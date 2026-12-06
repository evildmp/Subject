===================
Walk-through
===================

This walk-through is intended to provide orientation in the code, rather than an exhaustive enumeration of every real-world step.

Naturally the code loops, and on successive passes through the same logic under different conditions, the explanations provided will become less detailed, and some intermediate steps will be taken as read. All the same, it does walk through starting from the very beginning, until reaching a kind of meaningful end-point of success.

..  walk-through:: ../subject.py

    ..  heading:: Set up

    ..  step:: constants Sensory and hardware constants
        :start-at: sensory constants
        :end-before: # the forms of sensory impression

    ..  step:: data Basic data structures
        :start-at: # the forms of sensory impression
        :end-before: class Subject:
        :emphasize-lines: 2

        See :ref:`impression` and :ref:`pulse`. Note how *time* is part of the definition of ``Impression`` - its *pure form*.

    ..  heading:: Instantiation

    ..  step:: entrypoint Main entry-point
        :start-at: if __name__ == "__main__":
        :end-at: subject = Subject()
        :emphasize-lines: 3

        At the entry-point, the very first thing that happens is that a ``Subject`` is created:

    ..  step:: subject ``Subject``
        :symbol: Subject
        :end-at: self.understanding = Understanding(self)
        :emphasize-lines: 5-7

        The subject is created along with its powers, i.e. the faculties:

    ..  step:: sensibility ``Sensibility``
        :symbol: Sensibility.__init__
        :end-at: self.manifold = Manifold()
        :emphasize-lines: 3

        ``Sensibility``'s ``__init__()`` creates a ``Manifold`` instance in which impressions will be received. ``Manifold.impressions`` is a dictionary; when populated it will contain a key for each sense and a corresponding :ref:`impression` as its value.

    ..  step:: filters ``Filters``
        :symbol: Sensibility.__init__
        :start-at: self.filters = {
        :end-at: }
        :emphasize-lines: 2-4

        Filters are then created on ``Sensibility``, one for each sensory mode.

        Each filter provides smoothing of sensory signals at the organic level.

    ..  step:: sensibility-time ``Sensibility.time``
        :symbol: Sensibility
        :start-at: @property

        Time in the model is a property of Sensibility, :ref:`which could be misleading <time-not-a-property>`.

    ..  step:: imagination ``Imagination``
        :symbol: Imagination.__init__
        :start-at: self.pulse_synthesisers = {
        :end-at: }
        :emphasize-lines: 2-4

        Next, ``Subject`` creates its ``Imagination``, which sets up a :ref:`pulsesynthesiser` for each sensory mode.

        At present, we only admit of one kind of event: :ref:`pulse`. Each ``PulseSynthesiser`` is there to apprehend discrete events in that sense's stream of impressions, calibrated to the character of the sensor.

        :ref:`More about PulseSynthesisers <pulsesynthesiser>`.

    ..  step:: understanding ``Understanding``
        :symbol: Understanding.__init__
        :start-at: self.rules = {
        :end-before: self.schemas = {}
        :emphasize-lines: 2-4

        ``Understanding`` is created next, with a rule for each sensory mode.

        A rule recognises a certain kind of formal pattern. ``Periodicity`` and ``Unison`` are currently the only rules we have, though any future rules will share the same shape.

    ..  step:: sensuscommunis ``SensusCommunis``
        :symbol: Subject.__init__
        :start-at: self.sensus_communis = SensusCommunis(self)
        :end-at: self.sensus_communis = SensusCommunis(self)
        :emphasize-lines: 1

        ``Subject`` also sets up ``SensusCommunis``, which communicates the internal states and judgements of the subject, via the built-in 5×5 display (one column per sense for confidence and predictions of periodicity, and one for unison) and over radio.

    ..  heading:: The world begins

    ..  step:: subject-loop The "subject loop" generator
        :start-at: self.active = self.attend()
        :end-at: yield

        At this point the ``Subject`` is fully assembled, according to the definitions in the code, but it is inert. The final line in ``Subject.__init__()`` invokes ``Subject.attend()``.

        ``attend()`` contains the Python generator that will successively call the key powers of each of the subject's faculties.

    ..  step:: world-loop The "world loop"
        :start-after: # the "world loop"
        :end-at: affect(subject.sensibility)
        :emphasize-lines: 3, 5

        Next the code enters the "world loop", which it will continue to execute indefinitely. In each execution of the loop, the world’s objects ``affect()`` the subject’s ``Sensibility``, delivering fresh readings from the micro:bit’s sensors.

    ..  step:: affect ``affect()``
        :symbol: affect
        :emphasize-lines: 3-5

        ``affect()`` is a standalone function. It doesn't belong to the subject, it's at the boundary between the subject and its world - it acts on each mode of the subject's sensibility:

    ..  heading:: Active subjectivity begins

    ..  step:: sensibility-receive ``Sensibility.receive()``
        :symbol: Sensibility.receive
        :emphasize-lines: 3-5

        It's still up to sensibility to *receive* the sensory input; even raw sensibility is not simply passive. If a filter exists for a particular mode, it will be asked to process ``magnitude`` based on the current time; ``magnitude`` is then passed to ``Manifold.update()``.

    ..  step:: manifold-update ``Manifold.update()``
        :symbol: Manifold.update
        :emphasize-lines: 2

        Here an Impression with the appropriate values will be placed into the manifold, which is to say the ``Manifold.impressions`` dictionary is updated with it:

    ..  step:: next-active ``next(Subject.active)``
        :start-after: # the "world loop"
        :end-at: next(subject.active)
        :emphasize-lines: 5

        Next, the world loop advances the paused :step:`Subject generator <subject-loop>` into its very first cycle.

    ..  step:: subject-loop-first-cycle The subject loop
        :symbol: Subject.attend
        :start-at: while True
        :end-at: yield

        We're now in the first iteration of the subject loop, in which different powers of the imagination and understanding act in turn, along with the *Sensus Communis* - not itself a power, but an aspect of our aesthetic response, and our expression of it.

        ::

            Subject.attend()                          the 'Subject loop': invokes the faculties in turn
                Imagination.synthesise()              gathers a cycle’s pulses (across all senses)
                    PulseSynthesiser.apprehend()      detects/confirms discrete Pulse events
                Understanding.judge()                 evaluates Imagination.pulses against registered rules
                    Periodicity.apply_rule()          tests pulses for regularity, updates confidence
                    Unison.apply_rule()               tests whether two confirmed modes align
                Understanding.anticipate()            publishes active Schemas from rules
                    Periodicity.make_schema()         projects a rule into a Schema
                    Unison.make_schema()              projects a cross-modal rule into a Schema
                SensusCommunis.communicate()          expresses internal states via display and radio

    ..  heading:: Synthesis in the imagination

    ..  step:: imagination-synthesise-first-cycle ``Imagination.synthesise()``
        :symbol: Imagination.synthesise
        :end-at-first: self.pulses.append(pulse)
        :emphasize-lines: 10

        The first time round there will be no active :ref:`Schemas <schema>` from the understanding, so we take a simple path through the code.

        For each mode for which it's receiving impressions, ``synthesise()`` will send the sensory datum to :ref:`PulseSynthesiser.apprehend() <apprehend>`.

    ..  step:: pulse-synthesiser-apprehend-baseline ``PulseSynthesiser.apprehend()``
        :symbol: PulseSynthesiser.apprehend
        :end-at: threshold = max(eff_floor, self.k * self.deviation)
        :emphasize-lines: 3-6, 13-14, 20

        On the very first impression, there is no prior history to compare against, so ``apprehend()`` seeds the running ``mean`` and ``last_time`` and returns ``None``.

        With each subsequent impression, the running ``mean`` and ``deviation`` adapt to the recent signal. Because no ``Schema`` is active yet (``gain`` is ``0.0``), ``eff_floor`` and ``eff_min_impulse`` stay at their unrelaxed defaults when computing ``threshold``.

    ..  step:: pulse-synthesiser-apprehend-detect Detecting a potential ``Pulse``
        :symbol: PulseSynthesiser.apprehend
        :start-at: # if not already in a pulse
        :end-at: return None
        :emphasize-lines: 3-4

        When not already tracking a pulse, a rise above ``mean + threshold`` marks the start of a *potential* pulse (``in_pulse = True``), recording its starting time and initial peak.

    ..  step:: pulse-synthesiser-apprehend-confirm Confirming a ``Pulse``
        :symbol: PulseSynthesiser.apprehend
        :start-at:  # we're now tracking a pulse or a potential pulse
        :end-at: return pulse
        :emphasize-lines: 9-10, 12, 14-15

        If we're ``in_pulse`` from a previous cycle, ``impulse`` accumulates and ``peak`` tracks the highest point.

        If enough ``impulse`` has accumulated and the signal has dropped sufficiently from its peak (or drops near baseline), the candidate is confirmed (``emitted = True``, and a ``Pulse`` object is created).

        Once the signal settles back toward baseline, ``in_pulse`` and ``emitted`` reset so the synthesiser is ready for the next pulse.

        Let's assume now that we have confirmed our first pulse. ``apprehend()`` returns the ``Pulse`` to :step:`Imagination.synthesise() <imagination-synthesise-first-cycle>`, which appends it to ``Imagination.pulses``, and hands control back to the subject loop. And then it's the turn of the understanding.

    ..  heading:: Recording the first pulse

    ..  step:: understanding-judge-apply-first-pulse ``Understanding.judge()``
        :symbol: Understanding.judge
        :emphasize-lines: 9, 13

        ``Understanding.judge()`` uses ``Periodicity.apply_rule()`` and ``Unison.apply_rule()`` to evaluate the pulses in ``Imagination.pulses``.

    ..  step:: periodicity-apply-rule ``Periodicity.apply_rule()``
        :symbol: Periodicity.apply_rule
        :emphasize-lines: 4-6
        :end-at-first: return

        We've only recorded the first ``Pulse`` so far. The rule has no earlier pulse to measure an interval against. So ``apply_rule()`` copies the pulse's peak time from the imagination into the understanding's rule (``self.last_time``) and returns back through :step:`judge() <understanding-judge-apply-first-pulse>` and :step:`attend() <subject-loop-first-cycle>`.

        Because there are no active schemas to work with, the subsequent calls to ``Understanding.anticipate()`` and ``SensusCommunis.communicate()`` have nothing to do, so we yield back to the :step:`world loop <world-loop>`, which triggers another cycle of the :step:`subject loop <subject-loop>`.

        This will continue until the imagination has picked up a second pulse.

    ..  heading:: Recording the second pulse

    ..  step:: periodicity-apply-rule-second-pulse ``Periodicity.apply_rule()``
        :symbol: Periodicity.apply_rule
        :start-at: # there was a previous pulse
        :end-at-first: self.confidence = 0
        :emphasize-lines: 3, 7, 12-13

        Let's assume that after further iterations of the subject loop that the imagination has picked up a second pulse.

        If there is a meaningful interval between them, and it's within bounds, we'll set ``interval`` on the rule.

        Then we return through ``judge()`` to the subject loop again.

    ..  step:: understanding-anticipate ``Understanding.anticipate()``
        :symbol: Understanding.anticipate
        :end-at-first: schema = rule.make_schema()

        The subject loop next invokes ``Understanding.anticipate()``. ``anticipate()`` projects forward to shape apprehension of future events through schemas derived from the understanding's rules.

        It loops over the rules per mode; now it will call ``Periodicity.make_schema()``:

    ..  step:: periodicity-make-schema ``Periodicity.make_schema()``
        :symbol: Periodicity.make_schema
        :emphasize-lines: 6-14

        Now ``Periodicity`` has an interval to refer to, it can express its rule in a schema that it returns to the understanding.

    ..  step:: understanding-anticipate-with-schema ``Understanding.anticipate()``
        :symbol: Understanding.anticipate
        :start-at-first: if schema is not None
        :end-at: self.schemas[mode] = schema

        ``anticipate()`` receives the schema and places it in ``Understanding.schemas``.

    ..  heading:: Confidence

    ..  step:: periodicity-apply-rule-confidence ``apply_rule()``
        :symbol: Periodicity.apply_rule
        :start-at: # expectation was established
        :end-at-first: return
        :emphasize-lines: 8-9

        As the subject loop continues, let's assume that a third beat occurs. ``apply_rule()`` will increment ``confidence`` (which started out at 0), because it's starting to look like this might be a pattern, and with that we return all the way to the subject loop again.

    ..  step:: expression-confidence ``Expression.draw()``
        :symbol: Expression.draw
        :end-at-first: CONFIDENCE_BRIGHTNESS
        :dim-lines: 2-6, 11-29

        Via ``SensusCommunis.communicate()``, ``Expression.draw()`` is called by the subject loop each cycle, but now for the very first time it has something to do, lighting up the bottom pixel of that sense's confidence column on the display.

        As confidence grows, more dots in the column will light up.

    ..  step:: imagination-synthesise-confidence ``Imagination.synthesise()``
        :symbol: Imagination.synthesise
        :start-at-first: else
        :end-at: pulse = synthesiser.apprehend(impressions[mode], schema=schema)
        :emphasize-lines: 14

        Now that ``confidence == 1``, "shareable schemas" become possible. A shareable schema is one that we have confidence in, and that can be used to influence apprehension to pick up less distinct or well-timed pulses in a different sensory mode. In other words, as we become aware of a regular beat in one sense it becomes easier to detect it in another.

    ..  step:: pulsesynthesiser-apprehend-sensitivity ``apprehension()`` sensitivity
        :symbol: PulseSynthesiser.apprehend
        :start-at:  gain = schema.gain()
        :end-at-first: eff_min_impulse

        The schema can influence apprehension by increasing its sensitivity to a weak pulse within the expected time period. As ``confidence`` climbs, this influence strengthens.

    ..  step:: pulsesynthesiser-apprehend-timing ``apprehension()`` timing
        :symbol: PulseSynthesiser.apprehend
        :start-at:  peak_time = (
        :end-at-first: )

        The pulse isn't perfectly on time, but it's within acceptable limits. Rather than allowing it to introduce a distortion, instead we effectively pull its peak to where it "should" have been; this influence strengthens as we gain confidence.

    ..  step:: imagination-synthesise-fill-missing ``Imagination.synthesise()``
        :symbol: Imagination.synthesise
        :start-at-first: if (
        :emphasize-lines: 8

        Now we are back in ``synthesise()``, with a pulse to return, and can continue building confidence in successive cycles.

Not covered in this walk-through
================================

As noted, this walk-through isn't exhaustive. Some things it doesn't cover:

* **Pleasure**: as confidence builds, the understanding will produce a schema with ``confidence = 5``, triggering an expression of pleasure on the display.

* **'InterModal' agreement**: ``Unison`` is another rule, that looks for matches of tempo and phase between ``"motion"`` and ``"sound"``.

* **Expression by radio**: once a sense reaches ``PLEASURE_CONFIDENCE``, ``SensusCommunis`` broadcasts its tempo (in BPM) over ``radio`` and listens for other micro:bits, and responds pleasurably when its own experiences agree with those of others.

* **Covering missed beats**: once confidence >=5, Imagination can supply a single imagined pulse when a beat is missed.
