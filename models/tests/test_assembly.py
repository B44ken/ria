"""Integration checks against the exported robot, including the physical harness."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import head
import pcb
import wiring
import trimesh

repo = Path(__file__).resolve().parents[2]


class RobotAssembly(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scene = trimesh.load(repo / 'viewer/public/models/ria.glb')

    def mesh(self, name):
        transform, geometry = self.scene.graph[name]
        return self.scene.geometry[geometry].copy().apply_transform(transform).apply_scale(1000)

    def test_populated_board_and_battery(self):
        # Every supplied component model must survive KiCad -> robot -> viewer export.
        for ref, footprint in pcb.footprints.items():
            if pcb.entries(footprint, 'model'):
                with self.subTest(component=ref):
                    self.assertGreater(len(self.mesh(ref.lower().replace('-', '_')).faces), 0)
        battery = self.mesh('tattu_lipo_0')
        self.assertAlmostEqual(battery.bounds[0, 2], -7.6, places=4)
        self.assertAlmostEqual(battery.bounds[1, 2], 27.4, places=4)
        self.assertGreater(len(np.unique(self.mesh('esp_u1').visual.vertex_colors, axis=0)), 1)

    def test_exported_harness_reaches_real_pins(self):
        routes = self.scene.metadata['wiring']
        connections = [route for route in routes.values() if route['source'].startswith(('MOTOR-', 'SERVO-'))]
        self.assertEqual(len(connections), 18)  # four three-phase motors, two three-wire servos
        for name, route in routes.items():
            with self.subTest(wire=name):
                mesh = self.mesh(f'wire_{name}')
                self.assertTrue(mesh.is_watertight)
                self.assertEqual(mesh.body_count, 1)
                for point in (route['points'][0], route['points'][-1]):
                    self.assertLess(np.linalg.norm(mesh.vertices - point, axis=1).min(), route['radius']+.01)
                if route in connections:
                    ref, pad = route['source'].split('.')
                    point, net = wiring.terminal(ref, pad)
                    np.testing.assert_allclose(route['points'][0], point, atol=1e-6)
                    self.assertEqual(route['net'], net)

    def test_harness_clears_printed_assembly(self):
        routes = self.scene.metadata['wiring']
        points = np.vstack([wiring.centerline({**route, 'points': np.array(route['points'])})
                            for route in routes.values()])
        parts = ['head_top', 'head_bottom', 'head_tray']
        for side in ('right', 'left'):
            parts += [f'{side}_leg/upper_leg/upper_leg',
                      f'{side}_leg/upper_leg/lower_leg/lower_leg']
        for part in parts:
            distances = trimesh.proximity.signed_distance(self.mesh(part), points)
            for i, (name, route) in enumerate(routes.items()):
                with self.subTest(part=part, wire=name):
                    clearance = -distances[i*240:(i+1)*240].max()
                    self.assertGreaterEqual(clearance, route['radius']-.05)


if __name__ == '__main__':
    unittest.main()
