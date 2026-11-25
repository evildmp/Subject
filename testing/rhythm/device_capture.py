"""Run in RAM via mpremote; the host prepends RHYTHM_BPM."""
from microbit import running_time, sleep, set_volume
import music
import main

BPM = RHYTHM_BPM
if BPM not in (80, 110, 140, 170):
    raise ValueError("unsupported rhythm tempo")

DURATION_MS = 10000
VOLUME = 128
BEEP_MS = 30


def beat_offset(index):
    return int(index * 60000.0 / BPM + 0.5)


def optional_time(value):
    return "" if value is None else "%.1f" % value


def beep(phase, index, due, origin, frequency):
    # This measures pitch dispatch, not the physical speaker's sound onset.
    actual = running_time() - origin
    music.pitch(frequency, BEEP_MS, wait=False)
    print("BEAT,%s,%d,%d,%d,%d" % (phase, index, due, actual, frequency))


set_volume(VOLUME)
context = main.Subject()
acquisition = context.motion_acquisition
lowpass = context.motion_filter
event_apprehender = context.motion_apprehender
recogniser = context.motion_recogniser
anticipator = context.motion_anticipator
print("META,schema,2")
print("META,bpm,%d" % BPM)
print("META,duration_ms,%d" % DURATION_MS)
print("META,sample_min_ms,10")
print("META,volume,%d" % VOLUME)
print("META,beep_ms,%d" % BEEP_MS)
print("META,cutoff_hz,%.3f" % main.LOWPASS_CUTOFF)
origin = running_time() + beat_offset(8)
samples = 0
events = 0
beats = 0
try:
    for index in (0, 2, 4, 5, 6, 7):
        due = beat_offset(index) - beat_offset(8)
        while running_time() - origin < due:
            sleep(1)
        beep("count_in", index, due, origin, 660)
        beats += 1
    while running_time() < origin:
        sleep(1)
    next_beat = 0
    last_sample = -10
    while True:
        elapsed_time = running_time() - origin
        if elapsed_time >= DURATION_MS:
            break
        due = beat_offset(next_beat)
        if elapsed_time >= due:
            beep("recording", next_beat, due, origin,
                 1760 if next_beat % 4 == 0 else 1320)
            next_beat += 1
            beats += 1
        # Refresh elapsed after serial/beep work, before reading the sensor.
        elapsed_time = running_time() - origin
        if elapsed_time >= DURATION_MS:
            break
        context.elapsed_time = elapsed_time
        raw = acquisition.acquire()
        filtered = lowpass.update(raw)
        event = event_apprehender.apprehend(filtered)
        prior = recogniser.predicted_when
        anticipator_prior = anticipator.when
        recogniser.lapse_if_overdue()
        report = recogniser.recognise(event) if event is not None else None
        anticipator.anticipate()
        if event is not None:
            matched = recogniser.is_attuned()
            if report is not None:
                anticipator.expect(report)
        if event is not None:
            print("EVENT,%d,%d,%s,%s,%d,%s,%s,%d" % (
                event, elapsed_time, optional_time(prior),
                optional_time(recogniser.predicted_when),
                recogniser.consecutive_matches,
                optional_time(anticipator_prior),
                optional_time(anticipator.when), int(matched)))
            events += 1
        if elapsed_time - last_sample >= 10:
            mean = event_apprehender.stats.mean
            print("SAMPLE,%d,%d,%.1f,%.1f,%.1f" % (
                elapsed_time, raw, filtered, mean, filtered - mean))
            last_sample = elapsed_time
            samples += 1
    print("END,%d,%d,%d,%d" % (
        running_time() - origin, samples, events, beats))
finally:
    music.stop()
