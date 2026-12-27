"""Elliptical X-ray mirrors: from one focus to the other.

A point source sits at one focus of an ellipse. All the paths from one focus to
the other through the ellipse have the same length, so the parts of the pulse
that are reflected arrive together at the other focus, whatever their direction.
The focal spot is 0.66 wavelength wide (full width at half maximum of the
intensity).

The mirrors work in total external reflection. They stop where the grazing angle
reaches the critical angle (26.6 degrees for eps = 0.8). This is a flat version
of the elliptical glass capillaries that focus X-rays. The part of the pulse that
goes straight gets to the focus first, without being focused.
"""

import math

import meep as mp

from common import Example


def build_simulation(
    a: float = 25.0,
    b: float = 8.0,
    half_length: float = 18.0,
    epsilon: float = 0.8,
    f0: float = 2.0,
    resolution: int = 32,
) -> mp.Simulation:
    """Build the elliptical mirror simulation.

    Args:
        a: Half of the long axis of the ellipse.
        b: Half of the short axis of the ellipse.
        half_length: Half of the length of the mirrors.
        epsilon: Permittivity of the mirrors at f0, below 1.
        f0: Center frequency of the pulse.
        resolution: Pixels per unit length.
    """
    electrons = mp.DrudeSusceptibility(
        frequency=f0 * math.sqrt(1 - epsilon), gamma=0, sigma=1
    )
    plasma = mp.Medium(epsilon=1, E_susceptibilities=[electrons])

    count = 200
    xs = [half_length * (2 * i / count - 1) for i in range(count + 1)]
    geometry = []
    for side in (1, -1):
        surface = [mp.Vector3(x, side * b * math.sqrt(1 - (x / a) ** 2)) for x in xs]
        back = [
            mp.Vector3(half_length, side * (b + 2)),
            mp.Vector3(-half_length, side * (b + 2)),
        ]
        geometry.append(mp.Prism(surface + back, height=mp.inf, material=plasma))

    sources = [
        mp.Source(
            mp.GaussianSource(frequency=f0, width=1),
            component=mp.Ez,
            center=mp.Vector3(-math.sqrt(a**2 - b**2)),
        )
    ]

    return mp.Simulation(
        cell_size=mp.Vector3(2 * a + 6, 2 * b + 8),
        geometry=geometry,
        sources=sources,
        boundary_layers=[mp.PML(1.0)],
        resolution=resolution,
    )


EXAMPLE = Example(
    name="elliptical_mirror",
    title="Elliptical X-ray mirrors",
    build=build_simulation,
    fields={"Ez": mp.Ez},
    run_time=62,
    frame_interval=0.2,
    saturation=0.12,
    max_pixels=900,
    epsilon_frequency=2.0,
)
