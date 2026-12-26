"""Genuine, non-short-circuiting 7-module QA validator for Aperture 03 Blender GT.

Runs inside Blender 4.5.18 LTS with --background --factory-startup --disable-autoexec --python-exit-code 1.
All spatial, support, collision, door-sweep, stair-headroom, aisle-width, and camera assertions
are computed strictly from Blender's evaluated geometry, BVH trees, and ray casts.
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
import re
import shutil
import subprocess
import sys
import traceback
from collections import Counter
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path.cwd().resolve()
sys.path.insert(0, str(ROOT / 'scripts'))
from binary_audit import audit_files
from geometry_checks import (clashes, split_parts, supports, bearing_checks, mount_checks,
                             installation_checks, fitting_clashes, pivot_checks, EPS)
from fractions import Fraction


def parse_args():
    cli = argparse.ArgumentParser(description='7-module aggregated QA for Aperture 03 GT.')
    for flag in (
        'check-open', 'check-integrity', 'check-editability',
        'check-complexity', 'audit-spatial', 'check-provenance', 'check-delivery',
    ):
        cli.add_argument('--' + flag, action='store_true')
    cli.add_argument('--stage', choices=('draft', 'final'), default='draft')
    cli.add_argument('--binary', type=Path, action='append', default=[],
                     help='Additional in-project binary evidence for provenance audit')
    cli.add_argument('--out', type=Path, default=None)
    return cli.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])


args = parse_args()
OUT = None
if args.out is not None:
    OUT = (ROOT / args.out).resolve() if not args.out.is_absolute() else args.out.resolve()
    if not OUT.is_relative_to(ROOT):
        raise SystemExit('ERROR: --out must stay inside project workspace')
    OUT.mkdir(parents=True, exist_ok=True)

S = bpy.context.scene
O = S.objects
TOP_NAMES = (
    '01_Architecture_Shell',
    '02_Doors_Windows_Stairs',
    '03_MEP_Infrastructure',
    '04_Lab_Equipment_Furniture',
)
RECORDS: list[dict] = []


def add_rec(check_id: str, task_id: str, status: str, detail: str, **extra):
    rec = {'check_id': check_id, 'task_id': task_id, 'status': status, 'detail': detail}
    rec.update(extra)
    RECORDS.append(rec)
    print(f'[{status}] {check_id} ({task_id}): {detail}', flush=True)


def expect(check_id: str, task_id: str, ok: bool, detail: str, **extra):
    add_rec(check_id, task_id, 'PASS' if ok else 'FAIL', detail, **extra)


def save_json(filename: str, data):
    if OUT is not None:
        (OUT / filename).write_text(json.dumps(data, indent=2, ensure_ascii=False, default=str), encoding='utf-8')


def run_module(mod_name: str, task_id: str, fn):
    try:
        fn()
    except Exception as exc:
        add_rec(mod_name, task_id, 'ERROR', f'{type(exc).__name__}: {exc}',
                traceback=traceback.format_exc(limit=4))


def depsgraph():
    bpy.context.view_layer.update()
    return bpy.context.evaluated_depsgraph_get()


def col_objects(top_name: str) -> list:
    if top_name not in S.collection.children:
        return []
    seen = {}
    for obj in S.collection.children[top_name].all_objects:
        seen[obj.name] = obj
    return list(seen.values())


class EvalGeo:
    """Evaluated world-space triangle mesh with lazy BVHTree."""

    def __init__(self, obj, dg):
        ev = obj.evaluated_get(dg)
        self.obj = obj
        self.name = obj.name
        self.mesh = ev.data
        nv = len(self.mesh.vertices)
        buf = np.empty(nv * 3, dtype=np.float32)
        self.mesh.vertices.foreach_get('co', buf)
        mat = np.array(ev.matrix_world, dtype=np.float64)
        self.v = buf.reshape(-1, 3) @ mat[:3, :3].T + mat[:3, 3]
        self.lo = self.v.min(axis=0)
        self.hi = self.v.max(axis=0)
        self._tree = None

    @property
    def tree(self) -> BVHTree:
        if self._tree is None:
            tris = self.mesh.loop_triangles
            ids = np.empty(len(tris) * 3, dtype=np.int32)
            tris.foreach_get('vertices', ids)
            self._tree = BVHTree.FromPolygons(self.v.tolist(), ids.reshape(-1, 3).tolist(), all_triangles=True)
        return self._tree

    def ray(self, p, d, length: float):
        return self.tree.ray_cast(Vector(p), Vector(d), length)

    def aabb_overlap_min(self, other: 'EvalGeo') -> float:
        return float(np.min(np.minimum(self.hi, other.hi) - np.maximum(self.lo, other.lo)))


print('VERSION', bpy.app.version_string, bpy.app.build_hash.decode('ascii', 'ignore'), sys.version.split()[0], flush=True)


# ---------------------------------------------------------------------------
# A01: Open, Version, Units & Scene Baseline
# ---------------------------------------------------------------------------
def check_open():
    expect('A01_BLENDER_VERSION', 'A01', bpy.app.version == (4, 5, 18), f'Blender {bpy.app.version_string}')
    expect('A01_SAVED_FILEPATH', 'A01', bool(bpy.data.filepath), f'file={Path(bpy.data.filepath).name if bpy.data.filepath else ""}')
    expect('A01_METRIC_UNITS', 'A01', S.unit_settings.system == 'METRIC' and abs(S.unit_settings.scale_length - 1.0) < 1e-9,
           f'system={S.unit_settings.system} scale={S.unit_settings.scale_length}')
    missing_cols = [c for c in TOP_NAMES if c not in S.collection.children]
    expect('A01_TOP_COLLECTIONS', 'A01', not missing_cols, f'missing={missing_cols}')
    expect('A01_TIMELINE', 'A01', S.frame_start == 1 and S.frame_end == 240 and abs(S.render.fps / S.render.fps_base - 24.0) < 1e-6,
           f'frames={S.frame_start}..{S.frame_end} fps={S.render.fps}')
    expect('A01_OBJECT_COUNT', 'A01', len(O) > 100, f'objects={len(O)}')


# ---------------------------------------------------------------------------
# A02: Resource Integrity, Shaders, Animations & Naming Hygiene
# ---------------------------------------------------------------------------
def check_integrity():
    unpacked_paths = list(bpy.utils.blend_paths(absolute=False, packed=False))
    expect('A02_ZERO_LIBRARIES', 'A02', len(bpy.data.libraries) == 0, f'libraries={len(bpy.data.libraries)}')
    expect('A02_ZERO_EXTERNAL_PATHS', 'A02', len(unpacked_paths) == 0, f'unpacked_path_count={len(unpacked_paths)}')
    unpacked_imgs = [i.name for i in bpy.data.images if i.source not in ('GENERATED', 'VIEWER') and not i.packed_file]
    expect('A02_PACKED_IMAGES', 'A02', not unpacked_imgs, f'unpacked_images={unpacked_imgs}')
    expect('A02_NO_EMBEDDED_TEXT_OR_CACHE', 'A02', not bpy.data.texts and not bpy.data.cache_files,
           f'texts={len(bpy.data.texts)} caches={len(bpy.data.cache_files)}')
    expect('A02_WORLD_CAM_CYCLES', 'A02', bool(S.world and S.world.use_nodes and S.camera and S.render.engine == 'CYCLES'),
           f'engine={S.render.engine} world={bool(S.world)} cam={S.camera.name if S.camera else None}')

    meshes = [o for o in O if o.type == 'MESH']
    bad_meshes = []
    used_mats = set()
    for o in meshes:
        if not o.data.polygons or not o.data.materials or any(m is None for m in o.data.materials):
            bad_meshes.append(o.name)
            continue
        for p in o.data.polygons:
            if p.area <= 0 or p.material_index >= len(o.data.materials):
                bad_meshes.append(o.name)
                break
            used_mats.add(o.data.materials[p.material_index])
    expect('A02_VALID_MESHES', 'A02', not bad_meshes, f'meshes={len(meshes)} bad={bad_meshes[:8]}')

    def audit_node_tree(nt, visited=None) -> tuple[bool, set[str]]:
        if visited is None:
            visited = set()
        if nt is None or nt.name in visited:
            return True, set()
        visited.add(nt.name)
        if any(not lk.is_valid for lk in nt.links):
            return False, set()
        types = {nd.type for nd in nt.nodes}
        for nd in nt.nodes:
            if nd.type == 'GROUP' and nd.node_tree:
                ok_sub, sub_types = audit_node_tree(nd.node_tree, visited)
                if not ok_sub:
                    return False, types
                types |= sub_types
        return True, types

    bad_mats = []
    for m in used_mats:
        if not m.use_nodes or not m.node_tree:
            bad_mats.append((m.name, 'no_nodes'))
            continue
        outs = [n for n in m.node_tree.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output]
        ok_tree, ntypes = audit_node_tree(m.node_tree)
        if len(outs) != 1 or not outs[0].inputs['Surface'].is_linked or not ok_tree or 'BSDF_PRINCIPLED' not in ntypes:
            bad_mats.append((m.name, f'outs={len(outs)} ok={ok_tree}'))
    expect('A02_VALID_SHADERS', 'A02', not bad_mats and len(used_mats) >= 12,
           f'used_materials={len(used_mats)} bad={bad_mats[:6]}')

    from shader_checks import inspect_materials, render_probe
    ordered = sorted(used_mats,key=lambda m:m.name)
    inventory, invalid = inspect_materials(ordered)
    names = {m['group'] for m in inventory.values()}
    expect('A02_PARAMETER_LINKS','A02',not invalid and len(names)==len(ordered)==19,
           f'groups={len(names)} inputs={sum(len(m["parameters"]) for m in inventory.values())} invalid={invalid}')
    save_json('shader_parameters.json',inventory)
    if args.stage == 'final' and not invalid and len(ordered)==19:
        failures = render_probe(ordered, inventory, OUT)
        save_json('shader_parameters.json',inventory)
        expect('A02_PARAMETER_RESPONSE','A02', not failures, f'Cycles CPU 320x256 4spp probes=95 bad={failures}')

    doors = [o for o in O if o.get('gt_role') == 'door']
    bad_anim = []
    for o in doors + ([S.camera] if S.camera else []):
        act = o.animation_data.action if o.animation_data else None
        if not act or not act.fcurves:
            bad_anim.append(o.name)
            continue
        for fc in act.fcurves:
            if not fc.is_valid or len(fc.keyframe_points) < 3 or o.path_resolve(fc.data_path) is None:
                bad_anim.append(o.name)
                break
            if not all(math.isfinite(fc.evaluate(f)) for f in range(1, 241)):
                bad_anim.append(o.name)
                break
    animated = [o for o in O if o.animation_data and o.animation_data.action]
    if len(animated)!=5 or len(bpy.data.actions)!=5:
        bad_anim.append('unexpected actions')
    for o in animated:
        tracks = {(fc.data_path,fc.array_index) for fc in o.animation_data.action.fcurves}
        expected = ({('rotation_euler',2)} if o in doors else
                    {(path,i) for path in ('location','rotation_euler') for i in range(3)})
        if tracks!=expected:
            bad_anim.append((o.name,'unexpected channels'))
    expect('A02_ANIMATION_FCURVES', 'A02', len(doors) == 4 and not bad_anim,
           f'doors={len(doors)} bad_anim={bad_anim}')

    bad_names = [o.name for o in O if re.search(r'\.\d{3}$', o.name) or '|' in o.name]
    expect('A02_NAMING_HYGIENE', 'A02', not bad_names, f'bad_names={bad_names[:10]}')


# ---------------------------------------------------------------------------
# A03: Native Editability (Modifiers, Node Groups, Constraints, Independence)
# ---------------------------------------------------------------------------
def check_editability():
    mod_counts = Counter(m.type for o in O for m in o.modifiers)
    disabled_mods = [f'{o.name}:{m.name}' for o in O for m in o.modifiers if not (m.show_viewport and m.show_render)]
    expect('A03_ACTIVE_MODIFIERS', 'A03',
           not disabled_mods and mod_counts['SOLIDIFY'] >= 40 and mod_counts['BEVEL'] >= 150 and mod_counts['ARRAY'] >= 5,
           f'counts={dict(mod_counts)} disabled={disabled_mods[:6]}')

    # Ground slab MUST have real SOLIDIFY + BEVEL
    gslab = O.get('A_L00_GROUND_SLAB_01')
    gmods = {m.type for m in gslab.modifiers} if gslab else set()
    gthick = next((m.thickness for m in gslab.modifiers if m.type == 'SOLIDIFY'), 0.0) if gslab else 0.0
    expect('A03_GROUND_SLAB_SOLIDIFY', 'A03', {'SOLIDIFY', 'BEVEL'} <= gmods and abs(gthick-0.20) <= 0.002,
           f'mods={sorted(gmods)} thickness={round(gthick, 4)}m')

    # Mezzanine, roof, exterior shear & lintels retain SOLIDIFY + BEVEL
    must_solid = [
        o for o in O
        if o.get('gt_family') in ('mezzanine_slab', 'roof', 'shear_wall', 'lintel', 'sill', 'curtain_glass', 'cleanroom_glass')
    ]
    missing_solid = [o.name for o in must_solid if not ({'SOLIDIFY', 'BEVEL'} <= {m.type for m in o.modifiers})]
    expect('A03_SHELL_SOLIDIFY', 'A03', len(must_solid) >= 79 and not missing_solid,
           f'checked={len(must_solid)} missing={missing_solid[:6]}')

    # Stair tread ARRAY native parameter
    tread = O.get('S_L01_STAIR_TREAD_ARRAY')
    tarr = next((m for m in tread.modifiers if m.type == 'ARRAY'), None) if tread else None
    expect('A03_STAIR_ARRAY', 'A03',
           bool(tarr and tarr.count == 17 and tarr.use_constant_offset and np.allclose(tarr.constant_offset_displace, (0.0, 0.25, 3.0 / 18.0), atol=1e-4)),
           f'count={tarr.count if tarr else None} offset={tuple(round(x, 4) for x in tarr.constant_offset_displace) if tarr else None}')

    stair_errors = []
    for kind in ('TREAD', 'RISER', 'BEARING'):
        name = 'S_L01_STAIR_' + kind + '_ARRAY'
        obj = O.get(name)
        mods = {m.type: m for m in obj.modifiers} if obj else {}
        ar = mods.get('ARRAY')
        if not ('BEVEL' in mods and ar and ar.count == 17 and ar.use_constant_offset
                and not ar.use_relative_offset and not ar.use_object_offset
                and np.allclose(ar.constant_offset_displace, (0,0.25,1/6), atol=1e-4)):
            stair_errors.append(name)
    expect('A03_STAIR_STACKS', 'T02', not stair_errors, f'invalid={stair_errors}')

    # 4 Doors with signed LOCAL LIMIT_ROTATION 0..95 / -95..0
    doors = [o for o in O if o.get('gt_role') == 'door']
    bad_doors = []
    door_summary = []
    for o in doors:
        c = next((c for c in o.constraints if c.type == 'LIMIT_ROTATION'), None)
        sign = int(o.get('gt_swing_sign', 1))
        if not c or c.owner_space != 'LOCAL' or not (c.use_limit_x and c.use_limit_y and c.use_limit_z and c.use_transform_limit) or c.mute or abs(c.influence - 1.0) > 1e-6:
            bad_doors.append(o.name)
            continue
        bounds = sorted([round(math.degrees(v) * sign, 3) for v in (c.min_z, c.max_z)])
        if (bounds != [0.0, 95.0] or sign != (1 if o.name.endswith('_L') else -1)
                or max(abs(c.min_x), abs(c.max_x), abs(c.min_y), abs(c.max_y)) > 1e-6):
            bad_doors.append(f'{o.name}:{bounds}')
        door_summary.append((o.name, round(math.degrees(c.min_z), 1), round(math.degrees(c.max_z), 1)))
    expect('A03_DOOR_CONSTRAINTS', 'A03', len(doors) == 4 and not bad_doors,
           f'doors={door_summary} bad={bad_doors}')

    # Differentiated ShaderNodeTree node groups
    ngs = sorted(ng.name for ng in bpy.data.node_groups if ng.name.startswith('GT_MAT_'))
    expect('A03_SHADER_NODE_GROUPS', 'A03', len(ngs) >= 12, f'count={len(ngs)}')

    # All 48 countable fixtures & 14 instruments have unique mesh data blocks
    fixtures = [o for o in O if o.get('gt_role') == 'fixture' and o.get('gt_countable')]
    uniq_fix = len({o.data.name for o in fixtures})
    expect('A03_UNIQUE_FIXTURES', 'A03', len(fixtures) == 48 and uniq_fix == len(fixtures),
           f'fixtures={len(fixtures)} unique_meshes={uniq_fix}')

    equipment = fixtures + [o for o in O if o.get('gt_role')=='instrument' and o.get('gt_countable')]
    expect('A03_INDEPENDENT_ASSETS', 'T04', len(equipment)==62 and len({o.data for o in equipment})==62
           and all(o.data.users == 1 and o.visible_get() and not o.hide_render for o in equipment),
           f'count={len(equipment)} unique={len({o.data for o in equipment})}')

    # Real track lighting exists in MEP
    tracks = [o.name for o in col_objects('03_MEP_Infrastructure') if o.get('gt_family') == 'track_lighting']
    expect('A03_TRACK_LIGHTING', 'A03', len(tracks) >= 3, f'tracks={tracks}')


# ---------------------------------------------------------------------------
# A04: Complexity & Scene Inventory
# ---------------------------------------------------------------------------
def check_complexity():
    dg = depsgraph()
    col_counts = {n: len(col_objects(n)) for n in TOP_NAMES}
    fixtures = [o for o in O if o.get('gt_role') == 'fixture' and o.get('gt_countable')]
    devices = [o for o in O if o.get('gt_role') == 'instrument' and o.get('gt_countable')]
    families = Counter(o.get('gt_family', 'unknown') for o in fixtures)
    used_mats = sorted({
        o.data.materials[p.material_index].name
        for o in O if o.type == 'MESH'
        for p in o.data.polygons
        if p.material_index < len(o.data.materials) and o.data.materials[p.material_index]
    })
    low_fix = [o.name for o in fixtures if o.type != 'MESH' or o.hide_render or not o.visible_get() or len(o.data.polygons) < 25]

    def values(rna):
        result = {}
        for prop in rna.bl_rna.properties:
            if prop.type not in {'BOOLEAN','INT','FLOAT','ENUM','STRING'} or prop.is_readonly:
                continue
            v = getattr(rna,prop.identifier)
            if prop.type == 'STRING' and prop.identifier != 'name':
                continue
            result[prop.identifier] = list(v) if getattr(prop,'is_array',False) else v
        return result

    rows = []
    base_v = base_f = eval_v = eval_f = 0
    for o in O:
        e = o.evaluated_get(dg)
        bv = len(o.data.vertices) if o.type == 'MESH' else 0
        bf = len(o.data.polygons) if o.type == 'MESH' else 0
        ev = len(e.data.vertices) if o.type == 'MESH' else 0
        ef = len(e.data.polygons) if o.type == 'MESH' else 0
        base_v += bv; base_f += bf; eval_v += ev; eval_f += ef
        rows.append({
            'name': o.name,
            'role': o.get('gt_role'),
            'family': o.get('gt_family'),
            'level': o.get('gt_level'),
            'zone': o.get('gt_zone'),
            'support_id': o.get('gt_support_id'),
            'base_vf': [bv, bf],
            'eval_vf': [ev, ef],
            'modifiers': [m.type for m in o.modifiers],
            'constraints': [c.type for c in o.constraints],
            'modifier_settings': [values(m) for m in o.modifiers],
            'constraint_settings': [values(c) for c in o.constraints],
            'material_slots': [m.name for m in o.data.materials] if o.type=='MESH' else [],
            'animation': [dict(path=fc.data_path, axis=fc.array_index,
                               keys=[list(k.co) for k in fc.keyframe_points])
                          for fc in o.animation_data.action.fcurves] if o.animation_data and o.animation_data.action else [],
        })

    expect('A04_FIXTURE_COUNT', 'A04', len(fixtures) == 48 and len(families) == 13 and not low_fix,
           f'fixtures={len(fixtures)} families={len(families)} invalid={low_fix[:5]}')
    expect('A04_INSTRUMENT_COUNT', 'A04', len(devices) >= 14, f'instruments={len(devices)}')
    expect('A04_MATERIAL_VARIETY', 'A04', len(used_mats) >= 12, f'used_materials={len(used_mats)}')
    expect('A04_GEOMETRY_RICHNESS', 'A04', base_f >= 20000 and eval_f >= 200000 and eval_f > base_f,
           f'base_faces={base_f} evaluated_faces={eval_f} base_verts={base_v} eval_verts={eval_v}')

    inv = {
        'blender': bpy.app.version_string,
        'objects': len(O),
        'collections': col_counts,
        'fixtures': len(fixtures),
        'instruments': len(devices),
        'families': dict(families),
        'used_materials': used_mats,
        'base_vf': [base_v, base_f],
        'evaluated_vf': [eval_v, eval_f],
        'items': rows,
    }
    save_json('scene_inventory.json', inv)


# ---------------------------------------------------------------------------
# A05: Genuine Spatial Audit (T01-T04 + Full 240f Door Sweep + 240f Camera)
# ---------------------------------------------------------------------------
def audit_spatial():
    S.frame_set(1)
    dg = depsgraph()
    meshes = [o for o in O if o.type == 'MESH']
    G = {o.name: EvalGeo(o, dg) for o in meshes}
    spatial_out: dict = {}
    collision_out: dict = {'fixture_collisions': [], 'arch_collisions': [], 'door_collisions': [], 'camera_collisions': []}

    # --- T01: Exact Envelope (Above-Grade 12x9x6m + Total w/ Subgrade 12x9x6.2m) & Dense Enclosure Rays ---
    shell_objs = col_objects('01_Architecture_Shell')
    above_shell = [G[o.name] for o in shell_objs if o.type == 'MESH' and o.get('gt_envelope_part') != 'subgrade_foundation']
    all_shell = [G[o.name] for o in shell_objs if o.type == 'MESH']
    ext_above = np.max([g.hi for g in above_shell], axis=0) - np.min([g.lo for g in above_shell], axis=0)
    ext_total = np.max([g.hi for g in all_shell], axis=0) - np.min([g.lo for g in all_shell], axis=0)
    expect('A05_T01_ENVELOPE', 'T01',
           bool(np.allclose(ext_above, [12.0, 9.0, 6.0], atol=0.002) and np.allclose(ext_total, [12.0, 9.0, 6.2], atol=0.002)),
           f'above_grade={[round(float(x), 4) for x in ext_above]} with_foundation={[round(float(x), 4) for x in ext_total]}')

    elev_checks = [
        ('A_L00_GROUND_SLAB_01', 0.0),
        ('A_L02_OFFICE_DECK_01', 3.0),
        ('A_L02_STAIR_LANDING_01', 3.0),
        ('A_L06_COPING_SOUTH', 6.0),
        ('A_L06_COPING_NORTH', 6.0),
    ]
    bad_elev = [(n, round(float(G[n].hi[2]), 4) if n in G else None, z) for n, z in elev_checks if n not in G or abs(G[n].hi[2] - z) > 0.002]
    void_ok = ('A_L02_OFFICE_DECK_01' in G and G['A_L02_OFFICE_DECK_01'].lo[1] > 0.2 and G['A_L02_STAIR_LANDING_01'].lo[1] > 1.5)
    expect('A05_T01_ELEVATIONS', 'T01', not bad_elev and void_ok,
           f'bad_elev={bad_elev} double_height_void={void_ok}')

    # Enclosure ray tests against TRUE structural/glazing wall & roof panels ONLY (excludes decorative louvers/plaques!)
    ray_misses = []
    coverage_counts = {}
    facade_specs = [
        ('A_SOUTH', 1, -1, 4.5, 5.75, ('D_L01_ENTRY_LEAF_L', 'D_L01_ENTRY_LEAF_R')),
        ('A_NORTH', 1,  1, 4.5, 5.75, ()),
        ('A_WEST',  0, -1, 6.0, 4.12, ()),
        ('A_EAST',  0,  1, 6.0, 4.12, ()),
    ]
    for prefix, axis, side, half, span, extra_doors in facade_specs:
        cands = [
            g for n, g in G.items()
            if (n.startswith(prefix + '_') and g.obj.get('gt_role') in ('shell', 'glazing')) or n in extra_doors
        ]
        cnt = 0
        for u in np.arange(-span + 0.052, span, 0.10):
            for z in np.arange(0.041, 5.68, 0.10):
                p = [u, u, z]; p[axis] = side * (half + 0.05)
                d = [0.0, 0.0, 0.0]; d[axis] = -side
                if not any(g.ray(p, d, 0.55)[0] is not None for g in cands):
                    ray_misses.append((prefix, round(float(u), 3), round(float(z), 3)))
                cnt += 1
        coverage_counts[prefix] = cnt

    for label, z, dz, targets in [
        ('GROUND', -0.25, 1.0, [G['A_L00_GROUND_SLAB_01']]),
        ('ROOF',    6.10, -1.0, [g for g in G.values() if g.obj.get('gt_family') in ('roof', 'skylight_glass')]),
    ]:
        cnt = 0
        for x, y in itertools.product(np.arange(-5.74, 5.76, 0.10), np.arange(-4.24, 4.26, 0.10)):
            if not any(g.ray((x, y, z), (0.0, 0.0, dz), 0.60)[0] is not None for g in targets):
                ray_misses.append((label, round(float(x), 3), round(float(y), 3)))
            cnt += 1
        coverage_counts[label] = cnt

    # Probe the closed perimeter at sub-centimetre spacing, including the
    # original bypass coordinates. Exterior trim is never a substitute seal.
    entry = [g for n,g in G.items() if (n.startswith('A_SOUTH_') and g.obj.get('gt_role')=='shell')
             or n.startswith('D_L01_ENTRY_LEAF_')]
    probes = set()
    for sign in (-1,1):
        for x in (1.083,1.087,1.091,1.0935,1.095,1.099):
            probes.update((sign*x,z/1000) for z in range(10,2362,5))
    for z in (0.009,0.011,0.016,2.333,2.347,2.351,2.355,2.359):
        probes.update((x/1000,z) for x in range(-1100,1101,5))
    probes.update((x,z/1000) for x in (-0.001,0,0.001) for z in range(12,2358,5))
    # Sample both jamb and sill-return bevels on a 25 micrometre grid.
    # Use integer micrometres so both reported leak points are exact members.
    original_count = len(probes)
    for cx in (-1094000, -1044000, 1044000, 1094000):
        probes.update((x/1e6, z/1e6) for x in range(cx-2000, cx+2001, 25)
                      for z in range(6000, 10001, 25))
    probes.update((x/1e6, 0.0081) for x in range(-1100000, 1100001, 100))
    required = [(1.091,1.), (-1.091,1.), (0.5,2.355), (1.0939,0.0081), (-1.0939,0.0081)]
    probes.update(required)
    misses = [(x,z) for x,z in sorted(probes) if not any(
        g.ray((x,-4.55,z),(0,1,0),0.55)[0] is not None for g in entry)]
    expect('A05_T01_ENTRY_SEALS', 'T01', not misses,
           f'rays={len(probes)} misses={len(misses)} sample={misses[:5]}')
    spatial_out['entry'] = dict(count=len(probes), original_count=original_count, pitch_um=25,
                                misses=misses[:20], specific={str(p):p not in misses for p in required})
    expect('A05_T01_ENCLOSURE_RAYS', 'T01', not ray_misses,
           f'rays={sum(coverage_counts.values())} misses={len(ray_misses)} sample={ray_misses[:5]}')
    spatial_out['T01'] = {
        'above_grade_m': [round(float(x), 4) for x in ext_above],
        'total_with_foundation_m': [round(float(x), 4) for x in ext_total],
        'coverage_rays': coverage_counts,
        'misses': ray_misses[:20],
    }

    # --- T04: Individual foot supports and evaluated component SAT ---
    fixtures = [o for o in O if o.get('gt_role') == 'fixture' and o.get('gt_countable')]
    devices = [o for o in O if o.get('gt_role') == 'instrument' and o.get('gt_countable')]
    layouts = {}
    for name, g in G.items():
        layouts[name] = split_parts(g)
        _ = g.tree
    support_samples = []
    support_failures = []
    max_support_err = 0.0
    for o in fixtures + devices:
        g = G[o.name]
        sid = str(o.get('gt_support_id', ''))
        if sid not in G:
            support_failures.append((o.name, 'missing_support', sid))
            continue
        base = G[sid]
        errs = []
        try:
            points = list(supports(g))
        except (IndexError, ValueError, KeyError) as exc:
            support_failures.append((o.name, 'missing_component', str(exc)))
            continue
        for n, (x,y,z) in points:
            pt, normal, _, _ = base.ray((x,y,z+0.006), (0,0,-1), 0.12)
            if pt is None or normal.z < 0.9:
                support_failures.append((o.name, n, 'unsupported_foot', round(x,3), round(y,3), round(z,4)))
                continue
            errs.append(abs(float(pt.z)-z))
            support_samples.append([o.name,n,sid,round(float(x),5),round(float(y),5),round(float(z),6),round(errs[-1]*1000,6)])
        if errs:
            me = max(errs)
            max_support_err = max(max_support_err, me)
            if me > 0.002001:
                support_failures.append((o.name, 'err_gt_2mm', round(me, 5)))
        # Ensure inside interior floor bounds
        if not (g.lo[0] > -5.64 and g.hi[0] < 5.64 and g.lo[1] > -4.14 and g.hi[1] < 4.14):
            support_failures.append((o.name, 'outside_interior'))

    save_json('support_points.json', dict(samples=support_samples, failures=support_failures))
    pads = len({(p[0],p[1]) for p in support_samples})
    expect('A05_T04_SUPPORT_2MM', 'T04', not support_failures and pads==203 and len(fixtures)==48 and len(devices)==14,
           f'checked={len(fixtures) + len(devices)} pads={pads} samples={len(support_samples)} max_error_m={round(max_support_err, 6)} failures={support_failures[:6]}')

    # Test even support pairs, down to island level. Tangent planes have
    # zero depth and are accepted. Contained solids are still detected.
    fix_colls = []
    pairs = support_pairs = 0
    check_set = {o.name for o in fixtures+devices}
    for a,b in itertools.combinations(G.values(), 2):
        if a.name not in check_set and b.name not in check_set:
            continue
        pairs += 1
        if a.obj.get('gt_support_id') == b.name or b.obj.get('gt_support_id') == a.name:
            support_pairs += 1
        hits = clashes(a,b)
        if hits:
            fix_colls.append(dict(a=a.name,b=b.name,hits=hits))
    collision_out.update(fixture_collisions=fix_colls, pairs=pairs, support_pairs=support_pairs)
    expect('A05_T04_FIXTURE_COLLISIONS', 'T04', not fix_colls and support_pairs==62,
           f'pairs={pairs} support_pairs={support_pairs} collisions={len(fix_colls)} sample={str(fix_colls)[:600]}')

    # Critical Architectural/Stair/Cleanroom/MEP interference check (catches stair-pier, cleanroom-girder, etc.!)
    arch_colls = []
    stair_objs = [G[o.name] for o in O if o.type == 'MESH' and o.get('gt_role') == 'stair']
    pier_objs = [G[o.name] for o in O if o.type == 'MESH' and o.get('gt_role') == 'column']
    clean_objs = [G[o.name] for o in O if o.type == 'MESH' and o.get('gt_role') == 'cleanroom']
    girder_objs = [G[o.name] for o in O if o.type == 'MESH' and o.get('gt_family') == 'mezzanine_girder']
    lamps = [g for g in G.values() if g.obj.get('gt_family') in ('track_lighting','linear_luminaire')]
    plant = [g for g in G.values() if g.obj.get('gt_family') in
             ('hepa_diffuser','hvac_duct','hvac_saddle','cable_tray','roof_beam','mezzanine_slab','roof')]
    tests = list(itertools.product(stair_objs,pier_objs+clean_objs+lamps+[g for g in plant if g.obj.get("gt_family") in ("hvac_duct","cable_tray")]))
    tests += list(itertools.product(clean_objs,girder_objs+pier_objs))
    tests += list(itertools.combinations(lamps,2)) + list(itertools.product(lamps,clean_objs+plant+pier_objs+girder_objs))
    for a,b in tests:
        hits = clashes(a,b)
        if hits:
            arch_colls.append(dict(a=a.name,b=b.name,hits=hits))
    checks, errors = bearing_checks(G)
    spatial_out['stair_joints'] = checks
    expect('A05_T02_BEARINGS', 'T02', not errors, f'contacts={len(checks)} invalid={len(errors)} sample={errors[:4]}')
    checks, errors = mount_checks(G)
    spatial_out['mounts'] = checks
    expect('A05_MEP_MOUNTS','T02',not errors, f'contacts={len(checks)} invalid={len(errors)} sample={errors[:3]}')
    checks, errors = installation_checks(G)
    spatial_out['installation'] = dict(samples=checks, failures=errors)
    expect('A05_T02_INSTALLATION_CONTACT','T02',not errors,
           f'contacts={len(checks)} invalid={len(errors)} sample={errors[:3]}')
    fitting_pairs, fitting_errors = fitting_clashes(G)
    collision_out.update(fitting_pairs=fitting_pairs, fitting_collisions=fitting_errors)
    expect('A05_T02_FITTING_CLASHES','T02',not fitting_errors,
           f'pairs={fitting_pairs} collisions={len(fitting_errors)} sample={str(fitting_errors)[:450]}')
    expect('A05_MEP_LIGHTS','T02',len(lamps)==14 and not any(a['a'].startswith('M_') for a in arch_colls),
           f'lamps={len(lamps)} tested_pairs={len(tests)}')
    collision_out['arch_collisions'] = arch_colls
    expect('A05_T02_ARCH_CLASHES', 'T02', not arch_colls,
           f'arch_clashes={len(arch_colls)} sample={str(arch_colls)[:700]}')

    # --- T03: Door Sweep & Full 240-Frame BVH Clash Check ---
    doors = sorted([o for o in O if o.get('gt_role') == 'door'], key=lambda x: x.name)
    door_names = {o.name for o in doors}
    door_clashes = []
    door_peaks = {o.name: [999.0, -999.0] for o in doors}
    sample_frames = range(1,241)
    open_leaves = {}
    door_cache = {}
    pivot_samples, pivot_errors = [], []
    for f in sample_frames:
        S.frame_set(f)
        dg_f = depsgraph()
        cur_doors = []
        for o in doors:
            ev = o.evaluated_get(dg_f)
            sign = int(o.get('gt_swing_sign', 1))
            deg = math.degrees(ev.matrix_world.to_euler().z) * sign
            door_peaks[o.name][0] = min(door_peaks[o.name][0], deg)
            door_peaks[o.name][1] = max(door_peaks[o.name][1], deg)
            if deg < -0.05 or deg > 95.05 or (ev.matrix_world.translation - Vector(o['gt_hinge_xyz'])).length > 0.0005:
                door_clashes.append({'frame': f, 'door': o.name, 'reason': f'bad_angle_or_pivot:{deg:.2f}'})
            dg_geo = EvalGeo(o, dg_f)
            split_parts(dg_geo, layouts[o.name])
            if abs(deg-95.0) < 0.001:
                open_leaves[o.name] = dg_geo
            cur_doors.append(dg_geo)
            for other_name, other_g in G.items():
                if other_name in door_names or dg_geo.aabb_overlap_min(other_g) <= EPS:
                    continue
                key = (o.name,other_name,deg)
                if key not in door_cache:
                    door_cache[key] = clashes(dg_geo,other_g,first=True)
                if door_cache[key]:
                    door_clashes.append({'frame': f, 'door': o.name, 'hit': other_name, 'parts':door_cache[key]})
        checks, errors = pivot_checks(G, {g.name:g for g in cur_doors}, f)
        pivot_samples.extend(checks)
        pivot_errors.extend(errors)
        # Check paired leaves don't collide with each other
        for a, b in itertools.combinations(cur_doors, 2):
            if clashes(a,b,first=True):
                door_clashes.append({'frame': f, 'door': a.name, 'hit': b.name})

    S.frame_set(1)
    max_err = max((r[-1] for r in pivot_samples if r[-1] is not None), default=None)
    spatial_out['pivots'] = dict(count=len(pivot_samples), frames=len(sample_frames),
                                 max_error_mm=max_err, failures=pivot_errors[:20])
    save_json('pivot_contacts.json', dict(columns=['frame','negative_side','positive_side','xyz_m','error_mm'],
                                          samples=pivot_samples, failures=pivot_errors))
    expect('A05_T03_PIVOT_CONTACT','T03',not pivot_errors and len(pivot_samples)==24*len(sample_frames)+12,
           f'ENTRY+CLEAN frames={len(sample_frames)} contacts={len(pivot_samples)} max_error_mm={max_err} '
           f'invalid={len(pivot_errors)} sample={pivot_errors[:2]}')
    bad_range = [n for n, (lo, hi) in door_peaks.items() if abs(lo) > 0.05 or abs(hi - 95.0) > 0.05]
    collision_out['door_collisions'] = door_clashes
    expect('A05_T03_DOOR_SWEEP_240F', 'T03', len(doors)==4 and not door_clashes and not bad_range,
           f'frames_tested={len(sample_frames)} peaks={ {k: [round(v[0],1), round(v[1],1)] for k,v in door_peaks.items()} } clashes={len(door_clashes)} sample={door_clashes[:2]}')

    # --- T04: Real Obstacle-Bounded Corridor Widths (>= 1.50m) ---
    # Measure open leaves separately from fixed aisles, including both handles.
    openings = {}
    for label in ('ENTRY','CLEAN'):
        left = open_leaves.get('D_L01_'+label+'_LEAF_L')
        right = open_leaves.get('D_L01_'+label+'_LEAF_R')
        openings[label] = round(float(right.lo[0]-left.hi[0]),5) if left and right else 0
    expect('A05_T04_OPEN_THRESHOLDS','T04',min(openings.values())>=1.50, f'open_widths_m={openings}')
    def measure_aisle(axis: int, start: float, end: float, level_z: float, center: float) -> tuple[float, list[str]]:
        left, right = -100.0, 100.0
        near = ['', '']
        for g in G.values():
            if g.name in door_names:
                continue
            # Check ALL obstacles within human walk envelope [level_z + 0.01, level_z + 2.00]
            if g.hi[axis] <= start or g.lo[axis] >= end or g.hi[2] <= level_z + 0.01 or g.lo[2] >= level_z + 2.00:
                continue
            a, b = float(g.lo[1 - axis]), float(g.hi[1 - axis])
            if a <= center <= b:
                return 0.0, [g.name, g.name]
            if center < a < right:
                right = a; near[1] = g.name
            if left < b < center:
                left = b; near[0] = g.name
        return round(right - left, 4), near

    w_ground, near_g = measure_aisle(1, -4.05, 0.70, 0.0, 0.0)
    w_mezz, near_m = measure_aisle(0, -3.55, 1.50, 3.0, 1.60)
    expect('A05_T04_AISLE_CLEAR_WIDTH', 'T04', w_ground >= 1.50 and w_mezz >= 1.50,
           f'ground_aisle={w_ground}m ({near_g}) mezz_aisle={w_mezz}m ({near_m})')

    # --- T02: Full-Width Stair Treads, Landing & Continuous >= 2.00m Headroom ---
    floor_g = G['A_L00_GROUND_SLAB_01']
    land_g = G['A_L02_STAIR_LANDING_01']
    deck_g = G['A_L02_OFFICE_DECK_01']
    stair_g = G['S_L01_STAIR_TREAD_ARRAY']
    stair_x = -4.575
    head_fails = []
    min_head = 99.0
    min_head_hit = ''
    head_samples = 0

    def probe_walk_point(x: float, y: float, z: float, surf: EvalGeo, label: str):
        nonlocal min_head, min_head_hit, head_samples
        head_samples += 1
        pt, normal, _, _ = surf.ray((x, y, z + 0.06), (0.0, 0.0, -1.0), 0.085)
        if pt is None or abs(float(pt.z) - z) > 0.003 or normal.z < 0.95:
            head_fails.append((label, 'missing_step_surface', round(x, 3), round(y, 3), round(z, 3)))
            return
        head = 7.0
        blocker = ''
        for g in G.values():
            if g.hi[2] <= z + 0.01 or not (g.lo[0] <= x <= g.hi[0] and g.lo[1] <= y <= g.hi[1]):
                continue
            hit = g.ray((x, y, z + 0.01), (0.0, 0.0, 1.0), 7.0)
            if hit[0] is not None and (float(hit[0].z) - z) < head:
                head = float(hit[0].z) - z
                blocker = g.name
        if head < min_head:
            min_head = head
            min_head_hit = f'{label}@{blocker}'
        if head < 2.00:
            head_fails.append((label, 'headroom_lt_2m', round(x, 3), round(y, 3), round(z, 3), round(head, 4), blocker))

    # Ground approach from main axis to bottom of stair
    for x in np.linspace(stair_x, 0.0, 24):
        for y in np.linspace(-3.95, -2.55, 7):
            probe_walk_point(float(x), float(y), 0.0, floor_g, 'approach')
    # Walkable span from 30 mm inside each edge on all 17 treads
    for i in range(17):
        tz = (i + 1) * (3.0 / 18.0)
        ty = -2.325 + i * 0.25
        for x in np.linspace(stair_x - 0.72, stair_x + 0.72, 9):
            for dy in (-0.08, 0.0, 0.08):
                probe_walk_point(float(x), float(ty + dy), float(tz), stair_g, f'tread_{i + 1:02d}')
    # Upper landing & turn into mezzanine office
    for x in np.linspace(stair_x - 0.72, stair_x + 0.72, 9):
        for y in np.linspace(1.88, 3.35, 9):
            probe_walk_point(float(x), float(y), 3.0, land_g, 'landing')
    for x in np.linspace(-4.50, 1.40, 20):
        for y in np.linspace(1.85, 2.45, 5):
            probe_walk_point(float(x), float(y), 3.0, land_g if x < -3.72 else deck_g, 'mezz_walk')

    expect('A05_T02_STAIR_AND_HEADROOM', 'T02', not head_fails,
           f'samples={head_samples} min_headroom_m={round(min_head, 4)} ({min_head_hit}) fails={len(head_fails)} sample={head_fails[:4]}')

    # --- Camera Full 240-Frame Volumetric Clearance & Dual-Level Coverage ---
    cam_bad = []
    cam_pts = []
    for f in range(1, 241):
        S.frame_set(f)
        dg_f = depsgraph()
        pt = S.camera.matrix_world.translation.copy()
        cam_pts.append(pt)
        if not all(math.isfinite(c) for c in pt):
            cam_bad.append({'frame': f, 'reason': 'non_finite'})
            continue
        # Check clearance against ALL static meshes + evaluated doors at this exact frame
        for o in meshes:
            ev = o.evaluated_get(dg_f)
            loc = ev.matrix_world.inverted() @ pt
            # Fast AABB pre-filter in world space for non-doors
            if o.name not in door_names:
                g = G[o.name]
                if not (g.lo[0] - 0.20 <= pt.x <= g.hi[0] + 0.20 and
                        g.lo[1] - 0.20 <= pt.y <= g.hi[1] + 0.20 and
                        g.lo[2] - 0.20 <= pt.z <= g.hi[2] + 0.20):
                    continue
                if any(part.inside(np.array(pt)) for part in g.parts):
                    cam_bad.append({'frame': f, 'hit':o.name,'reason':'inside'})
                    break
            hit, hloc, _, _ = ev.closest_point_on_mesh(loc, distance=0.16)
            if hit:
                dist = (ev.matrix_world @ hloc - pt).length
                if dist < 0.14:
                    cam_bad.append({'frame': f, 'hit': o.name, 'dist_m': round(float(dist), 4)})
                    break
    S.frame_set(1)
    zs = [p.z for p in cam_pts]
    total_dist = sum((b - a).length for a, b in zip(cam_pts, cam_pts[1:]))
    dual_level = (min(zs) < 1.8 and max(zs) > 4.2 and total_dist > 14.0)
    collision_out['camera_collisions'] = cam_bad
    expect('A05_CAMERA_240F_CLEARANCE', 'T03', not cam_bad and dual_level,
           f'frames=240 path_len_m={round(total_dist, 2)} z_range=[{round(min(zs), 2)}, {round(max(zs), 2)}] clashes={len(cam_bad)} sample={cam_bad[:4]}')

    spatial_out['T02'] = {'samples': head_samples, 'min_headroom_m': round(min_head, 4), 'min_hit': min_head_hit, 'fails': head_fails[:10]}
    spatial_out['T03'] = {'door_peaks_deg': {k: [round(v[0], 2), round(v[1], 2)] for k, v in door_peaks.items()}, 'clashes': len(door_clashes)}
    spatial_out['T04'] = {'thresholds_m': openings, 'ground_aisle_m': w_ground, 'mezz_aisle_m': w_mezz, 'max_support_err_m': round(max_support_err, 6)}
    save_json('spatial_audit.json', spatial_out)
    save_json('collision_report.json', collision_out)
    save_json('camera_audit.json', {'frames': 240, 'path_len_m': round(total_dist, 3), 'z_min': round(min(zs), 3), 'z_max': round(max(zs), 3), 'clashes': cam_bad})


# ---------------------------------------------------------------------------
# A06: Provenance, Docs & Local-Path / Credential Hygiene Scan
# ---------------------------------------------------------------------------
def check_provenance():
    doc_files = [
        ROOT / 'README.md',
        ROOT / 'GT_SPEC_AND_TASKS.md',
        ROOT / 'LICENSE_AND_PROVENANCE.md',
        ROOT / 'UNIQUENESS_MANIFEST.md',
        ROOT / 'scripts' / 'audit_docs.py',
    ]
    doc_files.extend(ROOT/'scripts'/n for n in ('binary_audit.py','geometry_checks.py','shader_checks.py'))
    missing_docs = [str(p.relative_to(ROOT)) for p in doc_files if not p.exists()]
    if args.stage == 'final':
        expect('A06_REQUIRED_DOCS', 'A06', not missing_docs, f'missing={missing_docs}')
    else:
        add_rec('A06_REQUIRED_DOCS', 'A06', 'DEFERRED', f'draft stage (pending docs: {len(missing_docs)})')

    extra = [(ROOT / p).resolve() for p in args.binary]
    if any(not p.is_relative_to(ROOT) for p in extra):
        raise ValueError('binary must be inside project')
    reports = audit_files(ROOT, [Path(bpy.data.filepath).resolve(), *extra])
    save_json('binary_audit.json', reports)
    errors = [r for r in reports if r['issues']]
    blends = [(r['file'], r.get('codec'), r.get('raw_hits'), r.get('decoded_hits')) for r in reports if 'codec' in r]
    expect('A06_BINARY_PRIVACY', 'A06', bool(blends) and not errors,
           f'files={len(reports)} blends(raw,decoded)={blends} errors={str(errors)[:650]}')

    # Real hygiene scan across ALL deliverable scripts & docs (dynamic pattern avoids self-match)
    leak_pat = '|'.join([
        r'[A-Za-z]:\\' + 'Users' + r'\\',
        '/' + 'Users' + '/',
        r'BEGIN\s+PRIVATE\s+' + 'KEY',
        'sk-' + r'[A-Za-z0-9]{20,}',
        'ghp_' + r'[A-Za-z0-9]{20,}',
    ])
    leak_re = re.compile(leak_pat)
    scan_targets = list((ROOT / 'scripts').glob('*.py')) + [p for p in doc_files if p.exists() and p.suffix == '.md']
    leaks = []
    for fp in scan_targets:
        text = fp.read_text(encoding='utf-8', errors='ignore')
        for lineno, line in enumerate(text.splitlines(), 1):
            if leak_re.search(line):
                leaks.append(f'{fp.relative_to(ROOT)}:{lineno}')
    expect('A06_PATH_AND_SECRET_HYGIENE', 'A06', not leaks, f'scanned={len(scan_targets)} leaks={leaks[:8]}')


# ---------------------------------------------------------------------------
# A07: Delivery Artifacts & Real ffprobe Video Verification
# ---------------------------------------------------------------------------
def check_delivery():
    core = [ROOT / 'gt_duplex_lab_space.blend', ROOT / 'scripts' / 'verify_gt_space.py', ROOT / 'scripts' / 'render_6views.py']
    missing_core = [str(p.relative_to(ROOT)) for p in core if not p.exists()]
    expect('A07_LOADED_CANDIDATE', 'A07', Path(bpy.data.filepath).resolve() == core[0],
           f'opened={Path(bpy.data.filepath).name}')
    expect('A07_CORE_FILES', 'A07', not missing_core, f'missing={missing_core}')

    if args.stage == 'draft':
        add_rec('A07_FINAL_MEDIA', 'A07', 'DEFERRED', 'draft stage defers final 1080p/MP4 gate')
        return

    prev = ROOT / 'previews'
    req_imgs = [
        'six_view_audit.png',
        '01_ground_floor_wide.png',
        '02_mezzanine_overview.png',
        '03_cleanroom_detail.png',
        '04_rear_facade.png',
        '05_roof_off_plan.png',
    ]
    bad_imgs = []
    for name in req_imgs:
        p = prev / name
        if not p.exists() or p.stat().st_size < 10_000:
            bad_imgs.append(f'{name}:missing_or_tiny')
            continue
        im = bpy.data.images.load(str(p), check_existing=False)
        w, h = im.size[0], im.size[1]
        bpy.data.images.remove(im)
        if (w,h) != ((2904,1938) if name == 'six_view_audit.png' else (1920,1080)):
            bad_imgs.append(f'{name}:{w}x{h}')
    expect('A07_HERO_AND_SIX_VIEW_PNGS', 'A07', not bad_imgs, f'checked={len(req_imgs)} bad={bad_imgs}')

    mp4 = prev / 'duplex_lab_walkthrough.mp4'
    ffprobe = shutil.which('ffprobe')
    if not mp4.exists() or not ffprobe:
        expect('A07_MP4_FFPROBE', 'A07', False, f'mp4_exists={mp4.exists()} ffprobe={bool(ffprobe)}')
        return
    res = subprocess.run([
        ffprobe, '-v', 'error', '-count_frames', '-select_streams', 'v:0',
        '-show_entries', 'stream=codec_name,width,height,pix_fmt,r_frame_rate,avg_frame_rate,nb_read_frames,duration',
        '-show_entries', 'format=duration,size', '-of', 'json', str(mp4),
    ], capture_output=True, text=True, check=False)
    ok_vid = False
    vid_detail = f'ffprobe_rc={res.returncode}'
    if res.returncode == 0:
        info = json.loads(res.stdout)
        save_json('ffprobe_video.json',info)
        st = info['streams'][0]
        dur = float(info['format']['duration'])
        nf = int(st.get('nb_read_frames', 0))
        ok_vid = (
            st.get('codec_name') == 'h264'
            and int(st.get('width', 0)) == 1920
            and int(st.get('height', 0)) == 1080
            and st.get('pix_fmt') == 'yuv420p'
            and not res.stderr.strip()
            and Fraction(st['r_frame_rate']) == Fraction(st['avg_frame_rate']) == 24
            and abs(float(st['duration']) - 10) <= 0.001
            and nf == 240
            and abs(dur - 10.0) < 0.08
        )
        vid_detail = f"{st.get('codec_name')} {st.get('width')}x{st.get('height')} {st.get('pix_fmt')} fps={st['r_frame_rate']} avg={st['avg_frame_rate']} frames={nf} dur={dur:.3f}s"
    expect('A07_MP4_FFPROBE', 'A07', ok_vid, vid_detail)


# ---------------------------------------------------------------------------
# Execute Selected or All 7 Modules Without Short-Circuiting
# ---------------------------------------------------------------------------
selected = {
    'open': args.check_open,
    'integrity': args.check_integrity,
    'editability': args.check_editability,
    'complexity': args.check_complexity,
    'spatial': args.audit_spatial,
    'provenance': args.check_provenance,
    'delivery': args.check_delivery,
}
run_all = not any(selected.values())

if run_all or selected['open']:
    run_module('A01_MODULE', 'A01', check_open)
if run_all or selected['integrity']:
    run_module('A02_MODULE', 'A02', check_integrity)
if run_all or selected['editability']:
    run_module('A03_MODULE', 'A03', check_editability)
if run_all or selected['complexity']:
    run_module('A04_MODULE', 'A04', check_complexity)
if run_all or selected['spatial']:
    run_module('A05_MODULE', 'A05', audit_spatial)
if run_all or selected['provenance']:
    run_module('A06_MODULE', 'A06', check_provenance)
if run_all or selected['delivery']:
    run_module('A07_MODULE', 'A07', check_delivery)

counts = Counter(r['status'] for r in RECORDS)
failed = counts['FAIL'] + counts['ERROR'] + counts['BLOCKED']
summary = {
    'stage': args.stage,
    'modules': [k for k,v in selected.items() if run_all or v],
    'file': Path(bpy.data.filepath).name,
    'media_scope': 'format, dimensions, integrity and privacy; render revision and appearance require visual review',
    'counts': dict(counts),
    'exit_code': 0 if failed == 0 else 1,
    'records': RECORDS,
}
save_json('summary.json', summary)
print(f"QA_SUMMARY PASS={counts['PASS']} FAIL={counts['FAIL']} BLOCKED={counts['BLOCKED']} ERROR={counts['ERROR']} stage={args.stage}", flush=True)
sys.exit(0 if failed == 0 else 1)
