"""Frustrated total internal reflection between two prisms.

Two parallel beams hit the oblique face of a first silicon prism. The top beam
exits into open air; the bottom one meets a second prism across a thin gap and
can tunnel into it.
"""

import math

import meep as mp

from common import Example


def build_simulation(
    theta: float = 18, f0: float = 1, resolution: int = 32
) -> mp.Simulation:
    """Build the two-prism simulation.

    Args:
        theta: Sets the tilt of the oblique faces, in degrees.
        f0: Center frequency of the pulses.
        resolution: Pixels per unit length.
    """
    x1 = 1 / math.sin(math.radians(theta))
    silicon = mp.Medium(epsilon=12)

    geometry = [
        # First prism
        mp.Block(
            center=mp.Vector3(0, 8),
            size=mp.Vector3(24, 24, mp.inf),
            e1=mp.Vector3(1, x1),
            e2=mp.Vector3(0, 1),
            material=silicon,
        ),
        # Second prism
        mp.Block(
            center=mp.Vector3(2.5, -4),
            size=mp.Vector3(4, 9, mp.inf),
            e1=mp.Vector3(1, 0),
            e2=mp.Vector3(1, x1),
            material=silicon,
        ),
        # Block of air that cuts the exit face of the second prism
        mp.Block(
            center=mp.Vector3(7, -4),
            size=mp.Vector3(8, 9, mp.inf),
            material=mp.air,
        ),
    ]

    def gauss(p: mp.Vector3) -> float:
        return math.exp(-((p.y / 1.5) ** 2))

    sources = [
        mp.Source(
            mp.GaussianSource(frequency=f0, fwidth=f0 / 2),
            component=mp.Ey,
            center=mp.Vector3(-7, y),
            size=mp.Vector3(0, 16),
            amp_func=gauss,
        )
        for y in (3, -5)
    ]

    return mp.Simulation(
        cell_size=mp.Vector3(16, 16),
        geometry=geometry,
        sources=sources,
        boundary_layers=[mp.PML(1.0)],
        resolution=resolution,
    )


EXAMPLE = Example(
    name="effet_tunnel2",
    title="Frustrated total internal reflection between two prisms",
    build=build_simulation,
    fields={"Hz": mp.Hz},
    run_time=48,
)
