"""One-dimensional binary zone plate: opaque and transparent zones.

Same zones as in zone_plate.py, but one out of two is an absorber instead of a
phase shifter. Half of the light is absorbed, and a quarter goes straight through
(zero order), so in theory only 10% goes to the first order, against 41% with the
phase plate.

The focus is 5.8 times more intense than the beam, against 13 times with the
phase plate. The difference is less than a factor four because the plate has few
zones: at the focus, the zero order is not negligible and adds to the first one.
"""

import math

import meep as mp

from common import Example
from zone_plate import PLATE_X, zone_edges


def build_simulation(
    zones: int = 10,
    focal: float = 40,
    thickness: float = 3,
    absorption: float = 2.3,
    resolution: int = 20,
) -> mp.Simulation:
    """Build the binary zone plate simulation. The wavelength is 1.

    Args:
        zones: Number of zones on each side of the axis.
        focal: Focal length.
        thickness: Thickness of the absorber.
        absorption: Absorption per unit length of the absorber, for the intensity.
        resolution: Pixels per unit length.
    """
    # Absorption line at the frequency of the beam: eps = 1 + i * loss. It is close
    # to 1, as for X-rays, so the absorber hardly reflects.
    loss = absorption / (2 * math.pi)
    line = mp.LorentzianSusceptibility(frequency=1, gamma=1, sigma=loss)
    absorber = mp.Medium(epsilon=1, E_susceptibilities=[line])
    edges = zone_edges(int(zones), focal)
    geometry = [
        mp.Block(
            center=mp.Vector3(PLATE_X - thickness / 2, side * (inner + outer) / 2),
            size=mp.Vector3(thickness, outer - inner, mp.inf),
            material=absorber,
        )
        for inner, outer in zip(edges[1::2], edges[2::2])
        for side in (1, -1)
    ]

    # Uniform beam, as wide as the plate
    sources = [
        mp.Source(
            mp.ContinuousSource(frequency=1, width=3),
            component=mp.Ez,
            center=mp.Vector3(PLATE_X - thickness - 3),
            size=mp.Vector3(0, 2 * edges[-1]),
        )
    ]

    return mp.Simulation(
        cell_size=mp.Vector3(68, math.ceil(2 * edges[-1]) + 8),
        geometry=geometry,
        sources=sources,
        boundary_layers=[mp.PML(1.0)],
        resolution=resolution,
    )


EXAMPLE = Example(
    name="zone_plate_binary",
    title="One-dimensional binary zone plate",
    build=build_simulation,
    fields={"Ez": mp.Ez},
    run_time=90,
    frame_interval=0.3,
    saturation=0.6,
    max_pixels=480,
    epsilon_frequency=1.0,
)
