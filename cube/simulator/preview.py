import numpy as np

from cube.core import Frame


def preview(frame: Frame):
    import matplotlib.pyplot as plt

    rgb = frame.snapshot()
    x, y, z = np.nonzero(rgb.any(axis=-1))
    fig = plt.figure(facecolor="#111827")
    ax = fig.add_subplot(projection="3d", facecolor="#111827")
    ax.set_box_aspect((1, 1, 1))
    for axis, name in zip((ax.xaxis, ax.yaxis, ax.zaxis), ("X", "Y", "Z")):
        axis.set_pane_color((0.05, 0.08, 0.12, 1))
        axis.set_label_text(name, color="white")
        axis.set_ticks(range(8))
    ax.tick_params(colors="white")
    ax.set(xlim=(-.5, 7.5), ylim=(-.5, 7.5), zlim=(-.5, 7.5))
    ax.view_init(elev=15, azim=-155)
    ax.scatter(x, y, z, c=rgb[x, y, z] / 255, s=90, depthshade=False)
    plt.show()
    return fig
