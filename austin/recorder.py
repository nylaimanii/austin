"""Saves what austin did as movement, not video, so the camera can film it later from any angle. every recording is his real brain at that moment."""
import json, os, time
from pathlib import Path
import numpy as np
import torch
from .body import BODIES
from .env import Env, IDS
from .lessons import BY_ID

ROOT = Path(__file__).resolve().parent.parent
RUNS = Path(os.environ.get("AUSTIN_RUNS", ROOT / "runs"))


def watch(brain, lesson, n=6, seed=0, noise=0.):
    """n tries at the same time, everything written down"""
    e = Env(n, lesson, seed=seed, threads=2); quat = lambda: np.stack([d.xquat[IDS] for d in e.d]); rng = np.random.default_rng(seed)
    P, Q, D, G = [e.x[:, IDS].copy()], [quat()], [e.dirt.copy()], [e.goal.copy()]; end, why = np.zeros(n, int), [""] * n; fell, bump = np.full(n, -1), []
    for t in range(1, int(e.T.max()) + 1):
        with torch.no_grad(): a = brain.dist(torch.from_numpy(e.obs())).mean.numpy()
        _, fail, over, info = e.step(a + rng.normal(0, 1, a.shape) * noise)
        P.append(e.x[:, IDS].copy()); Q.append(quat()); D.append(e.dirt.copy()); G.append(e.goal.copy())
        for k in range(n):
            if info["fell"][k] and fell[k] < 0: fell[k] = t
            if not end[k] and (fail[k] or over[k]): end[k] = t; why[k] = "won" if info["won"][k] else "plant" if info["fell"][k] and lesson == 4 else "flipped" if e.upside[k] > 5 else "left" if fail[k] else "time"
        if (end > 0).all() and t > end.max() + 25: break
    return e, np.stack(P), np.stack(Q), np.stack(D), np.stack(G), end, why, fell


def write(name, w, k, lesson, steps, attempt, tag):
    e, P, Q, D, G, end, why, fell = w; n = min(len(P), end[k] + 26); d = D[:n, k]; ev = []
    for t in range(1, n):
        for i, j in np.argwhere(d[t] != d[t - 1]): ev.append([t, int(i), int(j), int(d[t, i, j])])
    meta = dict(id=name, lesson=lesson, title=BY_ID[lesson]["title"], steps=int(steps), attempt=int(attempt), tag=tag, end=why[k], won=why[k] == "won", secs=round(end[k] / 25, 1), plant=None if fell[k] < 0 else round(fell[k] / 25, 2),
                dirty=[int((d[0] > 0).sum()), int((d[end[k]] > 0).sum())], made=time.time())
    run = dict(meta=meta, fps=25, bodies=BODIES, pos=P[:n, k].round(4).tolist(), quat=Q[:n, k].round(4).tolist(), dirt=np.argwhere(d[0] > 0).tolist(), changes=ev, goal=G[:n, k].tolist())
    f = RUNS / f"{name}.json"; f.with_suffix(".tmp").write_text(json.dumps(run, separators=(",", ":"))); f.with_suffix(".tmp").rename(f)
    if name != "live":
        with open(RUNS / "index.jsonl", "a") as g: g.write(json.dumps(meta) + "\n")
    return meta


def save(brain, lesson, steps, attempt, tag="try", noise=.12, seed=None, n=6):
    """films a few tries and keeps: a normal one, the plant if it fell, a flip if there was one, and the best one"""
    w = watch(brain, lesson, n, seed if seed is not None else int(steps) % 99991, noise); why, fell, end = w[6], w[7], w[5]; keep = {0: tag}
    for k in range(n):
        if why[k] == "flipped" and "flip" not in keep.values(): keep.setdefault(k, "flip")
        elif fell[k] >= 0 and "plant" not in keep.values(): keep.setdefault(k, "plant")
    won = [k for k in range(n) if why[k] == "won"]
    if won: keep.setdefault(min(won, key=lambda k: end[k]), "best")
    return [write(f"L{lesson}_{int(steps):09d}_{t}", w, k, lesson, steps, attempt, t) for k, t in keep.items()]
