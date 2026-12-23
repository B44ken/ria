"""Static assembly harness; motor numbering and pin nets come from the PCB."""
import numpy as np
from scipy.interpolate import PchipInterpolator
from shapely.geometry import Point
import trimesh

import head
import pcb
from config import config
from lowerleg import ankle_z
from util.frames import left, right

phase_colors = ('#e7bd32', '#4284db', '#50a46b')
servo_colors = ('#513628', '#c93b35', '#e9a637')
port_y = config.electronics.wire_exit_y
port_z = head.floor_z + config.electronics.wire_exit_z


def terminal(ref, pad):
    footprint = pcb.footprints[ref]
    p = next(p for p in pcb.entries(footprint, 'pad') if p[1] == str(pad))
    x, y = head.pcb_xy(pcb.position(footprint, pcb.value(p, 'at')[:2]))
    z = pcb.thickness if ref not in pcb.connectors() else pcb.connectors()[ref].BoundingBox().zmax
    return np.array((x, y, head.floor_z + config.electronics.pcb_z + z)), pcb.value(p, 'net')[0]


def routes():
    result = {}
    for side, sign, transform, small, large, servo in (
            ('left', -1, left, 1, 3, 1), ('right', 1, right, 2, 4, 2)):
        def leg(point):
            return trimesh.transform_points([point], transform)[0]

        for kind, motor, radius in (('wheel', small, .65), ('knee', large, 1.0)):
            for i, color in enumerate(phase_colors):
                ref, pad = (f'MOTOR-J{motor}', i+1) if kind == 'wheel' else (f'MOTOR-J{3+(motor-3)*3+i}', 1)
                start, net = terminal(ref, pad)
                y, z = sign*(port_y + (i-1)*2.3), port_z + (.6 if kind == 'wheel' else -1.2)
                points = [start]
                if kind == 'knee':
                    points.append(start+(0, 0, 5))
                rail_x = 29.5 + i*1.5
                if kind == 'wheel':
                    points.append((sign*rail_x, start[1], start[2]))
                points += [(sign*rail_x, y, -17 if kind == 'knee' else -13.5),
                          (sign*34, y, z), (sign*44.5, y, z)]
                if kind == 'knee':
                    points += [leg((-25+(i-1)*2.3, -8, 5.5)), leg((-20, -4+i*2.3, 5.5))]
                else:
                    points += [leg((-29+(i-1)*1.6, -18, 7)), leg((-25+(i-1)*1.6, -65, 7)),
                               leg((-29+(i-1)*1.6, -90, 7)), leg((-29+(i-1)*1.6, -111, 7)),
                               leg((-23+(i-1)*1.6, -138, 7)), leg((-23+(i-1)*1.6, -181, 7)),
                               leg((-16, -206+i*2, ankle_z+2))]
                result[f'{side}_motor{motor}_{"abc"[i]}'] = dict(
                    points=np.array(points), radius=radius, color=color, net=net,
                    source=f'{ref}.{pad}', target=f'{side}/{kind}_motor/{"ABC"[i]}')
        for i, color in enumerate(servo_colors):
            start, net = terminal(f'SERVO-J{servo}', i+1)
            y, z = sign*(port_y+(i-1)*1.8), -22.0
            points = [start, (sign*(29.5+i*1.2), start[1], start[2]),
                      (sign*(34+i*1.2), y, -16),
                      (sign*34, y, z), (sign*44.5, y, z),
                      leg((-18+(i-1)*1.4, -27, 8)), leg((-15+(i-1)*1.4, -43, 8)),
                      leg((-6, -45, 7+i*1.5))]
            result[f'{side}_servo_{i+1}'] = dict(
                points=np.array(points), radius=.5, color=color, net=net,
                source=f'SERVO-J{servo}.{i+1}', target=f'{side}/sg90/{i+1}')
    for i in range(5):
        x = (i-2)*2.5
        points = [(-33+i*1.1, 15, 6.2+i*1.1), (-34+i*1.1, 22, 6.2+i*1.1),
                  (-20+i*1.1, 29, 6.2+i*1.1), (x, 34, 6.2), (x, 43, 6.2)]
        result[f'balance_{i}'] = dict(points=np.array(points), radius=.45,
            color='#24242b' if i == 0 else '#ca423b', net=f'CELL{i}',
            source=f'battery/balance/{i}', target=f'XHP-5.{i+1}')
    return result


def centerline(route):
    points = route['points']
    distance = np.r_[0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
    return PchipInterpolator(distance, points)(np.linspace(0, distance[-1], 240))


def meshes():
    for name, route in routes().items():
        mesh = trimesh.creation.sweep_polygon(Point(0, 0).buffer(route['radius'], quad_segs=3),
                                              centerline(route), engine='earcut')
        mesh.visual.face_colors = trimesh.visual.color.hex_to_rgba(route['color'])
        yield f'wire_{name}', mesh
    plug = trimesh.creation.box((14.8, 8, 5.7)).apply_translation((0, 43.5, 6.2))
    plug.visual.face_colors = (235, 232, 216, 255)
    yield 'balance_xhp5', plug
