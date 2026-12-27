"""Frustrated total internal reflection.

A gap of air of thickness 1 cuts a slab of silicon (n = 3.46). The beam hits it
at 17 degrees, just above the critical angle (16.8 degrees). Since the gap is
thinner than the wavelength in air (3.5), part of the light tunnels through.
"""

import math

import meep as mp

from common import Example


def build_simulation(
    gap: float = 1.0, theta: float = 18, f0: float = 0.288, resolution: int = 32
) -> mp.Simulation:
    """Build the frustrated total internal reflection simulation.

    Args:
        gap: Thickness of the gap of air.
        theta: Sets the tilt of the gap, atan(sin(theta)), in degrees.
        f0: Center frequency of the pulse.
        resolution: Pixels per unit length.
    """
    x1 = math.cos(math.radians(90 - theta))

    geometry = [
        mp.Block(
            center=mp.Vector3(),
            size=mp.Vector3(8, 16, mp.inf),
            material=mp.Medium(epsilon=12),
        ),
        # Tilted gap of air
        mp.Block(
            center=mp.Vector3(),
            size=mp.Vector3(mp.inf, gap, mp.inf),
            e1=mp.Vector3(x1, 1),
            e2=mp.Vector3(1, -x1),
            material=mp.air,
        ),
    ]

    def pulse(t: float) -> float:
        return math.exp(-(((t - 6) / 2) ** 2)) * math.cos(2 * math.pi * f0 * t)

    def gauss(p: mp.Vector3) -> float:
        return math.exp(-((p.y / 3) ** 2))

    sources = [
        mp.Source(
            mp.CustomSource(src_func=pulse),
            component=mp.Ey,
            center=mp.Vector3(-7),
            size=mp.Vector3(0, 16),
            amp_func=gauss,
        )
    ]

    return mp.Simulation(
        cell_size=mp.Vector3(16, 16),
        geometry=geometry,
        sources=sources,
        boundary_layers=[mp.PML(1.0)],
        resolution=resolution,
    )


EXAMPLE = Example(
    name="effet_tunnel",
    title="Frustrated total internal reflection",
    build=build_simulation,
    fields={"Hz": mp.Hz},
    run_time=48,
)
