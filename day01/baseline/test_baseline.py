import pytest

from p1_ttl_lru import TTLLRUCache
from p2_top_errors import top_error_services


class FakeClock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


# ---------- Problem 1 ----------
def test_basic_get_put():
    c = TTLLRUCache(2, ttl=10, clock=FakeClock())
    c.put("a", 1)
    assert c.get("a") == 1
    assert c.get("missing") is None


def test_lru_eviction_respects_get():
    c = TTLLRUCache(2, ttl=10, clock=FakeClock())
    c.put("a", 1)
    c.put("b", 2)
    c.get("a")            # a is now most recent
    c.put("c", 3)         # evicts b
    assert c.get("b") is None
    assert c.get("a") == 1 and c.get("c") == 3


def test_expiry():
    clk = FakeClock()
    c = TTLLRUCache(2, ttl=5, clock=clk)
    c.put("a", 1)
    clk.t = 4.9
    assert c.get("a") == 1
    clk.t = 5.0
    assert c.get("a") is None


def test_update_refreshes_ttl_and_recency():
    clk = FakeClock()
    c = TTLLRUCache(2, ttl=5, clock=clk)
    c.put("a", 1)
    c.put("b", 2)
    clk.t = 3
    c.put("a", 10)        # refresh a
    c.put("c", 3)         # b is LRU -> evicted
    clk.t = 7             # original a expiry (5) passed, refreshed expiry is 8
    assert c.get("a") == 10
    assert c.get("b") is None


def test_expired_entries_dropped_before_lru_eviction():
    clk = FakeClock()
    c = TTLLRUCache(2, ttl=5, clock=clk)
    c.put("old", 1)
    clk.t = 3
    c.put("fresh", 2)
    c.get("old")          # old is most recent but expires at 5
    clk.t = 6
    c.put("new", 3)       # old expired -> removed; fresh must survive
    assert c.get("fresh") == 2
    assert c.get("new") == 3


def test_invalid_args():
    with pytest.raises(ValueError):
        TTLLRUCache(0, ttl=1)


# ---------- Problem 2 ----------
LOGS = [
    "2026-12-18T10:01:07Z svc=payments status=502 latency_ms=812 path=/v1/refund",
    "2026-12-18T10:01:08Z svc=payments status=200 latency_ms=40 path=/v1/pay",
    "2026-12-18T10:01:09Z svc=orders status=500 latency_ms=90 path=/v1/o",
    "2026-12-18T10:01:10Z svc=auth status=503 latency_ms=12 path=/login",
    "2026-12-18T10:01:11Z svc=orders status=504 latency_ms=3000 path=/v1/o",
    "",
    "garbage line",
    "2026-12-18T10:01:12Z svc=search status=abc latency_ms=5 path=/q",
    "2026-12-18T10:01:13Z status=500 latency_ms=5 path=/nosvc",
    "2026-12-18T10:01:14Z svc=payments status=599 latency_ms=9 path=/v1/pay",
    "2026-12-18T10:01:15Z svc=auth status=404 latency_ms=9 path=/x",
    "2026-12-18T10:01:16Z svc=billing status=600 latency_ms=9 path=/x",
]


def test_top_two():
    assert top_error_services(LOGS, 2) == [("orders", 2), ("payments", 2)]


def test_top_all_and_ties():
    assert top_error_services(LOGS, 10) == [("orders", 2), ("payments", 2), ("auth", 1)]


def test_k_zero_and_empty():
    assert top_error_services(LOGS, 0) == []
    assert top_error_services([], 3) == []


def test_accepts_generator():
    assert top_error_services((l for l in LOGS), 1) == [("orders", 2)]
