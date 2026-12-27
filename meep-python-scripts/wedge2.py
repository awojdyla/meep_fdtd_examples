"""Tilted gap and straight gap, sheared version.

Variant of wedge.py. The ends of the tilted gap are horizontal instead of
perpendicular to its faces, its thickness is measured along x, and the straight
gap is moved to the left.
"""

import math

import meep as mp

from common import Example


def build_simulation(
    gap: float = 2.0, theta: float = 18, w0: float = 5.0, resolution: int = 48
) -> mp.Simulation:
    """Build the sheared wedge simulation.

    Args:
        gap: Thickness of the gaps of air.
        theta: Sets the tilt of the upper gap, atan(sin(theta)), in degrees.
        w0: Angular frequency of the pulses.
        resolution: Pixels per unit length.
    """
    x1 = math.cos(math.radians(90 - theta))

    geometry = [
        mp.Block(
            center=mp.Vector3(),
            size=mp.Vector3(16, 32, mp.inf),
            material=mp.Medium(epsilon=12),
        ),
        # Upper gap, tilted
        mp.Block(
            center=mp.Vector3(0, 8),
            size=mp.Vector3(16, gap, mp.inf),
            e1=mp.Vector3(x1, 1),
            e2=mp.Vector3(1, 0),
            material=mp.air,
        ),
        # Lower gap, at normal incidence
        mp.Block(
            center=mp.Vector3(-2.4, -8),
            size=mp.Vector3(gap, 16.5, mp.inf),
            material=mp.air,
        ),
    ]

    def pulse(t: float) -> float:
        return math.exp(-(((t - 6) / 2) ** 2)) * math.cos(t * w0)

    def gauss(p: mp.Vector3) -> float:
        return math.exp(-((p.y / 3) ** 2))

    sources = [
        mp.Source(
            mp.CustomSource(src_func=pulse),
            component=mp.Ey,
            center=mp.Vector3(-15, y),
            size=mp.Vector3(0, 16),
            amp_func=gauss,
        )
        for y in (8, -8)
    ]

    return mp.Simulation(
        cell_size=mp.Vector3(32, 32),
        geometry=geometry,
        sources=sources,
        boundary_layers=[mp.PML(1.0)],
        resolution=resolution,
    )


EXAMPLE = Example(
    name="wedge2",
    title="Tilted gap and straight gap, sheared version",
    build=build_simulation,
    fields={"Hz": mp.Hz},
    run_time=80,
    frame_interval=0.4,
    max_pixels=640,
)
