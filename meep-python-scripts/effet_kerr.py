"""Kerr effect.

An intense pulse crosses a medium whose index increases with the intensity
(instantaneous Kerr nonlinearity chi3). The pulse self-focuses, and its
spectrum broadens. Compare with chi3 = 0.
"""

import math

import meep as mp

from common import Example


def build_simulation(
    waist: float = 2.0, chi3: float = 2.0, resolution: int = 64
) -> mp.Simulation:
    """Build the Kerr medium simulation.

    Args:
        waist: Half-width of the beam, at 1/e in field.
        chi3: Kerr susceptibility of the medium.
        resolution: Pixels per unit length.
    """
    geometry = [
        mp.Block(
            center=mp.Vector3(-2),
            size=mp.Vector3(12, 7, mp.inf),
            material=mp.Medium(epsilon=3, chi3=chi3),
        )
    ]

    def gauss(p: mp.Vector3) -> float:
        return math.exp(-((p.y / waist) ** 2))

    sources = [
        mp.Source(
            mp.GaussianSource(frequency=1, fwidth=1),
            component=mp.Ez,
            center=mp.Vector3(-11),
            size=mp.Vector3(0, 8),
            amp_func=gauss,
        )
    ]

    return mp.Simulation(
        cell_size=mp.Vector3(24, 8),
        geometry=geometry,
        sources=sources,
        boundary_layers=[mp.PML(1.0)],
        resolution=resolution,
    )


EXAMPLE = Example(
    name="effet_kerr",
    title="Kerr effect",
    build=build_simulation,
    fields={"Ez": mp.Ez},
    run_time=36,
    frame_interval=0.2,
    max_pixels=768,
)
