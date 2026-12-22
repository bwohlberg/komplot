[![Python \>= 3.11](https://img.shields.io/badge/python-3.11+-green.svg)](https://www.python.org/)
[![Package License](https://img.shields.io/github/license/bwohlberg/komplot.svg)](https://github.com/bwohlberg/komplot/blob/main/LICENSE)
[![Code style](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
[![Documentation Status](https://readthedocs.org/projects/komplot/badge/?version=latest)](https://komplot.readthedocs.io/en/latest/?badge=latest)
[![PyPI package version](https://badge.fury.io/py/komplot.svg)](https://badge.fury.io/py/komplot)
[![PyPI download statistics](https://static.pepy.tech/personalized-badge/komplot?period=total&left_color=grey&right_color=brightgreen&left_text=downloads)](https://pepy.tech/project/komplot)
[![Conda Forge Release](https://img.shields.io/conda/vn/conda-forge/komplot.svg)](https://anaconda.org/conda-forge/komplot)
[![Conda Forge Downloads](https://img.shields.io/conda/dn/conda-forge/komplot.svg)](https://anaconda.org/conda-forge/komplot)
[![Run notebook on google colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/bwohlberg/komplot/blob/main/examples/komplot.ipynb)


# KomPlot

KomPlot provides a convenience layer around selected [matplotlib](https://matplotlib.org) plotting functions, making it possible to construct a useful plot in a single function call, which is particularly useful for use within an interactive [ipython](https://ipython.org) or [JupyterLab](https://jupyter.org) session. KomPlot also provides a number of interactive controls, including zooming by mouse wheel scroll, colormap shifts when viewing images, shifting between displayed slices of a volume, and a display of the controls available within a figure, with the colormap range or the displayed slice optionally shared between plots. Space for colorbars and volume slice sliders may be reserved within the layout of a figure, so that the plots themselves are not resized to accommodate them.


## Installation

The [online documentation](https://komplot.rtfd.io) includes [installation instructions](https://komplot.rtfd.io/en/stable/install.html).


## Usage Examples

Usage examples are available in directory `examples`. The same material is covered by a [Jupyter notebook](examples/komplot.ipynb), which may be run on [google colab](https://colab.research.google.com/github/bwohlberg/komplot/blob/main/examples/komplot.ipynb).


## Tests

The test suite is in directory `test`. To run it, install the test requirements
and run `pytest` in the root directory of the source distribution

```
pip install -e ".[tests]"
pytest
```


## License

KomPlot is distributed as open-source software under a BSD 3-Clause License (see the `LICENSE` file for details).
