"""Faster-than-light tunnelling through a multilayer.

Two identical pulses travel side by side: the bottom one in free space, as a
reference, the top one through eight tilted silicon layers. These layers have a
stop band at the frequency of the pulse (roughly 1.5 to 1.6 on this grid), where
light can only tunnel. The spectrum of the pulse is wider than this band: its
center is reflected, while its edges cross the layers slowly and come out mostly
after the end of the run.
"""

import math

import meep as mp

from common import Example


def build_simulation(
    thickness: float = 0.5, theta: float = 17, w0: float = 10.0, resolution: int = 32
) -> mp.Simulation:
    """Build the multilayer tunnelling simulation.

    Args:
        thickness: Thickness of each silicon layer.
        theta: Sets the tilt of the layers, atan(sin(theta)), in degrees.
        w0: Angular frequency of the pulse.
        resolution: Pixels per unit length.
    """
    x1 = math.cos(math.radians(90 - theta))

    # Eight tilted silicon layers, at x = -8, -7, ..., -1
    geometry = [
        mp.Block(
            center=mp.Vector3(x),
            size=mp.Vector3(mp.inf, thickness, mp.inf),
            e1=mp.Vector3(x1, 1),
            e2=mp.Vector3(1, -x1),
            material=mp.Medium(epsilon=12),
        )
        for x in range(-8, 0)
    ]
    # Nothing but air in the lower half, for the reference pulse
    geometry.append(
        mp.Block(
            center=mp.Vector3(0, -4),
            size=mp.Vector3(32, 8, mp.inf),
            material=mp.air,
        )
    )

    def pulse(t: float) -> float:
        return math.exp(-(((t - 6) / 2) ** 2)) * math.cos(t * w0)

    def gauss(p: mp.Vector3) -> float:
        return math.exp(-((p.y / 2) ** 2))

    sources = [
        mp.Source(
            mp.CustomSource(src_func=pulse),
            component=mp.Ey,
            center=mp.Vector3(-15, y),
            size=mp.Vector3(0, 16),
            amp_func=gauss,
        )
        for y in (-4, 4)
    ]

    return mp.Simulation(
        cell_size=mp.Vector3(32, 16),
        geometry=geometry,
        sources=sources,
        boundary_layers=[mp.PML(1.0)],
        resolution=resolution,
    )


EXAMPLE = Example(
    name="FTL",
    title="Faster-than-light tunnelling through a multilayer",
    build=build_simulation,
    fields={"Hz": mp.Hz},
    run_time=32,
    frame_interval=0.2,
    max_pixels=1024,
)
