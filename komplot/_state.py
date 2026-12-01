# -*- coding: utf-8 -*-
# Copyright (C) 2024-2026 by Brendt Wohlberg <brendt@ieee.org>
# All rights reserved. BSD 3-clause License.
# This file is part of the komplot package. Details of the copyright
# and user license can be found in the 'LICENSE.txt' file distributed
# with the package.

"""Plot base class and feature mixin classes.

Each plot type is implemented as a class that combines plot state,
construction of the matplotlib artists, and handling of the events
supporting its interactive features. The features themselves are
provided by mixin classes, each of which contributes state,
user-callable methods, and event handlers, so that a plot type declares
the features it supports via its base classes. For example

::

    class VolumeView(
        SliceMixin, ImageMixin, ClickMixin, ColorbarMixin, ZoomMixin, Plot
    ):

declares a plot type supporting slice selection, image display,
callbacks on a cursor click, colormap range adjustment, and axis zoom. Mouse scroll events are offered to the
handlers of each feature in the order in which the mixins are declared,
the first handler that claims the event terminating the dispatch.

This module defines the plot base class and the feature mixins that are
not specific to a single plot type; :class:`.ImageMixin`, which supports
both :class:`.ImageView` and :class:`.VolumeView`, is defined with the
former.
"""

from __future__ import annotations

import warnings
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, Callable, Dict, List, Optional, Tuple, Union

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes
from matplotlib.backend_bases import Event, MouseButton
from matplotlib.colors import Normalize
from matplotlib.figure import Figure
from matplotlib.widgets import Slider
from mpl_help import HelpSection, KeyBinding
from mpl_toolkits.axes_grid1.axes_divider import (
    AxesDivider,  # type: ignore[import-untyped]
)

from ._event import attach_figure_event_manager
from ._layout import RESERVED_NAMES

if TYPE_CHECKING:
    from ._share import ShareGroup


LogScaleType = Union[bool, Dict[str, Any]]

ScrollHandlerType = Callable[[Event], bool]


@dataclass(frozen=True)
class ClickLocation:
    """Location of a cursor click within a plot.

    The location of a click, as passed to each of the callbacks
    registered for a plot via :meth:`.ClickMixin.connect_click`. It is
    assembled from the classes of which the plot is composed, each of
    which contributes the components of the location that it determines,
    so that a plot type displaying slices of a volume reports the
    displayed slice as well as the coordinates within it. It is
    immutable, since the same location is passed to every callback
    registered for the plot.

    Attributes:
        x: Data `x` coordinate of the click.
        y: Data `y` coordinate of the click.
        slice_index: Index of the displayed volume slice, or ``None``
           for a plot that does not display slices of a volume.
    """

    x: float
    y: float
    slice_index: Optional[int] = None


ClickCallbackType = Callable[[ClickLocation], None]


def log_scale_kwargs(log: LogScaleType) -> Optional[Dict[str, Any]]:
    """Convert a log scale specification to axis scale keyword arguments.

    Args:
        log: A bool specifying whether to use a log scale, or a dict of
           keyword arguments for :meth:`~matplotlib.axes.Axes.set_xscale`
           or :meth:`~matplotlib.axes.Axes.set_yscale`, which also
           implies the use of a log scale.

    Returns:
        A dict of axis scale keyword arguments if a log scale is
        required, otherwise ``None``.
    """
    if isinstance(log, dict):
        return log
    return {} if log else None


def data_limits(data: np.ndarray) -> Tuple[float, float]:
    """Get the range of the values of an array.

    Args:
        data: Array for which the range is required.

    Returns:
        A tuple (`min`, `max`) of the minimum and maximum values of
        :code:`data`, ignoring NaN values.
    """
    return float(np.nanmin(data)), float(np.nanmax(data))


def _float_pair(values: Tuple[Any, Any]) -> Tuple[float, float]:
    """Convert a pair of values to a pair of floats.

    Values reported in the status of a plot are converted to float,
    whatever the numeric type with which matplotlib or numpy recorded
    them, so that the status of a plot is independent of the type of the
    data displayed in it, and is readable when it is displayed.

    Args:
        values: Pair of values to convert.

    Returns:
        The values as a tuple of floats.
    """
    return float(values[0]), float(values[1])


def figure_and_axes(
    ax: Optional[Axes],
    figsize: Optional[Tuple[int, int]] = None,
    fignum: Optional[int] = None,
    proj3d: bool = False,
) -> Tuple[Figure, Axes, bool]:
    """Get figure from axes or create new figure and axes.

    Args:
        ax: If ``None`` create a new figure and axes,
            otherwise use the figure associated with
            the specified axes.
        figsize: Specify dimensions of figure to be creaed as a tuple
            (`width`, `height`) in inches.
        fignum: Figure number of figure to be created.
        proj3d: If ``True`` ensure that axes is 3D.

    Returns: A tuple consisting of the figure, axes, and a flag
        indicating whether a new figure was created.
    """
    if ax is None:
        spkw = {"projection": "3d"} if proj3d else {}
        fig, ax = plt.subplots(subplot_kw=spkw, num=fignum, figsize=figsize)
        new_fig = True
    else:
        fig = ax.get_figure()  # type: ignore[assignment]
        assert isinstance(fig, Figure)
        if proj3d:
            # See https://stackoverflow.com/a/43563804
            #     https://stackoverflow.com/a/35221116
            if ax.name != "3d":
                # Space reserved for auxiliary axes belongs to the cell of the
                # gridspec rather than to the axes replaced within it
                reserved = {
                    name: getattr(ax, name)
                    for name in RESERVED_NAMES
                    if hasattr(ax, name)
                }
                ax.remove()
                ax = fig.add_subplot(ax.get_subplotspec(), projection="3d")
                for name, axs in reserved.items():
                    setattr(ax, name, axs)
        new_fig = False
    return fig, ax, new_fig


class Plot:
    """Base class for all plot types.

    Base class for all plot types, providing the figure and axes of the
    plot, registration with the event manager of the figure, and dispatch
    of mouse scroll events to the handlers contributed by feature mixin
    classes.

    Attributes:
        figure: Plot figure.
        axes: Plot axes.
        new_figure: ``True`` if the figure was created for this plot.
        event_manager: Event manager of the plot figure.
    """

    def __init__(self, figure: Figure, axes: Axes, new_figure: bool = False):
        """
        Args:
            figure: Plot figure.
            axes: Plot axes.
            new_figure: ``True`` if the figure was created for this plot.
        """
        self.figure = figure
        self.axes = axes
        self.new_figure = new_figure
        self._shown = False
        self.event_manager = attach_figure_event_manager(figure)
        self.event_manager.register_plot(self)

    def show_new_figure(self):
        """Show the figure if it was created for this plot.

        Show the figure if it was created for this plot and has not
        already been shown. It is called at the end of the initializer of
        each plot type, and has no effect when the plot was drawn in an
        axes specified by the user.
        """
        if self.new_figure and not self._shown:
            self._shown = True
            self.figure.show()

    def owns_axes(self, axes: Axes) -> bool:
        """Determine whether an axes belongs to this plot.

        Args:
            axes: Axes to test.

        Returns:
            ``True`` if :code:`axes` belongs to this plot.
        """
        return axes is self.axes

    def toolbar_message(self, msg: str):
        """Display message in toolbar if present.

        Args:
            msg: Message string.
        """
        if self.axes.figure.canvas.toolbar is not None:
            self.axes.figure.canvas.toolbar.set_message(msg)

    def scroll_handlers(self) -> Tuple[ScrollHandlerType, ...]:
        """Get the mouse scroll event handlers of this plot.

        Each feature mixin class extends the tuple returned by this
        method with its own handler, in order of declaration of the mixin
        classes.

        Returns:
            Tuple of scroll event handlers.
        """
        return ()

    def handle_scroll(self, event: Event) -> bool:
        """Offer a mouse scroll event to the handlers of this plot.

        The event is offered to each handler in turn, terminating when
        one of them claims it.

        Args:
            event: Mouse scroll event.

        Returns:
            ``True`` if the event was claimed by a handler.
        """
        for handler in self.scroll_handlers():
            if handler(event):
                return True
        return False

    def handle_click(self, event: Event) -> bool:
        """Offer a mouse button press event to the callbacks of this plot.

        A plot type supports callbacks on a cursor click within it by
        including :class:`.ClickMixin`, which overrides this method. A
        plot type that does not, such as a surface plot, the 3D axes of
        which has no data coordinates to report, discards the event.

        Args:
            event: Mouse button press event.

        Returns:
            ``True`` if the event was reported to at least one callback,
            which it never is for a plot type that provides no support
            for click callbacks.
        """
        return False

    def status(self) -> Dict[str, Any]:
        """Get the status of the interactive features of this plot.

        Each class of which a plot is composed may define this method to
        report the state of the features that it provides, the status of
        a plot being the merge of the dicts contributed by its classes,
        in order of declaration of the mixin classes. The status of an
        image view, for example, consists of the axis limits contributed
        by :class:`.ZoomMixin` together with the colormap range and its
        bounds contributed by :class:`.ColorbarMixin`, while that of a
        volume view also includes the slice index contributed by
        :class:`.SliceMixin`. A class that provides no interactive
        features contributes nothing, so that the status of a surface
        plot, which supports neither zoom nor colormap range
        adjustment, is an empty dict.

        Returns:
            Dict of status values, keyed by name.
        """
        return {}

    def help_section(self) -> Optional[HelpSection]:
        """Get the help for the interactive features of this class.

        Each class of which a plot is composed may define this method to
        describe the features that it provides, the help displayed for a
        figure being assembled from the sections contributed by the
        classes of its plots, as described in :mod:`komplot._help` and
        displayed by :func:`komplot.show_help`. A class that provides no
        interactive features, or one the features of which are not
        available in a particular plot, returns ``None``.

        Returns:
            Help section describing the features provided by this class,
            or ``None`` if it provides none.
        """
        return None


class ClickMixin:
    """Mixin class providing callbacks on a cursor click within a plot.

    Each callback registered via :meth:`connect_click` is called with
    the location of the click, as a :class:`.ClickLocation`, whenever
    the left mouse button is pressed within the plot axes, over the
    data displayed in it. A plot type including this mixin must call
    :meth:`init_click` in its initializer.

    The mixin is not included by a plot type the axes of which has no
    data coordinates to report, such as the 3D axes of a surface plot:
    a click in such an axes determines a ray rather than a point on the
    surface, and is in any case the matplotlib gesture for rotating the
    view.
    """

    axes: Axes
    figure: Figure
    _click_callbacks: Dict[int, ClickCallbackType]
    _click_cid: int

    def init_click(self):
        """Initialize click callback support."""
        self._click_callbacks = {}
        self._click_cid = 0

    def connect_click(self, callback: ClickCallbackType) -> int:
        """Register a callback called on a cursor click within this plot.

        The callback is called with the location of the click, as a
        :class:`.ClickLocation`, whenever the left mouse button is
        pressed within the axes of this plot, over the data displayed
        in it. Clicks outside the data, in an auxiliary axes of the
        plot, such as that of its colorbar or of its slice selection
        slider, or while a navigation mode of the figure toolbar is
        active, i.e. while pan or zoom is selected, are not reported,
        the last of these belonging to the toolbar rather than to the
        plot. Any number of callbacks may be registered, each of which
        is called, in the order in which they were registered, on every
        reported click.

        Args:
            callback: Function called with the location of a click.

        Returns:
            Connection identifier, for use in a subsequent call to
            :meth:`disconnect_click`.
        """
        self._click_cid += 1
        self._click_callbacks[self._click_cid] = callback
        return self._click_cid

    def disconnect_click(self, cid: int):
        """Remove a click callback registered for this plot.

        A connection identifier that does not correspond to a registered
        callback, including that of a callback that has already been
        removed, is ignored.

        Args:
            cid: Connection identifier returned by
               :meth:`connect_click`.
        """
        self._click_callbacks.pop(cid, None)

    def click_callbacks(self) -> List[ClickCallbackType]:
        """Get the click callbacks registered for this plot.

        Returns:
            List of registered callbacks, in the order in which they
            were registered.
        """
        return list(self._click_callbacks.values())

    def click_in_data(self, event: Event) -> bool:
        """Determine whether a click is within the data of this plot.

        The data of a plot is bounded by the data limits of its axes,
        which are the extent of the image displayed by an image view or
        a volume view, and the range of the values plotted by a line
        plot, the axes of which usually extends beyond them, so that a
        click in the margin around a line plot is not within its data.

        Args:
            event: Mouse button press event.

        Returns:
            ``True`` if the location of the click is within the data
            limits of the plot axes.
        """
        assert hasattr(event, "xdata") and hasattr(event, "ydata")
        if event.xdata is None or event.ydata is None:
            return False
        return bool(self.axes.dataLim.contains(event.xdata, event.ydata))

    def click_location(self, event: Event) -> ClickLocation:
        """Get the location of a click event within this plot.

        Each class of which a plot is composed may extend this method
        with the components of the location that it determines, as
        :class:`.SliceMixin` does with the index of the displayed
        volume slice.

        Args:
            event: Mouse button press event within the axes of this
               plot.

        Returns:
            Location of the click.
        """
        assert hasattr(event, "xdata") and hasattr(event, "ydata")
        return ClickLocation(x=float(event.xdata), y=float(event.ydata))

    def handle_click(self, event: Event) -> bool:
        """Offer a mouse button press event to the callbacks of this plot.

        Args:
            event: Mouse button press event.

        Returns:
            ``True`` if the event was reported to at least one callback.
        """
        assert hasattr(event, "inaxes") and hasattr(event, "button")
        if not self._click_callbacks:
            return False
        if event.inaxes is not self.axes:  # e.g. a colorbar or slider axes
            return False
        if event.button != MouseButton.LEFT:
            return False
        if self.navigation_active():
            return False
        if not self.click_in_data(event):
            return False
        location = self.click_location(event)
        for callback in self.click_callbacks():
            callback(location)
        return True

    def navigation_active(self) -> bool:
        """Determine whether a toolbar navigation mode is active.

        Returns:
            ``True`` if the figure has a toolbar on which a navigation
            mode, i.e. pan or zoom, is selected.
        """
        toolbar = self.figure.canvas.toolbar
        if toolbar is None:
            return False
        return bool(str(getattr(toolbar, "mode", "")))


class ZoomMixin:
    """Mixin class providing axis zoom via mouse wheel scroll.

    Mouse wheel scroll in the plot axes, without any modifier key
    depressed, zooms in or out at the cursor location, the axis limits
    being constrained to those recorded on initialization.

    Attributes:
        zoom_scale: Scaling factor for mouse wheel zoom.
        xlim_ref: Reference x-axis limits.
        ylim_ref: Reference y-axis limits.
    """

    axes: Axes
    event_manager: Any
    zoom_scale: float
    xlim_ref: Tuple[float, float]
    ylim_ref: Tuple[float, float]

    def init_zoom(self, zoom_scale: float = 2.0):
        """Initialize zoom support.

        Record the current axis limits as the reference limits, and
        connect the axis limit change callbacks. It should be called
        after the plot content determining the axis limits has been
        drawn.

        Args:
            zoom_scale: Scaling factor for mouse wheel zoom.
        """
        self.zoom_scale = zoom_scale
        self.xlim_ref = self.axes.get_xlim()
        self.ylim_ref = self.axes.get_ylim()
        self.axes.callbacks.connect("xlim_changed", self._xylim_changed_handler)
        self.axes.callbacks.connect("ylim_changed", self._xylim_changed_handler)

    def scroll_handlers(self) -> Tuple[ScrollHandlerType, ...]:
        """Prepend the zoom handler to the scroll event handlers."""
        return (self._scroll_zoom_handler,) + super().scroll_handlers()  # type: ignore[misc]

    def _scroll_zoom_handler(self, event: Event) -> bool:
        """Handle a mouse scroll event as an axis zoom.

        Args:
            event: Mouse scroll event.

        Returns:
            ``True`` if the event was claimed as a zoom.
        """
        assert hasattr(event, "inaxes") and hasattr(event, "button")
        assert hasattr(event, "xdata") and hasattr(event, "ydata")
        if event.inaxes is not self.axes:
            return False
        if any(self.event_manager.key_pressed.values()):  # modifier key depressed
            return False
        if event.button == "up":  # zoom in
            scale_factor = 1.0 / self.zoom_scale
        elif event.button == "down":  # zoom out
            scale_factor = self.zoom_scale
        else:
            return False
        # Ensure cursor is over valid region of plot
        if event.xdata is None or event.ydata is None:
            return False
        self.zoom_view(event.xdata, event.ydata, scale_factor)
        return True

    def _xylim_changed_handler(self, axes: Axes):
        """Callback for changes to axes limits."""
        self.zoom_toolbar_message()

    def zoom_view(self, xdata: float, ydata: float, scale_factor: float):
        """Zoom the view in this axes.

        Args:
            xdata: Data `x` coordinate of event location.
            ydata: Data `y` coordinate of event location.
            scale_factor: Zoom scale factor (greater than unity
              for zoom out, less than unity for zoom in).
        """
        ax = self.axes
        # Get the current x and y limits
        cur_xlim = ax.get_xlim()
        cur_ylim = ax.get_ylim()

        # Get distance from the cursor to the edge of the figure frame
        x_left = xdata - cur_xlim[0]
        x_right = cur_xlim[1] - xdata
        y_top = ydata - cur_ylim[0]
        y_bottom = cur_ylim[1] - ydata

        # Calculate new x and y limits
        new_xlim = (xdata - x_left * scale_factor, xdata + x_right * scale_factor)
        new_ylim = (ydata - y_top * scale_factor, ydata + y_bottom * scale_factor)

        # Ensure that x limit range is no larger than that of the reference
        if np.diff(new_xlim) > np.diff(self.xlim_ref):
            new_xlim *= np.diff(self.xlim_ref) / np.diff(new_xlim)  # type: ignore[assignment]
        # Ensure that lower x limit is not less than that of the reference
        if new_xlim[0] < self.xlim_ref[0]:
            new_xlim += np.array(self.xlim_ref[0] - new_xlim[0])  # type: ignore[assignment]
        # Ensure that upper x limit is not greater than that of the reference
        if new_xlim[1] > self.xlim_ref[1]:
            new_xlim -= np.array(new_xlim[1] - self.xlim_ref[1])  # type: ignore[assignment]

        # Ensure that ylim tuple has the smallest value first
        if self.ylim_ref[1] < self.ylim_ref[0]:
            ylim_ref = self.ylim_ref[::-1]
            new_ylim = new_ylim[::-1]
        else:
            ylim_ref = self.ylim_ref

        # Ensure that y limit range is no larger than that of the reference
        if np.diff(new_ylim) > np.diff(ylim_ref):
            new_ylim *= np.diff(ylim_ref) / np.diff(new_ylim)  # type: ignore[assignment]
        # Ensure that lower y limit is not less than that of the reference
        if new_ylim[0] < ylim_ref[0]:
            new_ylim += np.array(ylim_ref[0] - new_ylim[0])  # type: ignore[assignment]
        # Ensure that upper y limit is not greater than that of the reference
        if new_ylim[1] > ylim_ref[1]:
            new_ylim -= np.array(new_ylim[1] - ylim_ref[1])  # type: ignore[assignment]

        # Return the ylim tuple to its original order
        if self.ylim_ref[1] < self.ylim_ref[0]:
            new_ylim = new_ylim[::-1]

        # Set new x and y limits
        ax.set_xlim(new_xlim)
        ax.set_ylim(new_ylim)

        # Force redraw
        ax.figure.canvas.draw_idle()

    def zoom_toolbar_message(self):
        """Display toolbar message.

        This function is called on axis zoom events."""
        xlim = self.axes.get_xlim()
        ylim = self.axes.get_ylim()
        if ylim[0] > ylim[1]:
            ylim = ylim[::-1]
        msg = f"Zoom to [{ylim[0]:.1f}:{ylim[1]:.1f}, {xlim[0]:.1f}:{xlim[1]:.1f}]"
        self.toolbar_message(msg)  # type: ignore[attr-defined]

    def status(self) -> Dict[str, Any]:
        """Get the status of the zoom of this plot.

        Each pair of limits is reported in the order in which the axes
        records it, which is inverted for the `y` axis of an image
        display.

        Returns:
            Status dict extended with the current axis limits, i.e. the
            bounds of the zoom window, as :code:`"xlim"` and
            :code:`"ylim"`, and the reference limits to which zoom out
            is constrained, as :code:`"xlim_ref"` and
            :code:`"ylim_ref"`. The plot is not zoomed if the current
            limits are equal to the reference limits.
        """
        return {
            **super().status(),  # type: ignore[misc]
            "xlim": _float_pair(self.axes.get_xlim()),
            "ylim": _float_pair(self.axes.get_ylim()),
            "xlim_ref": _float_pair(self.xlim_ref),
            "ylim_ref": _float_pair(self.ylim_ref),
        }

    def help_section(self) -> Optional[HelpSection]:
        """Get the help for mouse wheel zoom.

        Returns:
            Help section describing zoom by mouse wheel scroll.
        """
        return HelpSection(
            title="Zoom",
            accent="purple",
            bindings=[
                KeyBinding(
                    "Mouse wheel", "Zoom in or out at the current cursor location"
                )
            ],
        )


class ColorbarMixin:
    """Mixin class providing colormap range adjustment via mouse wheel scroll.

    Mouse wheel scroll in the bottom/left half of the colorbar adjusts
    the colormap :code:`vmin`, and scroll in the top/right half adjusts
    the colormap :code:`vmax`. Each scroll shifts the limit by a
    fraction :attr:`cmap_delta` of the current colormap range, so that
    the adjustment is proportional to the range it operates on:
    narrowing the range slows as the range narrows, and widening it
    accelerates as the range widens, the number of scroll events
    required to traverse a range being independent of its size. The
    limits are constrained to the bounds :attr:`vmin_bound` and
    :attr:`vmax_bound`, which are the range of the displayed data where
    that is known, so that an initial colormap range narrower than the
    data, as specified by e.g. the :code:`vmin_quantile` parameter of
    :func:`komplot.imview`, may be widened to include all of the data,
    and to a minimum range :attr:`cmap_span_min`.
    If the plot belongs to a colormap share group (see
    :func:`komplot.share_cmap`), the adjustment is applied to every
    member of the group.

    Attributes:
        axesimage: The :class:`~matplotlib.image.AxesImage` associated
           with the colorbar.
        divider: The :class:`~mpl_toolkits.axes_grid1.axes_divider.AxesDivider`
           used to create axes for the colorbar.
        cbar_axes: The axes of the colorbar, or ``None`` if there is no
           colorbar.
        cbar_orient: Orientation of the colorbar, "vertical" or
           "horizontal", or ``None`` if there is no colorbar.
        cmap_delta: Fraction of the current colormap range by which a
           vmin/vmax shift changes it.
        vmin_ref: Reference colormap :code:`vmin`, i.e. its value on
           initialization.
        vmax_ref: Reference colormap :code:`vmax`, i.e. its value on
           initialization.
        vmin_bound: Lower bound for adjustment of colormap :code:`vmin`.
        vmax_bound: Upper bound for adjustment of colormap :code:`vmax`.
        cmap_span_min: Minimum colormap range. Since each shift is
           proportional to the current colormap range, repeated
           narrowing would otherwise drive the range towards zero, at
           which point it is no longer reliably representable: a
           near-singular range is expanded by matplotlib itself, with
           erratic results. It defaults to a small fraction of the
           initial colormap range, and may be changed by assignment.
    """

    axesimage: mpl.image.AxesImage
    divider: Optional[AxesDivider] = None
    cbar_axes: Optional[Axes] = None
    cbar_orient: Optional[str] = None
    cmap_delta: float
    vmin_ref: float
    vmax_ref: float
    vmin_bound: float
    vmax_bound: float
    cmap_span_min: float
    _cmap_group: Optional[ShareGroup] = None

    def init_colorbar(
        self,
        axesimage: mpl.image.AxesImage,
        divider: Optional[AxesDivider] = None,
        cbar_axes: Optional[Axes] = None,
        cbar_orient: Optional[str] = None,
        cbar_owner: Optional["ColorbarMixin"] = None,
        cmap_data_limits: Optional[Tuple[float, float]] = None,
        cmap_delta: float = 0.02,
    ):
        """Initialize colorbar support.

        Record the colorbar artists, the current colormap limits as the
        reference limits, and the bounds within which the colormap
        limits may be adjusted, together with the minimum colormap
        range.

        Args:
            axesimage: The :class:`~matplotlib.image.AxesImage`
               associated with the colorbar.
            divider: The axes divider used to create axes for the
               colorbar.
            cbar_axes: The axes of the colorbar.
            cbar_orient: Orientation of the colorbar, "vertical" or
               "horizontal". If :code:`cbar_axes` is specified and this
               is not, the matplotlib default of "vertical" is assumed.
            cbar_owner: Plot that has drawn its colorbar in an axes
               shared with this plot (see :func:`komplot.subplots`), if
               there is one, in which case this plot has no colorbar of
               its own, and a warning is emitted if their colormap
               ranges differ, since the colorbar of the other plot does
               not then represent the data of this one.
            cmap_data_limits: Range of the displayed data, as a tuple
               (`min`, `max`), which bounds the adjustment of the
               colormap limits. If ``None``, or not finite, the
               reference limits are used as the bounds. It is also
               ignored, for safety, if
               the colormap norm is not a linear
               :class:`~matplotlib.colors.Normalize`, since a limit
               valid for the data is not necessarily valid for a
               nonlinear norm: the :code:`vmin` of a
               :class:`~matplotlib.colors.LogNorm` of data including
               nonpositive values, for example.
            cmap_delta: Fraction of the current colormap range by which
               a vmin/vmax shift changes it.
        """
        self.axesimage = axesimage
        self.divider = divider
        self.cbar_axes = cbar_axes
        if cbar_axes is None:
            self.cbar_orient = None
        else:
            self.cbar_orient = "vertical" if cbar_orient is None else cbar_orient
        self.cmap_delta = cmap_delta
        self.vmin_ref, self.vmax_ref = self.cmap_limits
        self.cmap_span_min = 1e-3 * (self.vmax_ref - self.vmin_ref)
        if (
            cmap_data_limits is None
            or not all(np.isfinite(cmap_data_limits))
            or type(axesimage.norm) is not Normalize
        ):
            self.vmin_bound, self.vmax_bound = self.vmin_ref, self.vmax_ref
        else:
            self.vmin_bound = min(cmap_data_limits[0], self.vmin_ref)
            self.vmax_bound = max(cmap_data_limits[1], self.vmax_ref)
        self._cmap_group = None

        if cbar_owner is not None:
            owner_limits = cbar_owner.cmap_limits
            if owner_limits != self.cmap_limits:
                warnings.warn(
                    f"Colormap range {self.cmap_limits} of a plot sharing a colorbar "
                    f"differs from the range {owner_limits} of the plot that drew it, "
                    "which therefore does not represent the data of this plot. Plots "
                    "sharing a colorbar should be displayed with the same colormap "
                    "range, e.g. by specifying the same vmin and vmax for each.",
                    stacklevel=3,
                )

    @property
    def cmap_limits(self) -> Tuple[float, float]:
        """The current colormap limits, as a tuple (`vmin`, `vmax`).

        The limits are returned as floats, whatever the type with which
        matplotlib recorded them: they are integers when matplotlib
        determines them by autoscaling an array of integer type.
        """
        vmin, vmax = self.axesimage.norm.vmin, self.axesimage.norm.vmax
        # The limits are tuples for a multivariate norm, which komplot does not
        # support, matplotlib annotating them as those of the norm base class
        assert vmin is not None and not isinstance(vmin, tuple)
        assert vmax is not None and not isinstance(vmax, tuple)
        return float(vmin), float(vmax)

    @property
    def cmap_group(self) -> Optional[ShareGroup]:
        """The colormap share group of this plot, if any."""
        return self._cmap_group

    def owns_axes(self, axes: Axes) -> bool:
        """Determine whether an axes belongs to this plot."""
        if self.cbar_axes is not None and axes is self.cbar_axes:
            return True
        return super().owns_axes(axes)  # type: ignore[misc]

    def scroll_handlers(self) -> Tuple[ScrollHandlerType, ...]:
        """Prepend the colormap handler to the scroll event handlers."""
        return (self._scroll_cmap_handler,) + super().scroll_handlers()  # type: ignore[misc]

    def _scroll_cmap_handler(self, event: Event) -> bool:
        """Handle a mouse scroll event as a colormap range adjustment.

        Args:
            event: Mouse scroll event.

        Returns:
            ``True`` if the event was claimed as a colormap adjustment.
        """
        assert hasattr(event, "button")
        rel_pos = self._cbar_event_rel_pos(event)
        if rel_pos is None:
            return False
        if event.button == "up":
            sign = 1
        elif event.button == "down":
            sign = -1
        else:
            return False
        if rel_pos < 0.5:
            self.shift_cmap_vmin(sign * self.cmap_delta)
        elif rel_pos > 0.5:
            self.shift_cmap_vmax(sign * self.cmap_delta)
        return True

    def _cbar_event_rel_pos(self, event: Event) -> Optional[float]:
        """Determine relative position of an event in the colorbar.

        Args:
            event: Mouse event.

        Returns:
            Position of the event within the colorbar, as a fraction of
            its extent, or ``None`` if the event did not occur in the
            colorbar of this plot.
        """
        assert hasattr(event, "inaxes") and hasattr(event, "x") and hasattr(event, "y")
        if self.cbar_axes is None:
            return None
        if event.inaxes is not self.cbar_axes:
            return None
        box = self.cbar_axes.get_window_extent().bounds
        if self.cbar_orient == "vertical":
            rel_pos = (event.y - box[1]) / box[3]
        else:
            rel_pos = (event.x - box[0]) / box[2]
        return rel_pos

    def _cmap_apply(self, method: str, *args):
        """Apply a colormap adjustment to this plot or to its share group.

        Args:
            method: Name of the method to apply.
            *args: Arguments of the method.
        """
        if self._cmap_group is None:
            getattr(self, method)(*args)
        else:
            self._cmap_group.broadcast(method, *args)

    def shift_cmap_vmin(self, rel_delta: float):
        """Change colormap :code:`vmin`.

        Change the colormap :code:`vmin` of this plot by a fraction
        :code:`rel_delta` of the current colormap range, clipping it to
        :attr:`vmin_bound` and to the minimum colormap range. If the plot belongs to a colormap share
        group, the change is applied to every member of the group.

        Args:
            rel_delta: Signed change in colormap :code:`vmin` value, as
                a fraction of the current colormap range.
        """
        self._cmap_apply("apply_cmap_vmin", rel_delta)

    def shift_cmap_vmax(self, rel_delta: float):
        """Change colormap :code:`vmax`.

        Change the colormap :code:`vmax` of this plot by a fraction
        :code:`rel_delta` of the current colormap range, clipping it to
        :attr:`vmax_bound` and to the minimum colormap range. If the plot belongs to a colormap share
        group, the change is applied to every member of the group.

        Args:
            rel_delta: Signed change in colormap :code:`vmax` value, as
                a fraction of the current colormap range.
        """
        self._cmap_apply("apply_cmap_vmax", rel_delta)

    def apply_cmap_vmin(self, rel_delta: float):
        """Change the colormap :code:`vmin` of this plot only.

        Change the colormap :code:`vmin` of this plot by a fraction
        :code:`rel_delta` of the current colormap range, without
        applying the change to the colormap share group of the plot, if
        any.

        Args:
            rel_delta: Signed change in colormap :code:`vmin` value, as
                a fraction of the current colormap range.
        """
        vmin, vmax = self.cmap_limits
        abs_delta = rel_delta * (vmax - vmin)
        new_vmin = min(
            max(vmin + abs_delta, self.vmin_bound), vmax - self.cmap_span_min
        )
        self.axesimage.set_clim(vmin=new_vmin)
        self.axes.figure.canvas.draw_idle()  # type: ignore[attr-defined]

        msg = f"Color map vmin set to {self.cmap_limits[0]:.1f}"
        self.toolbar_message(msg)  # type: ignore[attr-defined]

    def apply_cmap_vmax(self, rel_delta: float):
        """Change the colormap :code:`vmax` of this plot only.

        Change the colormap :code:`vmax` of this plot by a fraction
        :code:`rel_delta` of the current colormap range, without
        applying the change to the colormap share group of the plot, if
        any.

        Args:
            rel_delta: Signed change in colormap :code:`vmax` value, as
                a fraction of the current colormap range.
        """
        vmin, vmax = self.cmap_limits
        abs_delta = rel_delta * (vmax - vmin)
        new_vmax = max(
            min(vmax + abs_delta, self.vmax_bound), vmin + self.cmap_span_min
        )
        self.axesimage.set_clim(vmax=new_vmax)
        self.axes.figure.canvas.draw_idle()  # type: ignore[attr-defined]

        msg = f"Color map vmax set to {self.cmap_limits[1]:.1f}"
        self.toolbar_message(msg)  # type: ignore[attr-defined]

    def status(self) -> Dict[str, Any]:
        """Get the status of the colormap range of this plot.

        The range is reported whether or not the plot has a colorbar of
        its own, since it may be adjusted via :meth:`shift_cmap_vmin`
        and :meth:`shift_cmap_vmax` by a plot that has none, which is
        not the case for the interactive adjustment described by
        :meth:`help_section`.

        Returns:
            Status dict extended with the current colormap limits, as
            :code:`"cmap_limits"`, the bounds within which they may be
            adjusted, as :code:`"cmap_bounds"`, and the colormap share
            group of the plot, as :code:`"cmap_group"`, which is
            ``None`` if it does not belong to one.
        """
        return {
            **super().status(),  # type: ignore[misc]
            "cmap_limits": self.cmap_limits,
            "cmap_bounds": _float_pair((self.vmin_bound, self.vmax_bound)),
            "cmap_group": self.cmap_group,
        }

    def help_section(self) -> Optional[HelpSection]:
        """Get the help for colormap range adjustment.

        The halves of the colorbar are named according to its
        orientation, and an adjustment applied to a colormap share group
        is noted as such.

        Returns:
            Help section describing adjustment of the colormap range by
            mouse wheel scroll in the colorbar, or ``None`` if the plot
            has no colorbar of its own, in which case no such adjustment
            is possible within it: a plot that defers to a colorbar
            shared with other plots is represented by the colorbar of
            the plot that draws it.
        """
        if self.cbar_axes is None:
            return None
        lower, upper = (
            ("lower", "upper") if self.cbar_orient == "vertical" else ("left", "right")
        )
        return HelpSection(
            title="Colormap Range",
            accent="orange",
            note=(
                None
                if self.cmap_group is None
                else "An adjustment is applied to every plot of the colormap "
                "share group."
            ),
            bindings=[
                KeyBinding(
                    f"Mouse wheel in {lower} half of colorbar",
                    "Increase or decrease the colormap vmin",
                ),
                KeyBinding(
                    f"Mouse wheel in {upper} half of colorbar",
                    "Increase or decrease the colormap vmax",
                ),
            ],
        )


class SliceMixin:
    """Mixin class providing volume slice selection.

    Mouse wheel scroll in the plot axes with the shift key depressed, or
    manipulation of the slice selection slider widget, changes the
    displayed slice of a volume. If the plot belongs to a slice share
    group (see :func:`komplot.share_slice`), the change is applied to
    every member of the group.

    Attributes:
        volume: The volume array, with the slice axis in the leading
           position.
        slider_axes: The axes of the slice selection slider, or ``None``
           if there is no slider.
        slider: The slice selection slider widget, or ``None`` if there
           is no slider.
    """

    volume: np.ndarray
    slider_axes: Optional[Axes] = None
    slider: Optional[Slider] = None
    _slice_index: int = 0
    _slice_group: Optional[ShareGroup] = None

    def init_slice(
        self,
        volume: np.ndarray,
        slider_axes: Optional[Axes] = None,
        slider: Optional[Slider] = None,
    ):
        """Initialize slice selection support.

        Args:
            volume: The volume array, with the slice axis in the leading
               position.
            slider_axes: The axes of the slice selection slider.
            slider: The slice selection slider widget.
        """
        self.volume = volume
        self.slider_axes = slider_axes
        self.slider = slider
        self._slice_index = 0
        self._slice_group = None
        if slider is not None:
            slider.on_changed(self._slider_changed_handler)

    @property
    def num_slices(self) -> int:
        """The number of slices of the volume."""
        return self.volume.shape[0]

    @property
    def slice_index(self) -> int:
        """The index of the displayed volume slice.

        Assignment to this property displays the specified slice,
        clipping the index to the valid range, and applies the change to
        the slice share group of the plot, if any.
        """
        return self._slice_index

    @slice_index.setter
    def slice_index(self, index: int):
        self.set_volume_slice(index)

    @property
    def slice_group(self) -> Optional[ShareGroup]:
        """The slice share group of this plot, if any."""
        return self._slice_group

    def owns_axes(self, axes: Axes) -> bool:
        """Determine whether an axes belongs to this plot."""
        if self.slider_axes is not None and axes is self.slider_axes:
            return True
        return super().owns_axes(axes)  # type: ignore[misc]

    def scroll_handlers(self) -> Tuple[ScrollHandlerType, ...]:
        """Prepend the slice shift handler to the scroll event handlers."""
        return (self._scroll_slice_handler,) + super().scroll_handlers()  # type: ignore[misc]

    def _scroll_slice_handler(self, event: Event) -> bool:
        """Handle a mouse scroll event as a slice shift.

        Args:
            event: Mouse scroll event.

        Returns:
            ``True`` if the event was claimed as a slice shift.
        """
        assert hasattr(event, "inaxes") and hasattr(event, "button")
        if event.inaxes is not self.axes:  # type: ignore[attr-defined]
            return False
        if not self.event_manager.key_pressed["shift"]:  # type: ignore[attr-defined]
            return False
        if event.button == "up":
            index = self._slice_index + 1
        elif event.button == "down":
            index = self._slice_index - 1
        else:
            return False
        self.set_volume_slice(index, update_slider=True, suppress_events=True)
        return True

    def _slider_changed_handler(self, val: float):
        """Callback for slice selection slider changes."""
        self.set_volume_slice(int(val), update_slider=True, suppress_events=True)

    def set_volume_slice(
        self, index: int, update_slider: bool = True, suppress_events: bool = False
    ):
        """Set the volume slice index.

        Set the volume slice index, clipping it to the valid range. If
        the plot belongs to a slice share group, the change is applied to
        every member of the group.

        Args:
            index: Index of volume slice to display.
            update_slider: If ``True`` also update the volume slice
              selection sider widget to the selected index.
            suppress_events: If ``True``, suppress events generated by
              the slider update.
        """
        index = int(min(max(index, 0), self.num_slices - 1))
        if self._slice_group is None:
            self.apply_volume_slice(index, update_slider, suppress_events)
        else:
            self._slice_group.broadcast(
                "apply_volume_slice", index, update_slider, True
            )

    def apply_volume_slice(
        self, index: int, update_slider: bool = True, suppress_events: bool = False
    ):
        """Display a volume slice in this plot only.

        Display the specified volume slice in this plot, without applying
        the change to the slice share group of the plot, if any.

        Args:
            index: Index of volume slice to display.
            update_slider: If ``True`` also update the volume slice
              selection sider widget to the selected index.
            suppress_events: If ``True``, suppress events generated by
              the slider update.
        """
        self._slice_index = index
        if self.slider is not None and update_slider:
            if suppress_events:
                self.slider.eventson = False
            self.slider.set_val(self._slice_index)
            if suppress_events:
                self.slider.eventson = True
        im = self.axesimage  # type: ignore[attr-defined]
        im.set_data(self.volume[self._slice_index])
        self.axes.figure.canvas.draw_idle()  # type: ignore[attr-defined]

        msg = f"Slice index {self._slice_index} of {self.volume.shape[0]}"
        self.toolbar_message(msg)  # type: ignore[attr-defined]

    def click_location(self, event: Event) -> ClickLocation:
        """Get the location of a click event within this plot.

        Extend the location determined by :class:`.ClickMixin`, which
        this method requires, with the index of the displayed slice, so
        that a click is reported with the slice within which it
        occurred.

        Args:
            event: Mouse button press event within the axes of this
               plot.

        Returns:
            Location of the click, extended with the index of the
            displayed volume slice.
        """
        location = super().click_location(event)  # type: ignore[misc]
        return replace(location, slice_index=self.slice_index)

    def status(self) -> Dict[str, Any]:
        """Get the status of the slice selection of this plot.

        Returns:
            Status dict extended with the index of the displayed volume
            slice, as :code:`"slice_index"`, the number of slices of the
            volume, as :code:`"num_slices"`, and the slice share group
            of the plot, as :code:`"slice_group"`, which is ``None`` if
            it does not belong to one.
        """
        return {
            **super().status(),  # type: ignore[misc]
            "slice_index": self.slice_index,
            "num_slices": self.num_slices,
            "slice_group": self.slice_group,
        }

    def help_section(self) -> Optional[HelpSection]:
        """Get the help for volume slice selection.

        Returns:
            Help section describing selection of the displayed volume
            slice, including the slice selection slider if the plot has
            one.
        """
        bindings = [
            KeyBinding(
                "Shift + Mouse wheel", "Display the next or previous volume slice"
            )
        ]
        if self.slider is not None:
            bindings.append(
                KeyBinding("Slider click or drag", "Select the volume slice to display")
            )
        return HelpSection(title="Volume Slice", accent="green", bindings=bindings)
