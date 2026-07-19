# Challenge: The Queue Width Explosion

Welcome to your GetIn Club Sandbox!

## P0 INCIDENT — viral referral job OOM killed (Exit 137)

**Marketing Ops:** BFS script finds users "within N degrees" for referral bonuses. Pod has 8GB RAM. Script died before finishing level 4 — queue width hit millions.

**Root cause:** Textbook BFS space is O(W), but in a dense graph W = b^d (exponential). Unbounded BFS = memory bomb.

---

## The trap

```python
# ❌ No depth tracking — queue grows as branching_factor^depth
queue.append(neighbor)  # 50^5 = 312M nodes → 32GB RAM
```

**O(W) in a textbook is O(b^d) in production.**

---

## Your task

Fix **`find_referral_network()`** in **`viral_referral.py`**:

1. Store `(user_id, depth)` tuples in the queue
2. Start with `(start_user, 0)`
3. Only enqueue neighbors when `current_depth < MAX_HOPS`

Do **not** modify `MockGraph` or `find_referral_network_broken`.

**Hint:**

```python
queue: deque[tuple[str, int]] = deque([(start_user, 0)])

while queue:
    current_user, current_depth = queue.popleft()
    total_found += 1

    if current_depth >= MAX_HOPS:
        continue

    for neighbor in graph.get_neighbors(current_user):
        if neighbor not in visited:
            visited.add(neighbor)
            queue.append((neighbor, current_depth + 1))
```

---

## Expected monitor output (after fix)

```text
🟢 FIXED (depth-limited BFS — MAX_HOPS=3):
   Total users found: 1,111
   Peak queue width: 1,000
   Memory: ~0.1 MB

✅ QUEUE EXPLOSION CONTAINED:
   Expansion capped at 3 hops · memory footprint stable
```

*(Simulation uses branching factor 10 for fast CI; production dense graphs use ~50 connections per user.)*

---

## Local setup

```bash
pip install -r requirements.txt
pytest -v
python referral_monitor.py
```

---

## Workflow

1. Fix `find_referral_network()` in `viral_referral.py`.
2. Run `pytest -v`.
3. Commit, push, open a PR against `main`.

## Push as GitHub template

Repo name: **`template-python-queue-width-explosion`**

Enable **Settings → Template repository** after pushing to your org.

---

## Book vs Prod

| Book | Prod |
|------|------|
| BFS space O(W) | W = b^d in dense graphs |
| Explore until empty | Product needs N hops, not whole graph |
| Queue = algorithm detail | Queue width = gigabytes of RAM |

---

## Tags

`algorithms` · `python` · `bfs` · `graph-traversal` · `space-complexity` · `memory-management` · `backend` · `book-vs-prod`

---

## Interview Tip

When asked about BFS or graph traversal, say: *"Textbook BFS space complexity is O(W) where W is max queue width. In a dense social graph where each user has 50 connections, W at depth d is 50^d — that's exponential memory. I debugged a referral job that OOM'd a production worker because it ran unbounded BFS to find 'all users within 5 degrees.' The fix wasn't a bigger server — it was depth-limited BFS aligned with what marketing actually needed. In production, you bound depth or use bidirectional search; you don't traverse the whole graph because the product question is always finite hops."*

---

## Key concepts

1. **BFS queue width** — largest frontier in level-order traversal
2. **Dense graphs** — W grows as b^d, not a small constant
3. **Depth-limited BFS** — align algorithm with product requirements
4. **OOM from algorithms** — space complexity has physical RAM cost
5. **Geometric series** — nodes through depth d: 1 + b + b² + … + b^d
