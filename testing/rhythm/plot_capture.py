"""Plot captured motion, event detections and recognition separately."""
import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from protocol import TEMPOS

PROJECT = Path(__file__).resolve().parents[2]
CAPTURES = PROJECT / "datasets" / "rhythm_tests"
GRAPHS = PROJECT / "graphs" / "rhythm_tests"


def latest_captures():
    latest = {}
    for directory in sorted(CAPTURES.iterdir()):
        metadata_path = directory / "metadata.json"
        if not metadata_path.is_file():
            continue
        metadata = json.loads(metadata_path.read_text())
        if metadata.get("complete") and metadata.get("bpm") in TEMPOS:
            latest[metadata["bpm"]] = directory
    if any(bpm not in latest for bpm in TEMPOS):
        raise FileNotFoundError("A complete capture for each tempo could not be found")
    return [latest[bpm] for bpm in TEMPOS]


def read_csv(path):
    with path.open(newline="") as file:
        return list(csv.DictReader(file))


def plot(directory):
    metadata = json.loads((directory / "metadata.json").read_text())
    if not metadata.get("complete"):
        raise ValueError("Capture is incomplete: " + str(directory))
    samples = read_csv(directory / "samples.csv")
    events = read_csv(directory / "events.csv")
    beats = read_csv(directory / "beats.csv")
    t = [int(row["elapsed_ms"]) / 1000 for row in samples]
    raw = [float(row["raw_strength"]) for row in samples]
    filtered = [float(row["filtered_strength"]) for row in samples]
    mean = [float(row["running_mean"]) for row in samples]
    event_times = [int(row["event_ms"]) / 1000 for row in events]
    trusted = [int(row["event_ms"]) / 1000 for row in events
               if int(row["recogniser_streak"]) >= 4]
    cues = [int(row["actual_dispatch_ms"]) / 1000 for row in beats
            if row["phase"] == "recording"]

    figure, (signal, timing) = plt.subplots(
        2, 1, figsize=(12, 5.5), sharex=True,
        gridspec_kw={"height_ratios": [4, 1]})
    signal.plot(t, raw, color="tab:blue", alpha=0.55, linewidth=0.8, label="Raw motion strength")
    signal.plot(t, filtered, color="tab:green", linewidth=1.4, label="Filtered motion")
    signal.plot(t, mean, color="gray", linestyle="--", linewidth=1, label="Moving mean")
    for index, at in enumerate(event_times):
        signal.axvline(at, color="tab:red", alpha=0.45, linewidth=0.8,
                       label="Detected beat" if index == 0 else None)
    signal.set_ylabel("Accelerometer strength")
    signal.set_title("{} bpm: motion and detected beats".format(metadata["bpm"]))
    signal.legend(loc="upper right", ncol=2, fontsize=9)
    signal.grid(alpha=0.2)
    timing.scatter(cues, [2] * len(cues), color="gray", marker="|", s=180)
    timing.scatter(event_times, [1] * len(event_times), color="tab:red", marker="|", s=180)
    timing.scatter(trusted, [0] * len(trusted), color="tab:purple", marker="s", s=25)
    timing.set_yticks([0, 1, 2], labels=["Pattern recognised", "Beat detected", "Metronome"])
    timing.set_ylim(-0.5, 2.5)
    timing.set_xlabel("Time since recording started (s)")
    timing.set_xlim(0, 10)
    timing.set_xticks(range(11))
    timing.grid(axis="x", alpha=0.2)
    figure.tight_layout()
    GRAPHS.mkdir(parents=True, exist_ok=True)
    output = GRAPHS / (directory.name + ".png")
    figure.savefig(output, dpi=150)
    plt.close(figure)
    print(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("captures", nargs="*", help="Capture directory names under datasets/rhythm_tests")
    parser.add_argument("--latest", action="store_true", help="Latest complete capture at each tempo")
    args = parser.parse_args()
    if args.latest and args.captures:
        parser.error("Use either --latest or explicit capture names")
    if not args.latest and not args.captures:
        parser.error("Specify --latest or capture names")
    directories = latest_captures() if args.latest else [CAPTURES / name for name in args.captures]
    for directory in directories:
        plot(directory)


if __name__ == "__main__":
    main()
