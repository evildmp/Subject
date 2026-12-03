====================================
Step-by-step code walk-through
====================================

Assembling the pieces of the ``Subject``
========================================

At the entry-point, a ``Subject`` is created::

    if __name__ == "__main__":
        subject = Subject()

It's created along with its powers, i.e. the faculties:

..  code-block:: python
    :emphasize-lines: 3-5

    class Subject:
        def __init__(self):
            self.sensibility = Sensibility(self)
            self.imagination = Imagination(self)
            self.understanding = Understanding(self)

``Sensibility``
===============

``Sensibility``'s ``__init__()`` creates a ``Manifold`` instance:

..  code-block:: python
    :emphasize-lines: 4

    class Sensibility:
        def __init__(self, subject):
            ...
            self.manifold = Manifold()

in which impressions will be received. ``Manifold.impressions`` is a dictionary; when populated it will contain a key for each sense and a corresponding :ref:`impression` as its value.

.. _filters:

Filters
-------

Filters are then created on Sensibility, one for each sensory mode:

..  code-block:: python
    :emphasize-lines: 5-7

    class Sensibility:
        def __init__(self, subject):
            ...
            self.filters = {
                "sound": LowPassFilter(AUDIO_CUTOFF),
                "motion": LowPassFilter(MOTION_CUTOFF),
                "light": LowPassFilter(LIGHT_CUTOFF),
            }

Each filter provides smoothing of sensory signals at the organic level.

``Imagination``
===============

Next, ``Subject`` creates its ``Imagination``, which sets up a :ref:`pulsesynthesiser` for each sensory mode:

..  code-block:: python
    :emphasize-lines: 5-7

    class Imagination:
        def __init__(self, subject):
            ...
            self.pulse_synthesisers = {
                "sound": PulseSynthesiser(time_constant=2000.0, k=2.3, floor=10.0),
                "motion": PulseSynthesiser(floor=15.0, min_impulse=2000.0),
                "light": PulseSynthesiser(),
            }

At present, we only admit of one kind of event: :ref:`pulse`. Each ``PulseSynthesiser`` is there to apprehend discrete events in that sense's stream of impressions, calibrated to the character of the sensor.

:ref:`More about PulseSynthesisers <pulsesynthesiser>`.

``Understanding``
=================

``Understanding`` is created next, with a rule for each sensory mode:

.. code-block:: python
    :emphasize-lines: 5-7

    class Understanding:
        def __init__(self, subject):
            ...
            self.rules = {
                "sound": EqualityOfInterval("sound"),
                "motion": EqualityOfInterval("motion"),
                "light": EqualityOfInterval("light"),
            }

A rule recognises a certain kind of formal pattern. ``EqualityOfInterval`` is currently the only rule we have, though any future rules will share the same shape.

``Subject`` also sets up ``Expression``, which communicates the internal states and judgements of the subject—via the built-in 5×5 display (one column per sense), and later over radio:

..  code-block:: python
    :emphasize-lines: 4

    class Subject:
        def __init__(self):
            ...
            self.expression = Expression(self)

.. _subject-attend-generator:

The ``Subject.attend()`` generator
===================================

At this point the ``Subject`` is fully assembled, according to the definitions in the code, but it is inert. The final line in ``Subject.__init__()`` invokes ``Subject.attend()``. This contains the Python generator that will successively call the key powers of each of the subject's faculties:

..  code-block:: python

    def attend(self):
        while True:
            self.imagination.synthesise()
            self.understanding.judge()
            self.understanding.anticipate()
            self.expression.draw()

            yield

The "world loop"
================

Next the code enters the "world loop". Two things occur here. The world’s objects first ``affect()`` the subject’s ``Sensibility``, delivering fresh readings from the micro:bit’s sensors. Then, ``next(subject.active)`` advances the generator to its first cycle.

..  code-block:: python
    :emphasize-lines: 4-6

    if __name__ == "__main__":
        subject = Subject()

        while True:
            affect(subject.sensibility)
            next(subject.active)

``affect()``
=============

``affect()`` is a standalone function. It doesn't belong to the subject, it's at the boundary between the subject and its world - it acts on each mode of the subject's sensibility::

    def affect(sensibility):
        sensibility.receive("sound", microbit.microphone.sound_level())
        sensibility.receive("light", microbit.display.read_light_level())
        sensibility.receive("motion", microbit.accelerometer.get_strength())

``Sensibility.receive()``
=========================

Even so, it is the sensibility that receives the sensory input; even raw sensibility is not simply passive. If a :ref:`filter <filters>` exists for that mode, it will be asked to process ``magnitude`` based on the current time:

..  code-block:: python
    :emphasize-lines: 3-6

    class Sensibility:
        def receive(self, mode, magnitude):
            t = self.t
            if mode in self.filters:
                magnitude = self.filters[mode].filter(magnitude, t)
            self.manifold.update(Impression(mode, t, magnitude))

Then an Impression with the appropriate values will be placed into the manifold, which is to say the ``Manifold.impressions`` dictionary is updated with it:

..  code-block:: python
    :emphasize-lines: 2-3

    class Manifold:
        def update(self, impression):
            self.impressions[impression.mode] = impression

The subject loop
================

When ``next(subject.active)`` is called in the world loop, we execute the subject loop of the paused :ref:`subject loop <subject-attend-generator>`  generator, starting with ...

``Imagination.synthesise()``
------------------------------------------------------------

The first time round there will be no active :ref:`Schemas <schema>` from the understanding, so we take a simple path through the code.

For each mode for which it's receiving impressions, ``synthesise()`` will send the sensory datum to :ref:`PulseSynthesise.apprehend() <apprehend>`.

This (again in the absence of a schema) tracks the signal's movement. When it detects a sufficient downward turn from a peak, it creates and returns a Pulse to ``synthesise()``, which appends it to ``Imagination.pulses``.

``Understanding.judge()``
-------------------------

Next to be called is ``Understanding.judge()``.
