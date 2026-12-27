"""Blazed X-ray grating, used in the right and in the wrong direction.

The grating works in total external reflection. The period is chosen to send the
first order at 40 degrees from the surface when the beam arrives at 30 degrees.
The facets are tilted by the blaze angle, 5 degrees, so that this direction is
also that of the mirror reflection on each facet.

In the top half the facets face the beam, and most of the light goes to the first
order (64%). In the bottom half the same grating is turned around: the orders are
in the same directions, but the first one gets four times less light (16%). The
zero order does not change, because light can travel the same path backwards
(reciprocity).

As in total_external_reflection.py, angles are much larger than in a real X-ray
grating: here eps = 0.5 and the critical angle is 45 degrees.

The script make_blazed_grating_gif.py also shows how much light goes in each
direction.
"""

import math

import meep as mp

from common import Example

OFFSET = 12.0  # distance between the axis of the cell and each beam


def build_simulation(
    alpha: float = 30,
    beta: float = 40,
    epsilon: float = 0.5,
    f0: float = 2.0,
    waist: float = 4.0,
    resolution: int = 24,
) -> mp.Simulation:
    """Build the blazed grating simulation.

    Args:
        alpha: Grazing angle of incidence, in degrees.
        beta: Grazing angle of the first order, in degrees; sets the period and
            the blaze angle.
        epsilon: Permittivity of the grating at f0, below 1.
        f0: Center frequency of the pulse.
        waist: Half-width of the beams, at 1/e in field.
        resolution: Pixels per unit length.
    """
    tilt = math.radians(alpha)
    blaze = math.radians(beta - alpha) / 2
    period = 1 / (f0 * (math.cos(tilt) - math.cos(math.radians(beta))))

    electrons = mp.DrudeSusceptibility(
        frequency=f0 * math.sqrt(1 - epsilon), gamma=0, sigma=1
    )
    plasma = mp.Medium(epsilon=1, E_susceptibilities=[electrons])

    # Summit of a facet, from the start of the groove
    top_s = period * math.cos(blaze) ** 2
    top_h = period * math.cos(blaze) * math.sin(blaze)
    thickness = 4
    # The gratings start where they would meet, on the axis of the cell
    first = -math.floor(0.92 * OFFSET / math.sin(tilt) / period)
    count = math.ceil(40 / math.cos(tilt) / period)
    length = count * period

    geometry = []
    for side in (1, -1):  # top grating, then its mirror image

        def place(s: float, h: float, side: int = side) -> mp.Vector3:
            """Convert a position along and above the surface to the cell."""
            x = s * math.cos(tilt) - h * math.sin(tilt)
            y = OFFSET + s * math.sin(tilt) + h * math.cos(tilt)
            return mp.Vector3(x, side * y)

        geometry.append(
            mp.Block(
                center=place(first * period + length / 2, -thickness / 2),
                size=mp.Vector3(length, thickness, mp.inf),
                e1=mp.Vector3(math.cos(tilt), side * math.sin(tilt)),
                e2=mp.Vector3(-math.sin(tilt), side * math.cos(tilt)),
                material=plasma,
            )
        )
        for i in range(first, first + count):
            start = i * period
            summit = start + (top_s if side == 1 else period - top_s)
            groove = [
                place(start, 0),
                place(start + period, 0),
                place(summit, top_h),
            ]
            geometry.append(mp.Prism(groove, height=mp.inf, material=plasma))

    def gauss(p: mp.Vector3) -> float:
        return math.exp(-((p.y / waist) ** 2))

    sources = [
        mp.Source(
            mp.GaussianSource(frequency=f0, width=4),
            component=mp.Ez,
            center=mp.Vector3(-26, side * OFFSET),
            size=mp.Vector3(0, 20),
            amp_func=gauss,
        )
        for side in (1, -1)
    ]

    return mp.Simulation(
        cell_size=mp.Vector3(56, 76),
        geometry=geometry,
        sources=sources,
        boundary_layers=[mp.PML(1.0)],
        resolution=resolution,
    )


EXAMPLE = Example(
    name="blazed_grating",
    title="Blazed X-ray grating",
    build=build_simulation,
    fields={"Ez": mp.Ez},
    run_time=67,
    frame_interval=0.3,
    saturation=0.3,
    max_pixels=640,
    epsilon_frequency=2.0,
)
