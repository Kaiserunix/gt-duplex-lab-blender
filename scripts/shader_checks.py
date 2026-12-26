"""Isolated, deterministic Cycles swatch tests. No changes to the saved file."""
from pathlib import Path
import tempfile
import bpy
import bmesh
import numpy as np
from binary_audit import strip_png

FIELDS = ('Base Color','Roughness','Metallic','Texture Scale','Bump Distance')


def value(s):
    return float(s.default_value) if s.type == 'VALUE' else list(s.default_value)


def inspect_materials(mats):
    results, bad = {}, []
    for mat in mats:
        nodes = mat.node_tree.nodes
        gs = [n for n in nodes if n.type=='GROUP' and n.node_tree]
        if len(gs)!=1:
            bad.append([mat.name,'missing group'])
            continue
        group = gs[0]
        tree = group.node_tree
        reached, queue = set(), [n for n in tree.nodes if n.type=='GROUP_OUTPUT' and n.is_active_output]
        while queue:
            node = queue.pop()
            if node in reached:
                continue
            reached.add(node)
            for socket in node.inputs:
                if socket.enabled:
                    queue.extend(l.from_node for l in socket.links if l.is_valid and not l.is_muted)
        params = {}
        for socket in group.inputs:
            linked = [f'{lk.to_node.name}.{lk.to_socket.name}' for n in tree.nodes if n.type=='GROUP_INPUT'
                      for out in n.outputs if out.identifier == socket.identifier for lk in out.links
                      if lk.is_valid and not lk.is_muted and lk.to_node in reached
                      and lk.to_socket.enabled and not lk.to_node.mute]
            params[socket.name] = dict(value=value(socket), live_links=linked)
            if not linked or socket.is_linked:
                bad.append([tree.name,socket.name])
        if set(params)!=set(FIELDS) or len(group.inputs)!=5:
            bad.append([tree.name,'socket schema'])
        results[mat.name] = dict(group=tree.name, parameters=params)
    return results, bad


def render_probe(mats, inventory, out):
    """Each material gets a separate tile. Keep the seed, light and camera fixed.
    Direct illumination only, so one tile cannot change a neighbour's bounce.
    """
    sc = bpy.data.scenes.new('QA_parameter_swatches')
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = 4
    sc.cycles.use_denoising = False
    sc.cycles.use_adaptive_sampling = False
    sc.cycles.max_bounces = 0
    sc.cycles.seed = 138
    sc.render.resolution_percentage = 100
    sc.render.resolution_x, sc.render.resolution_y = 320, 256
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_depth = '16'
    sc.render.image_settings.color_mode = 'RGB'
    sc.render.dither_intensity = 0.0
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.exposure = -2
    copies = []
    objects = []
    def put(data, location):
        o = bpy.data.objects.new(data.name, data)
        objects.append(o)
        sc.collection.objects.link(o)
        o.location = location
        return o
    try:
        cam = bpy.data.cameras.new('Probe_camera')
        sc.camera = put(cam,(0,0,12))
        cam.type = 'ORTHO'
        cam.ortho_scale = 10
        for i, (power, rot) in enumerate(((6,(0.52,-0.4,0)),(2,(-0.6,0.7,0.3)))):
            sun = bpy.data.lights.new('Probe_light_'+str(i),'SUN')
            sun.energy, sun.angle = power, 0.32
            put(sun,(0,0,8)).rotation_euler = rot
        for i, mat in enumerate(mats):
            mesh = bpy.data.meshes.new('Probe_' + mat.name)
            bm = bmesh.new()
            bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=0.86)
            bm.to_mesh(mesh)
            bm.free()
            for poly in mesh.polygons:
                poly.use_smooth = True
            obj = put(mesh,(2*(i%5)-4,2*(i//5)-3,0))
            obj.visible_shadow = False
            copy = mat.copy()
            copies.append(copy)
            mesh.materials.append(copy)
        groups = [next(n for n in m.node_tree.nodes if n.type=='GROUP') for m in copies]
        errors = []
        with tempfile.TemporaryDirectory(dir=out if out else None) as tmp:
            def draw(stem):
                path = (out or Path(tmp)) / ('swatches_' + stem + '.png')
                sc.render.filepath = str(path)
                if bpy.ops.render.render(scene=sc.name, write_still=True) != {'FINISHED'}:
                    raise RuntimeError('Cycles did not complete')
                strip_png(path)
                im = bpy.data.images.load(str(path), check_existing=False)
                try:
                    pixels = np.empty(320*256*4,np.float32)
                    im.pixels.foreach_get(pixels)
                    return pixels.reshape(256,320,4)[:,:,:3].copy()
                finally:
                    bpy.data.images.remove(im)
            baseline = draw('baseline')
            for j, field in enumerate(FIELDS):
                old = [value(group.inputs[field]) for group in groups]
                for v, group in zip(old,groups):
                    if j == 0:
                        new = [0.94,0.012,0.29,1.]
                    elif j in (1,2):
                        new = 0.02 if v > 0.5 else 0.93
                    elif j == 3:
                        new = v*31.7 if v < 10 else v*0.23
                    else:
                        new = 0.065
                    group.inputs[field].default_value = new
                changed = draw(str(j+1))
                for i, (mat, group) in enumerate(zip(mats,groups)):
                    row, col = (i//5)*64, (i%5)*64
                    sl = np.s_[row+6:row+58, col+6:col+58, :]
                    diff = np.abs(changed[sl]-baseline[sl])
                    count = int((diff.max(2)>0.0001).sum())
                    inventory[mat.name]['parameters'][field].update(
                        test_value=value(group.inputs[field]), changed_pixels=count, max_delta=float(diff.max()))
                    if not np.isfinite(diff).all() or count < 4:
                        errors.append([mat.name,field,count])
                    group.inputs[field].default_value = old[i]
        return errors
    finally:
        for obj in objects:
            data = obj.data
            bpy.data.objects.remove(obj, do_unlink=True)
            bpy.data.batch_remove(ids=[data])
        for mat in copies:
            bpy.data.materials.remove(mat)
        bpy.data.scenes.remove(sc)
