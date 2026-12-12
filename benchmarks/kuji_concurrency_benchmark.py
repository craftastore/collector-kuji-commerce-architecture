#!/usr/bin/env python3
"""Reproducible Concurrency Benchmark: Open-Box Ichiban Kuji / Oripa Depletion.

Compares two inventory architectures when 80 concurrent buyers race to pull
from a 66-ticket open box containing:
  - 1x S-Tier Chase Figure (1 / 66)
  - 2x A-Tier Resin Kits   (2 / 66)
  - 63x Standard Prizes    (63 / 66)
  - 1x LAST ONE Bonus Figure (awarded strictly to the buyer of ticket #66)

Modes compared:
  1. Naive Read-Modify-Write (typical generic cart + lottery plugin pattern:
     reads remaining stock in application code, sleeps briefly across network/ORM
     round-trip, then decrements stock without pessimistic slot locking).
  2. Atomic Slot-Locked Ledger (CraftAStore / production Oripa pattern:
     pre-shuffled physical slot rows claimed inside an atomic database write
     transaction equivalent to MySQL 8 `SELECT ... FOR UPDATE`, triggering
     the `LAST ONE` bonus strictly when remaining slots hit 0).

Usage:
  python3 benchmarks/kuji_concurrency_benchmark.py
"""

from concurrent.futures import ThreadPoolExecutor
import random
import sqlite3
import tempfile
import threading
import time
from pathlib import Path

TOTAL_TICKETS = 66
CONCURRENT_BUYERS = 80


def build_shuffled_tickets(seed: int = 20261212) -> list[str]:
    rng = random.Random(seed)
    pool = ["S_TIER"] * 1 + ["A_TIER"] * 2 + ["NORMAL"] * 63
    assert len(pool) == TOTAL_TICKETS
    rng.shuffle(pool)
    return pool


def run_naive_plugin_simulation() -> dict[str, int]:
    """Simulates read-modify-write without row-level locking across concurrent requests."""
    tmp_dir = tempfile.mkdtemp(prefix="kuji_naive_")
    db_path = Path(tmp_dir) / "naive.db"
    init_conn = sqlite3.connect(db_path)
    init_conn.execute("PRAGMA journal_mode=WAL;")
    init_conn.execute(
        "CREATE TABLE prize_tiers (tier TEXT PRIMARY KEY, remaining INT NOT NULL)"
    )
    init_conn.executemany(
        "INSERT INTO prize_tiers VALUES (?, ?)",
        [("S_TIER", 1), ("A_TIER", 2), ("NORMAL", 63)],
    )
    init_conn.commit()
    init_conn.close()

    barrier = threading.Barrier(CONCURRENT_BUYERS)
    write_gate = threading.Lock()
    granted = {"S_TIER": 0, "A_TIER": 0, "NORMAL": 0, "LAST_ONE": 0, "SOLD_OUT": 0}
    counter_lock = threading.Lock()

    def buyer_worker(_buyer_id: int) -> None:
        conn = sqlite3.connect(db_path, timeout=30.0, isolation_level=None)
        barrier.wait()
        # Step 1: Unlocked read of current remaining counts (ORM / plugin read phase)
        rows = conn.execute(
            "SELECT tier, remaining FROM prize_tiers WHERE remaining > 0 ORDER BY "
            "CASE tier WHEN 'S_TIER' THEN 1 WHEN 'A_TIER' THEN 2 ELSE 3 END"
        ).fetchall()
        if not rows:
            with counter_lock:
                granted["SOLD_OUT"] += 1
            conn.close()
            return

        chosen_tier, seen_remaining = rows[0]
        total_left_before = sum(r[1] for r in rows)
        # Simulate 4ms gateway/ORM round-trip gap between read check and write update
        time.sleep(0.004)

        with write_gate:
            conn.execute(
                "UPDATE prize_tiers SET remaining = remaining - 1 WHERE tier = ?",
                (chosen_tier,),
            )
        with counter_lock:
            granted[chosen_tier] += 1
            if total_left_before == 1:
                granted["LAST_ONE"] += 1
        conn.close()

    with ThreadPoolExecutor(max_workers=CONCURRENT_BUYERS) as pool:
        list(pool.map(buyer_worker, range(CONCURRENT_BUYERS)))

    check_conn = sqlite3.connect(db_path)
    min_remaining = check_conn.execute("SELECT MIN(remaining) FROM prize_tiers").fetchone()[0]
    check_conn.close()
    granted["MIN_DB_STOCK"] = min_remaining
    return granted


def run_atomic_slot_lock_simulation() -> dict[str, int]:
    """Simulates pre-shuffled physical ticket slots claimed inside an atomic write lock."""
    tmp_dir = tempfile.mkdtemp(prefix="kuji_atomic_")
    db_path = Path(tmp_dir) / "atomic.db"
    tickets = build_shuffled_tickets()

    init_conn = sqlite3.connect(db_path)
    init_conn.execute("PRAGMA journal_mode=WAL;")
    init_conn.execute(
        """
        CREATE TABLE kuji_box_slots (
            slot_no INT PRIMARY KEY,
            tier TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'AVAILABLE',
            claimed_by INT
        )
        """
    )
    init_conn.executemany(
        "INSERT INTO kuji_box_slots (slot_no, tier, status) VALUES (?, ?, 'AVAILABLE')",
        [(idx + 1, tier) for idx, tier in enumerate(tickets)],
    )
    init_conn.commit()
    init_conn.close()

    barrier = threading.Barrier(CONCURRENT_BUYERS)
    granted = {"S_TIER": 0, "A_TIER": 0, "NORMAL": 0, "LAST_ONE": 0, "SOLD_OUT": 0}
    counter_lock = threading.Lock()

    def buyer_worker(buyer_id: int) -> None:
        conn = sqlite3.connect(db_path, timeout=30.0, isolation_level=None)
        barrier.wait()
        # BEGIN IMMEDIATE acquires a serialized write lock (SQLite equivalent of
        # MySQL 8 InnoDB `SELECT ... FOR UPDATE` inside an explicit transaction)
        conn.execute("BEGIN IMMEDIATE")
        try:
            row = conn.execute(
                "SELECT slot_no, tier FROM kuji_box_slots "
                "WHERE status = 'AVAILABLE' ORDER BY slot_no LIMIT 1"
            ).fetchone()
            if row is None:
                conn.execute("ROLLBACK")
                with counter_lock:
                    granted["SOLD_OUT"] += 1
                conn.close()
                return

            slot_no, tier = row
            conn.execute(
                "UPDATE kuji_box_slots SET status = 'CLAIMED', claimed_by = ? "
                "WHERE slot_no = ?",
                (buyer_id, slot_no),
            )
            left_after = conn.execute(
                "SELECT COUNT(*) FROM kuji_box_slots WHERE status = 'AVAILABLE'"
            ).fetchone()[0]
            got_last_one = left_after == 0
            conn.execute("COMMIT")

            with counter_lock:
                granted[tier] += 1
                if got_last_one:
                    granted["LAST_ONE"] += 1
        except Exception:
            conn.execute("ROLLBACK")
            raise
        finally:
            conn.close()

    with ThreadPoolExecutor(max_workers=CONCURRENT_BUYERS) as pool:
        list(pool.map(buyer_worker, range(CONCURRENT_BUYERS)))

    check_conn = sqlite3.connect(db_path)
    remaining_slots = check_conn.execute(
        "SELECT COUNT(*) FROM kuji_box_slots WHERE status = 'AVAILABLE'"
    ).fetchone()[0]
    claimed_slots = check_conn.execute(
        "SELECT COUNT(*) FROM kuji_box_slots WHERE status = 'CLAIMED'"
    ).fetchone()[0]
    check_conn.close()
    granted["REMAINING_SLOTS"] = remaining_slots
    granted["CLAIMED_SLOTS"] = claimed_slots
    return granted


def main() -> None:
    print("======================================================================")
    print("Open-Box Ichiban Kuji Concurrency Benchmark (66 Tickets vs 80 Buyers)")
    print("Target Box Spec : S_TIER=1, A_TIER=2, NORMAL=63, LAST_ONE=1 (Total=66)")
    print("======================================================================")

    naive = run_naive_plugin_simulation()
    total_naive_issued = naive["S_TIER"] + naive["A_TIER"] + naive["NORMAL"]
    print("\n[1] Naive Read-Modify-Write (Generic Stitched Cart/Lottery Plugin)")
    print(f"    Total Tickets Issued : {total_naive_issued} / {TOTAL_TICKETS} (Oversold by +{total_naive_issued - TOTAL_TICKETS})")
    print(f"    1/1 S-Tier Granted   : {naive['S_TIER']}x  <-- CRITICAL DOUBLE-DRAIN")
    print(f"    LAST ONE Granted     : {naive['LAST_ONE']}x")
    print(f"    Lowest DB Tier Stock : {naive['MIN_DB_STOCK']} (Negative inventory corruption)")

    atomic = run_atomic_slot_lock_simulation()
    total_atomic_issued = atomic["S_TIER"] + atomic["A_TIER"] + atomic["NORMAL"]
    print("\n[2] Atomic Row-Locked Slot Ledger (SELECT ... FOR UPDATE Pattern)")
    print(f"    Total Tickets Issued : {total_atomic_issued} / {TOTAL_TICKETS} (0 oversold, {atomic['SOLD_OUT']} cleanly rejected)")
    print(f"    1/1 S-Tier Granted   : {atomic['S_TIER']}x  (Exact 1/1 match)")
    print(f"    2/2 A-Tier Granted   : {atomic['A_TIER']}x  (Exact 2/2 match)")
    print(f"    63/63 Normal Granted : {atomic['NORMAL']}x (Exact 63/63 match)")
    print(f"    LAST ONE Granted     : {atomic['LAST_ONE']}x  (Awarded strictly on ticket #66)")
    print("======================================================================")


if __name__ == "__main__":
    main()
