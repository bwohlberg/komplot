from imageio.v3 import imread

import komplot as kplt

imc = imread("imageio:immunohistochemistry.png")
img = imc[..., 0]


"""
We can view both images as subplots within the same figure, but a colorbar attached to the second image takes the space for itself from the axes of that image, with the undesirable result that the two images are displayed at different sizes.
"""

fig, ax = kplt.subplots(nrows=1, ncols=2, figsize=(16, 8), gridspec_kw={"wspace": 0.1})
fig.suptitle("Colorbar Attached to the Axes", fontsize=14)
kplt.imview(imc, title="Colour Image", ax=ax[0])
kplt.imview(
    img,
    cmap=kplt.cm.coolwarm,
    title="Monochrome Image",
    show_cbar=True,
    ax=ax[1],
)
fig.show()


"""
The solution is to reserve the space for the colorbar within the layout of the figure itself, via the `cbar` parameter of :func:`komplot.subplots`, which specifies the plots for which space is to be reserved. The images are then of equal size, and remain so when the figure is resized, since none of the space of either of them is taken by the colorbar. A colorbar is displayed by default in an axes for which space has been reserved. The space between the images is specified as usual by `wspace`, as a fraction of the width of an image, the default being that of matplotlib itself. We can also share x and y axes so that a zoom in one image is replicated in the other (this is, of course, only possible in the interactive version of this demonstration script).
"""

fig, ax = kplt.subplots(
    nrows=1,
    ncols=2,
    cbar=[False, True],
    sharex=True,
    sharey=True,
    figsize=(16, 8),
    gridspec_kw={"wspace": 0.1},
)
fig.suptitle("Colorbar in Reserved Space", fontsize=14)
kplt.imview(imc, title="Colour Image", ax=ax[0])
kplt.imview(img, cmap=kplt.cm.coolwarm, title="Monochrome Image", ax=ax[1])
fig.show()


"""
Space may be reserved for every plot of a figure, each of which then has a colorbar of its own. The side on which it is reserved is specified by `cbar_location`, its size by `cbar_size`, and the space between a plot and its colorbar by `cbar_pad`, the sizes being fractions of the size of a plot, so that the layout is unchanged by a resize of the figure. Since each image has a colorbar of its own, the images may be displayed with different colormaps; placing them in a colormap share group nevertheless applies an interactive adjustment of the range of either of them to both.
"""

fig, ax = kplt.subplots(
    nrows=1,
    ncols=2,
    cbar=True,
    cbar_location="bottom",
    cbar_size=0.04,
    cbar_pad=0.12,
    sharex=True,
    sharey=True,
    figsize=(14, 8),
    gridspec_kw={"wspace": 0.1},
)
fig.suptitle("A Colorbar for Each Image", fontsize=14)
iv0 = kplt.imview(imc[..., 0], cmap="Reds_r", title="Channel 0", ax=ax[0])
iv1 = kplt.imview(imc[..., 1], cmap="Greens_r", title="Channel 1", ax=ax[1])
kplt.share_cmap([iv0, iv1])
fig.show()


# Wait for enter on keyboard
input()
