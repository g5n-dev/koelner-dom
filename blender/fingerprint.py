"""Compare model content across two Blender 5.2 saves on the same platform.

    blender -b --factory-startup --disable-autoexec project.blend \
      --python-exit-code 1 -P blender/fingerprint.py -- --out project.json

The default summary intentionally excludes file previews, the UI, absolute paths,
storage layout and timestamps. --details lists the digest of each individual
block as well. For the same Blender version and host these should normally match.
This is an additional check, not a substitute for verify_project.py.
"""
import argparse, collections, hashlib, json, re, sys
from pathlib import Path

import bpy
import numpy as np


def serialize(record):
    return json.dumps(record, ensure_ascii=False, sort_keys=True,
                      separators=(',', ':'), allow_nan=False).encode('utf8')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def vector(values, key, dimension=1, dtype='<i4'):
    buf = np.empty(len(values)*dimension, dtype=dtype)
    if len(buf):
        values.foreach_get(key, buf)
    return sha(buf)


def name(item):
    return item.name if item else None


def default(socket):
    v = getattr(socket, 'default_value', None)
    if v is None or isinstance(v, (int, float, str)):
        return v
    if hasattr(v, 'name'):
        return v.name
    return list(v)


def shader(mat):
    tree = mat.node_tree
    if not tree:
        return []
    nodes = {}
    for n in tree.nodes:
        props = {k:getattr(n,k) for k in (
            'operation','blend_type','data_type','interpolation','projection','distribution',
            'extension','noise_dimensions','wave_type','wave_profile','vector_type',
            'gradient_type','mode','use_clamp','clamp_factor','clamp_result','space')
                 if hasattr(n,k)}
        if hasattr(n, 'image'):
            props['image'] = name(n.image)
        if hasattr(n, 'color_ramp'):
            ramp = n.color_ramp
            props['ramp'] = [ramp.interpolation, ramp.color_mode,
                             [[e.position, list(e.color)] for e in ramp.elements]]
        nodes[n.name] = [n.bl_idname, props, [default(s) for s in n.inputs],
                         [default(s) for s in n.outputs]]
    links = sorted((link.from_node.name, link.from_socket.identifier,
                    link.to_node.name, link.to_socket.identifier)
                   for link in tree.links)
    return nodes, links


def fingerprint(detail=False, raw=False):
    d = bpy.data
    record = collections.defaultdict(dict)
    sizes = collections.Counter()

    def add(group, block, item):
        record[group][block.name] = sha(serialize(item))

    for m in d.meshes:
        sizes['vertices'] += len(m.vertices)
        sizes['polygons'] += len(m.polygons)
        if not raw and re.match(r'^(L|P|T[1-5]) · ', m.name):
            # Plane cuts may assign different indices to equal surfaces.
            # The --raw-sections option retains index-sensitive values.
            if 'section_check' not in sys.modules:
                sys.path.insert(0, str(Path(__file__).resolve().parent))
            from section_check import surface
            add('sections', m, surface(m))
            continue
        add('positions', m, vector(m.vertices, 'co', 3, '<f4'))
        # Polygon offsets and their vertex sequences specify surface topology.
        # Internal edge numbers may change during parallel mesh assembly.
        add('faces', m, [vector(m.polygons, 'loop_start'), vector(m.loops, 'vertex_index')])
        add('assignment', m, [[name(x) for x in m.materials],
                              vector(m.polygons, 'material_index'),
                              vector(m.polygons, 'use_smooth', 1, '?')])
        add('uv', m, {u.name:vector(u.uv, 'vector', 2, '<f4') for u in m.uv_layers})
    for i in d.images:
        if i.type in {'RENDER_RESULT','COMPOSITING'}:
            continue
        pixels = np.empty(len(i.pixels), dtype='<f4')
        i.pixels.foreach_get(pixels)
        sizes['imagePixels'] += len(pixels)//4
        add('images', i, [list(i.size), i.colorspace_settings.name, sha(pixels)])
    for mat in d.materials:
        add('materials', mat, [list(mat.diffuse_color), shader(mat)])
    for world in d.worlds:
        add('worlds', world, [list(world.color), shader(world)])
    for txt in d.texts:
        add('texts', txt, txt.as_string())
    for o in d.objects:
        anim = o.animation_data
        add('objects', o, [o.type, name(o.data), name(o.parent),
                            name(anim.action) if anim else None,
                            [name(x.material) for x in o.material_slots]])
        add('transforms', o, [list(row) for row in o.matrix_basis])
    for a in d.actions:
        channels = []
        for layer in a.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for fc in bag.fcurves:
                        keys = fc.keyframe_points
                        sizes['channels'] += 1
                        sizes['keyframes'] += len(keys)
                        channels.append([bag.slot_handle, fc.data_path, fc.array_index,
                                         fc.extrapolation,
                                         vector(keys,'co',2,'<f4'),
                                         vector(keys,'interpolation'),
                                         vector(keys,'handle_left',2,'<f4'),
                                         vector(keys,'handle_right',2,'<f4')])
        add('actions', a, channels)
    for sc in d.scenes:
        add('scenes', sc, [name(sc.world), sc.frame_start, sc.frame_end, sc.render.fps,
                           sorted(o.name for o in sc.objects),
                           sorted((m.frame, m.name, name(m.camera)) for m in sc.timeline_markers)])
    result = {'blender':bpy.app.version_string, 'counts':dict(sizes),
              'blocks':{k:[len(v), sha(serialize(v))] for k,v in record.items()}}
    if detail:
        result['detail'] = record
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--details', action='store_true')
    ap.add_argument('--raw-sections', action='store_true',
                    help='Also require identical storage order for derived sections')
    ap.add_argument('--compare', type=Path)
    a = ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    if not bpy.app.background or not bpy.data.filepath:
        ap.error('Load a .blend in background mode')
    if a.out.exists() or a.out.suffix != '.json':
        ap.error('Provide a new .json path')
    result = fingerprint(a.details, a.raw_sections)
    with a.out.open('x', encoding='utf8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write('\n')
    print('Checked', result['counts'], flush=True)
    if a.compare:
        original = json.loads(a.compare.read_text(encoding='utf8'))
        for comp in [result,original]:
            comp.pop('detail',None)
        if result != original:
            changes = sorted(k for k in result['blocks'].keys() | original['blocks'].keys()
                             if result['blocks'].get(k) != original['blocks'].get(k))
            raise ValueError('Fingerprint differs. Check counts, app version and groups '+str(changes))
        print('All recorded fingerprints agree.')


if __name__ == '__main__':
    main()
