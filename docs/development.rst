====================================
Development and testing
====================================

``pyproject.toml`` packages ``subject`` for Python >=3.11 with optional dependency groups:

* ``dev`` (``pytest``, ``mpremote``)
* ``docs`` (``sphinx``, ``furo``, ``sphinx-autobuild``, ``sphinx-structured-toc``)

It configures ``pytest`` to run ``testing/test_subject.py``.

Setting up the environment
==========================

::

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -e ".[dev]"
    pip install -e ".[dev,docs]"  # to include documentation tools

Running tests
=============

::

    pytest -v

Flashing the micro:bit
======================

From the commandline (with the virtual environment activated of course)::

    # compact subject.py into build/subject.py
    python build.py
    # copy build.py to main.py on the micro:bit, then reset it
    mpremote fs cp build/subject.py :main.py + reset


How tests work
==============

The test suite runs under desktop Python using ``pytest`` rather than on the micro:bit hardware.

Hardware and clock stubs
------------------------

``subject.py`` depends on MicroPython's ``microbit`` and ``radio`` modules, ``time.ticks_ms()``, and ``time.ticks_diff()``. A shared ``pytest`` fixture in ``testing/conftest.py`` provides:

* A fake ``microbit`` module registered in ``sys.modules["microbit"]`` with controllable:

  * ``microphone.sound_level()``
  * ``accelerometer.get_strength()``
  * ``display.read_light_level()``
  * ``temperature()``
  * ``Image``
  * a 5x5 ``display`` buffer (``set_pixel`` and ``show``) for inspecting ``Expression`` output.

* A fake ``radio`` module registered in ``sys.modules["radio"]`` with:

  * ``config()``
  * ``on()``
  * ``send()``
  * ``receive()`` for inspecting ``SensusCommunis`` output and injecting incoming tempo messages.

* A controllable millisecond clock patched onto ``time.ticks_ms`` and ``time.ticks_diff`` so tests advance ``Sensibility.t`` and timing checks deterministically without real-time waiting.

Unit and dataset replay tests
-----------------------------

* **Unit tests** verify each faculty and rule in ``subject.py`` against synthetic inputs under controlled timing.
* **Dataset replay tests** verify pulse detection and ``Understanding`` confidence against recorded CSV datasets of rhythmic motion, rhythmic sound, everyday handling, and quiet baselines.

Datasets
---------------

A set of real-world raw sensor datasets help test ``subject.py``.

All are in ``datasets/`` and record sensor values with timestamps; the CSV files have a ``t_ms,<sensor>`` header:

* ``t_ms``: elapsed milliseconds since capture start.
* ``strength``: ``microbit.accelerometer.get_strength()``.
* ``sound_level``: ``microbit.microphone.sound_level()``.
* ``light_level``: ``microbit.display.read_light_level()``.
