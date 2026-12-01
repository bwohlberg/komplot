from imageio.v3 import imread

from komplot import imview, share_cmap, subplots

"""
Load examples images.
"""
img = imread("imageio:camera.png")
imc = imread("imageio:immunohistochemistry.png")


"""
Plot an image and return an image state object.
"""
iv = imview(imc)


"""
Plot two images as subplots of the same figure.
"""
fig, ax = subplots(
    nrows=1, ncols=2, cbar=True, sharex=True, sharey=True, figsize=(18, 8)
)
iv0 = imview(img, cmap="Greys", ax=ax[0])
iv1 = imview(img, cmap="Blues", ax=ax[1])
share_cmap([iv0, iv1])
fig.show()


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


iv = imview(img, title="Click within the image", show_cbar=True)
iv.connect_click(report_click)


input()
