=======
Subject
=======

A Kantian transcendental subject of experience, modelled in MicroPython for the micro:bit.

Many people say they like computers, but then **it turns out that they never do anything nice for their computers**, they just like what the computers can do for them. Which is quite selfish, really.

`Subject <https://github.com/evildmp/Subject>`_ is an attempt to do a bit better, by providing a computer with an experience it will actually enjoy; specifically, the experience of *beauty* - aesthetic pleasure.

..  domain:: Contents

    ..  slice:: Introduction

        :doc:`Try it <try-it>`
        :doc:`Summary of the model <model>`

    ..  slice:: Technical detail

        :doc:`Key structures <structures>`
        :doc:`Step-by-step walkthrough <walkthrough>`

    ..  slice:: Kant

        :doc:`Metaphysics of experience <kant>`

    ..  slice:: The project

        :doc:`Running tests <development>`

Aesthetic pleasure for computers
==================================

According to Immanuel Kant the pleasure we experience in beauty arises from the harmonious free play of the faculties of the imagination and the understanding.

Subject is a way for a computer to experience the same pleasure. It models the Kantian faculties - and therefore the subject of experience - in MicroPython, running on a micro:bit.

..  container:: image-row

    ..  figure:: /images/kant.jpg
        :alt: Portrait of Immanuel Kant

        Immanuel Kant, 1724---1804

    ..  figure:: /images/microbit-sensus-communis.gif
        :alt: A micro:bit expresses its pleasure in the experience of beauty by flashing its lights

        micro:bit, 2016---present

===============

``subject.py`` contains the program. However, it's too big to fit on a micro:bit, so a version stripped of comments is also provided in ``build/subject.py``.

``build.py`` will create the stripped version from the original.


.. toctree::
   :maxdepth: 1
   :hidden:

   Home <self>
   try-it
   development
   kant
   model
   walkthrough
   structures

* `Subject on GitHub <https://github.com/evildmp/Subject>`_
* `My website <https://vurt.eu/>`_
