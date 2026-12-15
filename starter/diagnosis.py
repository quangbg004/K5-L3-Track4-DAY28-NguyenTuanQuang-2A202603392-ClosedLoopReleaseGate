"""CP4 · Đếm thành công đúng thống kê (Wilson CI, Quy tắc 3/N, Chạy cặp) và Chẩn đoán nút thắt (Oracle Substitution)."""
from __future__ import annotations

import math
import numpy as np


def rule_of_three_upper_bound(n_runs: int, alpha: float = 0.05) -> float:
    """Cận trên tin cậy (1 - alpha) của xác suất va chạm khi chạy `n_runs` lượt độc lập đều KHÔNG va chạm.

    Công thức chính xác: `p_max = 1 - alpha ** (1 / n_runs)` (xấp xỉ `3 / n_runs` khi alpha = 0.05).
    Ví dụ: `n_runs = 30`, `alpha = 0.05` -> `p_max ≈ 0.0950` (tức vẫn có thể tới ~9,5 % va chạm, không phải 0 %!).
    Ném `ValueError` nếu `n_runs <= 0`.
    """
    if n_runs <= 0:
        raise ValueError("n_runs phải nguyên dương")
    return 1.0 - alpha ** (1.0 / n_runs)


def wilson_interval(k_success: int, n_total: int, z: float = 1.96) -> tuple[float, float]:
    """Khoảng tin cậy Wilson cho tỷ lệ thành công `k_success / n_total`.

    Công thức:
        denom = 1 + z^2 / N
        center = (p_hat + z^2 / (2N)) / denom
        half = (z / denom) * sqrt(p_hat * (1 - p_hat) / N + z^2 / (4 N^2))
    Trả về `(max(0.0, center - half), min(1.0, center + half))`. Ném `ValueError` nếu `n_total <= 0` hoặc `k_success` ngoài `[0, n_total]`.
    """
    if n_total <= 0 or not 0 <= k_success <= n_total:
        raise ValueError("Cần N > 0 và 0 <= k <= N")
    p = k_success / n_total
    denom = 1 + z**2 / n_total
    center = (p + z**2 / (2 * n_total)) / denom
    half = z / denom * math.sqrt(p * (1 - p) / n_total + z**2 / (4 * n_total**2))
    return max(0.0, center - half), min(1.0, center + half)


def paired_rollout_diff(v1_pass: np.ndarray, v2_pass: np.ndarray) -> dict:
    """Lập bảng đối chiếu 2×2 khi chạy v1 và v2 trên đúng cùng N kịch bản/seed.

    Trả về dict:
        - "n_pairs"          : N
        - "both_pass"        : số cặp cả v1 và v2 đều đạt
        - "v1_only"          : số cặp v1 đạt nhưng v2 trượt (suy giảm!)
        - "v2_only"          : số cặp v1 trượt nhưng v2 đạt (cải thiện!)
        - "both_fail"        : số cặp cả hai cùng trượt
        - "discordant_pairs" : `v1_only + v2_only` (những cặp cần mở log ra xem)
        - "net_gain_rate"    : `(v2_only - v1_only) / N`
    """
    v1 = np.asarray(v1_pass, dtype=bool)
    v2 = np.asarray(v2_pass, dtype=bool)
    if v1.shape != v2.shape or not v1.size:
        raise ValueError("Cần ít nhất một cặp và hai mảng cùng kích thước")
    v1_only = int(np.count_nonzero(v1 & ~v2))
    v2_only = int(np.count_nonzero(~v1 & v2))
    return {
        "n_pairs": v1.size,
        "both_pass": int(np.count_nonzero(v1 & v2)),
        "v1_only": v1_only,
        "v2_only": v2_only,
        "both_fail": int(np.count_nonzero(~v1 & ~v2)),
        "discordant_pairs": v1_only + v2_only,
        "net_gain_rate": (v2_only - v1_only) / v1.size,
    }


def oracle_bottleneck_attribution(base_rate: float, oracle_rates: dict[str, float]) -> dict:
    """Tìm nút thắt cổ chai lớn nhất bằng phép thay thế từng khối bằng đáp án chuẩn (Oracle Substitution).

    Tham số:
        base_rate    : tỷ lệ thành công vòng kín của cấu hình gốc (ví dụ 0.62).
        oracle_rates : dict `{tên_khối: tỷ_lệ_thành_công_khi_riêng_khối_đó_dùng_oracle}`.

    Trả về dict:
        - "gains"          : dict `{tên_khối: oracle_rate - base_rate}` được sắp xếp theo mức tăng GIẢM DẦN.
        - "top_bottleneck" : tên khối có mức tăng lớn nhất (nếu bằng nhau trong 1e-12 thì ưu tiên theo thứ tự chữ cái).
        - "top_gain"       : mức tăng của `top_bottleneck`.
    """
    gains = {name: float(rate - base_rate) for name, rate in oracle_rates.items()}
    ordered = sorted(gains, key=lambda k: (-gains[k], k))
    best = max(gains.values())
    winner = min(name for name, gain in gains.items() if best - gain <= 1e-12)
    return {
        "gains": {name: gains[name] for name in ordered},
        "top_bottleneck": winner,
        "top_gain": gains[winner],
    }


def scene_cluster_bootstrap_ci(
    ep_success: np.ndarray,
    cluster_ids: np.ndarray,
    n_boot: int = 400,
    seed: int = 0,
    alpha: float = 0.05,
) -> tuple[float, float]:
    """Khoảng tin cậy Bootstrap theo cụm cảnh (Scene-Cluster Bootstrap).

    Khi nhiều lượt chạy/khung đến từ cùng một cảnh đường phố (`cluster_id`), chúng không độc lập.
    Quy tắc lấy mẫu lại:
        1. Lấy danh sách các mã cụm duy nhất đã sắp xếp `uniq = np.unique(cluster_ids)` (số cụm C).
        2. Dùng `rng = np.random.default_rng(seed)` lặp `n_boot` lần:
           chọn có hoàn lại C mã cụm (`rng.choice(uniq, size=C, replace=True)`), gom toàn bộ kết quả
           `ep_success` của các cụm được chọn và tính tỷ lệ thành công trung bình của lượt bootstrap đó.
        3. Trả về `(low, high)` là phân vị `100 * (alpha / 2)` và `100 * (1 - alpha / 2)` của `n_boot` tỷ lệ này.
    """
    success = np.asarray(ep_success, dtype=float).ravel()
    ids = np.asarray(cluster_ids).ravel()
    if success.size != ids.size or not ids.size or n_boot <= 0:
        raise ValueError("Cần dữ liệu ghép theo cụm và số mẫu bootstrap dương")
    # Tính tổng và số lượt theo cụm để giữ đúng trọng số kể cả khi cụm to nhỏ khác nhau.
    unique, index, sizes = np.unique(ids, return_inverse=True, return_counts=True)
    totals = np.bincount(index, weights=success)
    rng = np.random.default_rng(seed)
    samples = rng.choice(len(unique), size=(n_boot, len(unique)), replace=True)
    rates = totals[samples].sum(axis=1) / sizes[samples].sum(axis=1)
    low, high = np.quantile(rates, [alpha / 2, 1 - alpha / 2])
    return float(low), float(high)
