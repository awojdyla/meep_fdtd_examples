"""Gouy phase shift through a focus.

A short pulse is focused by a plano-convex lens (n = 2). Follow the shape of
the pulse on the axis: its phase slips as it goes through the focus. The cell
is two-dimensional, so the lens is cylindrical and the total slip is pi/2.
"""

import math

import meep as mp

from common import Example


def build_simulation(
    radius: float = 16.0,
    thickness: float = 1.0,
    index: float = 2.0,
    resolution: int = 25,
) -> mp.Simulation:
    """Build the lens simulation.

    Args:
        radius: Radius of curvature of the lens.
        thickness: Thickness of the lens on the axis.
        index: Refractive index of the lens.
        resolution: Pixels per unit length.
    """
    waist = math.sqrt(thickness * (2 * radius - thickness)) / 1.5

    geometry = [
        mp.Sphere(
            center=mp.Vector3(radius - thickness - 8),
            radius=radius,
            material=mp.Medium(index=index),
        ),
        # Block of air that cuts the flat side of the lens, at x = -8
        mp.Block(
            center=mp.Vector3(8),
            size=mp.Vector3(32, mp.inf, mp.inf),
            material=mp.air,
        ),
    ]

    def gauss(p: mp.Vector3) -> float:
        return math.exp(-((p.y / waist) ** 2))

    sources = [
        mp.Source(
            mp.GaussianSource(frequency=2, fwidth=1),
            component=mp.Ez,
            center=mp.Vector3(-15),
            size=mp.Vector3(0, 16),
            amp_func=gauss,
        )
    ]

    return mp.Simulation(
        cell_size=mp.Vector3(32, 16),
        geometry=geometry,
        sources=sources,
        boundary_layers=[mp.PML(1.0)],
        resolution=resolution,
    )


EXAMPLE = Example(
    name="lentille",
    title="Gouy phase shift through a focus",
    build=build_simulation,
    fields={"Ez": mp.Ez},
    run_time=36,
    frame_interval=0.2,
    max_pixels=800,
)
