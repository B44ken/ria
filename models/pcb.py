"""mechanical references read from the control board; rear is -y."""
from functools import cache
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import cadquery as cq
import numpy as np
import sexpdata
from shapely.geometry import LineString
from shapely.ops import polygonize

folder = Path(__file__).resolve().parents[1] / 'pcb'
board = sexpdata.loads((folder / 'ria.kicad_pcb').read_text())


def entries(node, key):
    return [v for v in node if isinstance(v, list) and v and str(v[0]) == key]


def value(node, key):
    return entries(node, key)[0][1:]


edges = [g for kind in ('gr_line', 'gr_arc') for g in entries(board, kind)
         if value(g, 'layer') == ['Edge.Cuts']]
paths = []
for g in edges:
    if str(g[0]) == 'gr_arc':
        arc = cq.Edge.makeThreePointArc(*[cq.Vector(*value(g, k), 0) for k in ('start', 'mid', 'end')])
        points = [(round(p.x, 8), round(p.y, 8)) for p in arc.positions(np.linspace(0, 1, 33))]
        points[0], points[-1] = value(g, 'start'), value(g, 'end')
    else:
        points = [value(g, 'start'), value(g, 'end')]
    paths.append(LineString(points))
outline, = polygonize(paths)
cy = (outline.bounds[1] + outline.bounds[3])/2
# center on the board bounding box, including its front notch.
cx = (outline.bounds[0] + outline.bounds[2])/2
thickness = value(entries(board, 'general')[0], 'thickness')[0]
footprints = {next(p[2] for p in entries(f, 'property') if p[1] == 'Reference'): f
              for f in entries(board, 'footprint')}


def xy(point):
    return point[0] - cx, cy - point[1]


def position(footprint, point=(0, 0)):
    transform = entries(footprint, 'transform')[0]
    x, y = value(transform, 'translate')
    a = np.radians(value(transform, 'rotate')[0])
    px, py = point
    return xy((x + px*np.cos(a) + py*np.sin(a), y - px*np.sin(a) + py*np.cos(a)))


contacts = [(ref, position(f, value(p, 'at')[:2]), value(p, 'drill')[0])
            for ref, f in footprints.items() if ref in {f'MOTOR-J{i}' for i in range(3, 9)}
            for p in entries(f, 'pad')]


def substrate():
    boundary = []
    for g in edges:
        points = [cq.Vector(*xy(value(g, k)), 0)
                  for k in (('start', 'mid', 'end') if str(g[0]) == 'gr_arc' else ('start', 'end'))]
        boundary.append(cq.Edge.makeThreePointArc(*points) if str(g[0]) == 'gr_arc'
                        else cq.Edge.makeLine(*points))
    wire = cq.Wire.assembleEdges(boundary)
    shape = cq.Workplane('XY').add(wire).toPending().extrude(thickness)
    for f in footprints.values():
        for pad in entries(f, 'pad'):
            drills = entries(pad, 'drill')
            if drills and isinstance(drills[0][1], (int, float)):
                shape = shape.cut(cq.Workplane('XY').center(*position(f, value(pad, 'at')[:2]))
                                  .circle(drills[0][1]/2).extrude(thickness))
    return shape


@cache
def step(name):
    return cq.importers.importStep(str(folder / '3dmodels/ria.3dshapes' / name)).val()


@cache
def connectors():
    # the tall connectors determine the shelf clearance. usb has no supplied step model.
    result = {}
    for ref, f in footprints.items():
        if ref.startswith(('ENC-J', 'SERVO-J')) or ref in ('MOTOR-J1', 'MOTOR-J2', 'POWER-J1', 'ESP-U1'):
            model = entries(f, 'model')[0]
            shape = step(Path(model[1]).name)
            offset = value(entries(model, 'offset')[0], 'xyz')
            angle = value(entries(f, 'transform')[0], 'rotate')[0]
            result[ref] = shape.translate(tuple(offset)).rotate((0, 0, 0), (0, 0, 1), angle) \
                .translate((*position(f), thickness))
    f = footprints['USB-J1']
    result['USB-J1'] = cq.Workplane('XY').box(8.94, 7.3, 3.2, centered=(True, True, False)) \
        .translate((*position(f, (0, 1.319097)), thickness)).val()
    return result


def visual_meshes():
    """Populated board from KiCad, grouped by reference with native materials."""
    import trimesh
    from trimesh.transformations import rotation_matrix

    with TemporaryDirectory(prefix='ria-pcb-') as directory:
        path = Path(directory) / 'board.glb'
        subprocess.run(['kicad-cli', 'pcb', 'export', 'glb', '--output', str(path),
                        '--subst-models', '--no-dnp', '--no-board-body', '--include-pads',
                        '--include-silkscreen', '--user-origin', f'{cx}x{cy}mm',
                        str(folder / 'ria.kicad_pcb')], check=True)
        scene = trimesh.load(path)
    groups = {}
    for node in scene.graph.nodes_geometry:
        ancestor = node
        while ancestor not in footprints and ancestor != scene.graph.base_frame:
            ancestor = scene.graph.transforms.parents[ancestor]
        name = ancestor.lower().replace('-', '_') if ancestor in footprints else 'pcb_surfaces'
        transform, geometry = scene.graph[node]
        mesh = scene.geometry[geometry].copy().apply_transform(transform)
        if mesh.visual.kind == 'texture':
            mesh.visual = trimesh.visual.ColorVisuals(
                mesh=mesh, face_colors=mesh.visual.material.main_color)
        groups.setdefault(name, []).append(mesh)
    for name, meshes in groups.items():
        yield name, trimesh.util.concatenate(meshes).apply_scale(1000) \
            .apply_transform(rotation_matrix(np.pi/2, (1, 0, 0)))
