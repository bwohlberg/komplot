Installing KomPlot
==================

From PyPI
---------

The simplest way to install the most recent release of KomPlot from
`PyPI <https://pypi.python.org/pypi/komplot/>`_ is
::

   pip install komplot

which will install KomPlot and its primary dependencies. If the additional
dependencies for the example scripts are also desired, it can instead be
installed using
::

   pip install komplot[examples]

The help display for the interactive features of a figure (see the help
display section of the :doc:`overview`) is provided by the `mpl-help
<https://github.com/bwohlberg/mpl-help>`__ package, which is an optional
dependency since it is not available for all of the package managers via
which KomPlot may be installed. It may be installed together with KomPlot
using
::

   pip install komplot[help]

or on its own, at any time, using
::

   pip install mpl-help


From GitHub
-----------

The development version of KomPlot can be installed from the `GitHub repo
<https://github.com/bwohlberg/komplot>`__ using

::

   pip install git+https://github.com/bwohlberg/komplot
