=====================
KomPlot Release Notes
=====================


Version 0.0.6   (xxxx-xx-xx)
----------------------------

• No changes yet


Version 0.0.5   (2026-12-21)
----------------------------

• Add test suite.
• Add function ``subplots``, a drop-in replacement for
  ``matplotlib.pyplot.subplots`` that can reserve space for colorbars and
  volume slice sliders within the layout of the figure, via parameters
  ``cbar`` and ``slider``, instead of taking it from the axes of the plots
  themselves.
• A colorbar is now displayed by default by a plot in an axes for which space
  has been reserved, i.e. the ``show_cbar`` parameter of ``imview`` and
  ``volview`` now defaults to ``None``.
• The invisible colorbar created by passing ``show_cbar=None`` to ``imview``
  or ``volview``, which was the previous mechanism for maintaining the
  alignment of the plots of a figure, has been removed in favour of reserved
  space, together with the ``cbar_visible`` attribute of a plot with a
  colorbar.
• Add help for the interactive features of a figure, displayed and hidden by
  pressing the ``?`` key within it, and also by new function ``show_help``,
  each class of which a plot is composed describing the features that it
  provides via a new ``help_section`` method. The display is provided by the
  ``mpl-help`` package, which is a new optional dependency, installable via
  the new "help" extra.
• Add method ``status`` to the plot classes, reporting the state of the
  interactive features of a plot as a dict.
• Add support for registration of callback functions that are called when the
  left mouse button is pressed within a plot, over the data displayed in it,
  via new methods ``connect_click`` and ``disconnect_click`` of a new feature
  mixin class ``ClickMixin``, each callback being called with the location of
  the click as a new ``ClickLocation`` class.
• Major restructuring of the class hierarchy: each plot type is now a single
  class, combining plot state, construction, and event handling, composed from
  a common base class ``Plot`` and feature mixin classes (``ZoomMixin``,
  ``ColorbarMixin``, ``ImageMixin``, ``SliceMixin``, and ``ClickMixin``).
• Add functions ``share_cmap``, ``share_slice``, ``unshare_cmap``, and
  ``unshare_slice``, supporting sharing of colormap range and volume slice
  index between any number of plots, in the same or in different figures, the
  plots sharing a property forming a ``ShareGroup``. They
  replace methods ``set_cmap_share`` and ``set_slice_share`` of
  ``FigureEventManager``, which have been deprecated.
• Add functions ``plots`` and ``plot_for_axes``, replacing method
  ``get_axevman_for_axes`` of ``FigureEventManager``, which has been
  deprecated.
• The volume slice displayed by a volume view is now specified via the
  ``slice_index`` property.
• The API deprecated by the restructuring remains usable until version 0.0.7,
  each deprecated name emitting a ``DeprecationWarning`` and being translated
  into the corresponding part of the current API.
• Interactive adjustment of the colormap range is now bounded by the range of
  the displayed data rather than by the initial colormap range, the bounds
  being available as the ``vmin_bound`` and ``vmax_bound`` attributes of a
  plot with a colorbar.
• Each interactive shift of a colormap limit is now a fraction ``cmap_delta``
  of the current colormap range rather than of the initial range, so that the
  number of shifts required to traverse a range does not depend on its size.
• Fix bug in handling of log scale properties of ``plot`` function. Log scale
  properties of the ``plot`` and ``contour`` functions are now specified by
  passing a dict of keyword arguments as parameter ``xlog`` or ``ylog``.
• Fix bug in handling of ``cmap_delta`` parameter of image and volume views.
• Fix bugs in interactive colormap range adjustment: the adjustment failed for
  a plot with colormap limits determined by matplotlib autoscaling of an array
  of integer type, and a mouse scroll event in an invisible colorbar raised an
  exception instead of being ignored.
• The package now includes a ``py.typed`` marker, so that the annotations of
  its public API are used by a type checker run on code that imports it.
• Increase minimum supported Python version to 3.11.

..
   The entries above are the record of the deprecation of the API replaced in
   this version, and remain when that API is removed, which requires an entry
   of its own. The full set of changes required to remove it is the list in the
   docstring of ``komplot/_deprecated.py``.


Version 0.0.4   (2026-10-29)
----------------------------

• Fix bug in ``plot`` function return value discard mechanism.


Version 0.0.3   (2026-05-31)
----------------------------

• Fix bug in event handling.


Version 0.0.2   (2026-05-28)
----------------------------

• Bug and typing fixes.
• Add some ``matplotlib`` imports accessible from top-level package.


Version 0.0.1   (2025-07-04)
----------------------------

• Initial release.
