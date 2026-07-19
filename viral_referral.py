"""
Depth-limited BFS — unbounded queue width O(b^d) OOMs the pod.

Fix find_referral_network() to cap expansion at MAX_HOPS.
"""

from __future__ import annotations

from collections import deque
from typing import Any

# ── Simulation constants (fast for CI; branching_factor=50 at production scale) ─

MAX_HOPS = 3
BRANCHING_FACTOR = 10
SIM_OOM_NODE_LIMIT = 50_000
BYTES_PER_NODE = 100


# ── Mock infrastructure (DO NOT MODIFY) ───────────────────────────────────────

class MockGraph:
    """Dense social graph — each user connects to BRANCHING_FACTOR neighbors."""

    def __init__(self) -> None:
        self.nodes_explored = 0

    def reset(self) -> None:
        self.nodes_explored = 0

    def get_neighbors(self, user_id: str) -> list[str]:
        self.nodes_explored += 1
        return [f"{user_id}_n{i}" for i in range(BRANCHING_FACTOR)]


graph = MockGraph()


def expected_nodes_within_hops(hops: int = MAX_HOPS) -> int:
    """Geometric series: 1 + b + b^2 + ... + b^hops."""
    total = 0
    width = 1
    for _ in range(hops + 1):
        total += width
        width *= BRANCHING_FACTOR
    return total


# ── BFS stats (for monitor + tests) ───────────────────────────────────────────

_bfs_stats: dict[str, int] = {
    "peak_queue_size": 0,
    "total_found": 0,
}


def get_bfs_stats() -> dict[str, int]:
    return dict(_bfs_stats)


def _reset_bfs_stats() -> None:
    _bfs_stats["peak_queue_size"] = 0
    _bfs_stats["total_found"] = 0


# ── Broken reference (DO NOT MODIFY) ────────────────────────────────────────────

def find_referral_network_broken(start_user: str) -> int:
    """Unbounded BFS — queue width grows as O(branching_factor^depth)."""
    _reset_bfs_stats()
    graph.reset()

    queue: deque[str] = deque([start_user])
    visited = {start_user}
    total_found = 0
    peak_queue_size = 0

    while queue:
        peak_queue_size = max(peak_queue_size, len(queue))
        current_user = queue.popleft()
        total_found += 1

        if total_found > SIM_OOM_NODE_LIMIT:
            _bfs_stats["peak_queue_size"] = peak_queue_size
            _bfs_stats["total_found"] = total_found
            raise MemoryError(
                f"Simulated OOM: BFS exceeded {SIM_OOM_NODE_LIMIT:,} nodes "
                f"(queue width explosion O({BRANCHING_FACTOR}^d))."
            )

        for neighbor in graph.get_neighbors(current_user):
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append(neighbor)

    _bfs_stats["peak_queue_size"] = peak_queue_size
    _bfs_stats["total_found"] = total_found
    return total_found


# ── YOUR FIX ────────────────────────────────────────────────────────────────────

def find_referral_network(start_user: str) -> int:
    """
    Find users reachable within MAX_HOPS using depth-limited BFS.

    TODO:
    1. Store (user_id, depth) tuples in the queue
    2. Start with (start_user, 0)
    3. Before enqueuing neighbors, check current_depth < MAX_HOPS
    """
    _reset_bfs_stats()
    graph.reset()

    queue: deque[str] = deque([start_user])
    visited = {start_user}
    total_found = 0
    peak_queue_size = 0

    while queue:
        peak_queue_size = max(peak_queue_size, len(queue))
        current_user = queue.popleft()
        total_found += 1

        if total_found > SIM_OOM_NODE_LIMIT:
            _bfs_stats["peak_queue_size"] = peak_queue_size
            _bfs_stats["total_found"] = total_found
            raise MemoryError(
                f"Simulated OOM: BFS exceeded {SIM_OOM_NODE_LIMIT:,} nodes "
                f"(queue width explosion O({BRANCHING_FACTOR}^d))."
            )

        for neighbor in graph.get_neighbors(current_user):
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append(neighbor)

    _bfs_stats["peak_queue_size"] = peak_queue_size
    _bfs_stats["total_found"] = total_found
    return total_found


# ── Simulation helpers ──────────────────────────────────────────────────────────

def simulate_referral_bfs(
    bfs_fn,
    *,
    start_user: str = "user_0",
) -> dict[str, Any]:
    graph.reset()
    _reset_bfs_stats()

    try:
        total_found = bfs_fn(start_user)
        oom = False
    except MemoryError:
        total_found = get_bfs_stats()["total_found"]
        oom = True

    stats = get_bfs_stats()
    peak_queue = stats["peak_queue_size"]
    memory_mb = peak_queue * BYTES_PER_NODE / (1024 * 1024)
    expected_total = expected_nodes_within_hops(MAX_HOPS)
    max_queue_budget = BRANCHING_FACTOR ** MAX_HOPS

    return {
        "total_found": total_found,
        "peak_queue_size": peak_queue,
        "memory_mb": round(memory_mb, 2),
        "expected_total": expected_total,
        "max_queue_budget": max_queue_budget,
        "oom": oom,
        "bounded": (not oom) and peak_queue <= max_queue_budget,
        "depth_limited": (not oom) and total_found == expected_total,
    }


def run_referral_monitor(*, start_user: str = "user_0") -> str:
    broken = simulate_referral_bfs(find_referral_network_broken, start_user=start_user)
    fixed = simulate_referral_bfs(find_referral_network, start_user=start_user)

    lines = [
        "🔍 Queue Width & Memory Monitor",
        "",
        f"🔴 BROKEN (unbounded BFS — dense graph b={BRANCHING_FACTOR}):",
        f"   Total users found: {broken['total_found']:,}",
        f"   Peak queue width: {broken['peak_queue_size']:,}",
        f"   Memory: ~{broken['memory_mb']} MB",
    ]

    if broken["oom"] or not broken["bounded"]:
        lines.append("   ❌ Queue width explosion — OOM trajectory")

    lines.extend([
        "",
        f"🟢 FIXED (depth-limited BFS — MAX_HOPS={MAX_HOPS}):",
        f"   Total users found: {fixed['total_found']:,}",
        f"   Peak queue width: {fixed['peak_queue_size']:,}",
        f"   Memory: ~{fixed['memory_mb']} MB",
        f"   Expected total: {fixed['expected_total']:,}",
    ])

    if fixed["bounded"] and fixed["depth_limited"]:
        lines.extend([
            "",
            "✅ QUEUE EXPLOSION CONTAINED:",
            f"   Expansion capped at {MAX_HOPS} hops · memory footprint stable",
        ])
    else:
        lines.extend([
            "",
            "❌ Fix find_referral_network() in viral_referral.py",
        ])

    return "\n".join(lines)
