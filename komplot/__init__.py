# -*- coding: utf-8 -*-
# Copyright (C) 2024-2026 by Brendt Wohlberg <brendt@ieee.org>
# All rights reserved. BSD 3-clause License.
# This file is part of the komplot package. Details of the copyright
# and user license can be found in the 'LICENSE.txt' file distributed
# with the package.

"""Convenient plotting functions with interactive features.

Alternative high-level interface to selected :mod:`matplotlib`
plotting functions.
"""

import sys
from importlib.metadata import PackageNotFoundError, version

# Required only by the deprecated API support at the end of this file; delete
# with it (step 2 of the list in the docstring of komplot/_deprecated.py).
from typing import Any

from matplotlib import cm, colors, gridspec, rcParams, ticker
from matplotlib.pyplot import figure, gca, gcf, savefig, subplot

# isort: off

from ._contour import contour, ContourPlot
from ._imview import imview, ImageView, ImageMixin
from ._volview import volview, VolumeView
from ._plot import plot, LinePlot
from ._surface import surface, SurfacePlot
from ._layout import subplots
from ._event import (
    figure_event_manager,
    FigureEventManager,
    plots,
    plot_for_axes,
    show_help,
)
from ._state import (
    Plot,
    ZoomMixin,
    ColorbarMixin,
    SliceMixin,
    ClickMixin,
    ClickLocation,
)
from ._share import (
    ShareGroup,
    share_cmap,
    share_slice,
    unshare_cmap,
    unshare_slice,
)
from ._misc import close
from ._ipython import (
    config_notebook_plotting,
    set_ipython_plot_backend,
    set_notebook_plot_backend,
)
from ._version import local_version_label

_public_version = "0.0.5rc1"


def _package_version():
    return _public_version + local_version_label(_public_version)


def _installed_version():
    try:
        ver = version("komplot")
    except PackageNotFoundError:
        ver = _package_version()
    return ver


__version__ = _installed_version()


__all__ = [
    "contour",
    "imview",
    "plot",
    "surface",
    "volview",
    "subplots",
    "close",
    "ContourPlot",
    "ImageView",
    "LinePlot",
    "SurfacePlot",
    "VolumeView",
    "Plot",
    "ZoomMixin",
    "ColorbarMixin",
    "ImageMixin",
    "SliceMixin",
    "ClickMixin",
    "ClickLocation",
    "share_cmap",
    "share_slice",
    "unshare_cmap",
    "unshare_slice",
    "ShareGroup",
    "plots",
    "plot_for_axes",
    "show_help",
    "figure_event_manager",
    "FigureEventManager",
    "set_ipython_plot_backend",
    "set_notebook_plot_backend",
    "config_notebook_plotting",
]


# Imported items in __all__ appear to originate in top-level module
for name in __all__:
    getattr(sys.modules[__name__], name).__module__ = __name__


# Construct no-return-value versions of main plotting functions
def _discard_return(func, name):
    def wrapper(*args, **kwargs):
        func(*args, **kwargs)

    wrapper.__name__ = name
    wrapper.__qualname__ = name
    if hasattr(func, "__annotations__"):
        wrapper.__annotations__ = func.__annotations__.copy()
        del wrapper.__annotations__["return"]
    if hasattr(func, "__type_params__"):
        wrapper.__type_params__ = func.__type_params__
    docs = func.__doc__.split("\n")
    wrapper.__doc__ = docs[0] + "\n" + f"""
    This version of :func:`{func.__name__}` discards the return value, for use in
    Jupyter notebooks where the return value is not needed, and which would clutter
    the following output cell.
    """
    return wrapper


for func in (plot, contour, surface, imview, volview):
    name = func.__name__ + "_"
    setattr(sys.modules[__name__], name, _discard_return(func, name))
del func


# Compatibility support for the API deprecated in version 0.0.5, to be removed in
# the version specified by komplot._deprecated.REMOVED_IN. Completing the
# deprecation requires deleting the remainder of this file and the typing import
# at the head of it, together with the module imported here and its tests: the
# full list is the docstring of komplot/_deprecated.py.
from . import _deprecated

_deprecated.install()


def __getattr__(name: str) -> Any:
    """Get a deprecated attribute of the package, warning that it is deprecated."""
    return _deprecated.deprecated_attribute(name)
