"""Kiểm tra bổ sung cho thử thách mở trên 60 ca cắt ngang sát của P2."""
from pathlib import Path

import numpy as np

from lib.io import load_pack
from lib.sim import run_custom_policy_episode
from starter.open_vs_closed import closed_loop_score
from starter.release_gate import safe_policy_action


def main():
    root = Path(__file__).resolve().parents[1]
    data = load_pack(root / "tests/fixtures/P2").scenarios
    fields = ("v_init", "gap_cut", "t_cut", "gap_rear", "v_lead")
    wet = dict(road_wet=True, brake_eff=0.65)
    noisy = dict(sensor_noise_std=0.12, frame_drop_p=0.25)
    cases = {
        "P2": {},
        "wet": wet,
        "delay": dict(base_delay_s=0.35),
        "noise_drop": noisy,
        "long_route": dict(x_goal=15.5, v_cruise=1.85),
        "wet_delay_noise_stop": dict(**wet, **noisy, base_delay_s=0.30),
    }
    print("case | n | crash | near | hard | success | progress | score")
    for name, params in cases.items():
        episodes = []
        for i in range(len(data["v_init"])):
            sc = {k: float(data[k][i]) for k in fields}
            sc.update(params, seed=2800 + i)
            if name == "wet_delay_noise_stop":
                sc["sudden_stop_t"] = sc["t_cut"] + 0.40
            episodes.append(run_custom_policy_episode(safe_policy_action, sc))
        counts = [sum(int(ep[k]) for ep in episodes)
                  for k in ("collided", "near_misses", "hard_brakes", "success")]
        progress = np.mean([ep["progress"] for ep in episodes])
        score = np.mean([closed_loop_score(ep) for ep in episodes])
        print(name, len(episodes), *counts, f"{progress:.4f}", f"{score:.4f}", sep=" | ")


if __name__ == "__main__":
    main()
