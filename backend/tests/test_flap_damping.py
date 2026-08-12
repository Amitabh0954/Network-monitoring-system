from app.detection.flap_damping import FlapState, evaluate


def run_sequence(results: list[bool], start: FlapState = FlapState()) -> FlapState:
    state = start
    for success in results:
        state = evaluate(state, success)
    return state


def test_stays_up_under_intermittent_success():
    state = run_sequence([True, False, True, False, True])
    assert state.status == "up"


def test_flips_down_at_three_consecutive_fails():
    state = run_sequence([False, False, False])
    assert state.status == "down"


def test_stays_up_at_two_consecutive_fails():
    state = run_sequence([False, False])
    assert state.status == "up"
    assert state.consecutive_fail == 2


def test_fail_counter_resets_on_success():
    state = run_sequence([False, False, True])
    assert state.status == "up"
    assert state.consecutive_fail == 0


def test_down_stays_down_under_four_consecutive_successes():
    state = run_sequence([False, False, False])  # -> down
    state = run_sequence([True, True, True, True], start=state)
    assert state.status == "down"
    assert state.consecutive_success == 4


def test_down_flips_up_at_five_consecutive_successes():
    state = run_sequence([False, False, False])  # -> down
    state = run_sequence([True, True, True, True, True], start=state)
    assert state.status == "up"
    assert state.consecutive_success == 0


def test_success_counter_resets_on_fail_while_down():
    state = run_sequence([False, False, False])  # -> down
    state = run_sequence([True, True, False], start=state)
    assert state.status == "down"
    assert state.consecutive_success == 0
