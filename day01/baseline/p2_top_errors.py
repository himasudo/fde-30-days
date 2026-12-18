"""Baseline Problem 2 (15 minutes, closed book, no AI assistants).

You get raw API gateway log lines like:
    2026-12-18T10:01:07Z svc=payments status=502 latency_ms=812 path=/v1/refund
Lines can be malformed (missing fields, non-numeric status, blank). Skip those.

Return the k services with the most 5xx responses (status 500-599) as a list of
(service, count) tuples, sorted by count descending, then service name ascending.
Services with zero 5xx never appear. If k <= 0 return [].

Target: O(n log k) or O(n + m log m) where m = number of distinct services.
"""
from __future__ import annotations

from typing import Iterable


def top_error_services(lines: Iterable[str], k: int) -> list[tuple[str, int]]:
    raise NotImplementedError
