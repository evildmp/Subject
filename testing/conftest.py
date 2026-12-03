from pathlib import Path
import sys
import time
import types

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


class FakeMicrobitEnv:
    def __init__(self):
        self.now_ms = 0
        self.sound = 0
        self.motion = 1070
        self.light = 0
        self.temp = 20
        self.pixels = [[0] * 5 for _ in range(5)]
        self.radio_channel = None
        self.radio_on = False
        self.radio_sent = []
        self.radio_inbox = []

    def make_module(self):
        env = self
        mod = types.ModuleType("microbit")

        class FakeImage:
            def __init__(self, spec):
                self.rows = [[int(ch) for ch in row] for row in spec.split(":")]

        mod.Image = FakeImage
        mod.microphone = types.SimpleNamespace(sound_level=lambda: env.sound)
        mod.accelerometer = types.SimpleNamespace(get_strength=lambda: env.motion)
        mod.display = types.SimpleNamespace(
            read_light_level=lambda: env.light,
            set_pixel=lambda col, row, val: env.pixels[row].__setitem__(col, val),
            show=lambda img: [env.pixels[r].__setitem__(c, img.rows[r][c]) for r in range(5) for c in range(5)],
        )
        mod.temperature = lambda: env.temp
        return mod

    def make_radio_module(self):
        env = self
        mod = types.ModuleType("radio")
        mod.config = lambda **kwargs: setattr(env, "radio_channel", kwargs.get("channel"))
        mod.on = lambda: setattr(env, "radio_on", True)
        mod.send = lambda msg: env.radio_sent.append(msg)
        mod.receive = lambda: env.radio_inbox.pop(0) if env.radio_inbox else None
        return mod


@pytest.fixture
def env(monkeypatch):
    fake = FakeMicrobitEnv()
    monkeypatch.setitem(sys.modules, "microbit", fake.make_module())
    monkeypatch.setitem(sys.modules, "radio", fake.make_radio_module())
    monkeypatch.setattr(time, "ticks_ms", lambda: fake.now_ms, raising=False)
    monkeypatch.setattr(time, "ticks_diff", lambda new, old: new - old, raising=False)
    sys.modules.pop("subject", None)
    return fake
