"""Tilted gap and straight gap.

Two identical pulses cross a silicon slab (n = 3.46). The top one meets a gap of
air tilted slightly beyond the critical angle, the bottom one the same gap at
normal incidence.
"""

import math

import meep as mp

from common import Example


def build_simulation(
    gap: float = 2.0, theta: float = 18, w0: float = 5.0, resolution: int = 48
) -> mp.Simulation:
    """Build the wedge simulation.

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
            e2=mp.Vector3(1, -x1),
            material=mp.air,
        ),
        # Lower gap, at normal incidence
        mp.Block(
            center=mp.Vector3(0, -8),
            size=mp.Vector3(gap, 16, mp.inf),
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
    name="wedge",
    title="Tilted gap and straight gap",
    build=build_simulation,
    fields={"Hz": mp.Hz},
    run_time=80,
    frame_interval=0.4,
    max_pixels=640,
)
