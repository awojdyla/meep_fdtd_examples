"""Point source.

A point source radiates a short circular pulse. As in the original script, the
block of air covers the whole cell and hides the lens, so the pulse propagates
in free space. To bring the lens back, shrink or move that block and increase
the run time.
"""

import meep as mp

from common import Example


def build_simulation(
    radius: float = 15.0,
    thickness: float = 1.0,
    index: float = 2.0,
    resolution: int = 25,
) -> mp.Simulation:
    """Build the point source simulation.

    Args:
        radius: Radius of curvature of the (hidden) lens.
        thickness: Thickness of the lens on the axis.
        index: Refractive index of the lens.
        resolution: Pixels per unit length.
    """
    geometry = [
        mp.Sphere(
            center=mp.Vector3(radius - thickness + 8, 8),
            radius=radius,
            material=mp.Medium(index=index),
        ),
        # Block of air: covers the whole cell, lens included
        mp.Block(
            center=mp.Vector3(),
            size=mp.Vector3(32, mp.inf, mp.inf),
            material=mp.air,
        ),
    ]

    sources = [
        mp.Source(
            mp.GaussianSource(frequency=2, fwidth=1),
            component=mp.Ez,
            center=mp.Vector3(-15),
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
    name="lentille_point",
    title="Point source",
    build=build_simulation,
    fields={"Ez": mp.Ez},
    run_time=10,
    frame_interval=0.1,
    saturation=0.2,
    max_pixels=800,
)
