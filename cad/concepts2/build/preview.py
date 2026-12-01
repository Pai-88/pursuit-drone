# Offline shaded preview of the top surfaces (no CAD): orthographic iso view of the height field with the inlets cut.
import sys, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import LightSource
from surface import field, xf, yf, XX, YY, OUT, FLARE, Q
from layout import MOTORS, XFACE
import shapely
names = sys.argv[2:] or list(OUT)
fig = plt.figure(figsize=(6.2 * len(names), 9))
for i, n in enumerate(names):
    z = field(n); rim = OUT[n].buffer(FLARE, Q)
    ins = shapely.contains(rim, shapely.points(XX.ravel(), YY.ravel())).reshape(XX.shape) & (XX <= XFACE)
    for m in MOTORS:
        ins &= (XX - m[0]) ** 2 + (YY - m[1]) ** 2 > 28.75 ** 2
    Z = np.where(ins, z, np.nan)
    for row, (el, az) in enumerate(((32, -142), (90, -90))):
        ax = fig.add_subplot(2, len(names), 1 + i + row * len(names), projection='3d', proj_type='ortho')
        ls = LightSource(azdeg=315, altdeg=48)
        rgb = ls.shade(np.nan_to_num(Z, nan=15.0), cmap=plt.cm.gray, vert_exag=2.2, blend_mode='soft', vmin=-8, vmax=30)
        ax.plot_surface(XX, YY, Z, facecolors=rgb, rstride=1, cstride=1, linewidth=0, antialiased=False, shade=False)
        ax.set_box_aspect((np.ptp(xf), np.ptp(yf), 34)); ax.set_zlim(0, 34); ax.view_init(el, az); ax.set_axis_off()
        if row == 0: ax.set_title(n)
plt.tight_layout(); plt.savefig(sys.argv[1], dpi=75)
