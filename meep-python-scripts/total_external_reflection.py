"""Total external reflection on an X-ray mirror.

For X-rays, the index of matter is slightly below 1, so total reflection happens
in vacuum, on the outside of the mirror, below a critical grazing angle. Here the
mirror is a plasma with eps = 0.95 at the frequency of the pulse. Its critical
angle is asin(sqrt(1 - eps)) = 12.9 degrees, about ten times that of a real X-ray
mirror, so that everything fits in the cell.

The top beam hits its mirror at 10 degrees: it is totally reflected, with only an
evanescent field below the surface. The bottom beam hits an identical mirror at
20 degrees: 98% of it goes through.
"""

import math

import meep as mp

from common import Example


def build_simulation(
    theta: float = 10,
    theta_bottom: float = 20,
    epsilon: float = 0.95,
    f0: float = 2.0,
    waist: float = 3.0,
    resolution: int = 32,
) -> mp.Simulation:
    """Build the X-ray mirror simulation.

    Args:
        theta: Grazing angle on the top mirror, in degrees.
        theta_bottom: Grazing angle on the bottom mirror, in degrees.
        epsilon: Permittivity of the mirrors at f0, below 1.
        f0: Center frequency of the pulse.
        waist: Half-width of the beams, at 1/e in field.
        resolution: Pixels per unit length.
    """
    # Free electrons: eps(f) = 1 - (plasma_frequency / f)^2, as for X-rays far
    # from absorption edges
    plasma_frequency = f0 * math.sqrt(1 - epsilon)
    electrons = mp.DrudeSusceptibility(frequency=plasma_frequency, gamma=0, sigma=1)
    plasma = mp.Medium(epsilon=1, E_susceptibilities=[electrons])

    thickness = 4
    geometry = []
    for y, angle in ((7, math.radians(theta)), (-9, math.radians(theta_bottom))):
        normal = mp.Vector3(-math.sin(angle), math.cos(angle))
        # The surface of the mirror goes through (0, y)
        geometry.append(
            mp.Block(
                center=mp.Vector3(0, y) - normal.scale(thickness / 2),
                size=mp.Vector3(mp.inf, thickness, mp.inf),
                e1=mp.Vector3(math.cos(angle), math.sin(angle)),
                e2=normal,
                material=plasma,
            )
        )

    def gauss(p: mp.Vector3) -> float:
        return math.exp(-((p.y / waist) ** 2))

    sources = [
        mp.Source(
            mp.GaussianSource(frequency=f0, fwidth=0.4),
            component=mp.Ez,
            center=mp.Vector3(-29, y),
            size=mp.Vector3(0, 16),
            amp_func=gauss,
        )
        for y in (7, -9)
    ]

    return mp.Simulation(
        cell_size=mp.Vector3(60, 36),
        geometry=geometry,
        sources=sources,
        boundary_layers=[mp.PML(1.0)],
        resolution=resolution,
    )


EXAMPLE = Example(
    name="total_external_reflection",
    title="Total external reflection on an X-ray mirror",
    build=build_simulation,
    fields={"Ez": mp.Ez},
    run_time=65,
    frame_interval=0.15,
    max_pixels=960,
    epsilon_frequency=2.0,
)
