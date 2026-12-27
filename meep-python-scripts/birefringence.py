"""Birefringence.

A pulse polarized along z enters a crystal whose optical axis lies in the yz
plane, at 45 degrees. It splits into an ordinary pulse (n = 1.5) and an
extraordinary one (n = 1.72), which travels more slowly and falls behind.
"""

import math

import meep as mp

from common import Example


def build_simulation(resolution: int = 32) -> mp.Simulation:
    """Build the birefringent crystal simulation.

    Args:
        resolution: Pixels per unit length.
    """
    crystal = mp.Medium(
        epsilon_diag=mp.Vector3(2.25, 2.6125, 2.6125),
        epsilon_offdiag=mp.Vector3(0, 0, -0.3625),  # xy, xz, yz
    )
    geometry = [mp.Block(size=mp.Vector3(10, 8, mp.inf), material=crystal)]

    def gauss(p: mp.Vector3) -> float:
        return math.exp(-((p.y / 3) ** 2))

    sources = [
        mp.Source(
            mp.GaussianSource(frequency=1, fwidth=1),
            component=mp.Ez,
            center=mp.Vector3(-7),
            size=mp.Vector3(0, 8),
            amp_func=gauss,
        )
    ]

    return mp.Simulation(
        cell_size=mp.Vector3(16, 8),
        geometry=geometry,
        sources=sources,
        boundary_layers=[mp.PML(1.0)],
        resolution=resolution,
    )


EXAMPLE = Example(
    name="birefringence",
    title="Birefringence",
    build=build_simulation,
    fields={"Ez": mp.Ez},
    run_time=32,
    frame_interval=0.125,
    max_pixels=800,
)
