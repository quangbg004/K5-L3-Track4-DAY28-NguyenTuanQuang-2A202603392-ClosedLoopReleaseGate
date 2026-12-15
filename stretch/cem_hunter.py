"""ST2. Săn va chạm PercMLP_plus trong 120 lần mô phỏng, gồm hai đối chứng."""
from dataclasses import dataclass
from itertools import product

import numpy as np

from lib import sim
from starter.scenarios import min_ttc

# Ba trục lần lượt là tốc độ ban đầu, khoảng hở khi cắt ngang và trễ cộng thêm.
LOW = np.array([1.4, 1.4, 0.0])
HIGH = np.array([2.0, 6.4, 0.8])
BATCH = 10
ROUNDS = 3
CALLS = 40
SEED = 28


@dataclass(frozen=True)
class Trial:
    point: tuple[float, float, float]
    crash: bool
    ttc: float
    impact_speed: float

    @property
    def failure(self):
        return self.crash or self.ttc < 0.4

    @property
    def risk_order(self):
        # Xếp va chạm trước. Nếu TTC đều bằng 0, ưu tiên tốc độ va chạm lớn.
        return (not self.crash, self.ttc, -self.impact_speed)


def simulate(point):
    v, gap, delay = map(float, point)
    scenario = {"v_init": v, "t_cut": 2.0, "gap_cut": gap, "v_lead": 0.05}
    ep = sim.run_episode("PercMLP_plus", scenario, follower_mode="reactive", extra_delay_s=delay)
    ttc = min_ttc(ep["gaps_m"], ep["ego_speeds"], ep["lead_speeds"])
    impact = float(ep["ego_speeds"][-1] - ep["lead_speeds"][-1]) if ep["front_collision"] else 0.0
    return Trial((v, gap, delay), bool(ep["collided"]), ttc, impact)


def cem(seed=SEED):
    rng = np.random.default_rng(seed)
    points = rng.uniform(LOW, HIGH, size=(BATCH, 3))
    trials = []
    for step in range(ROUNDS):
        batch = [simulate(p) for p in points]
        trials.extend(batch)
        if step == ROUNDS - 1:
            break
        # Giữ lại các điểm tốt nhất đã tìm được. Dùng hỗn hợp Gaussian để
        # hai vùng nguy hiểm cách xa nhau không bị gộp thành một vùng an toàn.
        elite = sorted(trials, key=lambda t: t.risk_order)[:3]
        centers = np.array([t.point for t in elite])
        means = centers[rng.integers(len(centers), size=BATCH)]
        sigma = (0.12 * 0.5**step) * (HIGH - LOW)
        # Cắt phân phối ở biên bằng lấy mẫu lại, tránh lặp các điểm bị clip.
        points = rng.normal(means, sigma)
        outside = (points < LOW) | (points > HIGH)
        while outside.any():
            points[outside] = rng.normal(means, sigma)[outside]
            outside = (points < LOW) | (points > HIGH)
    # Dành 10 lượt cuối để kẹp biên theo gap ở cùng vận tốc và độ trễ.
    worst = min(trials, key=lambda t: t.risk_order)
    v, _, delay = worst.point
    short = worst if worst.crash else simulate((v, LOW[1], delay))
    if not worst.crash:
        trials.append(short)
    wide = simulate((v, HIGH[1], delay))
    trials.append(wide)
    while len(trials) < CALLS:
        if not short.crash or wide.crash:
            # Không chứng minh được hai đầu trái dấu. Tiếp tục thăm dò, không gán biên.
            trials.append(simulate(rng.uniform(LOW, HIGH)))
            continue
        mid = simulate((v, (short.point[1] + wide.point[1]) / 2, delay))
        trials.append(mid)
        if mid.crash:
            short = mid
        else:
            wide = mid
    bounds = (short.point[1], wide.point[1]) if short.crash and not wide.crash else None
    return trials, bounds


def monte_carlo(seed=SEED):
    # Cùng seed để 10 đề xuất đầu giống hệt vòng khởi tạo của CEM.
    points = np.random.default_rng(seed).uniform(LOW, HIGH, size=(CALLS, 3))
    return [simulate(p) for p in points]


def grid():
    # Tâm các ô tốc độ và khoảng hở. Giữ cả hai đầu dải trễ để so sánh theo cặp.
    v, gap = [lo + (np.arange(n) + 0.5) * (hi - lo) / n
              for lo, hi, n in zip(LOW[:2], HIGH[:2], (2, 4))]
    delays = np.linspace(LOW[2], HIGH[2], 5)
    return [simulate(p) for p in product(v, gap, delays)]


def plot_trials(runs):
    """Chiếu ba tập điểm lên mặt phẳng khoảng hở và độ trễ."""
    from pathlib import Path
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 3, figsize=(10.8, 3.8), sharex=True, sharey=True)
    groups = [
        ("TTC ≥ 0,4 s", "#267473", "o"),
        ("TTC < 0,4 s, chưa va", "#ce7a0a", "^"),
        ("Va chạm", "#ad334a", "X"),
    ]
    for ax, name, trials in zip(axes, ("CEM và chia đôi", "Monte Carlo", "Lưới đều"), runs.values()):
        for j, (label, color, marker) in enumerate(groups):
            picks = [t for t in trials if (2 if t.crash else int(t.failure)) == j]
            ax.scatter([t.point[1] for t in picks], [1000 * t.point[2] for t in picks],
                       label=label, color=color, edgecolor="white", linewidth=0.55, s=45, marker=marker)
        ax.set_title(f"{name}  ·  {sum(t.crash for t in trials)}/40 va chạm", weight="bold", fontsize=11)
        ax.set(xlim=(1.2, 6.6), ylim=(-40, 840), yticks=range(0, 801, 200))
        ax.set_axisbelow(True)
        ax.grid(color="#e2e8f0")
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylabel("Độ trễ cộng thêm (ms)", fontsize=10)
    axes[1].set_xlabel("Khoảng hở khi cắt ngang (m)", fontsize=10)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=3, frameon=False)
    fig.tight_layout(rect=(0, 0.12, 1, 1))
    fig.savefig(Path(__file__).with_name("cem_trials.png"), dpi=150, bbox_inches="tight")
    plt.close(fig)


def main():
    adaptive, bounds = cem()
    runs = {"CEM": adaptive, "MC": monte_carlo(), "grid": grid()}
    assert sum(map(len, runs.values())) == 120
    plot_trials(runs)
    print("method | calls | unique | crashes | failures | failures per 10 | worst")
    for name, trials in runs.items():
        hits = [int(t.failure) for t in trials]
        by_batch = np.array(hits).reshape(-1, BATCH).sum(axis=1).tolist()
        worst = min(trials, key=lambda t: t.risk_order)
        print(name, len(trials), len({t.point for t in trials}), sum(t.crash for t in trials),
              sum(hits), by_batch, worst, sep=" | ")
        print("crash calls", [i for i, t in enumerate(trials, 1) if t.crash])
    print("CEM gap bracket (crash, no crash)", bounds)
    for delay in sorted({t.point[2] for t in runs["grid"]}):
        group = [t for t in runs["grid"] if t.point[2] == delay]
        print(f"grid {delay:.1f}s | failures {sum(t.failure for t in group)}/{len(group)} "
              f"| crashes {sum(t.crash for t in group)} | min TTC {min(t.ttc for t in group):.4f}s")


if __name__ == "__main__":
    main()
