"""Austin goes to school. saves itself, records itself, moves up by itself.   python -m austin.train
--minutes N   stop after N minutes      --lesson N   start at a lesson"""
import argparse, json, os, shutil, time
import numpy as np
import torch
from .brain import Brain, ppo
from .env import ACT, Env, OBS
from .lessons import BY_ID, LESSONS
from . import recorder
from .notify import tell

RUNS = recorder.RUNS; SAVE = RUNS / "brain.pt"
EARLY = [30, 100, 200, 350, 500, 750, 1000, 1500, 2200, 3000, 4500, 6500, 9000, 13000, 18000, 25000]


def quiz(brain, lesson, n=100, seed=4242):
    """n tries with no practice wobble. the percent he gets right, and how often the plant died"""
    e = Env(n, lesson, seed=seed); done, won = np.zeros(n, bool), np.zeros(n, bool); fell = np.zeros(n, bool)
    for _ in range(int(e.T.max())):
        with torch.no_grad(): a = brain.dist(torch.from_numpy(e.obs())).mean.numpy()
        _, fail, over, i = e.step(a); won |= i["won"] & ~done; fell |= i["fell"] & ~done; done |= fail | over
        if done.all(): break
    return float(won.mean()), float(fell.mean())


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--minutes", type=float, default=0); ap.add_argument("--envs", type=int, default=256); ap.add_argument("--lesson", type=int, default=0); ap.add_argument("--quiet", action="store_true"); A = ap.parse_args()
    RUNS.mkdir(exist_ok=True); torch.set_num_threads(max(1, min(4, (os.cpu_count() or 2) // 2)))
    brain = Brain(OBS, ACT); opt = torch.optim.Adam(brain.parameters(), lr=1e-3); s = dict(lesson=1, steps=0, tries=0, since=0, secs=0., passed=[], best=0.)
    if SAVE.exists():
        c = torch.load(SAVE, weights_only=True); brain.load_state_dict(c["brain"]); opt.load_state_dict(c["opt"]); s = c["s"]; print(f"welcome back. lesson {s['lesson']}, {s['tries']:,} tries", flush=True)
    if A.lesson: s["lesson"] = A.lesson
    if s["lesson"] > len(LESSONS): print("austin is done. he can vacuum.", flush=True); return

    def save():
        torch.save(dict(brain=brain.state_dict(), opt=opt.state_dict(), s=s), SAVE.with_suffix(".tmp")); SAVE.with_suffix(".tmp").rename(SAVE)
    def status(**k):
        (RUNS / "status.tmp").write_text(json.dumps(dict(s, title=BY_ID[s["lesson"]]["title"], updated=time.time(), **k))); (RUNS / "status.tmp").rename(RUNS / "status.json")
    def film(tag="try", **k):
        if not A.quiet: recorder.save(brain, s["lesson"], s["steps"], s["tries"] - s["since"], tag, **k)
    def room_(): return Env(A.envs, s["lesson"], seed=s["steps"] % 9973 + s["lesson"], mix=.25 if s["lesson"] > 1 else 0)

    if s["steps"] == 0: film("first", noise=.4, n=8); tell("austin woke up. he has a vacuum and no idea.")
    env = room_(); env.t[:] = env.rng.integers(0, np.maximum(1, env.T // 2)); H, G, LAM = 24, .985, .95; t0 = mark = lastfilm = time.time(); it = 0; early = [e for e in EARLY if e > s["tries"] - s["since"]]; wins = []
    while True:
        O, U, L, R, D, V = [], [], [], [], [], []
        for _ in range(H):
            o = torch.from_numpy(env.obs())
            with torch.no_grad(): p = brain.dist(o); a = p.sample(); L.append(p.log_prob(a).sum(-1)); V.append(brain.value(o))
            r, fail, over, info = env.step(a.numpy()); r = torch.from_numpy(r.astype(np.float32)); ran = over & ~info["won"]
            if ran.any():                       # running out of time isn't his fault
                with torch.no_grad(): r = r + G * brain.value(torch.from_numpy(env.obs())) * torch.from_numpy(ran)
            done = fail | over; ks = np.flatnonzero(done); mine = env.les[ks] == s["lesson"]; s["tries"] += int(mine.sum()); wins += info["won"][ks][mine].tolist()
            if len(ks): env.reset(ks)
            O.append(o); U.append(a); R.append(r); D.append(torch.from_numpy(done).float())
        with torch.no_grad(): nv = brain.value(torch.from_numpy(env.obs()))
        adv, g = [None] * H, torch.zeros(env.n)
        for k in reversed(range(H)): nx = nv if k == H - 1 else V[k + 1]; g = R[k] + G * nx * (1 - D[k]) - V[k] + G * LAM * (1 - D[k]) * g; adv[k] = g
        O, U, L, V, adv = map(torch.cat, (O, U, L, V, adv)); ppo(brain, opt, O, U, L, adv, adv + V); brain.norm.update(O); s["steps"] += H * env.n; it += 1; wins = wins[-400:]
        now = time.time(); s["secs"] += now - mark; mark = now
        if it % 10 == 0: print(f"lesson {s['lesson']}  {s['steps']/1e6:5.2f}M  {s['tries'] - s['since']:6,} tries  wins {np.mean(wins or [0]):4.0%}  paid {float(torch.stack(R).mean()):+.3f}  wobble {float(brain.logstd.detach().exp().mean()):.2f}  {(now-t0)/60:.1f} min", flush=True)
        if early and s["tries"] - s["since"] >= early[0]: early = [e for e in early if e > s["tries"] - s["since"]]; film(noise=.2); lastfilm = time.time()
        elif now - lastfilm > 120: film(); lastfilm = time.time()
        if it % 15 == 0: save(); status(wins=float(np.mean(wins or [0])))
        if it % 60 == 0 and np.mean(wins or [0]) > BY_ID[s["lesson"]]["pass_at"] - .25:
            rate, fell = quiz(brain, s["lesson"]); print(f"  quiz: {rate:.0%}, plant died {fell:.0%}", flush=True)
            with open(RUNS / "progress.jsonl", "a") as f: f.write(json.dumps(dict(lesson=s["lesson"], steps=s["steps"], tries=s["tries"] - s["since"], secs=round(s["secs"]), rate=rate, plant=fell, t=time.time())) + "\n")
            if rate >= BY_ID[s["lesson"]]["pass_at"] and quiz(brain, s["lesson"], seed=int(now))[0] >= BY_ID[s["lesson"]]["pass_at"]:       # twice, on different rooms, so it isn't luck
                n = s["tries"] - s["since"]; print(f"PASSED lesson {s['lesson']} after {n:,} tries", flush=True); film("passed", noise=0., n=8); s["passed"].append(dict(lesson=s["lesson"], tries=n, secs=round(s["secs"]), rate=rate)); shutil.copy(SAVE, RUNS / f"brain_L{s['lesson']}.pt")
                tell(f"austin passed: {BY_ID[s['lesson']]['title']}. {n:,} tries. he won't shut up about it."); s["lesson"] += 1; s["since"] = s["tries"]; s["secs"] = 0.
                if s["lesson"] > len(LESSONS): save(); (RUNS / "DONE").write_text(json.dumps(s["passed"], indent=1)); tell("austin can vacuum the whole living room. he wants a raise."); return
                with torch.no_grad(): brain.logstd.clamp_(min=-1.4)
                save(); film("day_one", noise=.1); env = room_(); early = list(EARLY); wins = []; lastfilm = time.time()
        if A.minutes and now - t0 > A.minutes * 60: save(); print("time's up, saved", flush=True); return


if __name__ == "__main__": main()
