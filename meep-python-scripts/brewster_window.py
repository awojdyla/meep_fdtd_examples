"""Brewster windows as a polarizer.

A sub-cycle pulse crosses four silicon plates tilted at the Brewster angle
(73.7 degrees). The TM polarization (Hz) goes through without reflection, while
the TE polarization (Ez) is mostly reflected.
"""

import math

import meep as mp

from common import Example


def build_simulation(
    theta: float = 73.7, thickness: float = 1, resolution: int = 32
) -> mp.Simulation:
    """Build the Brewster window simulation.

    Args:
        theta: Angle of incidence on the plates, in degrees.
        thickness: Thickness of each plate.
        resolution: Pixels per unit length.
    """
    x1 = math.cos(math.radians(theta))
    x2 = -math.sin(math.radians(theta))

    geometry = [
        mp.Block(
            center=mp.Vector3(0, y),
            size=mp.Vector3(thickness, mp.inf, mp.inf),
            e1=mp.Vector3(x1, x2),
            e2=mp.Vector3(-x2, x1),
            material=mp.Medium(epsilon=11.7),
        )
        for y in (2, 0, -2, -4)
    ]

    def pulse(t: float) -> float:
        return math.exp(-(((t - 5) / 0.5) ** 2)) * math.cos(t)

    def gauss(p: mp.Vector3) -> float:
        return math.exp(-((p.y / 5) ** 2))

    # Same pulse on Ez (TE) and Ey (TM)
    sources = [
        mp.Source(
            mp.CustomSource(src_func=pulse),
            component=component,
            center=mp.Vector3(-47),
            size=mp.Vector3(0, 16),
            amp_func=gauss,
        )
        for component in (mp.Ez, mp.Ey)
    ]

    return mp.Simulation(
        cell_size=mp.Vector3(96, 32),
        geometry=geometry,
        sources=sources,
        boundary_layers=[mp.PML(1.0)],
        resolution=resolution,
    )


EXAMPLE = Example(
    name="brewster_window",
    title="Brewster windows as a polarizer",
    build=build_simulation,
    fields={"TE (Ez)": mp.Ez, "TM (Hz)": mp.Hz},
    run_time=128,
    frame_interval=0.5,
    max_pixels=768,
)
