import math

from hypothesis import HealthCheck, given, settings, strategies as st


finite_floats = st.floats(
    min_value=-1e6, max_value=1e6, allow_nan=False, allow_infinity=False
)
cutoffs = st.floats(min_value=0.1, max_value=100.0, allow_nan=False, allow_infinity=False)
dt_steps = st.lists(st.integers(min_value=0, max_value=1000), min_size=1, max_size=40)


def timestamps_from_dts(dts):
    t = 0
    out = []
    for dt in dts:
        t += dt
        out.append(t)
    return out


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(
    cutoff=cutoffs,
    samples=st.lists(
        st.tuples(st.integers(min_value=0, max_value=1000), finite_floats),
        min_size=1,
        max_size=40,
    ),
)
def test_low_pass_filter_stays_within_input_bounds(env, cutoff, samples):
    import subject as subject_mod

    lpf = subject_mod.Sensibility.LowPassFilter(cutoff)
    t = 0
    seen = []
    for dt, x in samples:
        t += dt
        y = lpf.filter(x, t)
        seen.append(x)
        assert math.isfinite(y)
        assert min(seen) - 1e-9 <= y <= max(seen) + 1e-9


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(cutoff=cutoffs, value=finite_floats, dts=dt_steps)
def test_low_pass_filter_preserves_constant_signal(env, cutoff, value, dts):
    import subject as subject_mod

    lpf = subject_mod.Sensibility.LowPassFilter(cutoff)
    for t in timestamps_from_dts(dts):
        assert math.isclose(lpf.filter(value, t), value, rel_tol=1e-9, abs_tol=1e-9)


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(
    mode=st.sampled_from(["sound", "motion", "light"]),
    t=st.integers(min_value=0, max_value=10_000),
    x=finite_floats,
)
def test_pulse_synthesiser_first_impression_returns_none(env, mode, t, x):
    import subject as subject_mod

    synth = subject_mod.PulseSynthesiser()
    assert synth.apprehend(subject_mod.Impression(mode, t, x)) is None


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(
    mode=st.sampled_from(["sound", "motion", "light"]),
    value=finite_floats,
    dts=dt_steps,
)
def test_pulse_synthesiser_constant_signal_emits_no_pulses(env, mode, value, dts):
    import subject as subject_mod

    synth = subject_mod.PulseSynthesiser()
    for t in timestamps_from_dts(dts):
        assert synth.apprehend(subject_mod.Impression(mode, t, value)) is None


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(
    mode=st.sampled_from(["sound", "motion", "light"]),
    samples=st.lists(
        st.tuples(st.integers(min_value=1, max_value=500), finite_floats),
        min_size=2,
        max_size=50,
    ),
)
def test_pulse_synthesiser_emitted_pulse_time_order(env, mode, samples):
    import subject as subject_mod

    synth = subject_mod.PulseSynthesiser()
    t = 0
    for dt, x in samples:
        t += dt
        pulse = synth.apprehend(subject_mod.Impression(mode, t, x))
        if pulse is not None:
            assert pulse.mode == mode
            assert pulse.start_time <= pulse.peak_time <= t
            assert math.isfinite(pulse.peak)


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(
    interval=st.integers(min_value=150, max_value=2000),
    expected_time=st.integers(min_value=0, max_value=100_000),
    confidence=st.integers(min_value=0, max_value=20),
    t=st.integers(min_value=-10_000, max_value=110_000),
)
def test_schema_gain_and_pull_time_bounds(env, interval, expected_time, confidence, t):
    import subject as subject_mod

    schema = subject_mod.Schema("motion", interval, expected_time, confidence=confidence)
    assert 0.0 <= schema.gain() <= 1.0

    pulled = schema.pull_time(t)
    if not schema.agrees(t):
        assert pulled == t
    else:
        lo, hi = min(t, expected_time), max(t, expected_time)
        assert lo <= pulled <= hi

    if schema.is_overdue(t):
        assert not schema.agrees(t)


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(
    mode=st.sampled_from(["sound", "motion", "light"]),
    interval=st.integers(min_value=150, max_value=2000),
    n_pulses=st.integers(min_value=2, max_value=12),
    start_time=st.integers(min_value=0, max_value=10_000),
)
def test_periodicity_steady_pulses_build_confidence(env, mode, interval, n_pulses, start_time):
    import subject as subject_mod

    rule = subject_mod.Periodicity(mode)
    assert rule.make_schema() is None

    for i in range(n_pulses):
        t = start_time + i * interval
        pulse = subject_mod.Pulse(mode, t, t, 100.0)
        rule.apply_rule(pulse, t)

    assert rule.interval == interval
    assert rule.confidence == n_pulses - 2
    assert rule.make_schema() is not None


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(
    mode=st.sampled_from(["sound", "motion", "light"]),
    steps=st.lists(
        st.tuples(
            st.integers(min_value=1, max_value=2500),
            st.booleans(),
            st.floats(min_value=0.0, max_value=500.0, allow_nan=False, allow_infinity=False),
            st.booleans(),
        ),
        min_size=1,
        max_size=40,
    ),
)
def test_periodicity_arbitrary_sequence_invariants(env, mode, steps):
    import subject as subject_mod

    rule = subject_mod.Periodicity(mode)
    t = 0
    for dt, has_pulse, peak, in_pulse in steps:
        t += dt
        pulse = subject_mod.Pulse(mode, t, t, peak) if has_pulse else None
        rule.apply_rule(pulse, t, in_pulse=in_pulse)

        assert rule.confidence >= 0
        assert rule.beats_since_miss >= 0
        if rule.interval is None:
            assert rule.confidence == 0
            assert rule.make_schema() is None
        else:
            assert rule.min_interval <= rule.interval <= rule.max_interval
            assert rule.last_time is not None
            assert rule.make_schema() is not None


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(
    mode=st.sampled_from(["sound", "motion", "light"]),
    interval=st.integers(min_value=150, max_value=2000),
    extra_ms=st.integers(min_value=1, max_value=1000),
)
def test_periodicity_timeout_respects_in_pulse(env, mode, interval, extra_ms):
    import subject as subject_mod

    for in_pulse in (True, False):
        rule = subject_mod.Periodicity(mode)
        for i in range(3):
            t = i * interval
            rule.apply_rule(subject_mod.Pulse(mode, t, t, 100.0), t)

        timeout_t = 2 * interval + int((1.0 + rule.tolerance) * interval) + extra_ms
        rule.apply_rule(None, timeout_t, in_pulse=in_pulse)

        if in_pulse:
            assert rule.interval == interval
        else:
            assert rule.interval is None
            assert rule.confidence == 0
            assert rule.confirmed_time is None


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(
    conf_a=st.integers(min_value=0, max_value=5),
    conf_b=st.integers(min_value=0, max_value=5),
    interval=st.integers(min_value=150, max_value=2000),
    now=st.integers(min_value=0, max_value=10_000),
)
def test_unison_requires_both_rules_confident(env, conf_a, conf_b, interval, now):
    import subject as subject_mod
    from hypothesis import assume

    assume(conf_a < 1 or conf_b < 1)

    ra = subject_mod.Periodicity("motion")
    rb = subject_mod.Periodicity("sound")
    ra.interval = interval
    rb.interval = interval
    ra.last_time = now
    rb.last_time = now
    ra.confidence = conf_a
    rb.confidence = conf_b

    unison = subject_mod.Unison("motion", "sound")
    unison.interval = interval
    unison.expected_time = now + interval
    unison.confidence = 3

    unison.apply_rule({"motion": ra, "sound": rb}, {}, now)
    assert unison.interval is None
    assert unison.expected_time is None
    assert unison.confidence == 0
    assert unison.make_schema() is None


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(
    interval=st.integers(min_value=150, max_value=2000),
    start_time=st.integers(min_value=0, max_value=10_000),
    phase_frac=st.floats(min_value=-0.15, max_value=0.15, allow_nan=False, allow_infinity=False),
    n_beats=st.integers(min_value=4, max_value=10),
)
def test_unison_synchronised_pulses_build_confidence(env, interval, start_time, phase_frac, n_beats):
    import subject as subject_mod

    offset = int(round(phase_frac * interval))
    ra = subject_mod.Periodicity("motion")
    rb = subject_mod.Periodicity("sound")
    unison = subject_mod.Unison("motion", "sound")
    rules = {"motion": ra, "sound": rb}

    prev_conf = 0
    for i in range(n_beats):
        t_m = start_time + i * interval
        t_s = t_m + offset
        pm = subject_mod.Pulse("motion", t_m, t_m, 100.0)
        ps = subject_mod.Pulse("sound", t_s, t_s, 100.0)
        now = max(t_m, t_s)
        ra.apply_rule(pm, now)
        rb.apply_rule(ps, now)
        unison.apply_rule(rules, {"motion": pm, "sound": ps}, now)
        assert unison.confidence >= prev_conf
        prev_conf = unison.confidence

    assert unison.confidence == n_beats - 3
    assert unison.make_schema() is not None
