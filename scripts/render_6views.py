"""Unified Cycles OptiX renderer for Aperture 03 GT audit, hero, storyboard & video.

Strictly read-only with respect to the opened .blend file (never saves back).
Run via Blender 4.5.18 LTS:
  blender --background --factory-startup --disable-autoexec --offline-mode \
    gt_duplex_lab_space.blend --python scripts/render_6views.py -- \
    --mode audit --draft --out work/qa_v003
"""
from __future__ import annotations
import argparse
import math
import shutil
import subprocess
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

ROOT = Path.cwd().resolve()
sys.path.insert(0, str(ROOT / 'scripts'))
from binary_audit import strip_png


def parse_args():
    p = argparse.ArgumentParser(description='Render Aperture 03 audit/hero/storyboard/video.')
    p.add_argument('--mode', choices=('audit', 'hero', 'storyboard', 'all', 'video'), default='audit')
    p.add_argument('--cpu', action='store_true')
    p.add_argument('--draft', action='store_true')
    p.add_argument('--final', action='store_true')
    p.add_argument('--samples', type=int, default=0, help='Override Cycles samples (0 = mode default)')
    p.add_argument('--size', type=int, default=0, help='Square size for audit tiles (0 = mode default)')
    p.add_argument('--out', type=Path, default=Path('previews'))
    p.add_argument('--video-frames-dir', type=Path, default=None)
    p.add_argument('--video-name', type=str, default='duplex_lab_walkthrough.mp4')
    p.add_argument('--frame-start', type=int, default=1)
    p.add_argument('--frame-end', type=int, default=240)
    return p.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])


# Crisp 5x7 uppercase bitmap font (zero Pillow / external font dependencies)
FONT_5X7 = {
    'A': ('01110', '10001', '10001', '11111', '10001', '10001', '10001'),
    'B': ('11110', '10001', '10001', '11110', '10001', '10001', '11110'),
    'C': ('01111', '10000', '10000', '10000', '10000', '10000', '01111'),
    'D': ('11110', '10001', '10001', '10001', '10001', '10001', '11110'),
    'E': ('11111', '10000', '10000', '11110', '10000', '10000', '11111'),
    'F': ('11111', '10000', '10000', '11110', '10000', '10000', '10000'),
    'G': ('01111', '10000', '10000', '10111', '10001', '10001', '01111'),
    'H': ('10001', '10001', '10001', '11111', '10001', '10001', '10001'),
    'I': ('11111', '00100', '00100', '00100', '00100', '00100', '11111'),
    'J': ('00111', '00010', '00010', '00010', '10010', '10010', '01100'),
    'K': ('10001', '10010', '10100', '11000', '10100', '10010', '10001'),
    'L': ('10000', '10000', '10000', '10000', '10000', '10000', '11111'),
    'M': ('10001', '11011', '10101', '10101', '10001', '10001', '10001'),
    'N': ('10001', '11001', '10101', '10011', '10001', '10001', '10001'),
    'O': ('01110', '10001', '10001', '10001', '10001', '10001', '01110'),
    'P': ('11110', '10001', '10001', '11110', '10000', '10000', '10000'),
    'Q': ('01110', '10001', '10001', '10001', '10101', '10010', '01101'),
    'R': ('11110', '10001', '10001', '11110', '10100', '10010', '10001'),
    'S': ('01111', '10000', '10000', '01110', '00001', '00001', '11110'),
    'T': ('11111', '00100', '00100', '00100', '00100', '00100', '00100'),
    'U': ('10001', '10001', '10001', '10001', '10001', '10001', '01110'),
    'V': ('10001', '10001', '10001', '10001', '10001', '01010', '00100'),
    'W': ('10001', '10001', '10001', '10101', '10101', '11011', '10001'),
    'X': ('10001', '10001', '01010', '00100', '01010', '10001', '10001'),
    'Y': ('10001', '10001', '01010', '00100', '00100', '00100', '00100'),
    'Z': ('11111', '00001', '00010', '00100', '01000', '10000', '11111'),
    '0': ('01110', '10011', '10101', '10101', '11001', '10001', '01110'),
    '1': ('00100', '01100', '00100', '00100', '00100', '00100', '01110'),
    '2': ('01110', '10001', '00001', '00110', '01000', '10000', '11111'),
    '3': ('11110', '00001', '00001', '01110', '00001', '00001', '11110'),
    '4': ('00010', '00110', '01010', '10010', '11111', '00010', '00010'),
    '5': ('11111', '10000', '11110', '00001', '00001', '10001', '01110'),
    '6': ('01110', '10000', '11110', '10001', '10001', '10001', '01110'),
    '7': ('11111', '00001', '00010', '00100', '01000', '01000', '01000'),
    '8': ('01110', '10001', '10001', '01110', '10001', '10001', '01110'),
    '9': ('01110', '10001', '10001', '01111', '00001', '00001', '01110'),
    '_': ('00000', '00000', '00000', '00000', '00000', '00000', '11111'),
    '-': ('00000', '00000', '00000', '11111', '00000', '00000', '00000'),
    '/': ('00001', '00010', '00010', '00100', '01000', '01000', '10000'),
    ':': ('00000', '00100', '00100', '00000', '00100', '00100', '00000'),
    ' ': ('00000', '00000', '00000', '00000', '00000', '00000', '00000'),
}


def draw_label(canvas: np.ndarray, text: str, x: int, y: int, scale: int = 2) -> None:
    text = text.upper()
    pad_x, pad_y = 8 * scale // 2, 5 * scale // 2
    text_w = len(text) * (6 * scale) - scale
    text_h = 7 * scale
    h, w, _ = canvas.shape
    y0, y1 = max(0, y - pad_y), min(h, y + text_h + pad_y)
    x0, x1 = max(0, x - pad_x), min(w, x + text_w + pad_x)
    canvas[y0:y1, x0:x1] = (canvas[y0:y1, x0:x1].astype(np.float32) * 0.25 + np.array([14, 18, 22]) * 0.75).astype(np.uint8)
    cx = x
    for ch in text:
        glyph = FONT_5X7.get(ch, FONT_5X7[' '])
        for ry, row in enumerate(glyph):
            for rx, bit in enumerate(row):
                if bit == '1':
                    py0, py1 = y + ry * scale, y + (ry + 1) * scale
                    px0, px1 = cx + rx * scale, cx + (rx + 1) * scale
                    if 0 <= py0 < h and 0 <= px0 < w:
                        canvas[py0:min(h, py1), px0:min(w, px1)] = (242, 245, 248)
        cx += 6 * scale


def enable_cycles_gpu(scene) -> str:
    scene.render.engine = 'CYCLES'
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception:
        pass
    prefs_addon = bpy.context.preferences.addons.get('cycles')
    if not prefs_addon:
        scene.cycles.device = 'CPU'
        return 'CPU'
    cprefs = prefs_addon.preferences
    for backend in ('OPTIX', 'CUDA'):
        try:
            cprefs.compute_device_type = backend
            cprefs.get_devices()
            gpu_found = False
            for d in cprefs.devices:
                if d.type == backend:
                    d.use = True
                    gpu_found = True
                else:
                    d.use = False
            if gpu_found:
                scene.cycles.device = 'GPU'
                return backend
        except Exception:
            continue
    scene.cycles.device = 'CPU'
    return 'CPU'


def load_rgb(path: Path) -> np.ndarray:
    im = bpy.data.images.load(str(path), check_existing=False)
    w, h = im.size[0], im.size[1]
    buf = np.empty(w * h * 4, dtype=np.float32)
    im.pixels.foreach_get(buf)
    bpy.data.images.remove(im)
    arr = buf.reshape((h, w, 4))[::-1, :, :3]
    return np.clip(arr * 255.0 + 0.5, 0, 255).astype(np.uint8)


def save_png(path: Path, arr: np.ndarray) -> None:
    h, w, _ = arr.shape
    im = bpy.data.images.new(path.stem, width=w, height=h, alpha=False)
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, :3] = arr[::-1].astype(np.float32) / 255.0
    im.pixels.foreach_set(rgba.reshape(-1))
    im.filepath_raw = str(path)
    im.file_format = 'PNG'
    im.save()
    strip_png(path)
    bpy.data.images.remove(im)


def make_montage(paths: list[Path], labels: list[str], out_path: Path, cols: int = 3, border: int = 6) -> None:
    imgs = [load_rgb(p) for p in paths]
    th, tw, _ = imgs[0].shape
    rows = math.ceil(len(imgs) / cols)
    cw = cols * tw + (cols + 1) * border
    ch = rows * th + (rows + 1) * border
    canvas = np.full((ch, cw, 3), (20, 24, 29), dtype=np.uint8)
    scale = max(2, tw // 280)
    for idx, (img, text) in enumerate(zip(imgs, labels)):
        r, c = divmod(idx, cols)
        y0 = border + r * (th + border)
        x0 = border + c * (tw + border)
        canvas[y0:y0 + th, x0:x0 + tw] = img
        draw_label(canvas, text, x0 + 14, y0 + 14, scale=scale)
    save_png(out_path, canvas)


def is_roof_cutaway_object(obj) -> bool:
    name = obj.name
    role = str(obj.get('gt_role', ''))
    zone = str(obj.get('gt_zone', ''))
    family = str(obj.get('gt_family', ''))
    if obj.type == 'LIGHT':
        return False
    if zone == 'ROOF' or obj.get('gt_level', 0) == 2:
        return True
    if family in ('roof', 'skylight', 'skylight_frame', 'skylight_glass', 'photovoltaic', 'rooftop_extractor', 'coping', 'roof_seam', 'roof_beam', 'hvac_duct', 'hvac_saddle', 'cable_tray', 'track_lighting', 'linear_luminaire'):
        return True
    prefixes = (
        'A_L06_', 'M_L06_', 'Roof |', 'Oculus |', 'Coping |',
        'Spine | perimeter', 'Ledger | roof', 'Supply |', 'Power | ladder',
    )
    if name.startswith(prefixes):
        return True
    if role in ('roof', 'skylight') or 'ROOF' in name.upper() or 'SKYLIGHT' in name.upper():
        return True
    return False


def main():
    args = parse_args()
    if not args.final and (args.samples > 16 or args.size > 960):
        raise ValueError('Draft views limited to 16 spp and 960 px')
    out_dir = (ROOT / args.out).resolve() if not args.out.is_absolute() else args.out.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    scene = bpy.context.scene
    orig_camera = scene.camera
    orig_frame = scene.frame_current
    orig_res = (scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage)
    orig_engine = scene.render.engine
    orig_samples = scene.cycles.samples

    is_final = args.final and not args.draft
    samples = args.samples if args.samples > 0 else (96 if is_final else 8)
    audit_size = args.size if args.size > 0 else (960 if is_final else 312)
    hero_w, hero_h = (1920, 1080) if is_final else (960, 540)
    if args.mode in ('hero','all') and not is_final and args.size:
        hero_w, hero_h = args.size, round(args.size*9/16)
    story_w, story_h = (304, 171) if not is_final else (960, 540)

    try:
        if args.cpu:
            scene.render.engine = 'CYCLES'
            backend = scene.cycles.device = 'CPU'
            scene.cycles.use_denoising = True
            scene.cycles.denoiser = 'OPENIMAGEDENOISE'
            scene.cycles.denoising_use_gpu = False
        else:
            backend = enable_cycles_gpu(scene)
        scene.cycles.samples = samples
        scene.cycles.max_bounces = 8 if is_final else 6
        scene.cycles.diffuse_bounces = 4
        scene.cycles.glossy_bounces = 4
        scene.cycles.transmission_bounces = 8
        scene.cycles.transparent_max_bounces = 8
        scene.cycles.sample_clamp_direct = 16.0
        scene.cycles.sample_clamp_indirect = 8.0
        scene.render.resolution_percentage = 100
        scene.render.image_settings.file_format = 'PNG'
        scene.render.image_settings.color_mode = 'RGB'
        scene.render.film_transparent = False
        scene.view_settings.view_transform = 'AgX'
        try:
            scene.view_settings.look = 'AgX - Medium Contrast'
        except Exception:
            pass

        def make_cam(name: str, loc, target, lens: float = 35.0, ortho_scale: float | None = None):
            cd = bpy.data.cameras.new(name + '_DATA')
            cd.clip_start = 0.04
            cd.clip_end = 150.0
            if ortho_scale is not None:
                cd.type = 'ORTHO'
                cd.ortho_scale = ortho_scale
            else:
                cd.type = 'PERSP'
                cd.lens = lens
            co = bpy.data.objects.new(name, cd)
            scene.collection.objects.link(co)
            co.location = Vector(loc)
            direction = Vector(target) - Vector(loc)
            if abs(direction.x) < 1e-6 and abs(direction.y) < 1e-6:
                co.rotation_euler = (0.0, 0.0, 0.0) if direction.z < 0 else (math.pi, 0.0, 0.0)
            else:
                co.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
            return co, cd

        def render_view(stem: str, loc, target, w: int, h: int, lens: float = 35.0,
                        frame: int = 1, hide_roof: bool = False, ortho_scale: float | None = None) -> Path:
            co, cd = make_cam('TMP_CAM_' + stem, loc, target, lens=lens, ortho_scale=ortho_scale)
            prev_cam = scene.camera
            hidden = []
            stage = None
            try:
                # Temporary neutral shadow floor under the foundation for
                # exterior plates only. The saved GT envelope stays unchanged.
                if stem in {'front','back','left','right','three_quarter_back','04_rear_facade'}:
                    mesh = bpy.data.meshes.new('Studio_ground')
                    mesh.from_pydata([(x,y,-0.201) for x,y in [(-80,-80),(80,-80),(80,80),(-80,80)]],[],[(0,1,2,3)])
                    stage = bpy.data.objects.new('Studio_ground',mesh)
                    scene.collection.objects.link(stage)
                    mat = bpy.data.materials.new('Neutral_backdrop')
                    mat.diffuse_color = (0.36,0.40,0.44,1)
                    mesh.materials.append(mat)
                scene.camera = co
                scene.render.resolution_x = w
                scene.render.resolution_y = h
                scene.frame_set(frame)
                if hide_roof:
                    for obj in scene.objects:
                        if is_roof_cutaway_object(obj):
                            hidden.append((obj, obj.hide_render))
                            obj.hide_render = True
                bpy.context.view_layer.update()
                out_path = out_dir / f'{stem}.png'
                scene.render.filepath = str(out_path)
                bpy.ops.render.render(write_still=True)
                strip_png(out_path)
                return out_path
            finally:
                for obj, prev in hidden:
                    obj.hide_render = prev
                if stage is not None:
                    bpy.data.objects.remove(stage, do_unlink=True)
                    bpy.data.meshes.remove(mesh)
                    bpy.data.materials.remove(mat)
                scene.camera = prev_cam
                bpy.data.objects.remove(co, do_unlink=True)
                bpy.data.cameras.remove(cd, do_unlink=True)

        # 1) Six-view architectural audit (strictly matching bid's 6 required angles with clean breathing margin)
        if args.mode in ('audit', 'all'):
            audit_specs = [
                ('front',              (0.0, -21.2, 3.1),  (0.0, 0.0, 2.85), 38.0, None),
                ('back',               (0.0,  21.2, 3.1),  (0.0, 0.0, 2.85), 38.0, None),
                ('left',               (-18.6, 0.0, 3.1),  (0.0, 0.0, 2.85), 38.0, None),
                ('right',              ( 18.6, 0.0, 3.1),  (0.0, 0.0, 2.85), 38.0, None),
                ('top',                (0.0,   0.0, 19.0), (0.0, 0.0, 0.0),  35.0, 15.6),
                ('three_quarter_back', (14.4, 13.0, 8.2),  (0.0, 0.0, 2.65), 35.0, None),
            ]
            audit_files = []
            audit_labels = []
            for name, loc, tgt, lens, ortho in audit_specs:
                p = render_view(name, loc, tgt, audit_size, audit_size, lens=lens, frame=1, ortho_scale=ortho)
                audit_files.append(p)
                audit_labels.append(name.upper())
            make_montage(audit_files, audit_labels, out_dir / 'six_view_audit.png', cols=3)

        # 2) Five promised 1080p hero views
        if args.mode in ('hero', 'all'):
            # Check if scene defines custom hero camera presets via scene custom props
            hero_specs = [
                ('01_ground_floor_wide',  (0.0, -3.55, 1.75),  (0.0,  2.40, 1.95), 20.0, 40,  False, None),
                ('02_mezzanine_overview', (4.45, 3.55, 4.75),  (-1.8, -1.60, 1.65), 22.0, 95, False, None),
                ('03_cleanroom_detail',   (0.0,  0.10, 1.65),  (0.15, 3.35, 1.35), 26.0, 95,  False, None),
                ('04_rear_facade',        (-11.8, 12.2, 5.2),  (0.0,  0.50, 2.75), 35.0, 1,   False, None),
                ('05_roof_off_plan',      (0.0,   0.0, 16.5),  (0.0,  0.00, 0.00), 35.0, 95,  True,  13.2),
            ]
            # Allow scene to supply calibrated hero coordinates via scene['hero_cameras_json']
            if 'hero_cameras_json' in scene:
                import json
                custom = json.loads(scene['hero_cameras_json'])
                hero_specs = [
                    (c['name'], tuple(c['loc']), tuple(c['target']), float(c['lens']),
                     int(c['frame']), bool(c.get('hide_roof', False)), c.get('ortho_scale'))
                    for c in custom
                ]
            for name, loc, tgt, lens, fr, hide_r, ortho in hero_specs:
                render_view(name, loc, tgt, hero_w, hero_h, lens=lens, frame=fr, hide_roof=hide_r, ortho_scale=ortho)

        # 3) Storyboard from the ACTUAL scene walkthrough camera
        if args.mode in ('storyboard', 'all'):
            assert orig_camera is not None, 'Scene has no active walkthrough camera'
            scene.camera = orig_camera
            scene.render.resolution_x = story_w
            scene.render.resolution_y = story_h
            frames = [1, 40, 85, 135, 190, 240]
            s_files = []
            s_labels = []
            for f in frames:
                scene.frame_set(f)
                bpy.context.view_layer.update()
                fp = out_dir / f'story_f{f:03d}.png'
                scene.render.filepath = str(fp)
                bpy.ops.render.render(write_still=True)
                strip_png(fp)
                s_files.append(fp)
                s_labels.append(f'FRAME {f:03d}')
            make_montage(s_files, s_labels, out_dir / 'walkthrough_storyboard.png', cols=3)

        # 4) Full 10-second 240-frame walkthrough video
        if args.mode == 'video':
            assert orig_camera is not None, 'Scene has no active walkthrough camera'
            scene.camera = orig_camera
            vid_w, vid_h = (1920, 1080) if is_final else (960, 540)
            scene.render.resolution_x = vid_w
            scene.render.resolution_y = vid_h
            frames_dir = args.video_frames_dir or (ROOT / 'work' / 'tmp' / 'video_frames')
            frames_dir = (ROOT / frames_dir).resolve() if not frames_dir.is_absolute() else frames_dir.resolve()
            frames_dir.mkdir(parents=True, exist_ok=True)
            for f in range(args.frame_start, args.frame_end + 1):
                scene.frame_set(f)
                bpy.context.view_layer.update()
                fp = frames_dir / f'frame_{f:04d}.png'
                scene.render.filepath = str(fp)
                bpy.ops.render.render(write_still=True)
                strip_png(fp)
            if args.frame_start == 1 and args.frame_end == 240:
                ffmpeg = shutil.which('ffmpeg')
                assert ffmpeg, 'ffmpeg not found in PATH'
                mp4_out = out_dir / args.video_name
                cmd = [
                    ffmpeg, '-y', '-framerate', '24',
                    '-start_number', '1',
                    '-i', str(frames_dir / 'frame_%04d.png'),
                    '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
                    '-crf', '18', '-preset', 'medium', '-movflags', '+faststart',
                    str(mp4_out),
                ]
                subprocess.run(cmd, check=True)
                print(f'VIDEO_OK path={mp4_out.name} size={mp4_out.stat().st_size}', flush=True)

        print(f'RENDER_OK mode={args.mode} backend={backend} samples={samples} out={out_dir.name}', flush=True)
    finally:
        scene.camera = orig_camera
        scene.frame_set(orig_frame)
        scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = orig_res
        scene.render.engine = orig_engine
        scene.cycles.samples = orig_samples


if __name__ == '__main__':
    main()
