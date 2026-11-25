# Motion rhythm captures

Micro:bit V2, MicroPython v1.18. Four tests: **80, 110, 140, 170 bpm**, 4/4,
each with **10 seconds of motion** after an eight-beat count-in. No music
track is needed: the device's beeps provide the tempo. Swing, shake, or wave
comfortably; motion can produce multiple detected events per beat or events
at slower rhythms. Beeps are timing cues, **not physical motion ground truth**.
A detected motion peak need not coincide with a beep.

## Commands

Run from the `aesthetics` project root. The existing `.venv` must contain
`mpremote`; the host code otherwise uses only the Python standard library.

```sh
# Offline: list the four tests, without device access.
.venv/bin/python -B testing/rhythm/run_suite.py --list

# Hardware: starts immediately, with no input prompt. Announce before invoking.
.venv/bin/python -B testing/rhythm/run_suite.py --bpm 80

# Optional explicit device selection; otherwise mpremote selects automatically.
.venv/bin/python -B testing/rhythm/run_suite.py --bpm 80 --port /dev/cu.usbmodemXXXX

# Hardware: manually run in a terminal; prompts before every test.
.venv/bin/python -B testing/rhythm/run_suite.py --all

# Offline unit tests, including fake-clock device execution and mocked processes.
.venv/bin/python -B -m unittest discover -s testing/rhythm -p test_suite.py -v
```

`--all` stops on capture failure. Enter starts the next test; `q` stops.
`--bpm` never reads interactive input. Each subprocess is bounded to 30 seconds,
including connection and count-in (six seconds at 80 bpm). A timeout kills the
host subprocess; it does not guarantee immediate termination of device code.

The runner invokes the project's `.venv/bin/python -m mpremote [connect PORT]
run device_runner.py`. `run` executes the script in device RAM, not a copied
device file. No device files are written or read. Importing existing device
`main` must not auto-run its `Subject`; this matches the inspected source/build.
The script creates `context = main.Subject()` and uses its `motion_acquisition`,
`motion_filter`, `motion_apprehender`, `motion_recogniser`, and `motion_anticipator`
components directly. `Subject` owns `elapsed_time` and supplies its `get_time`
callable to timed components; capture does not create an independent component
clock. It does not call `Subject.run()` or `Subject.cycle()`, use audio components
or audio hardware, read the microphone, match audio, draw on the display, or
change the detection algorithm. Existing subject beeps remain disabled;
this script supplies independent tempo beeps.

## Count-in and recording

Count-in: **one--two--one-two-three-four**, occupying eight beat positions.
Beep positions are **0, 2, 4, 5, 6, 7**; positions 1 and 3 are silent.
Recording starts at position **8**, the first beat of a new 4/4 bar.

- Count-in: 660 Hz.
- Recording: 1320 Hz, with 1760 Hz on the first beat of each four-beat bar.
- Fixed volume: 128; pitch duration: 30 ms; `music.pitch(..., wait=False)`.
- Times are integer milliseconds, scheduled independently from an absolute origin
  using rounded `index * 60000 / bpm`; no accumulated rounded-period drift.
- All actual beep dispatch times are measured immediately before the pitch call
  and emitted separately. They are **not assumed scheduled times** and do not
  measure acoustic onset. Serial printing and the pitch call can delay sampling
  or later beeps. No extra completion beep is issued.

## Sampling and CSV protocol

Fresh motion stages begin updating at recording start, not during count-in.
The capture loop is free-running: after any beep dispatch, it refreshes elapsed
milliseconds from `running_time() - origin` and assigns `context.elapsed_time`
before directly calling `MotionAcquisition.acquire()`, `LowPassFilter.update(raw)`,
then `MotionApprehender.apprehend(filtered)`. Timed components read the same
Subject-owned time through their supplied `get_time` callable. Acquisition owns the
`accelerometer.get_strength()` call; the capture script does not read the sensor
itself. No virtual-reality CSV source or `SoundAcquisition` is used here.
It has no recording-loop sleep.
Only sample **logging** is limited to one row per 10 ms; this is not a 100 Hz
sampling clock. Events are emitted separately, even when no sample row is due.
`event_ms` is the earlier peak timestamp returned by `MotionApprehender.apprehend`;
`confirmed_ms` is the current Subject-owned elapsed time supplied before the
apprehend call that confirms and delivers that peak. It does not measure serial transmission time.

USB serial logging changes throughput and timing compared with the uninstrumented
subject. One-decimal data fields keep typical sample output around 6 KB/s or less
at 100 rows/s, below the nominal 115200-baud budget; transport stalls and event
rows can still cause delays. This does not guarantee a minimum loop rate. There
are no long device-side buffers or on-device files. The existing recogniser and
anticipator retain their own unchanged internal state.

New captures use protocol schema 2, one record per newline, without a device CSV header:

| Prefix | Fields after prefix |
| --- | --- |
| `META` | key, value; schema, bpm, duration_ms, sample_min_ms, volume, beep_ms, cutoff_hz |
| `BEAT` | phase (`count_in`/`recording`), phase beat index, scheduled_ms, actual_dispatch_ms, pitch_hz |
| `SAMPLE` | elapsed_ms, raw_strength, filtered_strength, running_mean, xc |
| `EVENT` | event_ms, confirmed_ms, predicted_prior_ms, predicted_next_ms, recogniser_streak, anticipator_prior_ms, anticipator_next_ms, matched |
| `END` | actual elapsed_ms at finish, emitted sample count, event count, total beep count |

The parser also accepts schema 1 captures, whose `EVENT` records have seven
fields and omit `confirmed_ms`. Both schemas export eight named event fields;
legacy `confirmed_ms` is blank because confirmation timing is unknown, not
inferred from the peak or adjacent samples. Existing seven-column CSV recordings
remain readable by name-based consumers such as `plot_capture.py`.

All times share recording start as zero; count-in scheduled times are negative.
Recording beat indices restart at zero. `xc` is filtered strength minus the
running mean. Empty prediction fields mean `None`. Prediction times are rounded
to one decimal for transport, not exact stored float representations.
`predicted_prior_ms` and `anticipator_prior_ms` are read after peak identification,
**before** recogniser or anticipator updates. Each loop checks the recogniser's
deadline via `Recogniser.lapse_if_overdue()`, which uses its stored confirmation
allowance and the Subject-supplied time, and updates it with the actual peak
timestamp via `Recogniser.update(event_ms)`. It then calls
`Anticipator.anticipate()`. Subject configures the fixed confirmation allowances
when creating the components; they are not passed again each cycle. For a peak,
`Anticipator.confirm(event_ms)` runs before `Anticipator.expect(report)` for any
new report. Deadline checks may clear expired predictions; next fields are read
after these operations. `recogniser_streak` is the recogniser's
`consecutive_matches`; `matched` is the boolean returned by `Anticipator.confirm`.
These are not physical-beat scores. Offline unit tests use fake stages and
hardware modules; they do not access hardware.

## Host artifacts and validation

Each invocation creates a new UUID/timestamp directory under
`datasets/rhythm_tests/` using host-only parent creation. Existing captures are
never overwritten or removed. Artifacts:

- `raw_output.txt`: stdout/stderr streamed directly to disk during subprocess execution.
- `samples.csv`, `events.csv`, `beats.csv`: prefix-free records with named headers.
- `metadata.json`: status, complete flag, command, timestamps, timeout, SHA-256
  hashes of snapshots, protocol metadata on successful parsing, and failure details.
- `summary.json`: event count and median successive event interval in milliseconds
  (`null` when fewer than two events). No accuracy or improvement claim.
- `source_subject.py`, `deployed_subject.py`: snapshots of host `subject.py` and
  `build/subject.py`; `device_capture.py` and `device_runner.py`: the test script
  snapshot and its executed, BPM-prefixed form.

The parser checks metadata, field widths and numeric values, schedule/pitches,
actual dispatch times, sample spacing, strictly ascending event timestamps,
and (for schema 2) integer confirmation times satisfying
`event_ms <= confirmed_ms < 10000` with nondecreasing confirmation order,
terminating duration,
and emitted counts. Unknown mpremote/REPL lines stay in the raw file. This cannot
detect records omitted consistently from both the stream and END counts, or
recover samples that were never logged. Parsed CSV files may be partial after
validation failure. Early setup failures or timeouts may have no parsed CSVs.
Raw output, where the process started, and metadata are preserved on failure;
only a validated protocol **and** zero subprocess exit status mark completion.

**Device `main.py` is unverified against the deployed snapshot.** No device hash
or file retrieval is attempted. Review the installed firmware/deployed file
separately before interpreting results. The source snapshot may differ from the
build; capture hashes identify the host versions, not the device version.

There is no automatic restart of the normal `main.py` after a test. `mpremote`
may interrupt/reset the previous program to enter execution mode; completion
leaves device execution under mpremote's normal behavior. The parent manages
returning to normal operation. A separate, manually invoked command is:

```sh
.venv/bin/python -m mpremote reset
```

Use the same explicit `connect PORT` selector when applicable. Reset is not part
of this suite's capture commands, and may start the installed normal `main.py`.
Hardware captures, acoustic timing, and firmware compatibility require separate
on-device validation; offline tests do not establish those properties.
