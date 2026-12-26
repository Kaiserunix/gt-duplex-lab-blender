"""Part-level tests for the lab's mesh islands (convex panels, boxes, rods and bevels)."""
import itertools
from functools import cached_property
import numpy as np

EPS = 0.00005  # 0.05 mm numerical tolerance on normalized axes


def indices(seq, width):
    buf = np.empty(len(seq) * width, dtype=np.int32)
    seq.foreach_get('vertices', buf)
    return buf.reshape(-1, width)


def islands(mesh):
    edges = indices(mesh.edges, 2)
    roots = np.arange(len(mesh.vertices))
    while True:
        a, b = roots[edges].T
        different = a != b
        if not different.any():
            break
        np.minimum.at(roots, np.maximum(a, b), np.minimum(a, b))
        roots = roots[roots]
    order = roots.argsort(kind='stable')
    groups = np.split(order, np.flatnonzero(np.diff(roots[order])) + 1)
    return roots, groups


def topology(mesh):
    roots, groups = islands(mesh)
    tris = indices(mesh.loop_triangles, 3)
    ids = roots[tris[:, 0]]
    order = ids.argsort(kind='stable')
    tri_groups = np.split(tris[order], np.flatnonzero(np.diff(ids[order])) + 1)
    if len(groups) != len(tri_groups):
        raise ValueError('mesh contains loose geometry')
    return [(vs, np.searchsorted(vs, ts)) for vs, ts in zip(groups, tri_groups)]


def axes(rows):
    lengths = np.linalg.norm(rows, axis=1)
    mask = lengths > 1e-12
    unit = rows[mask] / lengths[mask, None]
    return unit[np.unique(unit.round(7), axis=0, return_index=True)[1]]


class Part:
    def __init__(self, index, vertices, tris):
        self.i = index
        self.v = vertices
        self.t = tris
        self.lo = vertices.min(axis=0)
        self.hi = vertices.max(axis=0)
        self.center = (self.lo + self.hi) / 2

    @cached_property
    def normals(self):
        a, b, c = self.v[self.t.T]
        return axes(np.cross(b-a, c-a))

    @cached_property
    def edges(self):
        a, b, c = self.v[self.t.T]
        return axes(np.vstack((a-b, b-c, c-a)))

    def inside(self, point):
        if np.any(point <= self.lo) or np.any(point >= self.hi):
            return False
        a, b, c = self.v[self.t.T]
        n = np.cross(b-a, c-a)
        return bool(np.all(np.einsum('ij,ij->i', point-a, n) <= 1e-12))

    def penetrates(self, other):
        # All face normals and edge cross products. Includes full containment.
        def separated(dirs):
            for j in range(0, len(dirs), 128):
                d = dirs[j:j+128].T
                u, v = self.v @ d, other.v @ d
                if np.any(u.max(0) - v.min(0) <= EPS) or np.any(v.max(0) - u.min(0) <= EPS):
                    return True
            return False
        if separated(self.normals) or separated(other.normals):
            return False
        # A common interior point is a positive witness even for nested solids.
        if self.inside(other.center) or other.inside(self.center):
            return True
        for edge in self.edges:
            if separated(axes(np.cross(edge, other.edges))):
                return False
        return True


def split_parts(g, layout=None):
    layout = layout if layout is not None else topology(g.mesh)
    parts = [Part(i, g.v[vs], ts) for i, (vs, ts) in enumerate(layout)]
    g.parts = parts
    g.lower = np.array([p.lo for p in parts])
    g.upper = np.array([p.hi for p in parts])
    return layout


def clashes(a, b, first=False):
    if a.aabb_overlap_min(b) <= EPS:
        return []
    for g in (a, b):
        if not hasattr(g, 'parts'):
            split_parts(g)
    mask = (np.minimum(a.upper[:, None], b.upper) - np.maximum(a.lower[:, None], b.lower) > EPS).all(2)
    hits = []
    for i, j in zip(*np.where(mask)):
        u, v = a.parts[i], b.parts[j]
        if u.penetrates(v):
            overlap = np.minimum(u.hi, v.hi) - np.maximum(u.lo, v.lo)
            hits.append(dict(parts=[int(i), int(j)], overlap_aabb_mm=(1000*overlap).round(3).tolist()))
            if first:
                break
    return hits


# Independent native component ordinals in construction order. These are
# identities, not height filters. A lifted or missing caster must still fail.
CONTACTS = {
    'esd_bench': (1, 3, 6, 8), 'design_desk': (1, 3, 6, 8),
    'lab_stool': (1, 3, 5, 7, 9), 'task_chair': (1, 3, 5, 7, 9),
    'review_chair': (1, 3, 5, 7, 9), 'review_table': (0, 2),
    'stock_rack': tuple(range(8)), 'service_cart': (0, 2, 5, 7),
    'oscilloscope': (0, 1, 2, 3), 'laminar_workstation': (10,),
    'iso_locker': (0,), 'instrument_tower': (0,), 'archive_cabinet': (0,),
    'specimen_vitrine': (0,), 'micro_additive_cell': (0,), 'stereo_optics': (0,),
    'cad_display': (0,), 'keypad': (0,)
}


def supports(g):
    """Match each structural base island to its modifier-evaluated counterpart."""
    obj = g.obj
    _, groups = islands(obj.data)
    world = np.array(obj.matrix_world)
    pts = np.array([v.co[:] for v in obj.data.vertices]) @ world[:3, :3].T + world[:3, 3]
    if len(groups) != len(g.parts):
        raise ValueError('unexpected change of support topology')
    used = set()
    for n in CONTACTS[obj['gt_family']]:
        native = pts[groups[n]]
        cost = (np.abs(g.lower - native.min(0)) + np.abs(g.upper - native.max(0))).sum(1)
        k = int(cost.argmin())
        if k in used or cost[k] > 0.05:
            raise ValueError('ambiguous evaluated support')
        used.add(k)
        part = g.parts[k]
        bottom = part.v[part.v[:, 2] <= part.lo[2] + 0.00001]
        center = bottom.mean(axis=0)
        # Test wide bases at inset corners as well as center. Narrow wheel
        # contacts use the midline of the actual bottom patch.
        yield n, center
        if np.min(np.ptp(bottom[:, :2], axis=0)) > 0.08:
            for sx, sy in itertools.product((-1, 1), repeat=2):
                yield n, center + np.ptp(bottom, axis=0) * (sx*0.35, sy*0.35, 0)


def bearing_checks(G):
    failures = []
    samples = []
    def join(label, a, b, start, axis, span, should):
        direction = np.zeros(3)
        direction[axis] = 1
        p = np.array(start, float)
        q = p + span * direction
        u = G[a].ray(q, -direction, span)[0] if a in G else None
        v = G[b].ray(p, direction, span)[0] if b in G else None
        pair = [None if t is None else round(float(t[axis]), 6) for t in (u, v)]
        samples.append([label, a, b, pair])
        if None in pair or max(abs(x-should) for x in pair) > EPS or abs(pair[0]-pair[1]) > EPS:
            failures.append([label, pair])
    seats = 'S_L01_STAIR_BEARING_ARRAY'
    tread = 'S_L01_STAIR_TREAD_ARRAY'
    for i in range(17):
        z = (i+1)/6
        for k, side in ((-1, 'WEST'), (1, 'EAST')):
            rail = 'S_L01_STAIR_STRINGER_RAIL_' + side
            joint = -4.575 + k * 0.754
            for dy in (-0.022, 0.022):
                y = -2.325 + i*0.25 + dy
                label = f'{side}-{i+1:02d}@{dy}'
                join(label+'-seat', seats, tread, (-4.575+k*0.71, y, z-0.070), 2, 0.018, z-0.062)
                a, b = (rail, seats) if k < 0 else (seats, rail)
                join(label+'-web', a, b, (joint-0.010, y, z-0.072), 0, 0.020, joint)
    return samples, failures


def mount_checks(G):
    failures = []
    log = []
    def contact(a, b, p, d, distance):
        p = np.array(p)
        d = np.array(d)
        u = G[a].ray(p+d*distance, -d, distance)[0] if a in G else None
        v = G[b].ray(p, d, distance)[0] if b in G else None
        gap = None if u is None or v is None else round(float((v-u).length)*1000, 4)
        log.append([a, b, p.tolist(), gap])
        if gap is None or gap > 0.05:
            failures.append(log[-1])
    mount = 'M_L02_CONFERENCE_VESA_BRACKET'
    for z in (4.18, 4.54):
        contact('M_L02_CONFERENCE_WALL_DISPLAY', mount, (5.59, 2.55, z), (1,0,0), 0.018)
        contact(mount, 'D_L00_A_EAST_MULLIONS_LOUVERS', (5.692,2.895,z), (1,0,0), 0.016)
        # Also prove continuity through the intermediate arm and bearing plates.
        if mount in G:
            m = G[mount]
            for x in (5.615, 5.688):
                before = m.ray((x-0.004,2.895,z), (1,0,0), 0.008)[0]
                after = m.ray((x+0.004,2.895,z), (-1,0,0), 0.008)[0]
                if any(h is None or abs(h.x-x)>EPS for h in (before,after)):
                    failures.append([mount,'arm',x,z])
    for k, side in ((-1,'W'), (1,'E')):
        for dx in (-0.32,0.32):
            contact('M_L01_CLEAN_HEPA_DIFFUSER_'+side, 'A_L02_OFFICE_DECK_01',
                    (k*0.85+dx,2.65,2.8), (0,0,1), 0.03)
    return log, failures


def joint_error(a, b, xyz, axis):
    """At a nominal interface, find the opposing faces of two evaluated solids.

    a lies on the negative side of the axis. Rays start 1 mm inside the
    opposite side so a missing face cannot be rescued by distant geometry.
    Return the largest of the position and separation errors, in mm.
    """
    p = np.array(xyz, dtype=float)
    d = np.eye(3)[axis]
    coords = []
    for g, sign in ((a, 1), (b, -1)):
        if g is None or g.obj.hide_render or not g.obj.visible_get():
            return None
        hit, normal, _, _ = g.ray(p + sign*0.001*d, -sign*d, 0.002)
        # Coplanar islands of a single object can return either face at a tie.
        if hit is None or (abs(normal[axis]) if a is b else normal[axis]*sign) < 0.99:
            return None
        coords.append(hit[axis])
    return round(float(np.ptp([p[axis], *coords]))*1000, 6)


def pivot_checks(G, leaves, frame):
    """Test the entry thrust plates and cleanroom barrel end faces in motion."""
    samples, failures = [], []
    def check(a, b, point, axis):
        err = joint_error(a, b, point, axis)
        row = [frame, a.name if a else None, b.name if b else None, point, err]
        samples.append(row)
        if err is None or err > EPS*1000:
            failures.append(row)

    for k, side, hand in ((-1, 'W', 'L'), (1, 'E', 'R')):
        for label, prefix, y, zlo, zhi in (
                ('ENTRY', 'A_SOUTH_PIVOT_', -4.145, 0.010, 2.350),
                ('CLEAN', 'D_L01_CLEAN_PIVOT_', 0.946, 0.185, 2.175)):
            pivot = G.get(prefix + side)
            leaf = leaves.get('D_L01_' + label + '_LEAF_' + hand)
            for dx in (-0.004, 0, 0.004):
                check(pivot, leaf, (k*1.065+dx, y, zlo), 2)
                check(leaf, pivot, (k*1.065+dx, y, zhi), 2)
            if frame != 1:
                continue
            # These are stationary load paths. Reject a moving or detached seat.
            if pivot and (pivot.obj.animation_data or pivot.obj.parent or pivot.obj.constraints
                          or pivot.obj.data.animation_data or len(pivot.parts) != 2):
                failures.append([pivot.name, 'expected two fixed bearing plates'])
            if label == 'ENTRY':
                check(G.get('D_L00_A_SOUTH_MULLIONS_LOUVERS'), pivot, (k*1.065, -4.15, 0.008), 2)
                check(pivot, G.get('A_SOUTH_DOOR_HEADER_01'), (k*1.065, -4.16, 2.360), 2)
            else:
                jamb = G.get('D_L01_CLEAN_JAMB_' + side)
                a, b = (jamb, pivot) if k < 0 else (pivot, jamb)
                for z in (0.177, 2.183):
                    for cy in (0.912, 0.923):
                        check(a, b, (k*1.100, cy, z), 0)
    return samples, failures


def installation_checks(G):
    """Trace each slat, both battens, each sign stroke and the sill lip."""
    samples, failures = [], []
    def check(a, b, xyz, axis):
        err = joint_error(G.get(a), G.get(b), xyz, axis)
        row = [a, b, list(map(float, xyz)), err]
        samples.append(row)
        if err is None or err > EPS*1000:
            failures.append(row)

    slats = 'A_L02_MEZZ_ACOUSTIC_SLAT_WALL'
    rails = 'A_L02_MEZZ_ACOUSTIC_CLEATS'
    letters = 'M_L00_SIGN_ENTRY_LAB03'
    studs = 'M_L00_SIGN_ENTRY_STANDOFFS'
    trim = 'D_L00_A_SOUTH_MULLIONS_LOUVERS'
    seal = 'A_SOUTH_ENTRY_REBATE_SEALS'
    for name, count in ((slats, 19), (rails, 2), (letters, 33), (studs, 33)):
        if name not in G or len(G[name].parts) != count:
            failures.append([name, 'expected islands', count])
    if slats in G:
        # Do not let the backing alone satisfy a double-sided coplanar ray.
        panel = G[slats]
        back = max(panel.parts, key=lambda p: p.hi[0])
        for p in panel.parts:
            if p is not back and abs(p.hi[0] - back.lo[0]) > EPS:
                failures.append([slats, p.i, 'slat to backing gap'])
    for z in (3.45, 4.95):
        for i in range(18):
            y = 0.72 + i*0.052
            # Trace from inside the backing and inside the oak respectively.
            check(slats, slats, (5.619, y, z), 0)
        for y in (0.72, 1.15, 1.58):
            check(slats, rails, (5.634, y, z), 0)
            check(rails, 'A_EAST_SHEAR_03', (5.640, y, z), 0)
    if letters in G:
        for stroke in G[letters].parts:
            x, _, z = stroke.center
            check(letters, studs, (x, -4.412, z), 1)
            check(studs, trim, (x, -4.395, z), 1)
    for x in (-1.08, 0, 1.08):
        check('A_L00_PLINTH_SOUTH', seal, (x, -4.313, 0.), 2)
        check(seal, trim, (x, -4.310, 0.004), 1)
    return samples, failures


def fitting_clashes(G):
    """Test every neighbour of the fittings, including their intended supports."""
    names = {'D_L01_CLEAN_PIVOT_W', 'D_L01_CLEAN_PIVOT_E', 'A_SOUTH_ENTRY_REBATE_SEALS',
             'A_L02_MEZZ_ACOUSTIC_CLEATS', 'A_L02_MEZZ_ACOUSTIC_SLAT_WALL',
             'M_L00_SIGN_ENTRY_STANDOFFS', 'M_L00_SIGN_ENTRY_LAB03'}
    pairs, errors = 0, []
    for a, b in itertools.combinations(G.values(), 2):
        if a.name in names or b.name in names:
            pairs += 1
            hits = clashes(a, b)
            if hits:
                errors.append(dict(a=a.name, b=b.name, hits=hits))
    # Also reject intersections within the new hardware and the slat panel.
    # The sign's existing glyph strokes intentionally join at their corners.
    for name in sorted(names - {'M_L00_SIGN_ENTRY_LAB03'}):
        if name not in G:
            errors.append(dict(missing=name))
            continue
        for a, b in itertools.combinations(G[name].parts, 2):
            if (np.minimum(a.hi, b.hi) - np.maximum(a.lo, b.lo) > EPS).all() and a.penetrates(b):
                errors.append(dict(a=name, b=name, parts=[a.i, b.i]))
    return pairs, errors
