"""Preview render for the Trident model (run with freecadcmd.exe after build_plate.py)."""
import os
import FreeCAD as App
import Part
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

d = os.path.dirname(os.path.abspath(__file__))  # hardware/REV_A/mech/
doc = App.openDocument(os.path.join(d, "model", "trident_plate.FCStd"))
doc.recompute()
L = np.array([0.3, -0.5, 0.8]); L /= np.linalg.norm(L)


def tris(shape, rgb, tol=0.3):
    pts, tr = shape.tessellate(tol)
    polys, cols = [], []
    for t in tr:
        p = [np.array((pts[i].x, pts[i].y, pts[i].z)) for i in t]
        n = np.cross(p[1] - p[0], p[2] - p[0]); nn = np.linalg.norm(n)
        k = 0.4 + 0.6 * abs((n / nn) @ L) if nn else 0.7
        polys.append(p); cols.append(tuple(min(1, c * k + 0.05) for c in rgb))
    return polys, cols


fig = plt.figure(figsize=(21, 7))
ax = fig.add_subplot(1, 3, 1, projection="3d")
P, C = tris(doc.getObject("Plate").Shape, (0.70, 0.75, 0.80))
grp = doc.getObject("BitaxePreview")
for o in (grp.Group if grp else []) + [doc.getObject("BackPlate")]:
    p, c = tris(o.Shape, o.PreviewColor[:3], 0.5)
    P += p; C += c
ax.add_collection3d(Poly3DCollection(P, facecolors=C, linewidths=0))
ax.set_xlim(-150, 150); ax.set_ylim(-150, 150); ax.set_zlim(-120, 180)
ax.view_init(35, -65); ax.set_axis_off(); ax.set_title("folded plate + Bitaxe stand-ins (preview only)")
ax.computed_zorder = False
axb = fig.add_subplot(1, 3, 2, projection="3d")
axb.add_collection3d(Poly3DCollection(P, facecolors=C, linewidths=0))
axb.set_xlim(-150, 150); axb.set_ylim(-150, 150); axb.set_zlim(-150, 150)
axb.view_init(-30, -115); axb.set_axis_off(); axb.set_title("from behind: back plate with keyholes")

ax2 = fig.add_subplot(1, 3, 3)
un = doc.getObject("Unfold").Shape
face = max(un.Faces, key=lambda f: f.Area)
for e in face.Edges:
    q = e.discretize(60); ax2.plot([v.x for v in q], [v.y for v in q], "k-", lw=0.8)
pcbs = doc.getObject("PCBs")
if pcbs:
    for s in pcbs.Shape.Solids:
        b = s.BoundBox
        ax2.add_patch(plt.Rectangle((b.XMin, b.YMin), b.XLength, b.YLength, fill=False, ec="tab:blue", ls="--", lw=1))
        ax2.text(b.Center.x, b.YMin + 5, "Bitaxe (front up)", color="tab:blue", ha="center")
ax2.set_aspect("equal"); ax2.set_title("flat pattern %.1f x %.1f mm" % (face.BoundBox.XLength, face.BoundBox.YLength))
plt.tight_layout(); plt.savefig(os.path.join(d, "preview", "trident_plate_preview.png"), dpi=110)
