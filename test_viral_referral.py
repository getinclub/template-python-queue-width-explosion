"""CI grader — BFS must be depth-limited to bound queue width."""

from __future__ import annotations

import inspect

import pytest

from viral_referral import (
    BRANCHING_FACTOR,
    MAX_HOPS,
    SIM_OOM_NODE_LIMIT,
    expected_nodes_within_hops,
    find_referral_network,
    find_referral_network_broken,
    get_bfs_stats,
    run_referral_monitor,
    simulate_referral_bfs,
)


def test_total_found_within_depth_limit():
    total = find_referral_network("user_0")

    assert total < SIM_OOM_NODE_LIMIT, (
        f"Found {total:,} nodes — BFS exceeded safe bounds. "
        "Track depth in the queue and stop expanding at MAX_HOPS."
    )
    assert total == expected_nodes_within_hops(MAX_HOPS), (
        f"Found {total:,} nodes. Expected {expected_nodes_within_hops(MAX_HOPS):,} "
        f"for MAX_HOPS={MAX_HOPS} and branching factor {BRANCHING_FACTOR}."
    )


def test_peak_queue_width_bounded():
    find_referral_network("user_0")
    stats = get_bfs_stats()

    max_queue_budget = BRANCHING_FACTOR ** MAX_HOPS
    assert stats["peak_queue_size"] <= max_queue_budget, (
        f"Peak queue width was {stats['peak_queue_size']:,}. "
        f"Expected at most {max_queue_budget:,} with depth-limited BFS."
    )


def test_does_not_trigger_simulated_oom():
    summary = simulate_referral_bfs(find_referral_network)

    assert summary["oom"] is False, (
        "Depth-limited BFS raised MemoryError. "
        "Stop enqueuing neighbors when current_depth >= MAX_HOPS."
    )


def test_tracks_depth_in_queue():
    source = inspect.getsource(find_referral_network).lower()

    assert "depth" in source, (
        "find_referral_network() must track depth (e.g. queue.append((node, depth)))."
    )
    assert "max_hops" in source, (
        "find_referral_network() must compare depth against MAX_HOPS before expanding."
    )


def test_broken_bfs_hits_oom_or_explodes():
    with pytest.raises(MemoryError):
        find_referral_network_broken("user_0")


def test_broken_summary_shows_explosion():
    summary = simulate_referral_bfs(find_referral_network_broken)

    assert summary["oom"] is True or summary["total_found"] > expected_nodes_within_hops(MAX_HOPS)


def test_fixed_summary_bounded():
    summary = simulate_referral_bfs(find_referral_network)

    assert summary["bounded"] is True
    assert summary["depth_limited"] is True


def test_referral_monitor_passes():
    report = run_referral_monitor()
    assert "✅ QUEUE EXPLOSION CONTAINED" in report
    assert "❌ Fix find_referral_network()" not in report
