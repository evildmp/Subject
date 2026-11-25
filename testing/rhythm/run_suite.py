#!/usr/bin/env python3
"""Host runner; hardware is accessed only after explicit --bpm or --all."""
import argparse
import csv
from datetime import datetime, timezone
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import uuid

from protocol import HEADERS, TEMPOS, parse_capture

SUITE = Path(__file__).resolve().parent
PROJECT = SUITE.parents[1]
TIMEOUT_SECONDS = 30


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def capture(bpm, port=None):
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    destination = PROJECT / "datasets" / "rhythm_tests" / (
        "%s_%dbpm_%s" % (stamp, bpm, uuid.uuid4().hex))
    destination.mkdir(parents=True, exist_ok=False)
    metadata = {
        "complete": False,
        "status": "starting",
        "bpm": bpm,
        "started_utc": stamp,
        "timeout_seconds": TIMEOUT_SECONDS,
        "device_main_verification": "unverified; no device file read performed",
        "timing": "BEAT actual_dispatch_ms measures pitch call dispatch, not acoustic onset",
        "logging": "USB serial logging changes loop throughput; samples are decimated, not loop-paced",
        "sources": {},
    }
    meta_path = destination / "metadata.json"
    write_json(meta_path, metadata)
    print("Capture: " + str(destination), flush=True)
    process = None
    try:
        for source, name in ((PROJECT / "subject.py", "source_subject.py"),
                             (PROJECT / "build" / "subject.py", "deployed_subject.py"),
                             (SUITE / "device_capture.py", "device_capture.py")):
            shutil.copyfile(source, destination / name)
            metadata["sources"][name] = {
                "path": str(source.relative_to(PROJECT)),
                "sha256": hashlib.sha256((destination / name).read_bytes()).hexdigest(),
            }
        runner = destination / "device_runner.py"
        runner.write_text("RHYTHM_BPM = %d\n" % bpm +
                          (destination / "device_capture.py").read_text(encoding="utf-8"),
                          encoding="utf-8")
        python = PROJECT / ".venv" / "bin" / "python"
        if not python.is_file():
            raise FileNotFoundError("project .venv/bin/python not found")
        command = [str(python), "-m", "mpremote"]
        if port:
            command.extend(["connect", port])
        command.extend(["run", str(runner)])
        metadata["command"] = command
        metadata["status"] = "running"
        write_json(meta_path, metadata)
        # The OS streams stdout/stderr directly to disk: no long host/device buffer.
        with (destination / "raw_output.txt").open("wb") as raw:
            process = subprocess.Popen(command, stdout=raw, stderr=subprocess.STDOUT,
                                       stdin=subprocess.DEVNULL, cwd=PROJECT)
            try:
                returncode = process.wait(timeout=TIMEOUT_SECONDS)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
                raise TimeoutError("mpremote capture exceeded 30 seconds")
            metadata["returncode"] = returncode
        with ExitStack() as stack:
            writers = {}
            for kind, header in HEADERS.items():
                name = {"SAMPLE": "samples.csv", "EVENT": "events.csv", "BEAT": "beats.csv"}[kind]
                stream = stack.enter_context((destination / name).open(
                    "w", newline="", encoding="utf-8"))
                writers[kind] = csv.writer(stream)
                writers[kind].writerow(header)
            raw = stack.enter_context((destination / "raw_output.txt").open(
                encoding="utf-8", errors="replace"))
            protocol_metadata, summary = parse_capture(raw, bpm, writers)
        metadata["protocol"] = protocol_metadata
        if returncode != 0:
            raise RuntimeError("mpremote exited with status %d" % returncode)
        write_json(destination / "summary.json", summary)
        metadata.update(complete=True, status="complete")
        print("Events: %d; median event interval (ms): %s" % (
            summary["event_count"], summary["median_event_interval_ms"]), flush=True)
        return True
    except (Exception, KeyboardInterrupt) as exc:
        if process is not None and process.poll() is None:
            process.kill()
            process.wait(timeout=5)
        metadata.update(complete=False, status="failed", error="%s: %s" % (type(exc).__name__, exc))
        print("Capture failed; preserved at %s: %s" % (destination, exc), file=sys.stderr)
        return False
    finally:
        metadata["finished_utc"] = datetime.now(timezone.utc).isoformat()
        write_json(meta_path, metadata)


def make_parser():
    parser = argparse.ArgumentParser(description="10-second motion-only rhythm captures")
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--list", action="store_true", help="list tests without contacting hardware")
    modes.add_argument("--bpm", type=int, choices=TEMPOS, help="start one capture without a prompt")
    modes.add_argument("--all", action="store_true", help="prompt before each of four captures")
    parser.add_argument("--port", help="mpremote device port; omitted means automatic selection")
    return parser


def main(argv=None):
    args = make_parser().parse_args(argv)
    if args.list:
        for bpm in TEMPOS:
            print("%d bpm, 4/4, 8-beat count-in, 10 seconds motion" % bpm)
        return 0
    if args.bpm is not None:
        return 0 if capture(args.bpm, args.port) else 1
    for bpm in TEMPOS:
        try:
            reply = input("%d bpm: prepare to move; Enter starts, q stops: " % bpm)
        except (EOFError, KeyboardInterrupt):
            return 1
        if reply.strip().lower() == "q":
            return 0
        if not capture(bpm, args.port):
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
