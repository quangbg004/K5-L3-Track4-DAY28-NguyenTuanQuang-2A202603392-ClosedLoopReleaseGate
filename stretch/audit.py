"""Đối chiếu CP1, CP2, CP4 và mở rộng dải trễ của CP5 trên dữ liệu cá nhân."""
from pathlib import Path

import numpy as np

from lib import sim
from lib.io import load_pack


def main():
    pack = load_pack(Path(__file__).resolve().parents[1] / "data/my_data")
    latencies = pack.replay["latencies_v2_ms"]
    print("late frames", sum(float(x) > 33.3 for x in latencies), "/", len(latencies))

    windows = pack.openloop
    for planner in ("EgoMLP", "PercMLP", "PercMLP_plus"):
        commands = [
            sim.planner_command(planner, h[-1], np.mean(h[-10:]), gap, v)
            for h, gap, v in zip(windows["v_histories"], windows["obs_gaps"], windows["obs_v_leads"])
            if gap < 50
        ]
        print(planner, "first acceleration", round(float(np.mean(commands)), 5), "m/s²")

    data = pack.scenarios
    keys = ("v_init", "t_cut", "gap_cut", "v_lead", "gap_rear")
    scenarios = [{k: float(data[k][i]) for k in keys} for i in range(len(data["v_init"]))]
    configs = {"v1": {"planner": "SafeRule", "det_mode": "v1"}, **pack.candidates["candidates"]}
    passes = {}
    print("delay (ms) | success | crashes | near misses")
    for name, cfg in configs.items():
        detector = cfg["det_mode"]
        print(name)
        for ms in range(0, 801, 100):
            eps = [
                sim.run_episode(cfg["planner"], sc, extra_delay_s=ms / 1000,
                                det_detect_delay_s=float(data[f"{detector}_delay"][i]),
                                det_missed=bool(data[f"{detector}_missed"][i]))
                for i, sc in enumerate(scenarios)
            ]
            counts = [sum(int(ep[key]) for ep in eps) for key in ("success", "collided", "near_misses")]
            print(ms, *counts, sep=" | ")
            if ms == 0:
                passes[name] = np.array([ep["success"] for ep in eps])

    before, after = passes["v1"], passes["v2_staged_patch"]
    print("1-based episode, slice (1=occluded, 3=night_rain), before, after")
    for i in np.flatnonzero(before != after):
        print(i + 1, data["slice_id"][i], before[i], after[i])

    for i, sc in enumerate(scenarios):
        ep = sim.run_episode("PercMLP", sc, det_missed=bool(data["v2_missed"][i]))
        if ep["success"] != passes["v2_monolith"][i]:
            print("oracle delay changed episode", i + 1, "to", ep["success"])


if __name__ == "__main__":
    main()
