==============
Key structures
==============

.. _impression:

``Impression``
==============

An ``Impression`` is the basic unit of ``Sensibility``, representing a single filtered reading at a moment in time. It's a ``namedtuple`` that records mode (i.e. of sensibility), a timestamp and its magnitude. This is a good model for Kant's account: impressions are always, necessarily, in time.

.. _pulse:

``Pulse``
=========

A ``Pulse`` represents a discrete event apprehended by ``Imagination`` from a stream of ``Impression``\ s. It's a ``namedtuple`` that records the mode, start timestamp, peak timestamp, and peak magnitude.


.. _pulses:

``Imagination.pulses``
======================

A list of pulses for the duration of one cycle of the subject loop; set to ``[]`` in ``Imagination.synthesise()``, and then populated with any pulses created in :ref:`PulseSynthesiser.apprehend() <apprehend>`.

.. _pulsesynthesiser:

``PulseSynthesiser``
====================

A ``PulseSynthesiser`` class segments a single sensory stream of ``Impression``\ s into discrete ``Pulse`` events. It recognises when a signal rises above its recent background, turns at a peak and then settles back down.

It maintains a running ``mean`` and ``deviation`` that adapt over ``time_constant``, so a pulse is always judged against the recent local baseline rather than a fixed absolute level:

* **Entering a pulse**: when an impression rises above ``mean + threshold`` (where ``threshold`` is the greater of ``floor`` and ``k * deviation``), ``in_pulse`` becomes ``True`` and ``impulse`` begins integrating excess magnitude over elapsed time.
* **Emitting at peak turnaround**: once the signal drops from its ``peak`` (or falls back toward the baseline) and has accumulated at least ``min_impulse``, it emits a ``Pulse``—rejecting brief low-amplitude ripples while still accepting sharp, high-amplitude impulses.
* **Re-arming**: ``in_pulse`` remains ``True`` until the signal settles back toward the baseline, preventing a single wave from triggering multiple pulses.
* **Guided by a Schema**: when a confirming ``Schema`` agrees with the current time, ``PulseSynthesiser`` temporarily relaxes ``floor`` and ``min_impulse`` and gently nudges ``peak_time`` toward ``expected_time``.

.. _apprehend:

``apprehend()``
---------------

``apprehend()`` does the work of filtering out jitter and small ripples and tremors, so that ordinary handling doesn't turn into a :ref:`pulse`. A bump or sharp movement could be interpreted as a ``Pulse``; even if isolated it is a real movement.

.. _schema:

``Schema``
==========

A ``Schema`` mediates representation between ``Understanding`` and ``Imagination``, by translating an active rule into concrete conditions in time.

For example, a ``Periodicity`` rule could contain an abstract temporal relation: "beats repeat every 500 ms." ``Schema`` translates that into something concrete that ``Imagination`` can work with: "The next beat is due at 2500 ms (±100 ms). During the period 2400–2600 ms, ``PulseSynthesiser`` should relax its threshold for accepting something as a beat, because that has already happened three times in a row and confidence that it's a real pattern is growing."

It affects:

* **When to be receptive**: ``agrees(time)`` and ``gain()`` define the time window around ``expected_time`` and the bounded weight (``0.0–1.0``) by which ``PulseSynthesiser`` lowers its threshold.
* **How much to adjust timing**: ``pull_time(peak_time)`` nudges a confirming pulse slightly toward ``expected_time`` without overriding real tempo shifts.
* **When to supply a missing beat**: ``is_overdue(now)`` and ``can_cover_miss`` tell ``Imagination`` when it may represent an expected pulse that sensibility failed to deliver.
