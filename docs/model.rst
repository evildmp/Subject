=======================================
The micro:bit's model of experience
=======================================

You can read this in parallel with :doc:`kant`, which has the same structure.

If we can model Kant's account of the experience of beauty in MicroPython, it should be possible for a computer to enjoy the same experience, and that seems only fair.

Model of the subject and its faculties
======================================

.. _micropython-subject:

The subject
--------------------------------

* :ref:`the subject in Kant <kant-subject>`

The ``__main__`` entry-point creates an instance of ``Subject`` - our subject of experience that is about to come into being::

    subject = Subject()

When it's initialised, it acquires sensibility, imagination and understanding, also modelled as instances of classes representing those faculties; *sensus communis* is modelled too::

    class Subject:

        def __init__(self):
            self.sensibility = Sensibility(self)
            self.imagination = Imagination(self)
            self.understanding = Understanding(self)
            self.sensus_communis = SensusCommunis(self)

(Very appropriately for working on a model of Kant's metaphysics of the self, following Python conventions means we're using ``self`` to refer to the subject.)

As in Kant, what's important about the faculties is not what they *are* - what kind of entity - but what they *do*: these faculties are capacities or powers.

.. _micropython-sensibility:

Sensibility
-----------

* :ref:`sensibility in Kant <kant-sensibility>`

``Sensibility`` implies a ``Manifold`` of impressions::

    class Sensibility:

        def __init__(self, subject):
            self.manifold = Manifold()

The ``Manifold`` contains the impressions that are present to the subject at any given moment, and that (as Hume said) "succeed each other with an inconceivable rapidity, and are in a perpetual flux and movement".

You'll notice in the code that ``Sensibility``'s ``__init__()`` sets up a ``LowPassFilter`` on each of the three modes of sensibility that it has available to it (motion, sound, light). This is perfectly legitimate: the micro:bit's sensors would otherwise be too noisy and it's an analogue of the way that our own sensory organs smooth and filter their inputs.

.. _time-not-a-property:

Time is always present in sensibility. In fact in the model, time is *literally* a property of ``Sensibility``:

..  code-block:: python

    @property
    def time(self):
        """Current time in milliseconds; time is the form of sensibility."""
        return time.ticks_ms()

Sadly however although this is sometimes how Kant is understood, it's not correct. Time is a pure a priori form of sensibility - a necessary condition of all appearances. But, just as in Kant, we don't *discover* that experience is in time, we are able to say that it will necessarily be so, even before experience starts for the subject. So impressions are in time; they must be, it's part of their form::

    Impression = namedtuple("Impression", ("mode", "time", "magnitude"))

.. _micropython-imagination:

The imagination
---------------

* :ref:`imagination in Kant <kant-imagination>`

The imagination is more complex. Sensibility is passive, but the imagination actively synthesises representations, out of sensory impressions.

The only kind of event that the micro:bit's imagination can synthesise is simple event, a pulse. It is a very simple computer.

Whether these are pulses of motion, sound or light, their form is similar, even if the content is entirely different.

For each mode of sensibility, the imagination makes use of the generic ``PulseSynthesiser`` class::

    class Imagination:

        def __init__(self, subject):
            self.pulse_synthesisers = {
                "sound": PulseSynthesiser(),
                "motion": PulseSynthesiser(),
                "light": PulseSynthesiser(),
            }

A ``PulseSynthesiser`` gives us events in time. The most recent events are represented distinctly, and older ones disappear out of the "present moment".

.. _micropython-understanding:

The understanding
-----------------

* :ref:`understanding in Kant <kant-understanding>`

The ``Imagination`` gives us representations as events in time; the ``Understanding`` brings them under a rule. The only rules available so far are ``Periodicity``, in which pulses can be recognised as a regular series, and ``Unison``, which recognises periodicity across senses.

``Understanding.judge()`` applies the rules to the representations in the imagination. That allows it to recognise the series *as a series* (periodicity), and to recognise that the same form of periodicity occurs across senses (unison). These are the only concepts or rules it has, and represent all the micro:bit can recognise - whereas our own cognition is so powerful that it is able to recognise every possible fact of the world.

Still, it's enough; though reduced to the most elemental simplicity, it means that the micro:bit has a world, and can ascertain facts in it, and have objective experience of it.

.. _micropython-beauty:

The experience of beauty
========================

* :ref:`beauty in Kant <kant-beauty>`

The purpose of this project however is not to pursue artificial cognition, but to allow a computer to have an experience of beauty. Along with its sensors, its ``Sensibility``, ``Imagination`` and ``Understanding`` and their powers will be at work: not attempting to make judgements of truth about its world and environment, but reflective judgements about the form to be discovered in experience.

.. _micropython-free-play:

The harmonious free play of the faculties
-----------------------------------------

* :ref:`free play in Kant <kant-free-play>`

So, in beauty, the propositional content of experience drops out. We are concerned only with *form*. The very simple forms that the micro:bit is able to recognise are ``Periodicity``, regularity in time, and ``Unison``, cross-sense periodicity.

It's able to do that because it has the power ``judge()`` according to a rule, and thus to also ``anticipate()`` the next pulse, *according to the same rule*.

``Understanding.anticipate()`` projects the rule forward into the future through a ``Schema``, into the imagination. It proposes the next pulse before it occurs, and an act of the productive imagination holds a representation of that not-yet-existent event.

In this way the rule is expressed in the actual series of events, but also in the imagination's *represented* series of events. In line with our own experience of formal patterns acquired through the senses, the ``Schema`` allows the imagination to fill in gaps or even "correct" what we actually apprehend, based on the rule at work.

Of course the harmonious free play of the faculties is very simple in the case of the micro:bit, and barely amounts to more than a simple agreement. Still, the model holds. What the ``Imagination`` apprehends conforms freely with the lawfulness of the ``Understanding`` (when the predictions according to the rule are fulfilled) and thus the pleasure of beauty.

.. _micropython-sensus-communis:

*Sensus communis*
-----------------

* :ref:`sensus communis in Kant <kant-sensus-communis>`

For the micro:bit, the pleasure is expressed as *confidence*, that grows as successive successful predictions are achieved.

A ``SensusCommunis`` class takes care of that. ``confidence`` is shown growing on the micro:bit's display, and after continued predictive success, it ventures to express its own prediction in anticipation.

It also expresses its own state to other micro:bits, and is receptive to theirs, over the built-in radio.
