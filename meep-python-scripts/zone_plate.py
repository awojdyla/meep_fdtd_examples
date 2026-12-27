"""One-dimensional X-ray zone plate with ten zones.

A zone plate is a grating with a varying line spacing (VLS): the period decreases
from the center to the edges, so that the first order always goes to the same
point. The edge of zone n is at sqrt(n * wavelength * focal + (n * wavelength / 2)^2).

One zone out of two is filled with a material of index below 1, as for X-rays,
thick enough to advance the wave by half a period. All the zones then add up at
the focus. The light that does not go to the first order is also visible: the
other orders focus closer, diverge, or go straight.

The focal spot is 1.05 wavelength wide (full width at half maximum of the
intensity), a bit less than the last zone, and receives 37% of the light.
"""

import math

import meep as mp

from common import Example

PLATE_X = -20.0  # exit side of the plate


def zone_edges(zones: int, focal: float) -> list[float]:
    """Return the edges of the zones, from the center, for a wavelength of 1."""
    return [math.sqrt(n * focal + (n / 2) ** 2) for n in range(zones + 1)]


def build_simulation(
    zones: int = 10, focal: float = 40, epsilon: float = 0.8, resolution: int = 20
) -> mp.Simulation:
    """Build the zone plate simulation. The wavelength is 1.

    Args:
        zones: Number of zones on each side of the axis.
        focal: Focal length.
        epsilon: Permittivity of the filled zones, below 1.
        resolution: Pixels per unit length.
    """
    electrons = mp.DrudeSusceptibility(
        frequency=math.sqrt(1 - epsilon), gamma=0, sigma=1
    )
    plasma = mp.Medium(epsilon=1, E_susceptibilities=[electrons])
    thickness = 0.5 / (1 - math.sqrt(epsilon))  # half a period of phase

    edges = zone_edges(int(zones), focal)
    geometry = [
        mp.Block(
            center=mp.Vector3(PLATE_X - thickness / 2, side * (inner + outer) / 2),
            size=mp.Vector3(thickness, outer - inner, mp.inf),
            material=plasma,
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
    name="zone_plate",
    title="One-dimensional X-ray zone plate",
    build=build_simulation,
    fields={"Ez": mp.Ez},
    run_time=90,
    frame_interval=0.3,
    saturation=0.6,
    max_pixels=480,
    epsilon_frequency=1.0,
)
