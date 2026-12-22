"""Preview render for the Trident model (run with freecadcmd.exe after build_plate.py)."""
import os, FreeCAD as App, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
d = os.path.dirname(os.path.abspath(__file__))  # hardware/REV_A/mech/
doc = App.openDocument(os.path.join(d, "model", "trident_plate.FCStd")); doc.recompute()
L = np.array([0.3, -0.5, -0.8]); L /= np.linalg.norm(L)
def tris(shape, rgb, tol=0.3):
    pts, tr = shape.tessellate(tol); P=[];C=[]
    for t in tr:
        p = [np.array((pts[i].x, pts[i].y, pts[i].z)) for i in t]
        n = np.cross(p[1]-p[0], p[2]-p[0]); nn = np.linalg.norm(n)
        k = 0.4 + 0.6*abs((n/nn)@L) if nn else 0.7
        P.append(p); C.append(tuple(min(1, c*k+0.05) for c in rgb))
    return P, C
fig = plt.figure(figsize=(16, 9)); ax = fig.add_subplot(111, projection="3d")
P, C = tris(doc.getObject("Plate").Shape, (0.70, 0.75, 0.80))
cols = {"PSU_LRS100": (0.62,0.64,0.66), "PSU_Terminals": (0.1,0.6,0.1), "DistributionPCB": (0.2,0.55,0.3),
        "DistributionPCB_Parts": (0.3,0.35,0.75), "Standoffs": (0.85,0.68,0.3), "PCBs": (0.1,0.1,0.16),
        "IecInlet": (0.12,0.12,0.12)}
for n, c in cols.items():
    o = doc.getObject(n)
    if o: p, cc = tris(o.Shape, c); P += p; C += cc
ax.add_collection3d(Poly3DCollection(P, facecolors=C, edgecolors="none"))
ax.set_xlim(-150, 150); ax.set_ylim(-150, 150); ax.set_zlim(-150, 150); ax.set_box_aspect((1,1,1), zoom=1.45)
ax.view_init(-70, 90, roll=0); ax.set_axis_off(); ax.set_title("from behind (back plate removed): PSU terminals and distribution PCB")
fig.savefig(os.path.join(d, "preview", "trident_inside_preview.png"), dpi=110, bbox_inches="tight")
