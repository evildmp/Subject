"""Record the live Subject audio path without changing its algorithms."""
from microbit import running_time
import main

subject = main.Subject(lifespan=20)
original_cycle = subject.cycle
original_acquire = subject.audio_acquisition.acquire
raw_level = 0
last_logged = -10


def time_field(value):
    return "" if value is None else "%.1f" % value


def acquire_audio():
    global raw_level
    raw_level = original_acquire()
    return raw_level


def recorded_cycle():
    global last_logged
    elapsed_time = subject.elapsed_time
    prior_event = subject.audio_identifier.last_event_t
    prior_prediction = subject.audio_recogniser.predicted_when
    prior_expectation = subject.audio_anticipator.awaiting_when
    prior_scheduled = len(subject.audio_anticipator.scheduled_whens)
    prior_match = subject.audio_matched_at
    prior_streak = subject.audio_recogniser.consecutive_matches
    started = running_time()
    original_cycle()
    cycle_ms = running_time() - started
    event = subject.audio_identifier.last_event_t
    if event == prior_event:
        event = None
    anticipated = len(subject.audio_anticipator.scheduled_whens) < prior_scheduled
    matched = subject.audio_matched_at != prior_match
    streak = subject.audio_recogniser.consecutive_matches
    if (elapsed_time - last_logged >= 10 or event is not None
            or anticipated or matched or streak != prior_streak):
        print("%d,%d,%.1f,%.1f,%s,%s,%s,%s,%d,%d,%d,%d,%d,%d" % (
            elapsed_time, raw_level, subject.audio_filter.y, subject.audio_identifier.stats.mean,
            time_field(event), time_field(prior_prediction), time_field(prior_expectation),
            time_field(subject.audio_recogniser.predicted_when), streak,
            subject.audio_anticipator.consecutive_matches, int(anticipated), int(matched),
            int(subject.audio_identifier.armed), cycle_ms))
        last_logged = elapsed_time


print("t_ms,sound_level,filtered_level,background_level,event_ms,prior_prediction_ms,"
      "prior_expectation_ms,next_prediction_ms,recognition_streak,match_streak,"
      "anticipated,matched,armed,cycle_ms")
subject.audio_acquisition.acquire = acquire_audio
subject.cycle = recorded_cycle
subject.run()
