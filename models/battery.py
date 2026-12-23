"""two 70 mm battery leads, routed with >=8 mm bends and a straight 13 mm tail."""
import cadquery as cq
import numpy as np
from scipy.interpolate import BSpline
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge
from OCP.Geom import Geom_BSplineCurve
from OCP.gp import gp_Pnt
from OCP.TColgp import TColgp_Array1OfPnt
from OCP.TColStd import TColStd_Array1OfReal, TColStd_Array1OfInteger

# cubic control points in mm from the bottom's inside face; the pack is rolled 90 degrees and yawed 80 degrees.
poles = np.array([
    [
        [-34.325568, 15.283923, 36.3],
        [-38.848063, 19.078747, 36.3],
        [-37.992461936, 30.117022242, 38.145352686],
        [-34.319714272, 34.040938643, 45.05639146],
        [-27.551752309, 33.721479418, 48.647919811],
        [-22.226740983, 26.192501541, 51.163698283],
        [-23.0, 16.3, 46.237831615],
        [-23.0, 16.3, 36.6],
    ],
    [
        [-34.325568, 15.283923, 41.1],
        [-38.258666, 18.584184, 41.1],
        [-38.828675415, 28.0434197, 46.320005555],
        [-32.751070247, 29.248345534, 53.228211948],
        [-26.899539664, 29.702963818, 55.641702746],
        [-17.959202893, 26.064707608, 54.041178712],
        [-15.8, 16.3, 43.985979205],
        [-15.8, 16.3, 36.6],
    ],
])
knots = [0, .2, .4, .6, .8, 1]
mults = [4, 1, 1, 1, 1, 4]
curves = [BSpline(np.repeat(knots, mults), points, 3) for points in poles]


def path(index):
    points = TColgp_Array1OfPnt(1, 8)
    values = TColStd_Array1OfReal(1, 6)
    counts = TColStd_Array1OfInteger(1, 6)
    for i, point in enumerate(poles[index], 1):
        points.SetValue(i, gp_Pnt(*point))
    for i, (knot, count) in enumerate(zip(knots, mults), 1):
        values.SetValue(i, knot)
        counts.SetValue(i, count)
    curve = Geom_BSplineCurve(points, values, counts, 3)
    bend = cq.Edge(BRepBuilderAPI_MakeEdge(curve).Edge())
    tail = cq.Edge.makeLine(bend.endPoint(), bend.endPoint() + cq.Vector(0, 0, -13))
    return cq.Wire.assembleEdges([bend, tail])


def lead(index, radius=2.25):
    plane = cq.Plane(origin=tuple(poles[index, 0]), normal=tuple(curves[index](0, nu=1)))
    return cq.Workplane(plane).circle(radius).sweep(path(index), isFrenet=False)


def cable_clip():
    # a roof saddle at x=-30 captures both leads beside the battery.
    centers = [curves[i](u)[[1, 2]] for i, u in enumerate((0.528867108147, 0.492489003802))]
    plane = cq.Plane(origin=(-30, 0, 0), xDir=(0, 1, 0), normal=(1, 0, 0))
    outer = cq.Workplane(plane).center(*centers[0]).circle(3.9).extrude(2, both=True)
    outer = outer.union(cq.Workplane(plane).center(*centers[1]).circle(3.9).extrude(2, both=True))
    bores = lead(0, 2.8).union(lead(1, 2.8))
    y, z = centers[0]
    mouth = cq.Workplane(plane).center(y, z-5).rect(4, 10).extrude(3, both=True)
    return outer.cut(bores).cut(mouth)
