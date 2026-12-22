from imageio.v3 import imread

from komplot import imview

"""
Load examples images.
"""
img = imread("imageio:camera.png")
imc = imread("imageio:immunohistochemistry.png")


"""
Display a colour image. The plot object that is returned provides access to the components of the plot and to the state of its interactive features.
"""
iv = imview(imc, title="Colour Image")


"""
Display a monochrome image with a specified colormap and a colorbar. The colorbar is attached to the axes of the plot, taking the space for it from the image itself, which is why an image with a colorbar is smaller than one without. Space may instead be reserved for it within the layout of the figure, as the colorbar examples show.
"""
iv = imview(img, cmap="viridis", show_cbar=True, title="Monochrome Image")


"""
The colormap range is the range of the displayed data by default. A narrower one may be specified by `vmin_quantile`, which sets the limits to that quantile of the data and to its complement, so that extreme values do not compress the range into which the rest of the data is mapped. It is only the initial range: since the interactive adjustment of the colormap range is bounded by the range of the data rather than by the initial range, a range narrowed in this way may be widened again to include all of the data.
"""
iv = imview(
    img,
    cmap="viridis",
    vmin_quantile=1e-2,
    show_cbar=True,
    title="Colormap Range from Quantiles",
)


input()
