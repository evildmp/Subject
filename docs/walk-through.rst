===================
Walk-through
===================

This walk-through is intended to provide orientation in the code, rather than an exhaustive enumeration of every real-world step.

Naturally the code loops, and on successive passes through the same logic under different conditions, the explanations provided will become less detailed, and some intermediate steps will be taken as read. All the same, it does walk through starting from the very beginning, until reaching a kind of meaningful end-point of success.

..  walk-through:: ../subject.py

    ..  heading:: Set up

    ..  step:: data Basic data structures in sensibility and imagination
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
        :end-at: self.sensus_communis = SensusCommunis(self)
        :emphasize-lines: 5-7, 9

        The subject is created along with its powers, i.e. the faculties. It also sets up ``SensusCommunis`` - not a faculty itself, but the subject's capacity to share and articulate a world of common experience.

    ..  step:: sensibility ``Sensibility``
        :symbol: Sensibility
        :end-at-first: LIGHT_METER_MAX

        ``Sensibility``' has a physical aspect, in the characteristics of the body that determine possible magnitudes and limits of experience.

    ..  step:: sensibility-init ``Sensibility.__init__()``
        :symbol: Sensibility.__init__
        :end-at: self.manifold = self.Manifold()
        :emphasize-lines: 3

        ``Sensibility``'s ``__init__()`` creates a ``Manifold`` instance in which impressions will be received. ``Manifold.impressions`` is a dictionary; when populated it will contain a key for each sense and a corresponding :ref:`impression` as its value.

    ..  step:: filters ``Sensibility.filters``
        :symbol: Sensibility
        :start-at: # The filters represent
        :end-at-first: }
        :emphasize-lines: 3-5

        Filters are then created on ``Sensibility``, one for each sensory mode.

        Each filter provides smoothing of sensory signals at the organic level.

    ..  step:: sensibility-time ``Sensibility.time``
        :symbol: Sensibility
        :start-at: @property
        :end-at: return time.ticks_ms()

        ``time`` in the Python code is literally a property of ``Sensibility``. There is a nuance here: :ref:`it's not correct to describe time as a property of sensibility <time-not-a-property>` in Kant's metaphysics.

    ..  step:: imagination ``Imagination``
        :symbol: Imagination
        :end-at: }
        :emphasize-lines: 13-15

        Next, ``Subject`` creates its ``Imagination``, which sets up a :ref:`pulsesynthesiser` for each sensory mode.

        At present, we only admit of one kind of event: :ref:`pulse`. Each ``PulseSynthesiser`` is there to apprehend discrete events in that sense's stream of impressions, calibrated to the character of the sensor.

        :ref:`More about PulseSynthesisers <pulsesynthesiser>`.

    ..  step:: understanding ``Understanding``
        :symbol: Understanding
        :end-before-first: self.schemas = {}
        :emphasize-lines: 9-11

        ``Understanding`` is created next, with a rule for each sensory mode.

        A rule recognises a certain kind of formal pattern. ``Periodicity`` and ``Unison`` are currently the only rules we have, though any future rules will share the same shape.

        All rules are subclasses of ``Rule``.

    ..  step:: sensuscommunis ``SensusCommunis``
        :symbol: SensusCommunis
        :end-at: INTERMODAL_COLUMNS =

        As the subject’s capacity to express its own experience, and be receptive to that of others, ``SensusCommunis`` communicates the internal states and judgements of the subject.

        It uses the built-in 5×5 display (one column per sense for confidence and predictions of periodicity, and one for unison) and over radio.

        First it defines various constants describing values related to physical expressivity.

    ..  step:: sensuscommunis-init ``SensusCommunis.__init__()``
        :symbol: SensusCommunis.__init__
        :emphasize-lines: 4-10, 12-17, 19-24

        ``SensusCommunis`` entails having a memory of what has been expressed and heard in time.


    ..  heading:: The world begins

    ..  step:: subject-loop The "subject loop" generator
        :start-at: self.active = self.attend()
        :end-at: yield
        :emphasize-lines: 1, 6-12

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
        :symbol: Sensibility.Manifold.update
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
        :end-at: threshold = max(effective_floor, self.k * self.deviation)
        :emphasize-lines: 3-6, 13-14, 18-19

        On the very first impression, there is no prior history to compare against, so ``apprehend()`` seeds the running ``mean`` and ``last_time`` and returns ``None``.

        With each subsequent impression, the running ``mean`` and ``deviation`` adapt to the recent signal. Because no ``Schema`` is active yet (``gain`` is ``0.0``), ``effective_floor`` and ``effective_min_impulse`` stay at their unrelaxed defaults when computing ``threshold``.

    ..  step:: pulse-synthesiser-apprehend-detect Detecting a potential ``Pulse``
        :symbol: PulseSynthesiser.apprehend
        :start-at: # if not already in a pulse
        :end-at: return None
        :emphasize-lines: 4-5

        When not already tracking a pulse, a rise above ``mean + threshold`` marks the start of a *potential* pulse (``in_pulse = True``), recording its starting time and initial peak.

        Over the next three steps, we'll follow the lifecycle of a pulse over multiple cycles of the subject loop.

    ..  step:: pulse-synthesiser-apprehend-track Tracking a potential ``Pulse``
        :symbol: PulseSynthesiser.apprehend
        :start-at:  # we're now tracking a pulse or a potential pulse
        :end-at: self.peak_time = time
        :emphasize-lines: 2, 5-7

        While we're ``in_pulse`` and the signal is still rising, ``impulse`` accumulates and ``peak`` tracks the highest point.

    ..  step:: pulse-synthesiser-apprehend-confirm Confirming a ``Pulse``
        :symbol: PulseSynthesiser.apprehend
        :start-at: # if impulse is big enough
        :end-at: pulse = Pulse(impression.mode, self.start_time, peak_time, self.peak)
        :emphasize-lines: 2-5, 12

        Once the signal drops sufficiently from its peak (or drops near baseline) with enough accumulated ``impulse``, the candidate is confirmed (``emitted = True``). A ``Pulse`` object is created (that will be returned in each cycle).

    ..  step:: pulse-synthesiser-apprehend-reset The end of the ``Pulse``
        :symbol: PulseSynthesiser.apprehend
        :start-at: if x - self.mean < 0.5 * threshold:
        :end-at: return pulse

        Once the signal settles back toward baseline, ``in_pulse`` and ``emitted`` reset so the synthesiser is ready for the next pulse.

        ``apprehend()`` returns the ``Pulse`` to :step:`Imagination.synthesise() <imagination-synthesise-first-cycle>`, which appends it to ``Imagination.pulses`` and hands control back to the subject loop—and next, the understanding.

    ..  heading:: Recording the first pulse

    ..  step:: understanding-judge-apply-first-pulse ``Understanding.judge()``
        :symbol: Understanding.judge
        :emphasize-lines: 9, 13

        ``Understanding.judge()`` uses:

        * ``Periodicity.apply_rule()``
        * ``Unison.apply_rule()``

        to evaluate the pulses in ``Imagination.pulses``. For simplicity we will only consider ``Periodicity`` in this walk-through.

    ..  step:: periodicity-apply-rule ``Periodicity.apply_rule()``
        :symbol: Periodicity.apply_rule
        :emphasize-lines: 4-6
        :end-at-first: return

        We've only recorded the first ``Pulse`` so far. The rule has no earlier pulse to measure an interval against. So ``apply_rule()`` copies the pulse's peak time from the imagination into the understanding's rule (``self.last_time``) and returns back through :step:`judge() <understanding-judge-apply-first-pulse>` and :step:`attend() <subject-loop-first-cycle>`.

        Because there are no active schemas to work with, the subsequent calls to ``Understanding.anticipate()`` and ``SensusCommunis.communicate()`` have nothing significant to do, so we yield back to the :step:`world loop <world-loop>`, which triggers another cycle of the :step:`subject loop <subject-loop>`.

        This will continue until the imagination has picked up a second pulse.

    ..  heading:: Recording the second pulse

    ..  step:: periodicity-apply-rule-second-pulse ``Periodicity.apply_rule()``
        :symbol: Periodicity.apply_rule
        :start-at: # there was a previous pulse
        :end-before: # expectation was
        :emphasize-lines: 4-6, 8-12, 17-21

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

        As the subject loop continues, let's assume that a third beat occurs. ``apply_rule()`` will increment ``confidence`` (which started out at 0), because it's starting to look like this might be a pattern, and with that we return all the way to the subject loop again.

    ..  step:: expression-confidence ``SensusCommunis.draw()``
        :symbol: SensusCommunis.draw
        :end-at-first: CONFIDENCE_BRIGHTNESS

        Via ``SensusCommunis.communicate()``, ``SensusCommunis.draw()`` is called by the subject loop each cycle. Until now it has only indicated sensor input, but now it can indicate more complex state of the subject, starting by lighting up the bottom pixel of the relevant sense's confidence column on the display.

        As confidence grows, more dots in the column will light up.

    ..  step:: imagination-synthesise-confidence ``Imagination.synthesise()``
        :symbol: Imagination.synthesise
        :start-at-first: else
        :end-at: pulse = synthesiser.apprehend(impressions[mode], schema=schema)

        Now that ``confidence == 1``, "shareable schemas" become possible. A shareable schema is one that we have confidence in, and that can be used to influence apprehension to pick up less distinct or well-timed pulses in a different sensory mode.

        In other words, as we become aware of a regular beat in one sense it becomes easier to detect it in another.

    ..  step:: pulsesynthesiser-apprehend-sensitivity apprehension sensitivity
        :symbol: PulseSynthesiser.apprehend
        :start-at:  # relax sensitivity
        :end-at-first: effective_min_impulse

        The schema can influence apprehension by increasing its sensitivity to a weak pulse within the expected time period. ``gain`` depends on ``confidence``; as ``confidence`` climbs, this influence strengthens.

    ..  step:: pulsesynthesiser-apprehend-timing ``apprehension()`` timing
        :symbol: PulseSynthesiser.apprehend
        :start-at:  # nudge towards
        :end-at-first: )

        Let's say a pulse isn't perfectly on time, but it's within acceptable limits. Rather than allowing it to introduce a distortion, instead we effectively pull its peak to where it "should" have been; this influence strengthens as we gain confidence.

    ..  step:: imagination-synthesise-fill-missing ``Imagination.synthesise()``
        :symbol: Imagination.synthesise
        :start-at-first: if (
        :emphasize-lines: 8-10, 12

        Now we are back in ``synthesise()``, with a pulse to return, and can continue building confidence in successive cycles.

Not covered in this walk-through
================================

As noted, this walk-through isn't exhaustive. Some things it doesn't cover:

* the full story of what is displayed as confidence grows

* the ``Unison`` rule, that looks for matches of tempo and phase between ``"motion"`` and ``"sound"``

* how the micro:bit communicates by radio with other micro:bits about its experiences

* how growing confidence allows the imagination to cover for a missed beat
