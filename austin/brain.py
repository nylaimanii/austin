"""Austin's brain. a small neural net, trained with PPO: try stuff, do more of what paid better than expected."""
import torch
import torch.nn as nn


class Norm(nn.Module):
    def __init__(self, n):
        super().__init__(); self.register_buffer("mean", torch.zeros(n)); self.register_buffer("var", torch.ones(n)); self.register_buffer("count", torch.tensor(1e-3))

    @torch.no_grad()
    def update(self, x):
        m, v, k = x.mean(0), x.var(0, unbiased=False), x.shape[0]; tot = self.count + k; d = m - self.mean
        self.var.copy_((self.var * self.count + v * k + d ** 2 * self.count * k / tot) / tot); self.mean.add_(d * k / tot); self.count.copy_(tot.clamp(max=3e6))

    def forward(self, x): return ((x - self.mean) / (self.var.sqrt() + 1e-2)).clamp(-8, 8)


class Brain(nn.Module):
    def __init__(self, obs, act):
        super().__init__(); net = lambda out: nn.Sequential(nn.Linear(obs, 256), nn.ELU(), nn.Linear(256, 128), nn.ELU(), nn.Linear(128, out))
        self.norm, self.pi, self.v = Norm(obs), net(act), net(1); self.logstd = nn.Parameter(torch.full((act,), -.6))
        with torch.no_grad(): self.pi[-1].weight.mul_(.05)

    def dist(self, o): return torch.distributions.Normal(self.pi(self.norm(o)), self.logstd.clamp(-2.3, 0).exp(), validate_args=False)
    def value(self, o): return self.v(self.norm(o)).squeeze(-1)


def ppo(brain, opt, o, a, lp, adv, ret, epochs=4, mbs=4, clip=.2, target=.012):
    adv = (adv - adv.mean()) / (adv.std() + 1e-6); kls = []
    for _ in range(epochs):
        for i in torch.randperm(len(o)).chunk(mbs):
            d = brain.dist(o[i]); nlp = d.log_prob(a[i]).sum(-1); ratio = (nlp - lp[i]).exp()
            loss = -torch.min(ratio * adv[i], ratio.clamp(1 - clip, 1 + clip) * adv[i]).mean() + .5 * (brain.value(o[i]) - ret[i]).pow(2).mean() - .002 * d.entropy().sum(-1).mean() + .02 * (d.mean.abs() - 1.1).clamp(min=0).pow(2).sum(-1).mean()
            opt.zero_grad(); loss.backward(); nn.utils.clip_grad_norm_(brain.parameters(), 1.); opt.step(); kls.append(((ratio - 1) - (nlp - lp[i])).mean().item())
    kl = sum(kls) / len(kls)
    for g in opt.param_groups: g["lr"] = max(5e-5, g["lr"] / 1.5) if kl > target * 2 else min(1.5e-3, g["lr"] * 1.3) if kl < target / 2 else g["lr"]
    return kl
