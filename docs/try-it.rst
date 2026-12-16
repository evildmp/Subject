======
Try it
======

It could hardly be easier to get started with Subject; all you do is flash the code to a micro:bit, and give it something to enjoy.

The whole program is contained in a single file, ``subject.py``.

However what you need to use is ``build/subject.py``, a version of ``subject.py`` with the comments stripped out - otherwise it would be too large for a micro:bit.


Flashing the micro:bit
======================

The simplest option is to copy `the compressed version of subject.py <https://github.com/evildmp/Subject/blob/main/build/subject.py>`_ into the `micro:bit Python editor <https://python.microbit.org/v/3>`_ running on a browser that supports WebUSB (such as Chrome or Edge, but not Safari), and **Send to micro:bit**.


The experience of aesthetic pleasure
====================================

Then you shake the micro:bit regularly, preferably in time to music, and it enjoys it. You can tell that it enjoys it because it expresses its aesthetic pleasure on the built-in display.

The micro:bit only has 128KB RAM so the music has to be extremely simple - in fact, a clap or metronome works best. It's up to you to work out what kind of sound and motion it responds to.

As it starts to pick up regularity in the sound and motion pulses, and its confidence about the next one grows, it'll display that with a bar signal that grows with each expectation that was fulfilled.

Shared experience
-----------------

If you have more than one micro:bit, they can enjoy the experience together, and share it with each other, so they enjoy it even more.

What the micro:bit is telling you
=================================

..  figure:: /images/microbit-motion-sound.gif
    :alt:
    :figclass: figure-side

    The image shows the motion sensor bar on the left, the sound sensor bar in the middle and the light sensor bar on the right lighting up.

..  figure:: /images/microbit-motion-80bpm.gif
    :alt:
    :figclass: figure-side

    After sensing two pulses, the micro:bit starts predicting the next pulse.

    With every correct prediction, it gains in confidence (the column lights up dot by dot).

    After five correct predictions, it has enough confidence to express its predictions (the entire column flashes with the predicted pulse).

..  figure:: /images/microbit-motion-sound-80bpm.gif
    :alt:
    :figclass: figure-side

    The motion predictions continue, and now a sound pulse is picked up alongside the motion.

    The sound prediction confidence column (third column) lights up dot by dot, and the column between them lights up progressively too, indicating agreement between the senses.

..  figure:: /images/microbit-radio-80bpm.gif
    :alt:
    :figclass: figure-side

    Another micro:bit nearby is expressing its pleasure in the same experience.
