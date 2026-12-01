# -*- coding: utf-8 -*-
# Copyright (C) 2026 by Brendt Wohlberg <brendt@ieee.org>
# All rights reserved. BSD 3-clause License.
# This file is part of the komplot package. Details of the copyright
# and user license can be found in the 'LICENSE.txt' file distributed
# with the package.

"""Tests for module komplot._state."""

import matplotlib.pyplot as plt
import numpy as np
import pytest
from conftest import (
    click_at_data,
    click_in_axes,
    left_click_event,
    scroll_at_data,
    scroll_in_axes,
)
from matplotlib.axes import Axes
from matplotlib.colors import LogNorm
from matplotlib.figure import Figure
from mpl_toolkits.axes_grid1 import make_axes_locatable

import komplot as kplt
from komplot import (
    ClickLocation,
    ClickMixin,
    ColorbarMixin,
    Plot,
    ZoomMixin,
    figure_event_manager,
)
from komplot._state import data_limits, figure_and_axes, log_scale_kwargs


class ZoomTestPlot(ZoomMixin, Plot):
    """A minimal plot type supporting axis zoom, for testing the mixin."""

    def __init__(self, xlim=(0.0, 10.0), ylim=(0.0, 10.0), zoom_scale=2.0):
        """Create a figure and axes with the specified axis limits."""
        fig, ax = plt.subplots()
        super().__init__(figure=fig, axes=ax)
        ax.set_xlim(*xlim)
        ax.set_ylim(*ylim)
        self.init_zoom(zoom_scale=zoom_scale)


class ClickTestPlot(ClickMixin, ZoomMixin, Plot):
    """A minimal plot type supporting click callbacks, for testing the mixin."""

    def __init__(self, xlim=(0.0, 10.0), ylim=(0.0, 10.0)):
        """Create a figure and axes with a line spanning the axis limits."""
        fig, ax = plt.subplots()
        super().__init__(figure=fig, axes=ax)
        ax.plot(xlim, ylim)
        ax.set_xlim(*xlim)
        ax.set_ylim(*ylim)
        self.init_zoom()
        self.init_click()


class ColorbarTestPlot(ColorbarMixin, ZoomMixin, Plot):
    """A minimal plot type supporting a colorbar, for testing the mixin."""

    def __init__(self, image, cmap_delta=0.02, **kwargs):
        """Display an image with a colorbar."""
        fig, ax = plt.subplots()
        super().__init__(figure=fig, axes=ax)
        axesimage = ax.imshow(image, vmin=image.min(), vmax=image.max(), **kwargs)
        divider = make_axes_locatable(ax)
        cbar_axes = divider.append_axes("right", size="5%", pad=0.2)
        plt.colorbar(axesimage, ax=ax, cax=cbar_axes)
        self.init_colorbar(
            axesimage,
            divider=divider,
            cbar_axes=cbar_axes,
            cmap_delta=cmap_delta,
        )
        self.init_zoom()


class AutoscaledColorbarTestPlot(ColorbarMixin, ZoomMixin, Plot):
    """A plot type with colormap limits determined by matplotlib.

    The colormap limits are determined by matplotlib autoscaling, which
    records them as integers when the displayed array is of integer
    type.
    """

    def __init__(self, image):
        """Display an image with a colorbar, without specifying limits."""
        fig, ax = plt.subplots()
        super().__init__(figure=fig, axes=ax)
        axesimage = ax.imshow(image)
        divider = make_axes_locatable(ax)
        cbar_axes = divider.append_axes("right", size="5%", pad=0.2)
        plt.colorbar(axesimage, ax=ax, cax=cbar_axes)
        self.init_colorbar(
            axesimage, divider=divider, cbar_axes=cbar_axes, cbar_orient="vertical"
        )
        self.init_zoom()


class ClippedColorbarTestPlot(ColorbarMixin, ZoomMixin, Plot):
    """A plot type with a colormap range narrower than its data range."""

    def __init__(self, image, vmin, vmax, **kwargs):
        """Display an image with colormap limits within its data range."""
        fig, ax = plt.subplots()
        super().__init__(figure=fig, axes=ax)
        axesimage = ax.imshow(image, vmin=vmin, vmax=vmax, **kwargs)
        divider = make_axes_locatable(ax)
        cbar_axes = divider.append_axes("right", size="5%", pad=0.2)
        plt.colorbar(axesimage, ax=ax, cax=cbar_axes)
        self.init_colorbar(
            axesimage,
            divider=divider,
            cbar_axes=cbar_axes,
            cbar_orient="vertical",
            cmap_data_limits=data_limits(image),
        )
        self.init_zoom()


class TestDataLimits:
    """Tests for function data_limits."""

    def test_limits(self, image):
        """The limits should be the minimum and maximum array values."""
        assert data_limits(image) == (image.min(), image.max())

    def test_limits_are_floats(self, image):
        """The limits should be floats for an array of any type."""
        assert all(
            isinstance(limit, float)
            for limit in data_limits((16.0 * image).astype("uint8"))
        )

    def test_nan_ignored(self, image):
        """NaN values should be ignored."""
        nan_image = np.concatenate((image.ravel(), [np.nan]))
        assert data_limits(nan_image) == data_limits(image)


class TestLogScaleKwargs:
    """Tests for function log_scale_kwargs."""

    @pytest.mark.parametrize("log", [False, None])
    def test_no_log_scale(self, log):
        """A false specification should indicate no log scale."""
        assert log_scale_kwargs(log) is None

    def test_log_scale(self):
        """A true specification should give empty keyword arguments."""
        assert log_scale_kwargs(True) == {}

    @pytest.mark.parametrize("log", [{}, {"base": 2}])
    def test_log_scale_kwargs(self, log):
        """A dict specification should be used as the keyword arguments."""
        assert log_scale_kwargs(log) == log


class TestFigureAndAxes:
    """Tests for function figure_and_axes."""

    def test_new_figure(self):
        """A new figure and axes should be created when no axes specified."""
        fig, ax, new_fig = figure_and_axes(None)
        assert new_fig
        assert isinstance(fig, Figure)
        assert isinstance(ax, Axes)
        assert ax.get_figure() is fig

    def test_new_figure_attributes(self):
        """Figure size and number should be as specified."""
        fig, ax, new_fig = figure_and_axes(None, figsize=(4, 3), fignum=7)
        assert new_fig
        assert fig.number == 7
        assert tuple(fig.get_size_inches()) == (4.0, 3.0)

    def test_existing_axes(self):
        """The figure of a specified axes should be returned."""
        ext_fig, ext_ax = plt.subplots()
        fig, ax, new_fig = figure_and_axes(ext_ax)
        assert not new_fig
        assert fig is ext_fig
        assert ax is ext_ax

    def test_new_figure_proj3d(self):
        """A new 3d axes should be created when requested."""
        _, ax, new_fig = figure_and_axes(None, proj3d=True)
        assert new_fig
        assert ax.name == "3d"

    def test_existing_axes_proj3d(self):
        """An existing 2d axes should be replaced by a 3d axes."""
        ext_fig, ext_ax = plt.subplots()
        fig, ax, new_fig = figure_and_axes(ext_ax, proj3d=True)
        assert not new_fig
        assert fig is ext_fig
        assert ax is not ext_ax
        assert ax.name == "3d"
        assert ext_ax not in fig.axes

    def test_existing_3d_axes_proj3d(self):
        """An existing 3d axes should be left unchanged."""
        _, ext_ax = plt.subplots(subplot_kw={"projection": "3d"})
        _, ax, _ = figure_and_axes(ext_ax, proj3d=True)
        assert ax is ext_ax


class TestPlot:
    """Tests for class Plot."""

    def test_attributes(self):
        """Figure and axes attributes should be as specified."""
        fig, ax = plt.subplots()
        plot = Plot(figure=fig, axes=ax)
        assert plot.figure is fig
        assert plot.axes is ax
        assert not plot.new_figure

    def test_event_manager_registration(self):
        """A plot should register with the event manager of its figure."""
        fig, ax = plt.subplots()
        plot = Plot(figure=fig, axes=ax)
        fem = figure_event_manager(fig)
        assert plot.event_manager is fem
        assert fem.plots == [plot]
        assert fem.plot_for_axes(ax) is plot

    def test_owns_axes(self):
        """A plot should own its own axes only."""
        fig, ax = plt.subplots(nrows=1, ncols=2)
        plot = Plot(figure=fig, axes=ax[0])
        assert plot.owns_axes(ax[0])
        assert not plot.owns_axes(ax[1])

    def test_no_scroll_handlers(self):
        """A plot with no feature mixins should have no scroll handlers."""
        fig, ax = plt.subplots()
        plot = Plot(figure=fig, axes=ax)
        assert plot.scroll_handlers() == ()
        assert not plot.handle_scroll(object())

    def test_show_new_figure(self, monkeypatch):
        """A figure created for the plot should be shown once only."""
        shown = []
        monkeypatch.setattr(Figure, "show", lambda self: shown.append(self))
        fig, ax = plt.subplots()
        plot = Plot(figure=fig, axes=ax, new_figure=True)
        plot.show_new_figure()
        plot.show_new_figure()
        assert shown == [fig]

    def test_show_existing_figure(self, monkeypatch):
        """A figure not created for the plot should not be shown."""
        shown = []
        monkeypatch.setattr(Figure, "show", lambda self: shown.append(self))
        fig, ax = plt.subplots()
        Plot(figure=fig, axes=ax).show_new_figure()
        assert shown == []

    def test_toolbar_message_without_toolbar(self):
        """A toolbar message should be discarded if there is no toolbar."""
        fig, ax = plt.subplots()
        assert fig.canvas.toolbar is None
        Plot(figure=fig, axes=ax).toolbar_message("message")

    def test_toolbar_message(self, toolbar_axes):
        """A toolbar message should be displayed if there is a toolbar."""
        fig, ax, toolbar = toolbar_axes
        Plot(figure=fig, axes=ax).toolbar_message("message")
        assert toolbar.messages == ["message"]


class TestScrollHandlerComposition:
    """Tests for the composition of scroll event handlers by the mixins."""

    @pytest.mark.parametrize(
        "plot_type,handlers",
        [
            (kplt.SurfacePlot, []),
            (kplt.LinePlot, ["zoom"]),
            (kplt.ContourPlot, ["cmap", "zoom"]),
            (kplt.ImageView, ["cmap", "zoom"]),
            (kplt.VolumeView, ["slice", "cmap", "zoom"]),
        ],
    )
    def test_handler_order(self, plot_type, handlers, image, volume, surface_data):
        """Handlers should be ordered as the mixins are declared."""
        data = {
            kplt.SurfacePlot: surface_data,
            kplt.LinePlot: image[0],
            kplt.ContourPlot: surface_data,
            kplt.ImageView: image,
            kplt.VolumeView: volume,
        }[plot_type]
        plot = plot_type(data)
        expected = [f"_scroll_{name}_handler" for name in handlers]
        assert [h.__name__ for h in plot.scroll_handlers()] == expected

    def test_custom_composition(self):
        """A plot type may be composed from any set of feature mixins."""
        plot = ZoomTestPlot()
        assert [h.__name__ for h in plot.scroll_handlers()] == ["_scroll_zoom_handler"]


class TestZoomMixin:
    """Tests for class ZoomMixin."""

    def test_limit_reference(self):
        """Reference limits should be initialized from the axes limits."""
        zplot = ZoomTestPlot(xlim=(1.0, 3.0), ylim=(-1.0, 5.0))
        assert zplot.xlim_ref == (1.0, 3.0)
        assert zplot.ylim_ref == (-1.0, 5.0)

    def test_zoom_in(self):
        """Zoom in at the centre should scale the limits about the centre."""
        zplot = ZoomTestPlot()
        zplot.zoom_view(5.0, 5.0, 0.5)
        assert zplot.axes.get_xlim() == pytest.approx((2.5, 7.5))
        assert zplot.axes.get_ylim() == pytest.approx((2.5, 7.5))

    def test_zoom_in_off_centre(self):
        """Zoom in should be centred on the event location."""
        zplot = ZoomTestPlot()
        zplot.zoom_view(2.0, 8.0, 0.5)
        assert zplot.axes.get_xlim() == pytest.approx((1.0, 6.0))
        assert zplot.axes.get_ylim() == pytest.approx((4.0, 9.0))

    def test_zoom_out_clipped_to_reference(self):
        """Zoom out should not exceed the reference limits."""
        zplot = ZoomTestPlot()
        zplot.zoom_view(5.0, 5.0, 0.5)
        zplot.zoom_view(5.0, 5.0, 8.0)
        assert zplot.axes.get_xlim() == pytest.approx((0.0, 10.0))
        assert zplot.axes.get_ylim() == pytest.approx((0.0, 10.0))

    def test_zoom_out_off_centre_clipped_to_reference(self):
        """Zoom out at an off-centre location should be shifted into range."""
        zplot = ZoomTestPlot()
        zplot.zoom_view(1.0, 9.0, 4.0)
        assert zplot.axes.get_xlim() == pytest.approx((0.0, 10.0))
        assert zplot.axes.get_ylim() == pytest.approx((0.0, 10.0))

    def test_zoom_out_clipped_to_upper_reference(self):
        """Zoom out should not exceed the upper reference limits."""
        zplot = ZoomTestPlot()
        zplot.axes.set_xlim(8.0, 10.0)
        zplot.axes.set_ylim(8.0, 10.0)
        zplot.zoom_view(9.5, 9.5, 2.0)
        assert zplot.axes.get_xlim() == pytest.approx((6.0, 10.0))
        assert zplot.axes.get_ylim() == pytest.approx((6.0, 10.0))

    def test_zoom_with_inverted_y_axis(self):
        """Zoom should respect an inverted y axis, as used for images."""
        zplot = ZoomTestPlot(ylim=(10.0, 0.0))
        zplot.zoom_view(5.0, 5.0, 0.5)
        ylim = zplot.axes.get_ylim()
        assert ylim[0] > ylim[1]
        assert ylim == pytest.approx((7.5, 2.5))
        zplot.zoom_view(5.0, 5.0, 8.0)
        assert zplot.axes.get_ylim() == pytest.approx((10.0, 0.0))

    def test_scroll_zoom_in(self):
        """Scroll up in the plot axes should zoom in."""
        zplot = ZoomTestPlot()
        scroll_at_data(zplot.axes, 5.0, 5.0, button="up")
        assert zplot.axes.get_xlim() == pytest.approx((2.5, 7.5))

    def test_scroll_zoom_out(self):
        """Scroll down in the plot axes should zoom out."""
        zplot = ZoomTestPlot()
        zplot.zoom_view(5.0, 5.0, 0.5)
        scroll_at_data(zplot.axes, 5.0, 5.0, button="down")
        assert zplot.axes.get_xlim() == pytest.approx((0.0, 10.0))

    def test_zoom_scale(self):
        """The zoom scaling factor should be as specified."""
        zplot = ZoomTestPlot(zoom_scale=4.0)
        scroll_at_data(zplot.axes, 5.0, 5.0, button="up")
        assert np.diff(zplot.axes.get_xlim()) == pytest.approx(2.5)

    def test_zoom_toolbar_message(self, toolbar_axes):
        """The zoom toolbar message should display the current limits."""
        fig, ax, toolbar = toolbar_axes
        ax.set_xlim(0.0, 10.0)
        ax.set_ylim(0.0, 10.0)
        zplot = kplt.plot(np.arange(2), ax=ax)
        zplot.zoom_view(5.0, 5.0, 0.5)
        zplot.zoom_toolbar_message()
        assert toolbar.messages[-1].startswith("Zoom to")

    def test_zoom_toolbar_message_inverted_y_axis(self, toolbar_axes):
        """The zoom toolbar message should order inverted y limits."""
        fig, ax, toolbar = toolbar_axes
        plot = kplt.plot(np.arange(2), ax=ax)
        ax.set_xlim(0.0, 10.0)
        ax.set_ylim(10.0, 0.0)
        plot.zoom_toolbar_message()
        assert toolbar.messages[-1] == "Zoom to [0.0:10.0, 0.0:10.0]"


class TestColorbarMixin:
    """Tests for class ColorbarMixin."""

    def test_colormap_limit_reference(self, image):
        """Reference limits should be initialized from the colormap limits."""
        cbplot = ColorbarTestPlot(image)
        assert cbplot.vmin_ref == image.min()
        assert cbplot.vmax_ref == image.max()
        assert cbplot.xlim_ref == cbplot.axes.get_xlim()

    def test_no_share_group(self, image):
        """A plot should not initially belong to a colormap share group."""
        assert ColorbarTestPlot(image).cmap_group is None

    def test_owns_colorbar_axes(self, image):
        """The colorbar axes should be owned by the plot."""
        cbplot = ColorbarTestPlot(image)
        assert cbplot.owns_axes(cbplot.cbar_axes)
        assert cbplot.owns_axes(cbplot.axes)

    def test_shift_vmin(self, image):
        """A vmin shift should be relative to the reference range."""
        cbplot = ColorbarTestPlot(image)
        vrange = cbplot.vmax_ref - cbplot.vmin_ref
        cbplot.shift_cmap_vmin(0.25)
        assert cbplot.axesimage.norm.vmin == pytest.approx(
            cbplot.vmin_ref + 0.25 * vrange
        )
        assert cbplot.axesimage.norm.vmax == cbplot.vmax_ref

    def test_shift_vmax(self, image):
        """A vmax shift should be relative to the reference range."""
        cbplot = ColorbarTestPlot(image)
        vrange = cbplot.vmax_ref - cbplot.vmin_ref
        cbplot.shift_cmap_vmax(-0.25)
        assert cbplot.axesimage.norm.vmax == pytest.approx(
            cbplot.vmax_ref - 0.25 * vrange
        )
        assert cbplot.axesimage.norm.vmin == cbplot.vmin_ref

    def test_shift_vmin_clipped_to_reference(self, image):
        """A vmin shift should not reduce vmin below the default bound."""
        cbplot = ColorbarTestPlot(image)
        cbplot.shift_cmap_vmin(-1.0)
        assert cbplot.axesimage.norm.vmin == cbplot.vmin_ref

    def test_shift_vmax_clipped_to_reference(self, image):
        """A vmax shift should not increase vmax above the default bound."""
        cbplot = ColorbarTestPlot(image)
        cbplot.shift_cmap_vmax(1.0)
        assert cbplot.axesimage.norm.vmax == cbplot.vmax_ref

    def test_shift_vmin_not_above_vmax(self, image):
        """A vmin shift should not raise vmin above vmax."""
        cbplot = ColorbarTestPlot(image)
        for _ in range(100):
            cbplot.shift_cmap_vmin(0.1)
        assert cbplot.axesimage.norm.vmin < cbplot.axesimage.norm.vmax

    def test_shift_vmax_not_below_vmin(self, image):
        """A vmax shift should not lower vmax below vmin."""
        cbplot = ColorbarTestPlot(image)
        for _ in range(100):
            cbplot.shift_cmap_vmax(-0.1)
        assert cbplot.axesimage.norm.vmax > cbplot.axesimage.norm.vmin

    def test_shift_toolbar_messages(self, image, recording_toolbar):
        """Colormap limit shifts should generate toolbar messages."""
        cbplot = ColorbarTestPlot(image)
        cbplot.figure.canvas.toolbar = recording_toolbar
        cbplot.shift_cmap_vmin(0.1)
        cbplot.shift_cmap_vmax(-0.1)
        assert recording_toolbar.messages[0].startswith("Color map vmin set to")
        assert recording_toolbar.messages[1].startswith("Color map vmax set to")

    def test_scroll_colorbar_lower(self, image):
        """Scroll in the lower half of the colorbar should shift vmin."""
        cbplot = ColorbarTestPlot(image)
        scroll_in_axes(cbplot.cbar_axes, 0.5, 0.25, button="up")
        assert cbplot.axesimage.norm.vmin == pytest.approx(
            cbplot.vmin_ref + 0.02 * (cbplot.vmax_ref - cbplot.vmin_ref)
        )

    def test_scroll_colorbar_upper(self, image):
        """Scroll in the upper half of the colorbar should shift vmax."""
        cbplot = ColorbarTestPlot(image)
        scroll_in_axes(cbplot.cbar_axes, 0.5, 0.75, button="down")
        assert cbplot.axesimage.norm.vmax == pytest.approx(
            cbplot.vmax_ref - 0.02 * (cbplot.vmax_ref - cbplot.vmin_ref)
        )

    def test_cmap_delta(self, image):
        """The colormap shift fraction should be as specified."""
        cbplot = ColorbarTestPlot(image, cmap_delta=0.1)
        assert cbplot.cmap_delta == 0.1
        scroll_in_axes(cbplot.cbar_axes, 0.5, 0.25, button="up")
        assert cbplot.axesimage.norm.vmin == pytest.approx(
            cbplot.vmin_ref + 0.1 * (cbplot.vmax_ref - cbplot.vmin_ref)
        )

    def test_apply_cmap_vmin(self, image):
        """A vmin change may be applied without sharing the change."""
        cbplot = ColorbarTestPlot(image)
        vrange = cbplot.vmax_ref - cbplot.vmin_ref
        cbplot.apply_cmap_vmin(0.25)
        assert cbplot.axesimage.norm.vmin == pytest.approx(
            cbplot.vmin_ref + 0.25 * vrange
        )

    def test_apply_cmap_vmax(self, image):
        """A vmax change may be applied without sharing the change."""
        cbplot = ColorbarTestPlot(image)
        vrange = cbplot.vmax_ref - cbplot.vmin_ref
        cbplot.apply_cmap_vmax(-0.25)
        assert cbplot.axesimage.norm.vmax == pytest.approx(
            cbplot.vmax_ref - 0.25 * vrange
        )

    def test_colorbar_orientation(self, image):
        """The colorbar orientation should be recorded."""
        cbplot = ColorbarTestPlot(image)
        assert cbplot.cbar_orient == "vertical"

    def test_colorbar_absent_not_adjusted(self, image):
        """A plot without a colorbar should not respond to a scroll event."""
        cbplot = ColorbarTestPlot(image)
        cbar_axes, cbplot.cbar_axes = cbplot.cbar_axes, None
        scroll_in_axes(cbar_axes, 0.5, 0.25, button="up")
        assert cbplot.axesimage.norm.vmin == cbplot.vmin_ref
        scroll_in_axes(cbar_axes, 0.5, 0.75, button="down")
        assert cbplot.axesimage.norm.vmax == cbplot.vmax_ref

    @pytest.mark.parametrize("dtype", ["uint8", "int32", "float32", "float64"])
    def test_cmap_limits_type(self, image, dtype):
        """The colormap limits should be floats for any array type."""
        cbplot = AutoscaledColorbarTestPlot((16.0 * image).astype(dtype))
        assert all(isinstance(limit, float) for limit in cbplot.cmap_limits)
        assert cbplot.cmap_limits == (cbplot.vmin_ref, cbplot.vmax_ref)

    @pytest.mark.parametrize("dtype", ["uint8", "int32"])
    def test_shift_autoscaled_integer_limits(self, image, dtype):
        """Shifts should be supported for integer colormap limits.

        Matplotlib records the colormap limits of an array of integer
        type as integers rather than floats when it determines them by
        autoscaling.
        """
        cbplot = AutoscaledColorbarTestPlot((16.0 * image).astype(dtype))
        vrange = cbplot.vmax_ref - cbplot.vmin_ref
        cbplot.shift_cmap_vmin(0.25)
        assert cbplot.cmap_limits[0] == pytest.approx(cbplot.vmin_ref + 0.25 * vrange)
        span = cbplot.cmap_limits[1] - cbplot.cmap_limits[0]
        cbplot.shift_cmap_vmax(-0.25)
        assert cbplot.cmap_limits[1] == pytest.approx(cbplot.vmax_ref - 0.25 * span)

    @pytest.mark.parametrize("dtype", ["uint8", "int32"])
    def test_scroll_autoscaled_integer_limits(self, image, dtype):
        """A colorbar scroll should be supported for integer limits."""
        cbplot = AutoscaledColorbarTestPlot((16.0 * image).astype(dtype))
        vrange = cbplot.vmax_ref - cbplot.vmin_ref
        scroll_in_axes(cbplot.cbar_axes, 0.5, 0.25, button="up")
        assert cbplot.cmap_limits[0] == pytest.approx(cbplot.vmin_ref + 0.02 * vrange)
        span = cbplot.cmap_limits[1] - cbplot.cmap_limits[0]
        scroll_in_axes(cbplot.cbar_axes, 0.5, 0.75, button="down")
        assert cbplot.cmap_limits[1] == pytest.approx(cbplot.vmax_ref - 0.02 * span)

    def test_bounds_default_to_reference_limits(self, image):
        """The adjustment bounds should default to the reference limits."""
        cbplot = ColorbarTestPlot(image)
        assert (cbplot.vmin_bound, cbplot.vmax_bound) == (
            cbplot.vmin_ref,
            cbplot.vmax_ref,
        )

    def test_bounds_from_data_limits(self, image):
        """The adjustment bounds should be the range of the data."""
        cbplot = ClippedColorbarTestPlot(image, 10.0, 20.0)
        assert (cbplot.vmin_ref, cbplot.vmax_ref) == (10.0, 20.0)
        assert (cbplot.vmin_bound, cbplot.vmax_bound) == data_limits(image)

    def test_bounds_not_narrower_than_reference_limits(self, image):
        """Data limits within the reference limits should not be bounds."""
        cbplot = ClippedColorbarTestPlot(image, -10.0, 100.0)
        assert (cbplot.vmin_bound, cbplot.vmax_bound) == (-10.0, 100.0)

    def test_bounds_ignored_for_nonlinear_norm(self, image):
        """Data limits should not bound the adjustment of a nonlinear norm.

        A colormap limit valid for the data is not necessarily valid for
        a nonlinear norm, the vmin of a LogNorm of data including
        nonpositive values being an example.
        """
        cbplot = ClippedColorbarTestPlot(image, None, None, norm=LogNorm())
        assert image.min() == 0.0
        assert cbplot.vmin_ref > 0.0
        assert (cbplot.vmin_bound, cbplot.vmax_bound) == (
            cbplot.vmin_ref,
            cbplot.vmax_ref,
        )

    def test_bounds_ignored_for_nonfinite_data_limits(self, image):
        """Nonfinite data limits should not bound the adjustment."""
        image = image.copy()
        image[0, 0] = np.inf
        cbplot = ClippedColorbarTestPlot(image, 10.0, 20.0)
        assert (cbplot.vmin_bound, cbplot.vmax_bound) == (10.0, 20.0)

    def test_shift_vmin_below_reference(self, image):
        """A vmin shift should be able to widen the colormap range."""
        cbplot = ClippedColorbarTestPlot(image, 10.0, 20.0)
        cbplot.shift_cmap_vmin(-0.5)
        assert cbplot.cmap_limits[0] == pytest.approx(5.0)

    def test_shift_vmax_above_reference(self, image):
        """A vmax shift should be able to widen the colormap range."""
        cbplot = ClippedColorbarTestPlot(image, 10.0, 20.0)
        cbplot.shift_cmap_vmax(0.5)
        assert cbplot.cmap_limits[1] == pytest.approx(25.0)

    def test_shift_vmin_clipped_to_bound(self, image):
        """A vmin shift should not reduce vmin below the lower bound."""
        cbplot = ClippedColorbarTestPlot(image, 10.0, 20.0)
        cbplot.shift_cmap_vmin(-100.0)
        assert cbplot.cmap_limits[0] == cbplot.vmin_bound == image.min()

    def test_shift_vmax_clipped_to_bound(self, image):
        """A vmax shift should not increase vmax above the upper bound."""
        cbplot = ClippedColorbarTestPlot(image, 10.0, 20.0)
        cbplot.shift_cmap_vmax(100.0)
        assert cbplot.cmap_limits[1] == cbplot.vmax_bound == image.max()

    def test_shift_size_relative_to_current_range(self, image):
        """A shift should be relative to the current colormap range."""
        cbplot = ClippedColorbarTestPlot(image, 10.0, 20.0)
        scroll_in_axes(cbplot.cbar_axes, 0.5, 0.25, button="down")
        assert cbplot.cmap_limits[0] == pytest.approx(10.0 - 0.02 * 10.0)

    def test_widening_shifts_accelerate(self, image):
        """Successive widening shifts should grow with the range."""
        cbplot = ClippedColorbarTestPlot(image, 10.0, 20.0)
        cbplot.shift_cmap_vmax(0.5)  # range 10.0 -> 15.0
        assert cbplot.cmap_limits == pytest.approx((10.0, 25.0))
        cbplot.shift_cmap_vmax(0.5)  # range 15.0 -> 22.5
        assert cbplot.cmap_limits == pytest.approx((10.0, 32.5))

    def test_narrowing_shifts_decelerate(self, image):
        """Successive narrowing shifts should shrink with the range."""
        cbplot = ClippedColorbarTestPlot(image, 10.0, 20.0)
        cbplot.shift_cmap_vmin(0.5)  # range 10.0 -> 5.0
        assert cbplot.cmap_limits == pytest.approx((15.0, 20.0))
        cbplot.shift_cmap_vmin(0.5)  # range 5.0 -> 2.5
        assert cbplot.cmap_limits == pytest.approx((17.5, 20.0))

    def test_minimum_span_default(self, image):
        """The minimum colormap range should be a fraction of the initial one."""
        cbplot = ClippedColorbarTestPlot(image, 10.0, 20.0)
        assert cbplot.cmap_span_min == pytest.approx(1e-3 * 10.0)

    def test_narrowing_limited_to_minimum_span(self, image):
        """Repeated narrowing should not reduce the range below the minimum.

        Since each shift is proportional to the current colormap range,
        repeated narrowing would otherwise drive the range towards zero,
        at which point matplotlib expands it again, with erratic
        results.
        """
        cbplot = ClippedColorbarTestPlot(image, 10.0, 20.0)
        for _ in range(40):
            cbplot.shift_cmap_vmin(0.5)
            cbplot.shift_cmap_vmax(-0.5)
        vmin, vmax = cbplot.cmap_limits
        assert vmax - vmin == pytest.approx(cbplot.cmap_span_min)
        assert 10.0 < vmin < vmax < 20.0

    def test_narrowing_limited_to_specified_minimum_span(self, image):
        """The minimum colormap range should be settable by the user."""
        cbplot = ClippedColorbarTestPlot(image, 10.0, 20.0)
        cbplot.cmap_span_min = 1.0
        for _ in range(20):
            cbplot.shift_cmap_vmin(0.5)
        assert cbplot.cmap_limits == pytest.approx((19.0, 20.0))

    def test_widening_to_bound_from_minimum_span(self, image):
        """A range narrowed to the minimum should be able to widen again."""
        cbplot = ClippedColorbarTestPlot(image, 10.0, 20.0)
        for _ in range(40):
            cbplot.shift_cmap_vmin(0.5)
        for _ in range(40):
            cbplot.shift_cmap_vmin(-0.5)
        assert cbplot.cmap_limits[0] == cbplot.vmin_bound

    def test_bound_reached_in_bounded_number_of_shifts(self, image):
        """Traversal of the adjustment range should not depend on its size.

        Since each shift is proportional to the current colormap range,
        the number of shifts required to widen the range from the
        initial limits to the bounds depends on their ratio rather than
        on their difference.
        """
        cbplot = ClippedColorbarTestPlot(image, 10.0, 20.0)
        shifts = 0
        while cbplot.cmap_limits != (cbplot.vmin_bound, cbplot.vmax_bound):
            cbplot.shift_cmap_vmin(-cbplot.cmap_delta)
            cbplot.shift_cmap_vmax(cbplot.cmap_delta)
            shifts += 1
            assert shifts < 200
        assert 50 < shifts < 150

    def test_user_specified_bound(self, image):
        """The adjustment bounds should be settable by the user."""
        cbplot = ClippedColorbarTestPlot(image, 10.0, 20.0)
        cbplot.vmin_bound = 8.0
        cbplot.shift_cmap_vmin(-100.0)
        assert cbplot.cmap_limits[0] == 8.0

    def test_zoom_still_supported(self, image):
        """Zoom support should be provided by the ZoomMixin base class."""
        cbplot = ColorbarTestPlot(image)
        xlim_ref = cbplot.xlim_ref
        cbplot.zoom_view(np.mean(xlim_ref), 2.0, 0.5)
        assert np.diff(cbplot.axes.get_xlim()) < np.diff(xlim_ref)


#: Status keys contributed by each of the feature mixin classes
ZOOM_STATUS_KEYS = ["xlim", "ylim", "xlim_ref", "ylim_ref"]
CMAP_STATUS_KEYS = ["cmap_limits", "cmap_bounds", "cmap_group"]
SLICE_STATUS_KEYS = ["slice_index", "num_slices", "slice_group"]


class TestStatusComposition:
    """Tests for the composition of the plot status by the mixins."""

    @pytest.mark.parametrize(
        "plot_type,keys",
        [
            (kplt.SurfacePlot, []),
            (kplt.LinePlot, ZOOM_STATUS_KEYS),
            (kplt.ContourPlot, ZOOM_STATUS_KEYS + CMAP_STATUS_KEYS),
            (kplt.ImageView, ZOOM_STATUS_KEYS + CMAP_STATUS_KEYS),
            (
                kplt.VolumeView,
                ZOOM_STATUS_KEYS + CMAP_STATUS_KEYS + SLICE_STATUS_KEYS,
            ),
        ],
    )
    def test_status_keys(self, plot_type, keys, image, volume, surface_data):
        """Each plot type should report the status of the features it provides."""
        data = {
            kplt.SurfacePlot: surface_data,
            kplt.LinePlot: image[0],
            kplt.ContourPlot: surface_data,
            kplt.ImageView: image,
            kplt.VolumeView: volume,
        }[plot_type]
        assert list(plot_type(data).status().keys()) == keys

    def test_custom_composition(self):
        """A plot type should report the status of its own mixins alone."""
        assert list(ZoomTestPlot().status().keys()) == ZOOM_STATUS_KEYS

    def test_no_features(self, surface_data):
        """A plot type providing no interactive features should report nothing."""
        assert kplt.SurfacePlot(surface_data).status() == {}

    def test_base_class_status(self):
        """The base class should report nothing of its own."""
        fig, ax = plt.subplots()
        assert Plot(figure=fig, axes=ax).status() == {}

    def test_status_is_a_new_dict(self, image):
        """The reported status should not be shared between calls."""
        iview = kplt.ImageView(image)
        status = iview.status()
        status["xlim"] = None
        assert iview.status()["xlim"] is not None

    def test_values_are_floats(self, image):
        """Numeric values should be floats, whatever matplotlib recorded.

        The type is compared rather than tested with isinstance since
        numpy.float64, which is the type in which matplotlib records
        axis limits, is a subclass of float.
        """
        status = AutoscaledColorbarTestPlot(image.astype(int)).status()
        for key in ZOOM_STATUS_KEYS + ["cmap_limits", "cmap_bounds"]:
            assert all(type(value) is float for value in status[key])


class TestZoomStatus:
    """Tests for the status reported by class ZoomMixin."""

    def test_limits(self):
        """The current and reference axis limits should be reported."""
        zplot = ZoomTestPlot(xlim=(1.0, 3.0), ylim=(-1.0, 5.0))
        status = zplot.status()
        assert status["xlim"] == (1.0, 3.0)
        assert status["ylim"] == (-1.0, 5.0)
        assert status["xlim_ref"] == (1.0, 3.0)
        assert status["ylim_ref"] == (-1.0, 5.0)

    def test_limits_after_zoom(self):
        """The current limits should follow a zoom, the reference limits not."""
        zplot = ZoomTestPlot()
        zplot.zoom_view(5.0, 5.0, 0.5)
        status = zplot.status()
        assert status["xlim"] == pytest.approx((2.5, 7.5))
        assert status["ylim"] == pytest.approx((2.5, 7.5))
        assert status["xlim_ref"] == (0.0, 10.0)
        assert status["ylim_ref"] == (0.0, 10.0)

    def test_inverted_y_axis(self, image):
        """Limits should be reported in the order in which the axes records them."""
        status = kplt.ImageView(image).status()
        assert status["ylim"][0] > status["ylim"][1]


class TestColorbarStatus:
    """Tests for the status reported by class ColorbarMixin."""

    def test_limits_and_bounds(self, image):
        """The colormap limits and adjustment bounds should be reported."""
        cbplot = ClippedColorbarTestPlot(image, 10.0, 20.0)
        status = cbplot.status()
        assert status["cmap_limits"] == cbplot.cmap_limits
        assert status["cmap_bounds"] == (cbplot.vmin_bound, cbplot.vmax_bound)
        assert status["cmap_limits"] != status["cmap_bounds"]

    def test_limits_after_shift(self, image):
        """The reported limits should follow an adjustment of the range."""
        cbplot = ClippedColorbarTestPlot(image, 10.0, 20.0)
        cbplot.shift_cmap_vmin(-0.1)
        status = cbplot.status()
        assert status["cmap_limits"] == cbplot.cmap_limits
        assert status["cmap_limits"][0] < 10.0

    def test_user_specified_bound(self, image):
        """The reported bounds should follow a change to one of them."""
        cbplot = ClippedColorbarTestPlot(image, 10.0, 20.0)
        cbplot.vmin_bound = 8.0
        assert cbplot.status()["cmap_bounds"][0] == 8.0

    def test_no_colorbar(self, image):
        """A plot without a colorbar should report its colormap range.

        The range of such a plot may still be adjusted
        programmatically, unlike the interactive adjustment described by
        its help section.
        """
        iview = kplt.ImageView(image, show_cbar=False)
        assert iview.cbar_axes is None
        assert iview.status()["cmap_limits"] == iview.cmap_limits

    def test_no_share_group(self, image):
        """A plot that shares its colormap range with none should report None."""
        assert kplt.ImageView(image).status()["cmap_group"] is None

    def test_share_group(self, image):
        """The colormap share group of a plot should be reported."""
        iviews = [kplt.ImageView(image) for _ in range(2)]
        group = kplt.share_cmap(iviews)
        assert all(iview.status()["cmap_group"] is group for iview in iviews)


class TestSliceStatus:
    """Tests for the status reported by class SliceMixin."""

    def test_index_and_count(self, volume):
        """The slice index and the number of slices should be reported."""
        vview = kplt.VolumeView(volume)
        status = vview.status()
        assert status["slice_index"] == 0
        assert status["num_slices"] == volume.shape[0]

    def test_index_after_change(self, volume):
        """The reported index should follow a change of the displayed slice."""
        vview = kplt.VolumeView(volume)
        vview.slice_index = 2
        assert vview.status()["slice_index"] == 2

    def test_no_share_group(self, volume):
        """A plot that shares its slice index with none should report None."""
        assert kplt.VolumeView(volume).status()["slice_group"] is None

    def test_share_group(self, volume):
        """The slice share group of a plot should be reported."""
        vviews = [kplt.VolumeView(volume) for _ in range(2)]
        group = kplt.share_slice(vviews)
        assert all(vview.status()["slice_group"] is group for vview in vviews)


class TestClickCallbacks:
    """Tests for the click callbacks registered for a plot."""

    def test_location(self, image):
        """A callback should be called with the location of the click."""
        locations = []
        iview = kplt.ImageView(image)
        iview.connect_click(locations.append)
        click_at_data(iview.axes, 2.0, 3.0)
        assert len(locations) == 1
        assert locations[0].x == pytest.approx(2.0)
        assert locations[0].y == pytest.approx(3.0)
        assert locations[0].slice_index is None

    def test_coordinates_are_floats(self, image):
        """Coordinates should be floats, whatever matplotlib recorded."""
        locations = []
        iview = kplt.ImageView(image)
        iview.connect_click(locations.append)
        click_at_data(iview.axes, 2.0, 3.0)
        # The type is compared rather than tested with isinstance since
        # numpy.float64 is a subclass of float
        assert type(locations[0].x) is float
        assert type(locations[0].y) is float

    def test_location_is_immutable(self, image):
        """The location passed to a callback should not be modifiable.

        The same location is passed to every callback registered for a
        plot, so one callback must not be able to modify what another
        receives.
        """
        locations = []
        iview = kplt.ImageView(image)
        iview.connect_click(locations.append)
        click_at_data(iview.axes, 2.0, 3.0)
        with pytest.raises(AttributeError):
            locations[0].x = 0.0

    @pytest.mark.parametrize(
        "plot_type", [kplt.LinePlot, kplt.ContourPlot, kplt.ImageView, kplt.VolumeView]
    )
    def test_every_plot_type_with_click_support(
        self, plot_type, image, volume, surface_data
    ):
        """Every plot type including the click mixin should report a click."""
        data = {
            kplt.LinePlot: image[0],
            kplt.ContourPlot: surface_data,
            kplt.ImageView: image,
            kplt.VolumeView: volume,
        }[plot_type]
        locations = []
        plot = plot_type(data)
        plot.connect_click(locations.append)
        click_in_axes(plot.axes)
        assert len(locations) == 1
        assert isinstance(locations[0], ClickLocation)

    def test_plot_type_without_click_support(self, surface_data):
        """A plot type that does not include the mixin should have no support.

        A surface plot does not include the mixin, since the 3D axes in
        which it is drawn has no data coordinates to report.
        """
        splot = kplt.SurfacePlot(surface_data)
        assert not isinstance(splot, ClickMixin)
        assert not hasattr(splot, "connect_click")
        assert not splot.handle_click(left_click_event(splot.axes, 0.0, 0.0))

    def test_custom_plot_type(self):
        """A plot type composed in user code should report a click."""
        locations = []
        cplot = ClickTestPlot()
        cplot.connect_click(locations.append)
        click_at_data(cplot.axes, 5.0, 5.0)
        assert len(locations) == 1

    def test_distinct_connection_ids(self, image):
        """Each registration should return a distinct identifier."""
        iview = kplt.ImageView(image)
        cids = [iview.connect_click(lambda loc: None) for _ in range(3)]
        assert len(set(cids)) == 3

    def test_callbacks_called_in_order(self, image):
        """Callbacks should be called in the order in which they were registered."""
        called = []
        iview = kplt.ImageView(image)
        for n in range(3):
            iview.connect_click(lambda loc, n=n: called.append(n))
        click_at_data(iview.axes, 2.0, 3.0)
        assert called == [0, 1, 2]

    def test_registered_callbacks(self, image):
        """The registered callbacks should be reported in registration order."""
        iview = kplt.ImageView(image)
        callbacks = [locations.append for locations in ([], [], [])]
        for callback in callbacks:
            iview.connect_click(callback)
        assert iview.click_callbacks() == callbacks

    def test_same_callback_twice(self, image):
        """A callback registered twice should be called twice."""
        locations = []
        iview = kplt.ImageView(image)
        iview.connect_click(locations.append)
        iview.connect_click(locations.append)
        click_at_data(iview.axes, 2.0, 3.0)
        assert len(locations) == 2

    def test_disconnect(self, image):
        """A disconnected callback should not be called."""
        locations = []
        iview = kplt.ImageView(image)
        cid = iview.connect_click(locations.append)
        iview.disconnect_click(cid)
        click_at_data(iview.axes, 2.0, 3.0)
        assert locations == []
        assert iview.click_callbacks() == []

    def test_disconnect_one_of_several(self, image):
        """Disconnection should not affect the other callbacks."""
        first: list = []
        second: list = []
        iview = kplt.ImageView(image)
        cid = iview.connect_click(first.append)
        iview.connect_click(second.append)
        iview.disconnect_click(cid)
        click_at_data(iview.axes, 2.0, 3.0)
        assert first == []
        assert len(second) == 1

    @pytest.mark.parametrize("cid", [0, 17])
    def test_disconnect_unknown_id(self, cid, image):
        """Disconnection of an unregistered identifier should be ignored."""
        iview = kplt.ImageView(image)
        iview.connect_click(lambda loc: None)
        iview.disconnect_click(cid)
        assert len(iview.click_callbacks()) == 1

    def test_disconnect_twice(self, image):
        """Repeated disconnection of the same identifier should be ignored."""
        iview = kplt.ImageView(image)
        cid = iview.connect_click(lambda loc: None)
        iview.disconnect_click(cid)
        iview.disconnect_click(cid)
        assert iview.click_callbacks() == []

    @pytest.mark.parametrize("button", [2, 3])
    def test_button_other_than_left(self, button, image):
        """A click with a button other than the left should be ignored."""
        locations = []
        iview = kplt.ImageView(image)
        iview.connect_click(locations.append)
        click_at_data(iview.axes, 2.0, 3.0, button=button)
        assert locations == []

    def test_click_in_colorbar_axes(self, image):
        """A click in the colorbar axes of the plot should be ignored."""
        locations = []
        iview = kplt.ImageView(image, show_cbar=True)
        iview.connect_click(locations.append)
        click_in_axes(iview.cbar_axes)
        assert locations == []

    def test_click_in_slider_axes(self, volume):
        """A click in the slider axes of the plot should be ignored."""
        locations = []
        vview = kplt.VolumeView(volume)
        vview.connect_click(locations.append)
        assert vview.slider_axes is not None
        click_in_axes(vview.slider_axes)
        assert locations == []

    def test_no_callbacks_registered(self, image):
        """A click should not be claimed by a plot with no callbacks."""
        iview = kplt.ImageView(image)
        assert not iview.handle_click(left_click_event(iview.axes, 2.0, 3.0))

    def test_click_claimed(self, image):
        """A click reported to a callback should be claimed by the plot."""
        iview = kplt.ImageView(image)
        iview.connect_click(lambda loc: None)
        assert iview.handle_click(left_click_event(iview.axes, 2.0, 3.0))

    def test_navigation_mode(self, image, recording_toolbar):
        """A click while a toolbar navigation mode is active should be ignored."""
        locations = []
        iview = kplt.ImageView(image)
        iview.figure.canvas.toolbar = recording_toolbar
        recording_toolbar.mode = "pan/zoom"
        iview.connect_click(locations.append)
        click_at_data(iview.axes, 2.0, 3.0)
        assert locations == []

    def test_navigation_mode_inactive(self, image, recording_toolbar):
        """A click with a toolbar but no navigation mode should be reported."""
        locations = []
        iview = kplt.ImageView(image)
        iview.figure.canvas.toolbar = recording_toolbar
        recording_toolbar.mode = ""
        iview.connect_click(locations.append)
        click_at_data(iview.axes, 2.0, 3.0)
        assert len(locations) == 1

    def test_no_toolbar(self, image):
        """A click in a figure with no toolbar should be reported."""
        iview = kplt.ImageView(image)
        assert iview.figure.canvas.toolbar is None
        assert not iview.navigation_active()


class TestVolumeClickLocation:
    """Tests for the slice index reported with a click in a volume view."""

    def test_slice_index(self, volume):
        """The location should include the displayed slice index."""
        locations = []
        vview = kplt.VolumeView(volume)
        vview.connect_click(locations.append)
        click_at_data(vview.axes, 2.0, 3.0)
        assert locations[0].slice_index == 0

    def test_slice_index_after_change(self, volume):
        """The reported index should be that displayed when the click occurred."""
        locations = []
        vview = kplt.VolumeView(volume)
        vview.connect_click(locations.append)
        click_at_data(vview.axes, 2.0, 3.0)
        vview.slice_index = 2
        click_at_data(vview.axes, 1.0, 1.0)
        assert [location.slice_index for location in locations] == [0, 2]

    def test_coordinates_within_slice(self, volume):
        """The coordinates should be those of the displayed slice."""
        locations = []
        vview = kplt.VolumeView(volume)
        vview.connect_click(locations.append)
        vview.slice_index = 3
        click_at_data(vview.axes, 2.0, 3.0)
        assert locations[0].x == pytest.approx(2.0)
        assert locations[0].y == pytest.approx(3.0)


class TestClickInData:
    """Tests for the exclusion of clicks outside the data of a plot."""

    @pytest.fixture
    def line_plot(self):
        """A line plot, the axes of which extends beyond its data."""
        x = np.linspace(0.0, 10.0, 32)
        return kplt.LinePlot(x, x**2)

    def test_axes_extends_beyond_data(self, line_plot):
        """The fixture should provide a margin in which to click.

        The axes of a line plot is padded beyond the range of the data
        plotted in it, which is what makes a click within the axes but
        outside the data possible at all; the axes of an image view, in
        contrast, matches the extent of the image.
        """
        xlim = line_plot.axes.get_xlim()
        assert xlim[0] < line_plot.axes.dataLim.intervalx[0]
        assert xlim[1] > line_plot.axes.dataLim.intervalx[1]

    def test_click_within_data(self, line_plot):
        """A click within the data should be reported."""
        locations = []
        line_plot.connect_click(locations.append)
        click_at_data(line_plot.axes, 5.0, 25.0)
        assert len(locations) == 1

    @pytest.mark.parametrize(
        "xdata,ydata", [(-0.3, 50.0), (10.3, 50.0), (5.0, -2.0), (5.0, 102.0)]
    )
    def test_click_outside_data(self, xdata, ydata, line_plot):
        """A click in the margin around the data should not be reported."""
        locations = []
        line_plot.connect_click(locations.append)
        click_at_data(line_plot.axes, xdata, ydata)
        assert locations == []

    def test_predicate(self, line_plot):
        """The predicate should distinguish the data from the margin."""
        assert line_plot.click_in_data(left_click_event(line_plot.axes, 5.0, 25.0))
        assert not line_plot.click_in_data(left_click_event(line_plot.axes, -0.3, 50.0))

    def test_image_edge_pixel(self, image):
        """A click in the outermost pixel of an image should be reported.

        The data limits of an image view are the extent of the image,
        which includes the outer half of each boundary pixel, so every
        click within the axes is within the data. A click on the exact
        boundary is not tested, since the round trip of the coordinates
        through the display transform can place it either side.
        """
        locations = []
        iview = kplt.ImageView(image)
        iview.connect_click(locations.append)
        click_at_data(iview.axes, -0.45, -0.45)
        assert len(locations) == 1

    def test_image_with_widened_axes(self, image):
        """A click beyond an image in a widened axes should not be reported.

        The axes of an image view matches the extent of the image, so a
        click outside the image requires axis limits set by the user.
        """
        locations = []
        iview = kplt.ImageView(image)
        iview.connect_click(locations.append)
        iview.axes.set_xlim(-2.0, 8.0)
        click_at_data(iview.axes, -1.5, 3.0)
        assert locations == []
        click_at_data(iview.axes, 2.0, 3.0)
        assert len(locations) == 1

    def test_zoomed_plot(self, line_plot):
        """A click within the data of a zoomed plot should be reported.

        The data limits of an axes are unchanged by a zoom, which
        changes only its view limits.
        """
        locations = []
        line_plot.connect_click(locations.append)
        line_plot.zoom_view(5.0, 25.0, 0.5)
        click_at_data(line_plot.axes, 5.0, 25.0)
        assert len(locations) == 1
