import numpy as np

import komplot as kplt

"""
Define an `x` array and three 1-d functions of it.
"""
x = np.linspace(-1, 1, 101)
y1 = np.abs(x)
y2 = np.abs(x) ** 1.5
y3 = x**2


"""
Plot the three functions on the same axes. Note that the function :func:`komplot.plot_` discards its return value, while :func:`komplot.plot` does not. Both are used here as a test that both versions function correctly.
"""
kplt.plot_(
    x,
    np.stack((y1, y2, y3)).T,
    xlabel="x",
    ylabel="y",
    title="Three Functions of x",
    legend=("$|x|$", "$|x|^{(3/2)}$", "$x^2$"),
    legend_loc="upper center",
)


"""
We can also create a plot and then add to it. In this case we need to create the figure object separately and pass it as argument to the :func:`komplot.plot` function so that it doesn't automatically call :meth:`fig.show() <matplotlib.figure.Figure.show>` after the first plot call.
"""
fig, ax = kplt.subplots()
kplt.plot(
    x,
    np.stack((y1, y2, y3)).T,
    xlabel="x",
    ylabel="y",
    title="Adding to an Existing Plot",
    legend=("$|x|$", "$|x|^{(3/2)}$", "$x^2$"),
    legend_loc="upper center",
    ax=ax,
)
kplt.plot(x[::5], y1[::5], lw=0, ms=8.0, marker="o", ax=ax)
fig.show()


"""
Either axis of a plot may be set to log scale by the `xlog` and `ylog` parameters. Passing ``True`` selects a log scale with the default properties, while properties such as the base may be specified by passing a dict of keyword arguments for :meth:`matplotlib.axes.Axes.set_xscale` or :meth:`matplotlib.axes.Axes.set_yscale` instead, so that the two axes may have distinct properties.
"""
xl = np.logspace(0, 3, 101)
kplt.plot_(
    xl,
    np.stack((xl, xl**1.5, xl**2)).T,
    xlog=True,
    ylog={"base": 2},
    xlabel="x",
    ylabel="y",
    title="Log Scale Plot",
    legend=("$x$", "$x^{(3/2)}$", "$x^2$"),
    legend_loc="upper left",
)


input()
