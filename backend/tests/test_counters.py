from datetime import datetime, timedelta, timezone

from app.detection.counters import COUNTER32_MAX, COUNTER64_MAX, compute_rate_bps

T0 = datetime(2026, 1, 1, tzinfo=timezone.utc)


def test_no_prior_sample_returns_none():
    assert compute_rate_bps(None, T0, 1000, T0 + timedelta(seconds=1)) is None


def test_no_current_sample_returns_none():
    assert compute_rate_bps(1000, T0, None, T0 + timedelta(seconds=1)) is None


def test_simple_rate_1mb_per_second():
    rate = compute_rate_bps(0, T0, 125_000, T0 + timedelta(seconds=1), counter_bits=64)
    assert rate == 1_000_000  # 125,000 bytes * 8 = 1,000,000 bits


def test_zero_elapsed_time_returns_none():
    assert compute_rate_bps(1000, T0, 2000, T0) is None


def test_negative_elapsed_time_returns_none():
    assert compute_rate_bps(1000, T0 + timedelta(seconds=1), 2000, T0) is None


def test_counter32_wraparound_handled():
    prev = COUNTER32_MAX - 100  # near the 32-bit ceiling
    curr = 50  # wrapped around and grew by 150 bytes total
    rate = compute_rate_bps(prev, T0, curr, T0 + timedelta(seconds=1), counter_bits=32)
    assert rate == 150 * 8


def test_counter64_wraparound_handled():
    prev = COUNTER64_MAX - 10
    curr = 5
    rate = compute_rate_bps(prev, T0, curr, T0 + timedelta(seconds=1), counter_bits=64)
    assert rate == 15 * 8


def test_counter32_wraparound_not_applied_at_64bit():
    # a 32-bit-sized "wrap" should NOT be corrected when treated as 64-bit
    prev = COUNTER32_MAX - 100
    curr = 50
    rate = compute_rate_bps(prev, T0, curr, T0 + timedelta(seconds=1), counter_bits=64)
    assert rate is not None
    assert rate > 0  # corrected via the 64-bit ceiling instead, still positive
