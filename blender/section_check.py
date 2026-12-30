"""Order-independent checks for derived sections in scenes 03, 04 and 12.

Use in Blender 5.2 with -- --out new-report.json. Optional --details records
hashes of individual meshes. Optional --compare accepts an earlier report.
The bmesh cutting operators can emit faces in different orders. Compare the
actual surfaces: group corners by their xyz and UV tuples, rotate each polygon
to a consistent starting corner while preserving winding, associate material
and smooth flag, then sort the records. Unused and duplicate points are included
in a separate sorted coordinate check. The tests operate on local mesh data.
Use fingerprint.py as well to compare object transforms and animation.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

import bpy
import numpy as np


def sha(x):
    return hashlib.sha256(x).hexdigest()


def digest(item):
    return sha(json.dumps(item, sort_keys=True, ensure_ascii=False).encode('utf-8'))


def select(values, key, dtype='<i4', n=1):
    buf = np.empty(len(values) * n, dtype=dtype)
    if len(buf):
        values.foreach_get(key, buf)
    if buf.dtype.kind == 'f':
        assert np.isfinite(buf).all()
        buf[buf == 0] = 0  # normalize signed zero
    return buf if n == 1 else buf.reshape(-1,n)


def byte_rows(matrix):
    m = np.ascontiguousarray(matrix)
    return m.view('V'+str(m.dtype.itemsize*m.shape[1])).ravel()


def rotate(indices):
    """Use the lexicographically first rotation. Resolve repeated minima too."""
    n, width = indices.shape
    offset = indices.argmin(axis=1)
    row = np.arange(n)
    out = indices[row[:,None], (offset[:,None]+np.arange(width)) % width]
    for r in np.nonzero((indices == out[:,0,None]).sum(axis=1) > 1)[0]:
        q = list(indices[r])
        out[r] = min(q[k:]+q[:k] for k in range(width) if q[k] == out[r,0])
    return out


def surface(mesh):
    xyz = select(mesh.vertices, 'co', '<f4', 3)
    vid = select(mesh.loops,'vertex_index')
    starts = select(mesh.polygons, 'loop_start')
    widths = np.diff(np.r_[starts, len(vid)])
    mid = select(mesh.polygons, 'material_index')
    smooth = select(mesh.polygons, 'use_smooth','?')
    uvs = [select(u.uv, 'vector', '<f4', 2) for u in mesh.uv_layers]

    def scan(layers):
        corner = np.column_stack([xyz[vid], *layers])
        book, ranks = np.unique(byte_rows(corner), return_inverse=True)
        ranks = ranks.ravel().astype('<i4')
        groups = {}
        for w in np.unique(widths):
            take = np.nonzero(widths == w)[0]
            idx = starts[take,None] + np.arange(w)
            faces = rotate(ranks[idx])
            rows = np.column_stack([faces, mid[take], smooth[take]]).astype('<i4',copy=False)
            groups[int(w)] = [len(take), sha(np.sort(byte_rows(rows)))]
        return digest([sha(book),groups])

    desc = dict(vertices=len(xyz), polygons=len(mid), positions=sha(np.sort(byte_rows(xyz))),
                materials=[m.name if m else '' for m in mesh.materials], faces=scan([]))
    if uvs:
        desc['layers'] = [x.name for x in mesh.uv_layers]
        desc['textured'] = scan(uvs)
    return desc


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', required=True, type=Path)
    ap.add_argument('--details', action='store_true')
    ap.add_argument('--compare', type=Path)
    opt = ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    if not bpy.app.background or not bpy.data.filepath or not __debug__:
        ap.error('Use a fresh Blender background session and load a model')
    if opt.out.exists() or opt.out.suffix != '.json':
        ap.error('Choose a new .json file')
    data = {}
    for m in bpy.data.meshes:
        if not re.match(r'^(L|P|T[1-5]) · ', m.name):
            continue
        data[m.name] = surface(m)
        if len(data) % 100 == 0:
            print('Checked',len(data),'derived meshes',flush=True)
    if not data:
        raise ValueError('No sections found')
    summary = dict(meshes=len(data), vertices=sum(v['vertices'] for v in data.values()),
                   polygons=sum(v['polygons'] for v in data.values()), digest=digest(data))
    report = dict(summary=summary)
    if opt.details:
        report['detail'] = data
    with opt.out.open('x',encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write('\n')
    print(summary)
    if opt.compare:
        expected = json.loads(opt.compare.read_text(encoding='utf-8'))
        if expected['summary'] != summary:
            if 'detail' in expected:
                mismatch = [k for k in data if data[k] != expected['detail'].get(k)]
                print('Different meshes',len(mismatch),mismatch[:5])
            raise ValueError('Section comparison failed')
        print('Section measurements agree.')


if __name__ == '__main__':
    main()
