"""Many copies of austin in many copies of the living room, all at once.

he gets paid for: moving the vacuum the right way, every crumb that is NEWLY clean, and finishing.
he pays for: flailing, bumping into things, and the plant.
if the plant goes over, dirt goes everywhere, and that is more floor he has to clean. never take that out.
"""
import os
from concurrent.futures import ThreadPoolExecutor
import mujoco
import numpy as np
from .body import BODIES, LEGS, NOZZLE, PLANT, STAND, VAC, xml
from . import room
from .lessons import BY_ID

SUB = 8                              # physics steps per decision: 25 decisions a second
MODEL = mujoco.MjModel.from_xml_string(xml())
NU = MODEL.nu
QJ = np.array([MODEL.joint(MODEL.actuator(i).trnid[0]).qposadr[0] for i in range(NU)])
VJ = np.array([MODEL.joint(MODEL.actuator(i).trnid[0]).dofadr[0] for i in range(NU)])
LO, HI = MODEL.actuator_ctrlrange.T
Q_VAC, Q_PLANT = MODEL.joint("vac").qposadr[0], MODEL.joint("plant").qposadr[0]
V_VAC = MODEL.joint("vac").dofadr[0]
IDS = np.array([MODEL.body(b).id for b in BODIES])
TIPS = np.array([MODEL.body(f"{k}_c").id for k in LEGS])
SCALE = np.where(np.arange(NU) < 18, .55, .45)
ACT = NU
_d = mujoco.MjData(MODEL); mujoco.mj_forward(MODEL, _d); HOME = _d.qpos.copy()
SOAK = 8                             # a crumb only comes up after 8 moments (.3 s) under the vacuum. rushing over it doesn't count, like a real one
SPILL = .34                          # how far the dirt flies when the plant falls
GRAV = np.array([0, 0, 1.])


def turn(v, yaw):                    # world to his point of view
    c, s = np.cos(yaw), np.sin(yaw); return np.stack([v[..., 0] * c + v[..., 1] * s, -v[..., 0] * s + v[..., 1] * c], -1)


def soft(v):                         # direction, and stronger the closer it is
    d = np.linalg.norm(v, axis=-1, keepdims=True) + 1e-6; return v / d * np.exp(-d / .3)


class Env:
    def __init__(self, n, lesson, seed=0, threads=None, mix=None):
        self.n, self.rng, self.lesson = n, np.random.default_rng(seed), lesson
        self.les = np.full(n, lesson)
        if mix: k = int(n * mix); self.les[n - k:] = self.rng.integers(1, lesson, k) if lesson > 1 else 1      # some copies review the old lessons so he doesn't forget
        self.d = [mujoco.MjData(MODEL) for _ in range(n)]
        self.threads = threads or max(1, (os.cpu_count() or 2) - 1); self.pool = ThreadPoolExecutor(self.threads)
        self.q, self.v = np.zeros((n, MODEL.nq)), np.zeros((n, MODEL.nv)); self.x = np.zeros((n, MODEL.nbody, 3)); self.R = np.zeros((n, MODEL.nbody, 9)); self.touch = np.zeros((n, 6)); self.bump = np.zeros(n)
        self.last, self.last2 = np.zeros((n, NU)), np.zeros((n, NU)); self.t = np.zeros(n, int); self.T = np.zeros(n, int)
        self.dirt = np.zeros((n, room.NX, room.NY), np.int8)          # 0 clean, 1 crumbs, 2 dirt from the plant
        self.soak = np.zeros((n, room.NX, room.NY), np.int16); self.start = np.ones(n); self.cleaned = np.zeros(n); self.goal = np.zeros((n, 2), int); self.left = np.zeros(n, int); self.wp = np.zeros((n, 2)); self.fell = np.zeros(n, bool); self.won = np.zeros(n, bool); self.upside = np.zeros(n, int); self.stuck = np.zeros(n)
        self.reset(np.arange(n))

    # ---- a new try
    def spot(self, near=None, lo=0, hi=9):
        for _ in range(200):
            i, j = self.rng.integers(room.NX), self.rng.integers(room.NY)
            if room.FREE[i, j] and (near is None or lo < np.hypot(room.CX[i] - near[0], room.CY[j] - near[1]) < hi): return i, j
        return 5, 5

    def place(self):
        """somewhere he and the vacuum both fit"""
        while True:
            x, y, a = self.rng.uniform(-1.1, 1.1), self.rng.uniform(-.8, .4), self.rng.uniform(-np.pi, np.pi); c, s = np.cos(a), np.sin(a)
            p = np.array([[x + c * k, y + s * k] for k in (-.2, 0, .2, .36, .5, .6)])
            if (np.linalg.norm(room.gaps(p[:, 0], p[:, 1]), axis=-1).min(-1) > np.array([.12, .3, .1, .1, .17, .14])).all() and abs(p).max() < 1.4 and p[:, 1].min() > -1.05: return x, y, a

    def reset(self, idx):
        for k in idx:
            L, d = self.les[k], self.d[k]; mujoco.mj_resetData(MODEL, d); d.qpos[:] = HOME; self.dirt[k] = 0; self.soak[k] = 0
            while True:
                x, y, a = self.place(); c, s = np.cos(a), np.sin(a); vx, vy = x + c * VAC[0], y + s * VAC[0]
                if L == 1:
                    r = self.rng.uniform(.65, 1.15); b = a + self.rng.uniform(-.25, .25); i, j = map(int, room.cell(vx + r * np.cos(b), vy + r * np.sin(b)))
                    if not (room.FREE[i, j] and room.clear(vx, vy, room.CX[i], room.CY[j]) and abs(vx + r * np.cos(b)) < 1.45 and -1.1 < vy + r * np.sin(b) < .7): continue
                    self.goal[k], self.left[k] = (i, j), 1
                elif L == 2: self.goal[k], self.left[k] = self.spot((vx, vy), .3, 1.1), 2
                elif L == 4:
                    g = self.spot((vx, vy), 1.1, 9)
                    # half the time the plant is right on the way
                    if room.clear(vx, vy, room.CX[g[0]], room.CY[g[1]]) or self.rng.random() < .5 and np.hypot(room.CX[g[0]] - PLANT[0], room.CY[g[1]] - PLANT[1]) > .55: continue
                    self.goal[k], self.left[k] = g, 1
                break
            q = [c * 0 + np.cos(a / 2), 0, 0, np.sin(a / 2)]
            d.qpos[:7] = [x, y, STAND, *q]; d.qpos[Q_VAC:Q_VAC + 7] = [vx, vy, VAC[2], *q]; d.qpos[Q_PLANT:Q_PLANT + 2] = PLANT
            if L == 3: self.mess(k, *self.spot((vx, vy), .3, 1.0), 9)
            if L == 5:
                for _ in range(13): self.mess(k, *self.spot(), 11)
            mujoco.mj_forward(MODEL, d); self.start[k] = max(1, (self.dirt[k] > 0).sum()); self.cleaned[k] = 0
            self.t[k], self.T[k] = 0, BY_ID[int(L)]["seconds"] * 25; self.last[k] = self.last2[k] = 0; self.fell[k] = self.won[k] = False; self.upside[k] = 0; self.stuck[k] = 0
            self.read(k)
            if L in (3, 5): self.pick(k, True)
        self.aim(idx)

    def mess(self, k, i, j, n):
        """a patch of crumbs that grows out from one spot"""
        have = [(i, j)]; self.dirt[k, i, j] = 1
        while len(have) < n:
            a, b = have[self.rng.integers(len(have))]; u, v = [(1, 0), (-1, 0), (0, 1), (0, -1)][self.rng.integers(4)]; a, b = a + u, b + v
            if 0 <= a < room.NX and 0 <= b < room.NY and room.FREE[a, b]:
                if (a, b) not in have: have.append((a, b))
                self.dirt[k, a, b] = 1
            elif self.rng.random() < .05: break

    # ---- one decision
    def read(self, k):
        d = self.d[k]; self.q[k], self.v[k], self.x[k], self.R[k] = d.qpos, d.qvel, d.xpos, d.xmat
        c = d.contact; g = MODEL.geom_bodyid[c.geom] if d.ncon else np.zeros((0, 2), int); self.touch[k] = [((g == b).any(1)).any() for b in TIPS]
        g0 = c.geom if d.ncon else np.zeros((0, 2), int); self.bump[k] = ((g0 >= 1) & (g0 <= 4)).any(1).sum() > 0

    def step(self, a):
        a = np.clip(a, -1, 1); ctrl = np.clip(.5 * (a + self.last) * SCALE, LO, HI)      # half of the last move is still in there, so he can't twitch
        def go(ks):
            for k in ks: self.d[k].ctrl[:] = ctrl[k]; mujoco.mj_step(MODEL, self.d[k], SUB); self.read(k)
        was = self.nozzle()[0].copy(); list(self.pool.map(go, np.array_split(np.arange(self.n), self.threads * 2)))
        self.t += 1; noz, yaw = self.nozzle(); up = self.R[:, IDS[0], 8]
        # moving the vacuum the right way
        to = self.wp - was; dist = np.linalg.norm(to, axis=1); gone = ((noz - was) * to / (dist[:, None] + 1e-6)).sum(1); near = np.minimum(dist, .1) / .1
        r = 14 * np.clip(gone, -.02, .016) * np.maximum(near, .3) - .012
        flat = self.R[:, IDS[-2], 8] > .93; hyaw = self.yaw(); facing = np.cos(np.arctan2(to[:, 1], to[:, 0]) - hyaw); r += .012 * facing
        r -= .05 * np.clip(np.linalg.norm(self.v[:, :2], axis=1) - .45, 0, 1.5); r += .02 * np.clip(up - .9, -1, .1) - .012 * (~flat) - .0016 * ((a - self.last) ** 2).sum(1) - .0005 * (a ** 2).sum(1) - .02 * self.bump
        # crumbs under the nozzle
        dx, dy = room.GX[None] - noz[:, 0, None, None], room.GY[None] - noz[:, 1, None, None]; c, s = np.cos(yaw)[:, None, None], np.sin(yaw)[:, None, None]
        under = (abs(dx * c + dy * s) < NOZZLE[0] + .03) & (abs(-dx * s + dy * c) < NOZZLE[1] + .02) & flat[:, None, None]
        self.soak = np.where(under & (self.dirt > 0), self.soak + 1, 0); gone_ = self.soak >= SOAK; got = gone_.sum((1, 2)); self.dirt[gone_] = 0; self.cleaned += got; r += .35 * got; self.stuck = np.where(got > 0, 0, self.stuck + 1)
        # the plant
        over = (self.R[:, IDS[-1], 8] < .6) & ~self.fell
        for k in np.flatnonzero(over):
            self.fell[k] = True; r[k] -= 3.
            p = self.x[k, IDS[-1], :2] + self.R[k, IDS[-1]].reshape(3, 3)[:2, 2] * .2
            if self.les[k] in (3, 5): self.dirt[k][(np.hypot(room.GX - p[0], room.GY - p[1]) < SPILL * self.rng.uniform(.75, 1.05, room.GX.shape)) & room.FREE] = 2
        # did he get there
        at = np.hypot(noz[:, 0] - room.CX[self.goal[:, 0]], noz[:, 1] - room.CY[self.goal[:, 1]]) < .09; at &= flat & (up > .7)          # no throwing it there
        for k in np.flatnonzero(at & (self.les != 3) & (self.les != 5) & ~self.won):
            self.left[k] -= 1; r[k] += 1.5
            if self.left[k] <= 0: self.won[k] = not (self.les[k] == 4 and self.fell[k])
            else: self.goal[k] = self.spot(noz[k], .3, 1.1)
        dirty = (self.dirt > 0).sum((1, 2)); clean = (self.les == 3) & (dirty == 0) | (self.les == 5) & (dirty <= .05 * self.start) & (~self.fell | (self.t >= self.T - 1))
        clean &= ~(self.fell & (self.les == 5)); self.won |= clean;          # a clean room with a dead plant doesn't count
        r += 3. * (clean | (self.won & (self.les == 4)))
        self.upside = np.where(up < .35, self.upside + 1, 0); far = abs(self.x[:, IDS[0], :2] - [0, -.2]).max(1) > 1.9
        fail = (self.upside > 25) | far | (self.fell & (self.les == 4)) | ~np.isfinite(self.q).all(1); r -= 3. * fail
        over = self.won | (self.t >= self.T) | (self.les == 5) & self.fell & (dirty <= .05 * self.start)
        for k in np.flatnonzero(np.isin(self.les, (3, 5)) & ~self.won): self.pick(k)
        self.last2, self.last = self.last, a; self.aim()
        return np.nan_to_num(r), fail, over & ~fail, dict(won=self.won.copy(), dirty=dirty, fell=self.fell.copy())

    def yaw(self): return np.arctan2(self.R[:, IDS[0], 3], self.R[:, IDS[0], 0])
    def nozzle(self): b = IDS[-2]; return self.x[:, b, :2], np.arctan2(self.R[:, b, 3], self.R[:, b, 0])

    # ---- the map in his pocket: which crumb is next, and the way there
    def pick(self, k, new=False):
        g = self.goal[k]
        if not new and self.dirt[k, g[0], g[1]] and self.stuck[k] % 200 != 199: return
        ds = np.argwhere(self.dirt[k] > 0)
        if not len(ds): return
        x, y = self.x[k, IDS[-2], :2]; h = np.arctan2(self.R[k, IDS[0], 3], self.R[k, IDS[0], 0]); i, j = map(int, room.cell(x, y))
        gx, gy = room.CX[ds[:, 0]], room.CY[ds[:, 1]]; e = np.hypot(gx - x, gy - y); D = room.field(i, j)[ds[:, 0], ds[:, 1]] if room.FREE[i, j] else e
        back = 1 - np.cos(np.arctan2(gy - y, gx - x) - h); cost = np.maximum(D, e) + .22 * back
        if self.stuck[k] % 200 == 199: cost = cost + self.rng.uniform(0, .8, len(ds))      # stuck on one: try another
        self.goal[k] = ds[cost.argmin()]

    def aim(self, idx=None):
        idx = range(self.n) if idx is None else idx
        for k in idx: x, y = self.x[k, IDS[-2], :2]; self.wp[k] = room.way(x, y, *map(int, self.goal[k]))

    # ---- what he can feel and see
    def obs(self):
        h = self.yaw(); R = self.R[:, IDS[0]].reshape(-1, 3, 3); up = R[:, 2, :]; v = self.v; noz, ny = self.nozzle(); hp = self.x[:, IDS[0], :2]
        lin, ang = v[:, :3], v[:, 3:6]; to = turn(self.wp - noz, h); d = np.linalg.norm(to, axis=1, keepdims=True) + 1e-6; end = turn(np.stack([room.CX[self.goal[:, 0]], room.CY[self.goal[:, 1]]], 1) - noz, h)
        pl = self.x[:, IDS[-1]]; G = lambda p: turn(soft(room.gaps(p[:, 0], p[:, 1], pl)), h[:, None]).reshape(self.n, -1)
        rel = turn(noz - hp, h); dy = ny - h
        parts = [up, self.x[:, IDS[0], 2:3] * 5, turn(lin[:, :2], h) * 2, lin[:, 2:], ang * .3, self.q[:, QJ], v[:, VJ] * .1, self.last, self.last2 - self.last, self.touch,
                 rel * 3, np.cos(dy)[:, None], np.sin(dy)[:, None], self.R[:, IDS[-2], 8:9], turn(v[:, V_VAC:V_VAC + 2], h) * 2, to / d, np.minimum(d, .5) * 2, np.clip(end, -1, 1), G(noz), G(hp), self.fell[:, None] * 1.]
        return np.nan_to_num(np.concatenate(parts, 1)).clip(-20, 20).astype(np.float32)


OBS = Env(1, 1, threads=1).obs().shape[1]
