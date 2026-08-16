COUNTER32_MAX = 2**32
COUNTER64_MAX = 2**64


def compute_rate_bps(
    prev_value: int | None,
    prev_timestamp,
    curr_value: int | None,
    curr_timestamp,
    counter_bits: int = 64,
) -> float | None:
    """Derive a bits-per-second rate from two cumulative octet-counter
    samples. Pure function — no I/O, easy to table-test.

    Returns None when there's no valid prior sample, the clock didn't
    advance, or a counter reset (device reboot) makes the delta meaningless
    (curr < prev after wraparound correction)."""
    if prev_value is None or curr_value is None:
        return None

    elapsed_seconds = (curr_timestamp - prev_timestamp).total_seconds()
    if elapsed_seconds <= 0:
        return None

    counter_max = COUNTER64_MAX if counter_bits == 64 else COUNTER32_MAX

    delta = curr_value - prev_value
    if delta < 0:
        # counter wrapped around (or reset) — assume a single wrap
        delta += counter_max
        if delta < 0:
            return None  # still negative: a real reset, not a wrap

    return (delta * 8) / elapsed_seconds
