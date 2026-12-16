from collections import namedtuple
import math
import microbit
import radio
import time

# the forms of sensory impression and discrete representations in the imagination
Impression = namedtuple("Impression", ("mode", "time", "magnitude"))
Pulse = namedtuple("Pulse", ("mode", "start_time", "peak_time", "peak"))


class Subject:

    def __init__(self):
        #  the faculties
        self.sensibility = Sensibility(self)
        self.imagination = Imagination(self)
        self.understanding = Understanding(self)

        self.sensus_communis = SensusCommunis(self)
        self.active = self.attend()

    # the main subject loop
    def attend(self):
        """Running-time generator; steps the subject's powers once per next() call."""
        while True:
            self.imagination.synthesise()
            self.understanding.judge()
            self.understanding.anticipate()
            self.sensus_communis.communicate()

            yield


class Sensibility:
    """Receptive capacity of a Subject"""

    # constants representing physical characteristics of sensibility
    MOTION_CUTOFF = 4.0  # Hz
    LIGHT_CUTOFF = 4.0  # Hz
    AUDIO_CUTOFF = 10.0  # Hz
    GRAVITATIONAL_ACCELERATION = 1070.0  # gravity is always present
    MOTION_DEVIATION_MAX = 2394.0  # not a raw sensor value; takes gravity into account
    SOUND_METER_MAX = 128.0
    LIGHT_METER_MAX = 255.0

    def __init__(self, subject):
        self.subject = subject
        self.manifold = self.Manifold()  # impressions are received in the manifold

        # The filters represent smoothing of sensory signals, at the organic level.
        self.filters = {
            "sound": self.LowPassFilter(self.AUDIO_CUTOFF),
            "motion": self.LowPassFilter(self.MOTION_CUTOFF),
            "light": self.LowPassFilter(self.LIGHT_CUTOFF),
        }

    @property
    def time(self):
        """Current time in milliseconds; time is the form of sensibility."""
        return time.ticks_ms()

    def receive(self, mode, magnitude):
        time = self.time
        if mode in self.filters:
            magnitude = self.filters[mode].filter(magnitude, time)
        self.manifold.update(Impression(mode, time, magnitude))

    def intensity(self, impression):
        """Return a sensory impression's magnitude normalised to 0.0..1.0."""
        if impression.mode == "motion":
            value = abs(impression.magnitude - self.GRAVITATIONAL_ACCELERATION)
            max_value = self.MOTION_DEVIATION_MAX
        elif impression.mode == "sound":
            value = impression.magnitude
            max_value = self.SOUND_METER_MAX
        else:
            value = impression.magnitude
            max_value = self.LIGHT_METER_MAX
        return min(max(value, 0) / max_value, 1)

    class Manifold:
        """Instantaneous sensory manifold holding the current Impression for each mode."""

        def __init__(self):
            # When populated the impressions dictionary will contain a key for each sense,
            # and a corresponding Impression namedtuple as its value.
            self.impressions = {}

        def update(self, impression):
            self.impressions[impression.mode] = impression

    class LowPassFilter:
        """Single-pole low-pass filter adjusted for elapsed milliseconds."""

        def __init__(self, cutoff):
            # decay rate per ms, modelled on simple resistor/capacitor filter circuit
            self.decay_rate = 2 * math.pi * cutoff / 1000.0
            self.y = None
            self.last_time = None

        def filter(self, x, time):
            if self.y is None:
                self.y = x
            else:
                dt = time - self.last_time
                # smoothing factor alpha determined by decay rate/time since last sample; the
                # time delta and decay_rate are combined in an exponential function
                alpha = 1 - math.exp(-self.decay_rate * dt)
                self.y += alpha * (x - self.y)
            self.last_time = time
            return self.y


class Imagination:
    """Synthesises successive sensory impressions into coherent perceptual wholes."""

    def __init__(self, subject):
        self.subject = subject

        # At present, we only admit of one kind of event: Pulses. There could be others in
        # the future, but for now, we'll keep it simple. For each sensory mode there is a
        # PulseSynthesiser, that is able to apprehend discrete events in the stream of
        # impressions.

        self.pulse_synthesisers = {
            "sound": PulseSynthesiser(time_constant=2000.0, k=2.3, floor=10.0),
            "motion": PulseSynthesiser(floor=15.0, min_impulse=2000.0),
            "light": PulseSynthesiser(),
        }
        self.pulses = []  # set of pulses across senses, for this cycle

    def synthesise(self):
        now = self.subject.sensibility.time
        impressions = self.subject.sensibility.manifold.impressions
        schemas = self.subject.understanding.schemas

        self.pulses = []
        if not schemas:
            for mode, synthesiser in self.pulse_synthesisers.items():
                if mode in impressions:
                    pulse = synthesiser.apprehend(impressions[mode])
                    if pulse is not None:
                        self.pulses.append(pulse)
        else:  # select schema with highest confidence
            shareable_schema = None
            for candidate in schemas.values():
                if candidate.confidence >= 1 and (
                    shareable_schema is None
                    or candidate.confidence > shareable_schema.confidence
                ):
                    shareable_schema = candidate

            for mode, synthesiser in self.pulse_synthesisers.items():
                local_schema = schemas.get(mode)
                schema = local_schema if local_schema is not None else shareable_schema
                pulse = None
                if mode in impressions:  # use schema to influence apprehension
                    pulse = synthesiser.apprehend(impressions[mode], schema=schema)
                if (
                    pulse is None
                    and local_schema is not None
                    and not synthesiser.in_pulse
                    and local_schema.can_cover_miss
                    and local_schema.is_overdue(now)
                ):  # cover a missed pulse
                    pulse = Pulse(
                        mode, local_schema.expected_time, local_schema.expected_time, 0
                    )
                if pulse is not None:
                    self.pulses.append(pulse)


class PulseSynthesiser:
    """Segments a single sensory stream into discrete rise-and-fall pulses."""

    def __init__(self, time_constant=1000.0, k=0.7, floor=1.0, min_impulse=0.0):
        self.decay_rate = 1.0 / time_constant
        self.k = k
        self.floor = floor
        self.min_impulse = min_impulse
        self.mean = None
        self.deviation = 0.0
        self.last_time = None
        self.in_pulse = False
        self.emitted = False
        self.start_time = None
        self.peak_time = None
        self.peak = None
        self.impulse = 0.0

    def apprehend(self, impression, schema=None):
        time, x = impression.time, impression.magnitude
        if self.mean is None:
            self.mean = x
            self.last_time = time
            return None

        dt = max(0, time - self.last_time)
        alpha = 1 - math.exp(-self.decay_rate * dt)
        self.last_time = time

        delta = x - self.mean
        self.mean += alpha * delta
        self.deviation += alpha * (abs(delta) - self.deviation)

        # relax sensitivity  while expecting a pulse
        gain = schema.gain() if (schema is not None and schema.agrees(time)) else 0.0
        effective_floor = self.floor * (1.0 - 0.4 * gain)
        effective_min_impulse = self.min_impulse * (1.0 - 0.4 * gain)

        threshold = max(effective_floor, self.k * self.deviation)

        # if not already in a pulse, and it looks like one is starting, start tracking it
        if not self.in_pulse:
            if x - self.mean > threshold:
                # next iteration knows we have a potential pulse
                self.in_pulse = True
                self.emitted = False
                self.start_time = time
                self.peak_time = time
                self.peak = x
                self.impulse = 0.0
            return None

        # we're now tracking a pulse or a potential pulse
        self.impulse += max(0.0, x - self.mean) * dt  # definite integral across time
        pulse = None
        if not self.emitted:  # it's a potential pulse only at this stage
            if x > self.peak:
                self.peak = x
                self.peak_time = time
            # if impulse is big enough, signal is coming down from the peak: confirm pulse
            elif (
                self.peak - x >= 0.25 * threshold or x - self.mean < 0.5 * threshold
            ) and self.impulse >= effective_min_impulse:
                self.emitted = True  # confirm as pulse

                # nudge towards expected_time if we have a schema
                peak_time = (
                    schema.pull_time(self.peak_time) if schema is not None else self.peak_time
                )

                pulse = Pulse(impression.mode, self.start_time, peak_time, self.peak)

        # the successful pulse is over, or the potential pulse has failed
        if x - self.mean < 0.5 * threshold:
            self.in_pulse = False
            self.emitted = False
        return pulse


class Understanding:
    """Applies provisional temporal rules to the pulses synthesised by Imagination."""

    def __init__(self, subject):
        self.subject = subject

        # a rule recognises a certain kind of formal pattern
        self.rules = {
            "sound": Periodicity("sound"),
            "motion": Periodicity("motion"),
            "light": Periodicity("light"),
        }
        self.schemas = {}
        self.intermodal_rules = {
            ("motion", "sound"): Unison("motion", "sound"),
        }
        self.intermodal_schemas = {}
        self.anticipated = {}
        self.last_anticipated_time = {}

    def judge(self):
        """Evaluates pulses that have already occurred usung rules."""
        now = self.subject.sensibility.time
        pulses_by_mode = {p.mode: p for p in self.subject.imagination.pulses}

        # apply any applicable per-sense rules to what's in Imagination.pulses
        for mode, rule in self.rules.items():
            in_pulse = self.subject.imagination.pulse_synthesisers[mode].in_pulse
            rule.apply_rule(pulses_by_mode.get(mode), now, in_pulse=in_pulse)

        # apply any applicable inter-sense rules to what's in Imagination.pulses
        for rule in self.intermodal_rules.values():
            rule.apply_rule(self.rules, pulses_by_mode, now)

    def anticipate(self):
        """Projects forward by creating new schemas."""
        now = self.subject.sensibility.time

        # Publish active schemas from the rules that currently hold, for Imagination
        self.schemas = {}
        for mode, rule in self.rules.items():
            schema = rule.make_schema()
            if schema is not None:
                self.schemas[mode] = schema

        self.intermodal_schemas = {}
        for pair, rule in self.intermodal_rules.items():
            schema = rule.make_schema()
            if schema is not None:
                self.intermodal_schemas[pair] = schema

        # Mark newly due beats once for SensusCommunis and Expression
        self.anticipated = {}
        for key, schema in list(self.schemas.items()) + list(
            self.intermodal_schemas.items()
        ):
            if (
                schema.is_due(now)
                and self.last_anticipated_time.get(key) != schema.expected_time
            ):
                self.last_anticipated_time[key] = schema.expected_time
                self.anticipated[key] = schema

    def observation(self):
        """Returns the subject's strongest current judgement, as (form, bpm),
        and whether a pulse matching it is due now, or (None, False).
        """
        for key, rule in list(self.rules.items()) + list(self.intermodal_rules.items()):
            observation = rule.observation()
            if observation is not None:
                return observation, key in self.anticipated
        return None, False


class Rule:
    """Base interface for rules of Understanding."""

    name = None
    implies = ()

    def __init__(self):
        self.confidence = 0

    def apply_rule(self, *args, **kwargs):
        raise NotImplementedError

    def make_schema(self):
        raise NotImplementedError

    def observation(self):
        raise NotImplementedError

    def reset(self):
        self.confidence = 0


class Periodicity(Rule):
    """Tracks a provisional temporal interval rule for a single sensory mode.
    This is currently the only rule we have, but any future rules will share the
    same shape.
    """

    name = "periodicity"

    def __init__(self, mode, tolerance=0.2, min_interval=150, max_interval=2000):
        super().__init__()
        self.mode = mode
        self.tolerance = tolerance
        self.min_interval = min_interval
        self.max_interval = max_interval
        self.last_time = None
        self.interval = None
        self.beats_since_miss = 4
        self.confirmed_time = None

    def reset(self):
        super().reset()
        self.interval = None
        self.beats_since_miss = 4
        self.confirmed_time = None

    def observation(self):
        if self.confidence < Schema.PLEASURE_CONFIDENCE or not self.interval:
            return None
        return (self.name, int(60000 / self.interval + 0.5), self.mode)

    def make_schema(self):
        if self.interval is None:
            return None
        # is this schema allowed to cover for missing pulses?
        can_cover = (
            self.confidence >= Schema.PLEASURE_CONFIDENCE and self.beats_since_miss >= 4
        )
        return Schema(
            self.mode,
            self.interval,
            self.last_time + self.interval,
            self.confidence,
            self.tolerance,
            can_cover,
            self.confirmed_time,
        )

    def apply_rule(self, pulse, now, in_pulse=False):
        if pulse is not None:
            time = pulse.peak_time
            if self.last_time is None:  # we have a pulse, but no previous pulse
                self.last_time = time
                return

            # there was a previous pulse (self.last_time) and now a new one
            dt = time - self.last_time

            # make sure time has moved on before trying to record an interval
            if dt <= 0:
                return

            # no interval established yet (or pulse fell outside the expected window)
            if (
                self.interval is None
                or abs(dt - self.interval) > self.tolerance * self.interval
            ):
                self.last_time = time
                self.beats_since_miss = 4
                self.confirmed_time = None

                # if the interval was consistent with the frequency we can handle,
                # it creates an expectation
                if self.min_interval <= dt <= self.max_interval:
                    self.interval = dt
                    self.confidence = 0
                else:
                    self.interval = None
                    self.confidence = 0
                return

            # expectation was established and this pulse matched it
            self.confirmed_time = self.last_time + self.interval
            if pulse.peak == 0:  # is this a synthetic missed-beat placeholder
                self.beats_since_miss = 0
            else:
                # update interval as an exponential moving average,
                # for smoothing and gradual tempo shifts
                self.interval = 0.5 * self.interval + 0.5 * dt
                self.confidence += 1
                self.beats_since_miss += 1
            self.last_time = time
            return

        if (
            not in_pulse
            and self.interval is not None
            and now - self.last_time > (1.0 + self.tolerance) * self.interval
        ):
            self.reset()


class Unison(Rule):
    """Tracks cross-modal temporal agreement between two modes as a separate
    dimension of confidence."""

    name = "unison"
    implies = ("periodicity",)

    def __init__(self, mode_a, mode_b, tolerance=0.2):
        super().__init__()
        self.modes = (mode_a, mode_b)
        self.tolerance = tolerance
        self.interval = None
        self.expected_time = None
        self.confirmed_modes = set()
        self.confirmed_time = None

    def reset(self):
        super().reset()
        self.interval = None
        self.expected_time = None
        self.confirmed_modes.clear()
        self.confirmed_time = None

    def observation(self):
        if self.confidence < Schema.PLEASURE_CONFIDENCE or not self.interval:
            return None
        return (self.name, int(60000 / self.interval + 0.5), self.modes)

    def make_schema(self):
        if self.expected_time is None:
            return None
        return Schema(
            self.modes,
            self.interval,
            self.expected_time,
            self.confidence,
            self.tolerance,
            confirmed_time=self.confirmed_time,
        )

    def _compatible(self, ra, rb):
        if (
            ra is None
            or rb is None
            or ra.interval is None
            or rb.interval is None
            or ra.confidence < 1
            or rb.confidence < 1
        ):
            return False
        tol = self.tolerance * min(ra.interval, rb.interval)
        expected_a = ra.last_time + ra.interval
        expected_b = rb.last_time + rb.interval
        return (
            abs(ra.interval - rb.interval) <= tol
            and abs(expected_a - expected_b) <= tol
        )

    def apply_rule(self, rules, pulses_by_mode, now):
        ra = rules.get(self.modes[0])
        rb = rules.get(self.modes[1])
        if (
            ra is None
            or rb is None
            or ra.interval is None
            or rb.interval is None
            or ra.confidence < 1
            or rb.confidence < 1
        ):
            self.reset()
            return

        if self.expected_time is None:
            if self._compatible(ra, rb):
                self.interval = 0.5 * (ra.interval + rb.interval)
                self.expected_time = 0.5 * (
                    (ra.last_time + ra.interval) + (rb.last_time + rb.interval)
                )
                self.confidence = 0
                self.confirmed_modes.clear()
            return

        tol = self.tolerance * self.interval
        for mode in self.modes:
            pulse = pulses_by_mode.get(mode)
            if (
                pulse is not None
                and pulse.peak > 0
                and abs(pulse.peak_time - self.expected_time) <= tol
            ):
                self.confirmed_modes.add(mode)

        if len(self.confirmed_modes) == 2:
            if self._compatible(ra, rb):
                self.confirmed_time = self.expected_time
                self.confidence += 1
                self.interval = 0.5 * (ra.interval + rb.interval)
                self.expected_time = 0.5 * (
                    (ra.last_time + ra.interval) + (rb.last_time + rb.interval)
                )
                self.confirmed_modes.clear()
            else:
                self.reset()
        elif now > self.expected_time + tol:
            self.reset()


class Schema:
    """Temporal mediation between Understanding's rule and Imagination."""

    PLEASURE_CONFIDENCE = 5

    def __init__(
        self,
        mode,
        interval,
        expected_time,
        confidence=0,
        tolerance=0.2,
        can_cover_miss=False,
        confirmed_time=None,
    ):
        self.mode = mode
        self.interval = interval
        self.expected_time = expected_time
        self.confidence = confidence
        self.tolerance = tolerance
        self.can_cover_miss = can_cover_miss
        self.confirmed_time = confirmed_time

    def agrees(self, time):
        return (
            self.confidence >= 1
            and abs(time - self.expected_time) <= self.tolerance * self.interval
        )

    def gain(self):
        return min(self.confidence, self.PLEASURE_CONFIDENCE) / float(
            self.PLEASURE_CONFIDENCE
        )

    def pull_time(self, peak_time):
        if not self.agrees(peak_time):
            return peak_time
        pull = 0.2 * self.gain()
        return int(round(peak_time + pull * (self.expected_time - peak_time)))

    def is_due(self, now):
        return self.confidence >= 1 and now >= self.expected_time

    def is_overdue(self, now):
        return now > self.expected_time + self.tolerance * self.interval


class SensusCommunis:
    """Communal sense: expresses the subject's judgements and attends to others."""

    SENSOR_BRIGHTNESS = 5
    CONFIDENCE_BRIGHTNESS = 9
    PLEASURE_FLASH_MS = 80
    RIPPLE_IMAGES = (
        microbit.Image("00000:00000:00400:00000:00000"),
        microbit.Image("00000:00000:00900:00000:00000"),
        microbit.Image("00000:00900:09990:00900:00000"),
        microbit.Image("00000:09990:09090:09990:00000"),
        microbit.Image("00000:09990:09990:09990:00000"),
        microbit.Image("03330:30003:30003:30003:03330"),
        microbit.Image("09990:90009:90009:90009:09990"),
        microbit.Image("09990:99999:99999:99999:09990"),
    )
    RADIO_CHANNEL = 7
    RADIO_EXPIRY = 15000
    RADIO_BPM_TOLERANCE = 12

    COLUMNS = (("motion", 0), ("sound", 2), ("light", 4))
    INTERMODAL_COLUMNS = ((("motion", "sound"), 1),)

    def __init__(self, subject):
        self.subject = subject
        # records of what has been expressed over the radio
        self.local_rule = None
        self.local_bpm = 0
        self.heard_rule = None
        self.heard_bpm = 0
        self.heard_at = 0
        self.matched = False
        self.matched_at = 0
        # when the column flash began
        self.flash_started_at = {
            "motion": None,
            "sound": None,
            "light": None,
            ("motion", "sound"): None,
        }
        # a record of the last time it was expressed, to help avoid repeating it
        self.last_expressed_time = {
            "motion": None,
            "sound": None,
            "light": None,
            ("motion", "sound"): None,
        }

        radio.config(channel=self.RADIO_CHANNEL)
        radio.on()

    def communicate(self):
        now = self.subject.sensibility.time

        observation, due_now = self.subject.understanding.observation()
        if observation is not None:
            rule_name, bpm, modes = observation
            if bpm != self.local_bpm or rule_name != self.local_rule or due_now:
                senses = " ".join(modes) if isinstance(modes, tuple) else modes
                radio.send("{}, {}, {}".format(rule_name, bpm, senses))
        else:
            rule_name = None
            bpm = 0
            if self.local_bpm > 0:
                radio.send("0")
        self.local_rule = rule_name
        self.local_bpm = bpm

        message = radio.receive()
        if message is not None:
            parts = [p.strip() for p in message.split(",")]
            if len(parts) == 1 and parts[0] == "0":
                self.heard_rule = None
                self.heard_bpm = 0
            elif len(parts) >= 2:
                try:
                    self.heard_bpm = max(int(parts[1]), 0)
                    self.heard_rule = parts[0] if self.heard_bpm > 0 else None
                    self.heard_at = now
                except ValueError:
                    pass
        if self.heard_bpm and now - self.heard_at > self.RADIO_EXPIRY:
            self.heard_rule = None
            self.heard_bpm = 0

        matched = (
            self.local_bpm > 0
            and self.heard_bpm > 0
            and self._rules_match(self.local_rule, self.heard_rule)
            and abs(self.local_bpm - self.heard_bpm) <= self.RADIO_BPM_TOLERANCE
        )
        if matched and not self.matched:
            self.matched_at = now
        self.matched = matched

        if self.matched:
            beats = (now - self.matched_at) * self.local_bpm / 60000.0
            microbit.display.show(
                self.RIPPLE_IMAGES[int(((beats / 2) % 1) * len(self.RIPPLE_IMAGES))]
            )
        else:
            self.draw()

    def _rules_match(self, a, b):
        if a == b:
            return True
        u = self.subject.understanding
        for rule in list(u.rules.values()) + list(u.intermodal_rules.values()):
            if (rule.name == a and b in rule.implies) or (
                rule.name == b and a in rule.implies
            ):
                return True
        return False

    def express_pleasure(self, key, col, schema, now):
        trigger_time = None
        if (
            key in self.subject.understanding.anticipated
            and schema.expected_time != self.last_expressed_time[key]
        ):
            trigger_time = schema.expected_time
        elif (
            schema.confirmed_time is not None
            and schema.confirmed_time != self.last_expressed_time[key]
            and now - schema.confirmed_time < self.PLEASURE_FLASH_MS
        ):
            trigger_time = schema.confirmed_time

        if trigger_time is not None:
            self.flash_started_at[key] = now
            self.last_expressed_time[key] = trigger_time

        start = self.flash_started_at[key]
        if start is not None:
            if now - start < self.PLEASURE_FLASH_MS:
                for row in range(5):
                    microbit.display.set_pixel(col, row, self.CONFIDENCE_BRIGHTNESS)
                return
            self.flash_started_at[key] = None
        for row in range(5):
            microbit.display.set_pixel(col, row, 0)

    def draw(self):
        now = self.subject.sensibility.time
        impressions = self.subject.sensibility.manifold.impressions
        schemas = self.subject.understanding.schemas
        intermodal_schemas = self.subject.understanding.intermodal_schemas

        for mode, col in self.COLUMNS:
            schema = schemas.get(mode)
            confidence = schema.confidence if schema is not None else 0

            if confidence >= Schema.PLEASURE_CONFIDENCE:
                self.express_pleasure(mode, col, schema, now)
                continue

            self.flash_started_at[mode] = None
            self.last_expressed_time[mode] = None

            if mode in impressions:
                self.draw_sensor_bar(
                    col, self.subject.sensibility.intensity(impressions[mode])
                )
            else:
                for row in range(5):
                    microbit.display.set_pixel(col, row, 0)

            for i in range(min(confidence, 5)):
                microbit.display.set_pixel(col, 4 - i, self.CONFIDENCE_BRIGHTNESS)

        for pair, col in self.INTERMODAL_COLUMNS:
            schema = intermodal_schemas.get(pair)
            confidence = schema.confidence if schema is not None else 0

            if confidence >= Schema.PLEASURE_CONFIDENCE:
                self.express_pleasure(pair, col, schema, now)
                continue

            self.flash_started_at[pair] = None
            self.last_expressed_time[pair] = None

            for row in range(5):
                microbit.display.set_pixel(
                    col, row, self.CONFIDENCE_BRIGHTNESS if 4 - row < confidence else 0
                )

    def draw_sensor_bar(self, col, intensity):
        """Light up display column `col` top-down at ~55% brightness."""
        level = intensity * 5
        for row in range(5):
            microbit.display.set_pixel(
                col,
                row,
                max(
                    0,
                    min(
                        self.SENSOR_BRIGHTNESS,
                        int((level - row) * self.SENSOR_BRIGHTNESS),
                    ),
                ),
            )


def affect(sensibility):
    """Read hardware outside the cognitive model and deliver values to Sensibility."""
    sensibility.receive("sound", microbit.microphone.sound_level())
    sensibility.receive("light", microbit.display.read_light_level())
    sensibility.receive("motion", microbit.accelerometer.get_strength())


# the entry-point into this world

if __name__ == "__main__":
    # creates the subject with its powers, and the generator in Subject.attend()
    subject = Subject()

    # the "world loop"
    while True:
        # the world's objects affect the subject's sensibility
        affect(subject.sensibility)
        # advances to the next cycle of the generator
        next(subject.active)
