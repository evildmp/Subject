==========================================
Subject of experience, in MicroPython
==========================================

Many people say they like computers, but then **it turns out that they never do anything nice for their computers**. They just like what the computers can do for them, which is not the same thing at all.

`Subject <https://github.com/evildmp/Subject>`_ does better. It provides a computer with an experience it will actually enjoy; specifically, the experience of *beauty* - aesthetic pleasure.

Aesthetic pleasure for computers
==================================

According to Immanuel Kant the pleasure we experience in beauty arises from the *harmonious free play of the faculties of the imagination and the understanding*.

Subject is a way for a computer to experience the same pleasure. It models the Kantian faculties, and therefore the subject of experience, in `MicroPython <https://micropython.org>`_, running on a `micro:bit <https://microbit.org>`_ (price: about £18).

In this documentation
=====================

..  domain:: Contents

    ..  slice:: Introduction

        :doc:`Try it <try-it>`

    ..  slice:: Technical detail

        :doc:`Key structures <structures>`
        :doc:`Step-by-step walkthrough <walkthrough>`

    ..  slice:: Metaphysics of experience

        :doc:`Kant <kant>`
        :doc:`model`

    ..  slice:: The project

        :doc:`development`


..  container:: image-row

    ..  figure:: /images/kant.jpg
        :alt: Portrait of Immanuel Kant

        Immanuel Kant, 1724---1804

    ..  figure:: /images/microbit-sensus-communis.gif
        :alt: A micro:bit expresses its pleasure in the experience of beauty by flashing its lights

        micro:bit, 2016---present

===============

``subject.py`` contains the program. However, it's too big to fit on a micro:bit, so `a smaller version stripped of comments is also provided <https://github.com/evildmp/Subject/blob/main/build/subject.py>`_.

``build.py`` will create the stripped version from the original.


.. toctree::
   :maxdepth: 1
   :hidden:

   Home <self>
   try-it
   kant
   model
   walkthrough
   structures
   development

* `Subject on GitHub <https://github.com/evildmp/Subject>`_
* `My website <https://vurt.eu/>`_
