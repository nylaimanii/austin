"""The floor plan. where he can go, and the shortest way to anywhere. austin doesn't learn this part, it's the map in his pocket."""
import heapq
import numpy as np
from .body import AREA, COUCH, TABLE, LAMP, PLANT, PLANT_R

CELL = .1
X0, X1, Y0, Y1 = AREA
NX, NY = round((X1 - X0) / CELL), round((Y1 - Y0) / CELL)
CX, CY = X0 + (np.arange(NX) + .5) * CELL, Y0 + (np.arange(NY) + .5) * CELL
GX, GY = np.meshgrid(CX, CY, indexing="ij")


def gaps(x, y, plant=None):
    """vector from a point to the nearest edge of the table, couch, lamp and plant. shape (..., 4, 2)"""
    x, y = np.asarray(x, float), np.asarray(y, float); out = []
    def rnd(cx, cy, r):
        dx, dy = cx - x, cy - y; d = np.hypot(dx, dy) + 1e-9; k = np.maximum(d - r, 1e-3) / d; return np.stack([dx * k, dy * k], -1)
    out.append(rnd(*TABLE))
    out.append(np.stack([np.clip(x, COUCH[0] - COUCH[2], COUCH[0] + COUCH[2]) - x, np.clip(y, COUCH[1] - COUCH[3], COUCH[1] + COUCH[3]) - y], -1))
    out.append(rnd(*LAMP))
    px, py = PLANT if plant is None else (plant[..., 0], plant[..., 1]); out.append(rnd(px, py, PLANT_R))
    return np.stack(out, -2)


_d = np.linalg.norm(gaps(GX, GY), axis=-1)
FREE = (_d.min(-1) > .13)                                   # the vacuum fits here
CROWD = 1 + 2.5 * np.clip(.34 - _d.min(-1), 0, .3) / .3     # going close to things is allowed, just not the first choice
_fields = {}


def field(i, j):
    """distance from everywhere to cell (i, j), walking around the furniture"""
    if (i, j) in _fields: return _fields[i, j]
    D = np.full((NX, NY), 1e3); D[i, j] = 0; q = [(0., i, j)]
    while q:
        d, a, b = heapq.heappop(q)
        if d > D[a, b]: continue
        for u in (-1, 0, 1):
            for v in (-1, 0, 1):
                p, s = a + u, b + v
                if (u or v) and 0 <= p < NX and 0 <= s < NY and FREE[p, s] and (not (u and v) or FREE[a + u, b] and FREE[a, b + v]):
                    w = d + CELL * (1.4142 if u and v else 1) * CROWD[p, s]
                    if w < D[p, s] - 1e-9: D[p, s] = w; heapq.heappush(q, (w, p, s))
    # cells inside furniture point to the nearest free one, for when he's been shoved in there
    D2 = D.copy()
    for a, b in np.argwhere(~FREE):
        k = np.hypot(GX - CX[a], GY - CY[b]) + np.where(FREE, 0, 99); c = np.unravel_index(k.argmin(), k.shape); D2[a, b] = D[c] + k[c] + .5
    _fields[i, j] = D2; return D2


def cell(x, y):
    return np.clip(((np.asarray(x) - X0) / CELL).astype(int), 0, NX - 1), np.clip(((np.asarray(y) - Y0) / CELL).astype(int), 0, NY - 1)


def clear(ax, ay, bx, by):
    t = np.linspace(0, 1, max(2, int(np.hypot(bx - ax, by - ay) / .05))); i, j = cell(ax + (bx - ax) * t, ay + (by - ay) * t); return FREE[i, j].all()


def way(x, y, i, j, ahead=4):
    """the next point to head for on the way to cell (i, j)"""
    if clear(x, y, CX[i], CY[j]): return CX[i], CY[j]
    D = field(i, j); a, b = map(int, cell(x, y))
    if not FREE[a, b]:
        k = np.hypot(GX - x, GY - y) + np.where(FREE, 0, 99); a, b = np.unravel_index(k.argmin(), k.shape); return CX[a], CY[b]
    for n in range(ahead):
        p = [(D[u, v], u, v) for u in range(max(0, a - 1), min(NX, a + 2)) for v in range(max(0, b - 1), min(NY, b + 2))]; _, u, v = min(p)
        if n and not clear(x, y, CX[u], CY[v]): break
        a, b = u, v
    return CX[a], CY[b]
