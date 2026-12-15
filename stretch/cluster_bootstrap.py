"""ST1. So sánh bootstrap từng lượt với bootstrap theo cảnh trên cùng kết quả."""
from pathlib import Path

import numpy as np

from lib import sim
from lib.io import check_hashes, load_pack
from starter.diagnosis import scene_cluster_bootstrap_ci


def compare(success, cluster_ids, n_boot=10_000, seed=28):
    """Cả hai khoảng đều dùng phân vị 2,5% và 97,5% của tỷ lệ thành công."""
    success = np.asarray(success, dtype=float)
    rng = np.random.default_rng(seed)
    episodes = rng.choice(success, size=(n_boot, success.size), replace=True)
    independent = np.quantile(episodes.mean(axis=1), [0.025, 0.975])
    clustered = scene_cluster_bootstrap_ci(success, cluster_ids, n_boot=n_boot, seed=seed)
    return float(success.mean()), independent, clustered


def rollout(data, planner, detector):
    fields = ("v_init", "t_cut", "gap_cut", "gap_rear", "v_lead")
    for i, delay in enumerate(data[f"{detector}_delay"]):
        scenario = {k: float(data[k][i]) for k in fields}
        episode = sim.run_episode(
            planner, scenario, follower_mode="reactive", det_detect_delay_s=float(delay),
            det_missed=bool(data[f"{detector}_missed"][i]),
        )
        yield episode["success"]


def main():
    path = Path(__file__).resolve().parents[1] / "data/my_data"
    if check_hashes(path):
        raise ValueError("Dữ liệu thay đổi, cần chạy lại gen-data")
    pack = load_pack(path)
    data = pack.scenarios
    ids = data["cluster_id"]
    scenes, sizes = np.unique(ids, return_counts=True)
    if len(scenes) != 15 or not np.all(sizes == 4):
        raise ValueError("ST1 yêu cầu 15 cảnh, mỗi cảnh 4 lượt")
    print(f"MSHV {pack.meta['mshv']} | {len(ids)} lượt | {len(scenes)} cảnh")
    print("cấu hình | thành công | CI lượt | rộng | CI cảnh | rộng | chênh lệch")
    runs = {"v1": list(rollout(data, "SafeRule", "v1"))}
    for name, cfg in pack.candidates["candidates"].items():
        runs[name] = list(rollout(data, cfg["planner"], cfg["det_mode"]))

    # Đối chứng riêng để minh họa khi kết quả trong từng cảnh trùng hoàn toàn.
    runs["synthetic"] = np.isin(ids, scenes[:12])
    for name, success in runs.items():
        rate, episode, scene = compare(success, ids)
        e_width, s_width = np.ptp(episode), np.ptp(scene)
        print(f"{name} | {rate:.2%} | [{episode[0]:.2%}, {episode[1]:.2%}] | {e_width:.2%}"
              f" | [{scene[0]:.2%}, {scene[1]:.2%}] | {s_width:.2%} | {s_width-e_width:+.2%}")


if __name__ == "__main__":
    main()
