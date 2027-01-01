"""Cherenkov radiation: a charge faster than light in glass.

Two charges cross a block of glass (n = 1.5), where light travels at 0.67 c. The
top one goes at 0.9 c, faster than light in glass: it leaves a shock wave behind,
like a supersonic plane. The light goes at 42 degrees from the path of the charge,
given by cos(angle) = 1 / (n * beta). The bottom charge goes at 0.6 c, slower than
light in glass: it only carries its own field along and does not radiate.

The charges come from vacuum, where neither of them radiates, except for a flash
when they enter the glass (transition radiation). The index does not depend on the
frequency here, so the shock wave is as thin as the charge. An absorbing layer
separates the two halves.
"""

import meep as mp

from common import Example
from moving_charge import MovingChargeSimulation, Trajectory


def build_simulation(
    beta: float = 0.9,
    beta_slow: float = 0.6,
    index: float = 1.5,
    radius: float = 0.12,
    resolution: int = 25,
) -> mp.Simulation:
    """Build the Cherenkov simulation.

    Args:
        beta: Speed of the top charge, relative to c.
        beta_slow: Speed of the bottom charge, relative to c.
        index: Refractive index of the glass.
        radius: Radius of the charges.
        resolution: Pixels per unit length.
    """
    cell = mp.Vector3(48, 42)
    entrance = -12.0

    def straight(speed: float, y: float) -> Trajectory:
        # Start early or late, to enter the glass at the same time
        return lambda t: mp.Vector3(entrance + speed * (t - 13), y)

    def glass(material: mp.Medium, height: float) -> mp.Block:
        length = cell.x / 2 - entrance
        return mp.Block(
            center=mp.Vector3(entrance + length / 2),
            size=mp.Vector3(length, height, mp.inf),
            material=material,
        )

    geometry = [glass(mp.Medium(index=index), mp.inf)]
    # Matched absorber (same electric and magnetic losses), stronger in the middle
    layers = 20
    for i in range(layers):
        height = 8 * (1 - i / layers)
        loss = 4 * ((i + 1) / layers) ** 3
        losses = {"D_conductivity": loss, "B_conductivity": loss}
        geometry += [
            mp.Block(
                size=mp.Vector3(mp.inf, height, mp.inf),
                material=mp.Medium(epsilon=1, **losses),
            ),
            glass(mp.Medium(epsilon=index**2, **losses), height),
        ]

    return MovingChargeSimulation(
        charges=[(straight(beta, 12), 1), (straight(beta_slow, -12), 1)],
        radius=radius,
        cell_size=cell,
        geometry=geometry,
        boundary_layers=[mp.PML(1.0)],
        resolution=resolution,
    )


EXAMPLE = Example(
    name="cherenkov",
    title="Cherenkov radiation",
    build=build_simulation,
    fields={"Hz": mp.Hz},
    run_time=52,
    frame_interval=0.2,
    saturation=0.3,
    max_pixels=880,
)
