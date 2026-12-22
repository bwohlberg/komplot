import numpy as np
from imageio.v3 import imread

import komplot as kplt

"""
Load examples image and volume.
"""
img = imread("imageio:camera.png")
vol = imread("imageio:stent.npz")


"""
Register a callback that is called on a cursor click within a plot, printing the coordinates of the click and the value of the pixel at that location. Only clicks over the displayed image are reported, and not those while a navigation mode of the figure toolbar is active, i.e. while pan or zoom is selected.
"""


def report_click(loc):
    # Index of the pixel containing the click. It is clipped since a click
    # on the outer edge of a boundary pixel rounds to an index just beyond
    # the end of the corresponding axis.
    row = min(int(loc.y + 0.5), img.shape[0] - 1)
    col = min(int(loc.x + 0.5), img.shape[1] - 1)
    print(f"x: {loc.x:7.2f}  y: {loc.y:7.2f}  img[{row}, {col}]: {img[row, col]}")


iv = kplt.imview(img, cmap="viridis", title="Click Within the Image", show_cbar=True)
iv.connect_click(report_click)


"""
The state of the interactive features of a plot is reported as a dict by its :meth:`~komplot.Plot.status` method. The status is assembled from the classes of which the plot is composed, so that it describes the features that are actually available in that plot: the volume views below report the bounds of the zoom window together with the reference limits to which zoom out is constrained, the colormap range and the bounds within which it may be adjusted, and the index of the displayed slice together with the number of slices. Each shared property also reports the share group to which the plot belongs, which is ``None`` for a plot that does not share that property.
"""

fig, ax = kplt.subplots(
    nrows=1, ncols=2, cbar=True, slider=True, sharex=True, sharey=True, figsize=(10, 8)
)
fig.suptitle("Shared Volume Views", fontsize=14)
vv0 = kplt.volview(vol, slice_axis=2, title="Axis 0-1 Slices", ax=ax[0])
vv1 = kplt.volview(vol, slice_axis=1, title="Axis 0-2 Slices", ax=ax[1])
kplt.share_slice([vv0, vv1])
kplt.share_cmap([vv0, vv1])
vv0.slice_index = 100
fig.show()

for name, value in vv0.status().items():
    print(f"{name:12}: {value}")


"""
The plots of a figure are returned by :func:`komplot.plots`, in the order in which they were created, and the plot that owns an axes by :func:`komplot.plot_for_axes`, so that a plot may be reached from the figure or the axes in which it was created rather than from the value returned by the plotting function. A click callback is removed by passing the identifier returned by its registration to :meth:`~komplot.ClickMixin.disconnect_click`.
"""

fig, ax = kplt.subplots(nrows=1, ncols=2, cbar=[True, False], figsize=(12, 5))
fig.suptitle("An Image View and a Line Plot", fontsize=14)
kplt.imview(img, cmap="viridis", title="Image View", ax=ax[0])
kplt.plot(
    np.arange(img.shape[1]),
    img[img.shape[0] // 2],
    xlabel="column",
    ylabel="value",
    title="Central Row of the Image",
    ax=ax[1],
)
fig.show()

print("plots of the figure:", [type(plot).__name__ for plot in kplt.plots(fig)])
image_plot = kplt.plot_for_axes(ax[0])
print("plot owning the first axes:", type(image_plot).__name__)

cid = image_plot.connect_click(report_click)
image_plot.disconnect_click(cid)
print("callback registered and removed again")


# Wait for enter on keyboard
input()
