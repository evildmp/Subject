"""Offline CSV protocol validation. No device imports or third-party packages."""
import csv
import math
import statistics

TEMPOS = (80, 110, 140, 170)
DURATION_MS = 10000
COUNT_POSITIONS = (0, 2, 4, 5, 6, 7)
HEADERS = {
    "SAMPLE": ("elapsed_ms", "raw_strength", "filtered_strength", "running_mean", "xc"),
    "EVENT": ("event_ms", "confirmed_ms", "predicted_prior_ms", "predicted_next_ms",
              "recogniser_streak", "anticipator_prior_ms", "anticipator_next_ms", "matched"),
    "BEAT": ("phase", "index", "scheduled_ms", "actual_dispatch_ms", "pitch_hz"),
}


class ProtocolError(ValueError):
    pass


def validate_bpm(bpm):
    if type(bpm) is not int or bpm not in TEMPOS:
        raise ValueError("bpm must be one of 80, 110, 140, 170")
    return bpm


def beat_offset(index, bpm):
    validate_bpm(bpm)
    return int(index * 60000.0 / bpm + 0.5)


def schedule(bpm):
    """Scheduled times relative to recording start; never actual sound times."""
    validate_bpm(bpm)
    origin = beat_offset(8, bpm)
    result = [("count_in", i, beat_offset(i, bpm) - origin, 660)
              for i in COUNT_POSITIONS]
    index = 0
    while beat_offset(index, bpm) < DURATION_MS:
        result.append(("recording", index, beat_offset(index, bpm),
                       1760 if index % 4 == 0 else 1320))
        index += 1
    return result


def integer(text):
    try:
        value = int(text)
    except ValueError as exc:
        raise ProtocolError("invalid integer: " + repr(text)) from exc
    if str(value) != text:
        raise ProtocolError("noncanonical integer: " + repr(text))
    return value


def number(text, optional=False):
    if optional and text == "":
        return None
    try:
        value = float(text)
    except ValueError as exc:
        raise ProtocolError("invalid number: " + repr(text)) from exc
    if not math.isfinite(value):
        raise ProtocolError("nonfinite number")
    return value


def parse_capture(lines, bpm, writers=None):
    """Validate a stream, optionally exporting rows as they arrive.

    Unknown lines are mpremote/REPL diagnostics, retained in raw output only.
    A recognized partial line, missing END, or inconsistent counts is a failure.
    Host memory holds only detected event times and the small beep schedule.
    """
    expected = schedule(bpm)
    writers = writers or {}
    metadata = {}
    required = {"bpm": str(bpm), "duration_ms": "10000",
                "sample_min_ms": "10", "volume": "128", "beep_ms": "30"}
    counts = {"SAMPLE": 0, "EVENT": 0, "BEAT": 0}
    last_sample = -10
    event_times = []
    last_confirmation = None
    last_beat = None
    ended = False
    started = False
    for line_no, line in enumerate(lines, 1):
        prefix = line.split(",", 1)[0].strip()
        if prefix not in ("META", "BEAT", "SAMPLE", "EVENT", "END"):
            continue
        try:
            if not line.endswith("\n"):
                raise ProtocolError("truncated record (missing newline)")
            row = next(csv.reader([line], strict=True))
            kind, fields = row[0], row[1:]
            if ended:
                raise ProtocolError("record after END")
            if kind == "META":
                if started or len(fields) != 2 or fields[0] in metadata:
                    raise ProtocolError("invalid or duplicate META")
                if fields[0] not in (*required, "schema", "cutoff_hz"):
                    raise ProtocolError("unknown META key")
                metadata[fields[0]] = fields[1]
                continue
            if not started:
                if (metadata.get("schema") not in ("1", "2")
                                        or any(metadata.get(key) != value for key, value in required.items())):
                    raise ProtocolError("missing or inconsistent META")
                if number(metadata.get("cutoff_hz", "")) <= 0:
                    raise ProtocolError("invalid cutoff")
                started = True
            if kind == "END":
                if len(fields) != 4:
                    raise ProtocolError("invalid END width")
                elapsed_time, samples, events, beats = map(integer, fields)
                if elapsed_time < DURATION_MS or (samples, events, beats) != (
                        counts["SAMPLE"], counts["EVENT"], counts["BEAT"]):
                    raise ProtocolError("END duration/count mismatch")
                if not samples or beats != len(expected):
                    raise ProtocolError("missing samples or scheduled beats")
                ended = True
                metadata["end_elapsed_ms"] = elapsed_time
                continue
            legacy_event = kind == "EVENT" and metadata["schema"] == "1"
            width = len(HEADERS[kind]) - int(legacy_event)
            if len(fields) != width:
                raise ProtocolError("invalid " + kind + " width")
            if legacy_event:
                fields.insert(1, "")
            if kind == "BEAT":
                phase, index, due, actual, pitch = fields
                index, due, actual, pitch = map(integer, (index, due, actual, pitch))
                pos = counts[kind]
                if pos >= len(expected) or (phase, index, due, pitch) != expected[pos]:
                    raise ProtocolError("unexpected beat schedule/pitch")
                if actual < due or (last_beat is not None and actual < last_beat):
                    raise ProtocolError("invalid actual beat time")
                if phase == "recording" and not 0 <= actual < DURATION_MS:
                    raise ProtocolError("recording beep outside capture")
                last_beat = actual
            elif kind == "SAMPLE":
                elapsed_time, raw = map(integer, fields[:2])
                filtered, mean, xc = map(number, fields[2:])
                if (not 0 <= elapsed_time < DURATION_MS or elapsed_time - last_sample < 10
                        or raw < 0 or filtered < 0 or mean < 0):
                    raise ProtocolError("invalid sample timing/strength")
                if abs((filtered - mean) - xc) > 0.16:
                    raise ProtocolError("inconsistent sample deviation")
                last_sample = elapsed_time
            else:
                elapsed_time = integer(fields[0])
                if not legacy_event:
                    confirmed = integer(fields[1])
                    if (not elapsed_time <= confirmed < DURATION_MS
                            or (last_confirmation is not None and confirmed < last_confirmation)):
                        raise ProtocolError("invalid event confirmation")
                    last_confirmation = confirmed
                prior, next_time = (number(value, True) for value in fields[2:4])
                streak = integer(fields[4])
                ant_prior, ant_next = (number(value, True) for value in fields[5:7])
                matched = integer(fields[7])
                if (not 0 <= elapsed_time < DURATION_MS or streak < 0 or matched not in (0, 1)
                        or any(value is not None and value < 0
                               for value in (prior, next_time, ant_prior, ant_next))
                        or (event_times and elapsed_time <= event_times[-1])):
                    raise ProtocolError("invalid event")
                event_times.append(elapsed_time)
            if kind != "BEAT" and counts["BEAT"] < len(COUNT_POSITIONS) + 1:
                raise ProtocolError("motion record before recording beat zero")
            counts[kind] += 1
            if kind in writers:
                writers[kind].writerow(fields)
        except (ValueError, csv.Error) as exc:
            raise ProtocolError("line %d: %s" % (line_no, exc)) from exc
    if not ended:
        raise ProtocolError("missing END: capture incomplete")
    intervals = [b - a for a, b in zip(event_times, event_times[1:])]
    return metadata, {
        "event_count": len(event_times),
        "median_event_interval_ms": statistics.median(intervals) if intervals else None,
    }
