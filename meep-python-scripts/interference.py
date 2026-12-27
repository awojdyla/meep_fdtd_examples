"""Interference on a beam splitter.

Two beams meet at right angles on a gap of air between two glass prisms
(n = 1.45). The gap is thinner than the wavelength and the beams hit it at 45
degrees, just above the critical angle, so each one is partly reflected and
partly transmitted, and the outputs interfere.
"""

import math

import meep as mp

from common import Example


def build_simulation(gap: float = 0.5, resolution: int = 32) -> mp.Simulation:
    """Build the beam splitter simulation.

    Args:
        gap: Thickness of the gap of air.
        resolution: Pixels per unit length.
    """
    geometry = [
        mp.Block(
            center=mp.Vector3(),
            size=mp.Vector3(8, 8, mp.inf),
            material=mp.Medium(epsilon=2.1),
        ),
        # Gap of air along the diagonal
        mp.Block(
            center=mp.Vector3(),
            size=mp.Vector3(mp.inf, gap, mp.inf),
            e1=mp.Vector3(1, 1),
            e2=mp.Vector3(-1, 1),
            material=mp.air,
        ),
    ]

    def gauss_y(p: mp.Vector3) -> float:
        return math.exp(-((p.y / 2) ** 2))

    def gauss_x(p: mp.Vector3) -> float:
        return math.exp(-((p.x / 2) ** 2))

    sources = [
        # Beam going to the right
        mp.Source(
            mp.GaussianSource(frequency=1, fwidth=1),
            component=mp.Ey,
            center=mp.Vector3(-7),
            size=mp.Vector3(0, 16),
            amp_func=gauss_y,
        ),
        # Beam going up
        mp.Source(
            mp.GaussianSource(frequency=1, fwidth=1),
            component=mp.Ex,
            center=mp.Vector3(0, -7),
            size=mp.Vector3(16, 0),
            amp_func=gauss_x,
        ),
    ]

    return mp.Simulation(
        cell_size=mp.Vector3(16, 16),
        geometry=geometry,
        sources=sources,
        boundary_layers=[mp.PML(1.0)],
        resolution=resolution,
    )


EXAMPLE = Example(
    name="interference",
    title="Interference on a beam splitter",
    build=build_simulation,
    fields={"Hz": mp.Hz},
    run_time=24,
    frame_interval=0.125,
)
