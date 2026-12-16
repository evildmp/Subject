import csv
from pathlib import Path
import statistics

DATASETS = Path(__file__).resolve().parent.parent / "datasets"


def replay_csv(env, filename, value_column, attr_name):
    import subject as subject_mod

    s = subject_mod.Subject()
    pulses = []
    with open(DATASETS / filename, newline="") as f:
        for row in csv.DictReader(f):
            env.now_ms = int(row["t_ms"])
            setattr(env, attr_name, float(row[value_column]))
            subject_mod.affect(s.sensibility)
            next(s.active)
            pulses.extend(s.imagination.pulses)
    return pulses


def test_subject_instantiation_and_sensibility_time(env):
    import subject as subject_mod

    s = subject_mod.Subject()
    env.now_ms = 500
    assert s.sensibility.time == 500
    env.now_ms = 525
    assert s.sensibility.time == 525


def test_sensibility_manifold_and_filtering(env):
    import subject as subject_mod

    s = subject_mod.Subject()
    env.now_ms = 0
    s.sensibility.receive("sound", 0.0)
    s.sensibility.receive("temperature", 21)

    env.now_ms = 20
    s.sensibility.receive("sound", 100.0)
    s.sensibility.receive("temperature", 25)

    sound_imp = s.sensibility.manifold.impressions["sound"]
    temp_imp = s.sensibility.manifold.impressions["temperature"]
    assert sound_imp.time == 20
    assert 0.0 < sound_imp.magnitude < 100.0
    assert temp_imp.magnitude == 25


def test_pulse_synthesiser_quiet_produces_no_pulses(env):
    import subject as subject_mod

    synth = subject_mod.PulseSynthesiser(floor=5.0)
    for time in range(0, 2000, 10):
        pulse = synth.apprehend(subject_mod.Impression("motion", time, 1070.0))
        assert pulse is None


def test_pulse_synthesiser_detects_single_pulse(env):
    import subject as subject_mod

    synth = subject_mod.PulseSynthesiser(floor=5.0)
    completed = []
    for time in range(0, 1000, 10):
        magnitude = 1070.0 + (80.0 if 300 <= time <= 400 else 0.0)
        pulse = synth.apprehend(subject_mod.Impression("motion", time, magnitude))
        if pulse is not None:
            completed.append(pulse)

    assert len(completed) == 1
    p = completed[0]
    assert p.mode == "motion"
    assert p.start_time == 300
    assert p.peak_time == 300
    assert p.peak == 1150.0


def test_expression_draws_sensor_bars_confidence_and_pleasure(env):
    import subject as subject_mod

    s = subject_mod.Subject()
    env.now_ms = 0
    env.motion = 1070 + 2394
    env.sound = 128
    env.light = 255
    subject_mod.affect(s.sensibility)
    next(s.active)

    assert [env.pixels[row][0] for row in range(5)] == [5, 5, 5, 5, 5]
    assert [env.pixels[row][2] for row in range(5)] == [5, 5, 5, 5, 5]
    assert [env.pixels[row][4] for row in range(5)] == [5, 5, 5, 5, 5]
    assert [env.pixels[row][1] for row in range(5)] == [0, 0, 0, 0, 0]
    assert [env.pixels[row][3] for row in range(5)] == [0, 0, 0, 0, 0]

    # Confidence builds bottom-up at 100% (9) and overwrites sensor pixels (5).
    s.understanding.schemas["motion"] = subject_mod.Schema("motion", 500, 1000, 2)
    s.sensus_communis.draw()
    assert [env.pixels[row][0] for row in range(5)] == [5, 5, 5, 9, 9]

    # At confidence >= 5 (pleasure), column flashes at 100% on expected beat and is off between beats.
    motion_rule = s.understanding.rules["motion"]
    motion_rule.interval = 500
    motion_rule.last_time = 500
    motion_rule.confidence = 5
    env.now_ms = 950
    s.understanding.anticipate()
    s.sensus_communis.draw()
    assert [env.pixels[row][0] for row in range(5)] == [0, 0, 0, 0, 0]

    env.now_ms = 1000
    s.understanding.anticipate()
    s.sensus_communis.draw()
    assert [env.pixels[row][0] for row in range(5)] == [9, 9, 9, 9, 9]

    env.now_ms = 1079
    s.sensus_communis.draw()
    assert [env.pixels[row][0] for row in range(5)] == [9, 9, 9, 9, 9]

    env.now_ms = 1080
    s.sensus_communis.draw()
    assert [env.pixels[row][0] for row in range(5)] == [0, 0, 0, 0, 0]


def test_replay_motion_90bpm(env):
    pulses = [p for p in replay_csv(env, "jumping_90bpm.csv", "strength", "motion") if p.mode == "motion"]
    gaps = [b.peak_time - a.peak_time for a, b in zip(pulses, pulses[1:])]
    assert len(pulses) >= 10
    # 90 BPM corresponds to ~667 ms per beat.
    assert 550 <= statistics.median(gaps) <= 780, gaps


def test_replay_motion_150bpm(env):
    pulses = [p for p in replay_csv(env, "jumping_150bpm.csv", "strength", "motion") if p.mode == "motion"]
    gaps = [b.peak_time - a.peak_time for a, b in zip(pulses, pulses[1:])]
    assert len(pulses) >= 20
    # 150 BPM corresponds to ~400 ms per beat.
    assert 340 <= statistics.median(gaps) <= 460, gaps


def test_replay_baseline_datasets_produce_no_pulses(env):
    cases = (
        ("at_rest.csv", "strength", "motion"),
        ("near_silence.csv", "sound_level", "sound"),
        ("steady_light.csv", "light_level", "light"),
        ("low_ambient_noise.csv", "sound_level", "sound"),
    )
    for filename, col, mode in cases:
        pulses = [p for p in replay_csv(env, filename, col, mode) if p.mode == mode]
        assert pulses == [], (filename, pulses)


def test_periodicity_steady_pulses_build_confidence(env):
    import subject as subject_mod

    rule = subject_mod.Periodicity("motion")
    rule.apply_rule(subject_mod.Pulse("motion", 0, 100, 1500), 120)
    assert rule.make_schema() is None

    rule.apply_rule(subject_mod.Pulse("motion", 500, 600, 1500), 620)
    exp1 = rule.make_schema()
    assert exp1.mode == "motion"
    assert exp1.interval == 500
    assert exp1.expected_time == 1100
    assert exp1.confidence == 0

    rule.apply_rule(subject_mod.Pulse("motion", 1000, 1100, 1500), 1120)
    exp2 = rule.make_schema()
    assert exp2.confidence == 1
    assert exp2.interval == 500
    assert exp2.expected_time == 1600

    rule.apply_rule(subject_mod.Pulse("motion", 1500, 1620, 1500), 1640)
    exp3 = rule.make_schema()
    assert exp3.confidence == 2
    assert exp3.interval == 510


def test_periodicity_irregular_pulses_do_not_build_confidence(env):
    import subject as subject_mod

    rule = subject_mod.Periodicity("motion")
    times = [100, 600, 1500, 1800, 2700]
    exps = []
    for time in times:
        rule.apply_rule(subject_mod.Pulse("motion", time - 20, time, 1500), time + 20)
        exps.append(rule.make_schema())
    assert all(e is None or e.confidence == 0 for e in exps)


def test_periodicity_lapses_when_overdue(env):
    import subject as subject_mod

    rule = subject_mod.Periodicity("motion")
    rule.apply_rule(subject_mod.Pulse("motion", 0, 100, 1500), 120)
    rule.apply_rule(subject_mod.Pulse("motion", 500, 600, 1500), 620)
    exp = rule.make_schema()
    assert exp.expected_time == 1100

    # Still within tolerance (1100 + 0.2 * 500 = 1200)
    rule.apply_rule(None, 1150)
    assert rule.make_schema() is not None
    # Past deadline -> lapses
    rule.apply_rule(None, 1201)
    assert rule.make_schema() is None
    assert rule.confidence == 0


def max_confidence(env, filename, value_column, attr_name, mode):
    import subject as subject_mod

    s = subject_mod.Subject()
    best = 0
    with open(DATASETS / filename, newline="") as f:
        for row in csv.DictReader(f):
            env.now_ms = int(row["t_ms"])
            setattr(env, attr_name, float(row[value_column]))
            subject_mod.affect(s.sensibility)
            next(s.active)
            schema = s.understanding.schemas.get(mode)
            if schema is not None and schema.confidence > best:
                best = schema.confidence
    return best


def test_understanding_recognises_jumping_and_rejects_handling(env):
    import subject as subject_mod

    assert max_confidence(env, "jumping_90bpm.csv", "strength", "motion", "motion") >= 10
    assert max_confidence(env, "jumping_150bpm.csv", "strength", "motion", "motion") >= 20
    assert max_confidence(env, "everyday_handling.csv", "strength", "motion", "motion") < subject_mod.Schema.PLEASURE_CONFIDENCE


def test_understanding_recognises_sound_120bpm(env):
    cases = (
        ("sound_120bpm_short.csv", 7),
        ("sound_120bpm_1.csv", 38),
        ("sound_120bpm_2.csv", 52),
        ("sound_120bpm_3.csv", 58),
        ("sound_120bpm_wide.csv", 35),
        ("sound_120bpm_4.csv", 30),
    )
    for filename, min_conf in cases:
        assert max_confidence(env, filename, "sound_level", "sound", "sound") >= min_conf, filename


def test_understanding_anticipates_due_schema_once(env):
    import subject as subject_mod

    s = subject_mod.Subject()
    env.now_ms = 0
    _ = s.sensibility.time

    # Unconfirmed schema (confidence == 0) does not trigger anticipation.
    motion_rule = s.understanding.rules["motion"]
    motion_rule.interval = 500
    motion_rule.last_time = 500
    motion_rule.confidence = 0
    env.now_ms = 1000
    s.understanding.anticipate()
    assert s.understanding.anticipated == {}

    # Confirmed schema (confidence >= 1) fires once when now >= expected_time.
    motion_rule.confidence = 1
    env.now_ms = 999
    s.understanding.anticipate()
    assert s.understanding.anticipated == {}

    env.now_ms = 1000
    s.understanding.anticipate()
    assert "motion" in s.understanding.anticipated

    env.now_ms = 1010
    s.understanding.anticipate()
    assert s.understanding.anticipated == {}


def test_imagination_primed_by_schema_catches_softer_pulse_and_nudges_timing(env):
    import subject as subject_mod

    # A soft pulse (floor=20, amplitude=15) is missed without schema.
    synth_plain = subject_mod.PulseSynthesiser(floor=20.0)
    plain_pulses = []
    for time in range(0, 600, 10):
        mag = 1070.0 + (15.0 if 400 <= time <= 430 else 0.0)
        p = synth_plain.apprehend(subject_mod.Impression("motion", time, mag))
        if p is not None:
            plain_pulses.append(p)
    assert plain_pulses == []

    # With a high-confidence schema around time=410, the same soft pulse is caught and nudged toward 410.
    synth_primed = subject_mod.PulseSynthesiser(floor=20.0)
    schema = subject_mod.Schema("motion", 400, 410, 5)
    primed_pulses = []
    for time in range(0, 600, 10):
        mag = 1070.0 + (15.0 if 400 <= time <= 430 else 0.0)
        p = synth_primed.apprehend(subject_mod.Impression("motion", time, mag), schema=schema)
        if p is not None:
            primed_pulses.append(p)
    assert len(primed_pulses) == 1
    assert 400 < primed_pulses[0].peak_time <= 410


def test_pleasure_covers_one_missed_pulse_and_enforces_four_beat_cooldown(env):
    import subject as subject_mod

    s = subject_mod.Subject()
    rule = s.understanding.rules["motion"]

    # Build confidence to 5 (beats at 0, 500, 1000, 1500, 2000, 2500, 3000).
    for i in range(7):
        env.now_ms = i * 500
        s.imagination.pulses = [subject_mod.Pulse("motion", env.now_ms, env.now_ms, 1500)]
        s.understanding.judge()
        s.understanding.anticipate()
    assert s.understanding.schemas["motion"].confidence == 5
    assert s.understanding.schemas["motion"].expected_time == 3500

    # Miss beat at 3500 -> Imagination fills it once overdue (3500 + 100 + 1 = 3601).
    env.now_ms = 3601
    s.imagination.synthesise()
    assert len(s.imagination.pulses) == 1
    assert s.imagination.pulses[0].peak_time == 3500
    s.understanding.judge()
    s.understanding.anticipate()
    assert s.understanding.schemas["motion"].confidence == 5
    assert s.understanding.schemas["motion"].expected_time == 4000

    # Three real beats (4000, 4500, 5000) -> still within 4-beat cooldown (beats_since_miss == 3).
    for time in (4000, 4500, 5000):
        env.now_ms = time
        s.imagination.pulses = [subject_mod.Pulse("motion", time, time, 1500)]
        s.understanding.judge()
        s.understanding.anticipate()
    assert s.understanding.schemas["motion"].confidence == 8

    # Miss beat at 5500 (only 3 real beats since last miss) -> resets confidence to 0.
    env.now_ms = 5601
    s.imagination.synthesise()
    assert s.imagination.pulses == []
    s.understanding.judge()
    s.understanding.anticipate()
    assert "motion" not in s.understanding.schemas
    assert rule.confidence == 0

    # Rebuild to confidence 5, miss once, complete 4 real beats, then miss again -> allowed.
    for i in range(7):
        time = 6000 + i * 500
        env.now_ms = time
        s.imagination.pulses = [subject_mod.Pulse("motion", time, time, 1500)]
        s.understanding.judge()
        s.understanding.anticipate()
    assert s.understanding.schemas["motion"].confidence == 5

    # First miss at 9500 covered.
    env.now_ms = 9601
    s.imagination.synthesise()
    s.understanding.judge()
    s.understanding.anticipate()
    assert s.understanding.schemas["motion"].confidence == 5

    # Four real beats (10000, 10500, 11000, 11500).
    for time in (10000, 10500, 11000, 11500):
        env.now_ms = time
        s.imagination.pulses = [subject_mod.Pulse("motion", time, time, 1500)]
        s.understanding.judge()
        s.understanding.anticipate()

    # Second miss at 12000 -> covered again after 4 real beats.
    env.now_ms = 12101
    s.imagination.synthesise()
    s.understanding.judge()
    assert s.understanding.schemas["motion"].confidence == 9


def test_imagination_borrows_established_schema_across_modes_without_covering_misses(env):
    import subject as subject_mod

    s = subject_mod.Subject()
    # Quiet baseline in sound so mean/deviation are settled near 0.
    for time in range(0, 800, 10):
        env.now_ms = time
        s.sensibility.receive("sound", 0.0)
        s.imagination.synthesise()

    # Motion has an established schema expecting a pulse at time=1000 (confidence=5, floor=10 -> 6).
    s.understanding.schemas["motion"] = subject_mod.Schema(
        "motion", 500, 1000, confidence=5, can_cover_miss=True
    )

    # A soft sound pulse (amplitude 8.0, below floor=10.0 but above 6.0) peaks at time=1020.
    sound_pulses = []
    for time in range(800, 1200, 10):
        env.now_ms = time
        s.sensibility.manifold.update(subject_mod.Impression("sound", time, 8.0 if 990 <= time <= 1020 else 0.0))
        s.imagination.synthesise()
        sound_pulses.extend(p for p in s.imagination.pulses if p.mode == "sound")

    assert len(sound_pulses) == 1
    assert sound_pulses[0].peak_time < 1020

    # When overdue with no sound impression, borrowed schema must NOT fabricate a virtual sound pulse.
    env.now_ms = 1150
    s.sensibility.manifold.update(subject_mod.Impression("sound", 1150, 0.0))
    s.imagination.synthesise()
    assert [p for p in s.imagination.pulses if p.mode == "sound"] == []


def test_unison_builds_separate_confidence_and_draws_col_1(env):
    import subject as subject_mod

    s = subject_mod.Subject()

    # Feed 8 synchronous beats at 500 ms intervals for motion and sound.
    for i in range(8):
        time = i * 500
        env.now_ms = time
        s.imagination.pulses = [
            subject_mod.Pulse("motion", time, time, 1500),
            subject_mod.Pulse("sound", time, time, 50),
        ]
        s.understanding.judge()
        s.understanding.anticipate()

    # Individual schemas reach confidence 6 (beats 2..7), while intermodal reaches 5 (beats 3..7).
    assert s.understanding.schemas["motion"].confidence == 6
    assert s.understanding.schemas["sound"].confidence == 6
    inter = s.understanding.intermodal_schemas[("motion", "sound")]
    assert inter.confidence == 5
    assert inter.expected_time == 4000

    # At time=4000, columns 0, 1, and 2 all flash together at CONFIDENCE_BRIGHTNESS.
    env.now_ms = 3950
    s.sensus_communis.draw()
    assert [env.pixels[row][1] for row in range(5)] == [0, 0, 0, 0, 0]

    env.now_ms = 4000
    s.understanding.anticipate()
    s.sensus_communis.draw()
    assert [env.pixels[row][0] for row in range(5)] == [9, 9, 9, 9, 9]
    assert [env.pixels[row][1] for row in range(5)] == [9, 9, 9, 9, 9]
    assert [env.pixels[row][2] for row in range(5)] == [9, 9, 9, 9, 9]

    # If sound drops out while motion continues, intermodal resets even though motion stays confident.
    env.now_ms = 4000
    s.imagination.pulses = [subject_mod.Pulse("motion", 4000, 4000, 1500)]
    s.understanding.judge()
    s.understanding.anticipate()

    env.now_ms = 4150
    s.imagination.pulses = []
    s.understanding.judge()
    s.understanding.anticipate()
    assert ("motion", "sound") not in s.understanding.intermodal_schemas
    assert s.understanding.schemas["motion"].confidence == 7

    s.sensus_communis.draw()
    assert [env.pixels[row][1] for row in range(5)] == [0, 0, 0, 0, 0]


def test_expression_flashes_when_confirmed_beat_arrives_slightly_early(env):
    import subject as subject_mod

    s = subject_mod.Subject()

    # Build sound confidence to PLEASURE_CONFIDENCE (5) with 500 ms beats (expected_time -> 3500).
    for i in range(7):
        time = i * 500
        env.now_ms = time
        s.imagination.pulses = [subject_mod.Pulse("sound", time, time, 50)]
        s.understanding.judge()
        s.understanding.anticipate()
    assert s.understanding.schemas["sound"].confidence == 5
    assert s.understanding.schemas["sound"].expected_time == 3500

    # Next beat lands 10 ms early (peak_time=3490, emitted at now=3495 before expected_time=3500).
    env.now_ms = 3495
    s.imagination.pulses = [subject_mod.Pulse("sound", 3485, 3490, 50)]
    s.understanding.judge()
    s.understanding.anticipate()
    s.sensus_communis.draw()

    assert s.understanding.schemas["sound"].confidence == 6
    assert [env.pixels[row][2] for row in range(5)] == [9, 9, 9, 9, 9]


def test_sensus_communis_configures_radio_and_exchanges_tempo(env):
    import subject as subject_mod

    s = subject_mod.Subject()
    assert env.radio_channel == subject_mod.SensusCommunis.RADIO_CHANNEL
    assert env.radio_on is True

    # Sending: pleasure at 120 BPM (500 ms) sends "periodicity, 120, motion" and "0" when pleasure ends.
    env.now_ms = 1000
    rule = s.understanding.rules["motion"]
    rule.interval = 500
    rule.confidence = 5
    s.understanding.anticipated["motion"] = object()
    s.sensus_communis.communicate()
    assert env.radio_sent == ["periodicity, 120, motion"]

    rule.interval = None
    rule.confidence = 0
    s.understanding.anticipated.clear()
    env.now_ms = 1200
    s.sensus_communis.communicate()
    assert env.radio_sent == ["periodicity, 120, motion", "0"]

    # Receiving: hears "periodicity, 120, sound" and expires after RADIO_EXPIRY.
    env.radio_inbox.append("periodicity, 120, sound")
    env.now_ms = 2000
    s.sensus_communis.communicate()
    assert s.sensus_communis.heard_rule == "periodicity"
    assert s.sensus_communis.heard_bpm == 120

    env.now_ms = 2000 + subject_mod.SensusCommunis.RADIO_EXPIRY + 1
    s.sensus_communis.communicate()
    assert s.sensus_communis.heard_rule is None
    assert s.sensus_communis.heard_bpm == 0


def test_sensus_communis_plays_ripple_when_tempos_match(env):
    import subject as subject_mod

    s = subject_mod.Subject()
    rule = s.understanding.rules["motion"]
    rule.interval = 500
    rule.confidence = 5
    env.radio_inbox.append("other, 120, motion")

    # Different rule with same BPM does not match.
    env.now_ms = 2500
    s.sensus_communis.communicate()
    assert s.sensus_communis.matched is False

    env.radio_inbox.append("periodicity, 125, sound")

    # Match at time=3000 (same rule, 120 vs 125 BPM, within RADIO_BPM_TOLERANCE=12) -> frame 0 (center dot 4).
    env.now_ms = 3000
    s.sensus_communis.communicate()
    assert s.sensus_communis.matched is True
    assert env.pixels[2][2] == 4
    assert env.pixels[0][0] == 0

    # Halfway through 2 beats (1 full 500 ms beat later, time=3500) -> frame 4 (3x3 block at 9).
    env.now_ms = 3500
    s.sensus_communis.communicate()
    assert env.pixels[1][1] == 9
    assert env.pixels[2][2] == 9


def test_sensus_communis_matches_unison_with_periodicity(env):
    import subject as subject_mod

    s = subject_mod.Subject()
    unison = s.understanding.intermodal_rules[("motion", "sound")]
    unison.interval = 500
    unison.confidence = 5
    env.radio_inbox.append("periodicity, 120, sound")

    env.now_ms = 1000
    s.sensus_communis.communicate()
    assert s.sensus_communis.matched is True


def test_sensus_communis_does_not_match_unison_with_unrelated_rule(env):
    import subject as subject_mod

    s = subject_mod.Subject()
    unison = s.understanding.intermodal_rules[("motion", "sound")]
    unison.interval = 500
    unison.confidence = 5
    env.radio_inbox.append("some_rule, 120, sound")

    env.now_ms = 1000
    s.sensus_communis.communicate()
    assert s.sensus_communis.matched is False
