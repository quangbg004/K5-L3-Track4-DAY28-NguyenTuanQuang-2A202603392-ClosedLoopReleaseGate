"""Kiểm chứng bổ sung. Chạy từ thư mục gốc bằng python -m pytest -q stretch."""
import numpy as np
import pytest

from starter import diagnosis, open_vs_closed, release_gate, replay, scenarios
from stretch import cem_hunter


def test_strict_thresholds_and_seed_zero():
    assert replay.realtime_drop_rate([33.3, 33.31, 0, 1]) == 0.25
    manifest = dict.fromkeys(replay.REQUIRED_MANIFEST_KEYS, "x")
    assert replay.validate_manifest(dict(manifest, seed=0))["valid"]
    diff = replay.perception_slice_diff({"a": 0.90, "b": 0.8}, {"a": 0.88, "b": 0.779})
    assert diff["regressed_slices"] == ["b"]
    with pytest.raises(ValueError):
        replay.compare_replay_outputs(np.zeros((2, 1)), np.zeros(2))


def test_multidimensional_ade_and_tied_ranks():
    assert open_vs_closed.open_loop_ade([[[3, 4], [0, 0]]], np.zeros((1, 2, 2))) == 2.5
    ranks = open_vs_closed.rank_reversal_summary({"b": 1, "a": 1, "c": 2}, {"c": 1, "a": 0, "b": 0})
    assert ranks["spearman_goodness_corr"] == pytest.approx(-1)


def test_safe_suffix_after_nonmonotone_crashes():
    def toy(planner, sc, extra_delay_s):
        return {"collided": sc["gap_cut"] in (1, 3)}

    result = scenarios.find_failure_boundary("toy", np.arange(1, 6), [0], toy)
    assert result["critical_gaps"] == [4]
    assert result["crash_rate"] == 0.4
    assert np.isinf(scenarios.min_ttc([], [], []))


def test_cluster_ratio_matches_literal_resampling():
    # Tái tạo bằng cách nối trực tiếp từng cụm, gồm cả cụm lặp và kích thước không đều.
    ids = np.array([8, 4, 4, 2, 8, 8, 1, 8])
    successes = np.array([1, 0, 1, 1, 1, 0, 0, 1])
    rng = np.random.default_rng(17)
    rates = []
    for _ in range(301):
        sampled = rng.choice(np.unique(ids), size=4, replace=True)
        rates.append(np.concatenate([successes[ids == k] for k in sampled]).mean())
    ci = diagnosis.scene_cluster_bootstrap_ci(successes, ids, n_boot=301, seed=17, alpha=0.2)
    np.testing.assert_allclose(ci, np.quantile(rates, [0.1, 0.9]))


def test_one_percent_claim_requires_299_independent_clean_trials():
    assert 0.99**298 > 0.05 >= 0.99**299
    assert diagnosis.rule_of_three_upper_bound(298) > 0.01
    assert diagnosis.rule_of_three_upper_bound(299) < 0.01


def test_wilson_and_oracle_tie_breaks():
    reports = {k: {"gate": {"decision": "PROMOTE"}, "closed_loop_wilson_low": score}
               for k, score in (("z", 0.91), ("a", 0.91 - 5e-13))}
    assert release_gate.choose_release_plan(reports)["selected_candidate"] == "a"
    oracle = diagnosis.oracle_bottleneck_attribution(0.6, {"z": 0.91, "a": 0.91 - 5e-13})
    assert oracle["top_bottleneck"] == "a"


def test_policy_respects_limits_and_stale_frames():
    obs = dict(v_ego=1.6, v_cruise=1.7, est_delay_s=0.2, road_wet=False, obs_gap=2.0,
               obs_age_s=0.0, obs_v_lead=0.1, base_perc_cmd=0.0)
    fresh = release_gate.safe_policy_action(obs)
    stale = release_gate.safe_policy_action(dict(obs, obs_age_s=0.5))
    assert -2.4 <= stale < fresh <= 1.0
    assert release_gate.safe_policy_action(dict(obs, obs_gap=0.2)) == -2.4


def test_cem_budget_and_boundary(monkeypatch):
    original = cem_hunter.sim.run_episode
    calls = 0

    def counted(*args, **kwargs):
        nonlocal calls
        calls += 1
        return original(*args, **kwargs)

    monkeypatch.setattr(cem_hunter.sim, "run_episode", counted)
    adaptive, bounds = cem_hunter.cem()
    random = cem_hunter.monte_carlo()
    grid = cem_hunter.grid()
    assert calls == 120
    assert len(adaptive) == len(random) == len(grid) == 40
    assert adaptive[:10] == random[:10]
    assert bounds is not None and 0 < bounds[1] - bounds[0] < 0.01
    for gap, expected in zip(bounds, (True, False)):
        assert any(t.point[1] == gap and t.crash == expected for t in adaptive)
