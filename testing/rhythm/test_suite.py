"""Offline tests only: fake device modules and mocked mpremote processes."""
import csv
import io
from pathlib import Path
import subprocess
import tempfile
import types
import unittest
from unittest import mock

import protocol
import run_suite


class ProtocolTests(unittest.TestCase):
    def fixture(self, bpm=80, schema=2):
        rows = ["META,schema,%d" % schema, "META,bpm,%d" % bpm, "META,duration_ms,10000",
                "META,sample_min_ms,10", "META,volume,128", "META,beep_ms,30",
                "META,cutoff_hz,4.000"]
        beats = protocol.schedule(bpm)
        for phase, index, due, pitch in beats:
            rows.append("BEAT,%s,%d,%d,%d,%d" % (phase, index, due, due + 1, pitch))
            if phase == "recording" and index == 0:
                rows.extend(["SAMPLE,2,1000,1000.0,1000.0,0.0",
                             ("EVENT,20,30,,40.0,0,,,0" if schema == 2 else "EVENT,20,,40.0,0,,,0"),
                             ("EVENT,40,50,40.0,60.0,1,,60.0,1" if schema == 2
                              else "EVENT,40,40.0,60.0,1,,60.0,1"),
                             "SAMPLE,100,1000,1000.0,1000.0,0.0"])
        rows.append("END,10001,2,2,%d" % len(beats))
        return "\n".join(rows) + "\n"

    def parse(self, text, bpm=80):
        return protocol.parse_capture(io.StringIO(text), bpm)

    def test_all_tempos_and_summary(self):
        for bpm in protocol.TEMPOS:
            for schema in (1, 2):
                with self.subTest(bpm=bpm, schema=schema):
                    meta, summary = self.parse(self.fixture(bpm, schema), bpm)
                    self.assertEqual(meta["bpm"], str(bpm))
                    self.assertEqual(meta["schema"], str(schema))
                    self.assertEqual(summary, {"event_count": 2, "median_event_interval_ms": 20})

    def test_count_in_and_recording_schedule(self):
        beats = protocol.schedule(80)
        self.assertEqual(beats[:6], [("count_in", i, due, 660) for i, due in
                                    zip((0, 2, 4, 5, 6, 7), (-6000, -4500, -3000, -2250, -1500, -750))])
        self.assertEqual(beats[6], ("recording", 0, 0, 1760))
        for bpm in protocol.TEMPOS:
            recording = protocol.schedule(bpm)[6:]
            self.assertTrue(all(0 <= row[2] < 10000 for row in recording))
            self.assertEqual([row[3] for row in recording[:5]], [1760, 1320, 1320, 1320, 1760])

    def test_invalid_tempos(self):
        for bpm in (0, 79, 150, 180, "80", 80.0, True):
            with self.subTest(bpm=bpm), self.assertRaises(ValueError):
                protocol.schedule(bpm)
        for argv in ([], ["--bpm", "150"], ["--list", "--all"]):
            with mock.patch("sys.stderr", io.StringIO()), self.assertRaises(SystemExit):
                run_suite.make_parser().parse_args(argv)

    def test_noise_and_csv_export(self):
        buffers = {kind: io.StringIO() for kind in protocol.HEADERS}
        writers = {kind: csv.writer(stream) for kind, stream in buffers.items()}
        protocol.parse_capture(io.StringIO("Connected to micro:bit\n" + self.fixture() + ">>> \n"), 80, writers)
        self.assertEqual(len(buffers["EVENT"].getvalue().splitlines()), 2)
        self.assertIn("count_in,0,-6000,-5999,660", buffers["BEAT"].getvalue())

    def test_normalized_event_export(self):
        for schema in (1, 2):
            with self.subTest(schema=schema):
                output = io.StringIO()
                writer = csv.writer(output)
                writer.writerow(protocol.HEADERS["EVENT"])
                protocol.parse_capture(io.StringIO(self.fixture(schema=schema)), 80,
                                       {"EVENT": writer})
                rows = list(csv.DictReader(io.StringIO(output.getvalue())))
                self.assertEqual(len(protocol.HEADERS["EVENT"]), 8)
                self.assertEqual(protocol.HEADERS["EVENT"][:2], ("event_ms", "confirmed_ms"))
                self.assertEqual([row["confirmed_ms"] for row in rows],
                                 ["30", "50"] if schema == 2 else ["", ""])
                self.assertEqual(rows[1], dict(zip(protocol.HEADERS["EVENT"],
                                 ("40", "50" if schema == 2 else "", "40.0", "60.0",
                                  "1", "", "60.0", "1"))))

    def test_confirmation_validation(self):
        text = self.fixture()
        for confirmation in ("19", "10000", "-1", "30.0", "", "030"):
            with self.subTest(confirmation=confirmation), self.assertRaises(protocol.ProtocolError):
                self.parse(text.replace("EVENT,20,30,", "EVENT,20,%s," % confirmation))
        with self.assertRaises(protocol.ProtocolError):
            self.parse(text.replace("EVENT,20,30,", "EVENT,20,60,"))
        for confirmation in ("20", "50", "9999"):
            with self.subTest(valid_confirmation=confirmation):
                self.parse(text.replace("EVENT,20,30,", "EVENT,20,%s," % confirmation)
                           .replace("EVENT,40,50,", "EVENT,40,%s," % max(50, int(confirmation))))

    def test_schema_event_widths(self):
        for schema in (1, 2):
            text = self.fixture(schema=schema)
            for replacement in (3, 3 - schema):
                with self.subTest(schema=schema, replacement=replacement), \
                        self.assertRaises(protocol.ProtocolError):
                    self.parse(text.replace("META,schema,%d" % schema,
                                            "META,schema,%d" % replacement))

    def test_truncation(self):
        text = self.fixture()
        for broken in (text.rsplit("END,", 1)[0], text[:-1], text[:-10], ""):
            with self.subTest(broken=broken[-30:]), self.assertRaises(protocol.ProtocolError):
                self.parse(broken)

    def test_invalid_records(self):
        text = self.fixture()
        mutations = [
            ("META,bpm,80", "META,bpm,110"),
            ("META,schema,2", "META,schema,2\nMETA,schema,2"),
            ("META,cutoff_hz,4.000", "META,cutoff_hz,nan"),
            ("BEAT,count_in,0,-6000,-5999,660", "BEAT,count_in,0,-6000,-6001,660"),
            ("BEAT,recording,0,0,1,1760", "BEAT,recording,0,0,1,1320"),
            ("SAMPLE,100,", "SAMPLE,3,"),
            ("1000.0,1000.0,0.0", "1000.0,1000.0,2.0"),
            ("EVENT,40,50,40.0", "EVENT,19,50,40.0"),
            ("EVENT,40,50,40.0", "EVENT,20,50,40.0"),
            ("EVENT,20,30,,40.0,0,,,0", "EVENT,20,30,,nan,0,,,0"),
            ("EVENT,20,30,,40.0,0,,,0", "EVENT,20,30,,40.0,-1,,,0"),
            ("EVENT,40,50,40.0,60.0,1,,60.0,1", "EVENT,40,50,-1,60.0,1,,60.0,1"),
            ("EVENT,40,50,40.0,60.0,1,,60.0,1", "EVENT,40,50,40.0,60.0,1,,-1,1"),
            ("EVENT,40,50,40.0,60.0,1,,60.0,1", "EVENT,40,50,40.0,60.0,1,,60.0,2"),
            ("END,10001,2,2,", "END,9999,2,2,"),
            ("END,10001,2,2,", "END,10001,3,2,"),
        ]
        for old, new in mutations:
            with self.subTest(new=new), self.assertRaises(protocol.ProtocolError):
                self.parse(text.replace(old, new))
        with self.assertRaises(protocol.ProtocolError):
            self.parse(text + "SAMPLE,9999,1000,1000.0,1000.0,0.0\n")

    def test_zero_events(self):
        text = "\n".join(line for line in self.fixture().splitlines()
                         if not line.startswith("EVENT,")) + "\n"
        _, summary = self.parse(text.replace("END,10001,2,2,", "END,10001,2,0,"))
        self.assertEqual(summary, {"event_count": 0, "median_event_interval_ms": None})


class DeviceSimulationTests(unittest.TestCase):
    def test_device_script_with_fake_clock(self):
        source = (run_suite.SUITE / "device_capture.py").read_text()
        for bpm in protocol.TEMPOS:
            with self.subTest(bpm=bpm):
                clock = [0]
                readings = [0]
                pitches = []
                volume = []
                cycles = []
                report = 60.0
                context = None
                allowance_reads = []
                configured = []

                def running_time():
                    clock[0] += 1
                    return clock[0]

                def sleep(ms):
                    clock[0] += ms

                def strength():
                    readings[0] += 1
                    return 1000

                class MotionAcquisition:
                    def __init__(self, virtual_reality=None):
                        self_test.assertIsNone(virtual_reality)

                    def acquire(self):
                        cycles.append([("acquire", context.elapsed_time)])
                        return microbit.accelerometer.get_strength()

                class LowPassFilter:
                    def __init__(self, cutoff):
                        self_test.assertEqual(cutoff, 4.0)

                    def update(self, raw):
                        cycles[-1].append(("filter", raw, context.elapsed_time))
                        return 900.0

                class MotionApprehender:
                    def __init__(self):
                        self.stats = types.SimpleNamespace(mean=950.0)
                        self.last_detection_t = None

                    @property
                    def confirmation_grace(self):
                        allowance_reads.append(10)
                        return 10

                    def apprehend(self, filtered):
                        elapsed_time = context.elapsed_time
                        cycles[-1].append(("identify", elapsed_time, filtered))
                        if elapsed_time >= 20 and self.last_detection_t is None:
                            self.last_detection_t = elapsed_time
                            return elapsed_time - 10
                        return None

                class Recogniser:
                    def __init__(self, get_time, confirmation_grace=0):
                        self.get_time = get_time
                        self.confirmation_grace = confirmation_grace
                        configured.append(("recogniser", confirmation_grace))
                        self.prediction = 40.0
                        self.consecutive_matches = 0

                    @property
                    def predicted_when(self):
                        cycles[-1].append(("predicted_when",))
                        return self.prediction

                    def lapse_if_overdue(self):
                        elapsed_time = self.get_time() - self.confirmation_grace
                        cycles[-1].append(("deadline", elapsed_time))
                        if elapsed_time >= 10:
                            self.prediction = None

                    def recognise(self, event):
                        cycles[-1].append(("recognise", event))
                        self_test.assertIsNone(self.prediction)
                        self.prediction = 40.0
                        self.consecutive_matches = 1
                        return report

                    def is_attuned(self):
                        cycles[-1].append(("matched",))
                        return True

                class Anticipator:
                    def __init__(self, get_time):
                        self.get_time = get_time
                        configured.append(("anticipator",))
                        self.prediction = 60.0

                    @property
                    def when(self):
                        cycles[-1].append(("when",))
                        return self.prediction

                    def anticipate(self):
                        elapsed_time = self.get_time()
                        cycles[-1].append(("anticipate", elapsed_time))
                        if elapsed_time >= 20:
                            self.prediction = None

                    def expect(self, received):
                        cycles[-1].append(("expect", received))
                        self_test.assertIs(received, report)
                        self.prediction = 60.0

                self_test = self

                microbit = types.SimpleNamespace(
                    accelerometer=types.SimpleNamespace(get_strength=strength),
                    running_time=running_time, sleep=sleep, set_volume=volume.append)
                class Subject(types.SimpleNamespace):
                    def __init__(self):
                        nonlocal context
                        super().__init__(elapsed_time=0, run=mock.Mock(), cycle=mock.Mock())
                        context = self
                        get_time = lambda: self.elapsed_time
                        self.motion_acquisition = MotionAcquisition()
                        self.motion_filter = LowPassFilter(4.0)
                        self.motion_apprehender = MotionApprehender()
                        delay = self.motion_apprehender.confirmation_grace
                        self.motion_recogniser = Recogniser(get_time, confirmation_grace=delay)
                        self.motion_anticipator = Anticipator(get_time)

                main = types.SimpleNamespace(Subject=mock.Mock(side_effect=Subject),
                                             LOWPASS_CUTOFF=4.0)
                music = types.SimpleNamespace(
                    pitch=lambda frequency, duration, wait: pitches.append((frequency, duration, wait)),
                    stop=mock.Mock())
                output = io.StringIO()
                with mock.patch.dict("sys.modules", {"microbit": microbit, "main": main, "music": music}), \
                        mock.patch("sys.stdout", output):
                    exec(compile(source, "device_capture.py", "exec"), {"RHYTHM_BPM": bpm})
                main.Subject.assert_called_once_with()
                self.assertEqual(allowance_reads, [10])
                self.assertEqual(configured, [("recogniser", 10), ("anticipator",)])
                context.run.assert_not_called()
                context.cycle.assert_not_called()
                meta, summary = protocol.parse_capture(io.StringIO(output.getvalue()), bpm)
                self.assertEqual(meta["schema"], "2")
                event_rows = [line.split(",")[1:] for line in output.getvalue().splitlines()
                              if line.startswith("EVENT,")]
                self.assertEqual(len(event_rows), 1)
                self.assertEqual(len(event_rows[0]), 8)
                self.assertEqual(int(event_rows[0][1]) - int(event_rows[0][0]), 10)
                self.assertEqual(event_rows[0][2:], ["40.0", "40.0", "1", "60.0", "60.0", "1"])
                event_t, confirmed_t = map(int, event_rows[0][:2])
                for cycle in cycles:
                    elapsed_time = cycle[0][1]
                    expected = [("acquire", elapsed_time), ("filter", 1000, elapsed_time),
                                ("identify", elapsed_time, 900.0), ("predicted_when",),
                                ("when",), ("deadline", elapsed_time - 10)]
                    if elapsed_time == confirmed_t:
                        expected.append(("recognise", event_t))
                    expected.append(("anticipate", elapsed_time))
                    if elapsed_time == confirmed_t:
                        expected.extend([("matched",), ("expect", report),
                                         ("predicted_when",), ("when",)])
                    self.assertEqual(cycle, expected)
                self.assertEqual(readings[0], len(cycles))
                samples = [line for line in output.getvalue().splitlines() if line.startswith("SAMPLE,")]
                self.assertTrue(all(row.endswith(",1000,900.0,950.0,-50.0") for row in samples))
                self.assertGreater(readings[0], len(samples))
                self.assertLessEqual(len(samples), 1000)
                self.assertEqual(volume, [128])
                self.assertTrue(all(duration == 30 and wait is False for _, duration, wait in pitches))
                self.assertEqual(summary["event_count"], 1)
                music.stop.assert_called_once()


class HostTests(unittest.TestCase):
    def test_list_and_single_bpm_do_not_prompt(self):
        with mock.patch("builtins.input", side_effect=AssertionError("unexpected prompt")), \
                mock.patch.object(run_suite, "capture", return_value=True) as capture, \
                mock.patch("sys.stdout", io.StringIO()) as output:
            self.assertEqual(run_suite.main(["--list"]), 0)
            self.assertEqual(len(output.getvalue().splitlines()), 4)
            capture.assert_not_called()
            self.assertEqual(run_suite.main(["--bpm", "80", "--port", "/fake/device"]), 0)
            capture.assert_called_once_with(80, "/fake/device")

    def test_all_prompts_and_stops_on_failure(self):
        with mock.patch("builtins.input", return_value="") as prompt, \
                mock.patch.object(run_suite, "capture", side_effect=[True, False]) as capture:
            self.assertEqual(run_suite.main(["--all"]), 1)
            self.assertEqual(prompt.call_count, 2)
            self.assertEqual(capture.call_args_list, [mock.call(80, None), mock.call(110, None)])

    def test_capture_success_failure_timeout_and_uniqueness(self):
        # All temporary writes stay under this suite; no real datasets or device access.
        with tempfile.TemporaryDirectory(dir=run_suite.SUITE) as temporary:
            project = Path(temporary)
            (project / "build").mkdir()
            (project / ".venv" / "bin").mkdir(parents=True)
            (project / ".venv" / "bin" / "python").touch()
            (project / "subject.py").write_text("source snapshot\n")
            (project / "build" / "subject.py").write_text("deployed snapshot\n")
            suite = project / "testing" / "rhythm"
            suite.mkdir(parents=True)
            (suite / "device_capture.py").write_text(
                (run_suite.SUITE / "device_capture.py").read_text())
            fixture = ProtocolTests().fixture()
            for mode in ("success", "truncated", "nonzero", "timeout"):
                process = mock.Mock()
                process.poll.return_value = 0
                process.wait.return_value = 0 if mode != "nonzero" else 1
                if mode == "timeout":
                    process.wait.side_effect = [subprocess.TimeoutExpired("fake", 30), -9]

                def popen(command, **kwargs):
                    kwargs["stdout"].write((fixture if mode != "truncated" else "META,schema,2\n").encode())
                    return process

                with mock.patch.object(run_suite, "PROJECT", project), \
                        mock.patch.object(run_suite, "SUITE", suite), \
                        mock.patch.object(run_suite.subprocess, "Popen", side_effect=popen), \
                        mock.patch("sys.stdout", io.StringIO()), mock.patch("sys.stderr", io.StringIO()):
                    self.assertEqual(run_suite.capture(80), mode == "success")
                if mode == "timeout":
                    process.kill.assert_called_once()
            captures = list((project / "datasets" / "rhythm_tests").iterdir())
            self.assertEqual(len(captures), 4)
            import json
            complete = []
            for directory in captures:
                metadata = json.loads((directory / "metadata.json").read_text())
                complete.append(metadata["complete"])
                self.assertTrue((directory / "raw_output.txt").is_file())
                self.assertEqual((directory / "source_subject.py").read_text(), "source snapshot\n")
                self.assertEqual((directory / "deployed_subject.py").read_text(), "deployed snapshot\n")
            self.assertEqual(complete.count(True), 1)


if __name__ == "__main__":
    unittest.main()
