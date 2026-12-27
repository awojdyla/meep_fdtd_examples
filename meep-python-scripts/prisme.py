"""Total internal reflection in a silicon prism.

A near single-cycle pulse enters a silicon prism (n = 3.41) and is totally
reflected by the hypotenuse, which it hits at 90 - theta = 42 degrees. At this
angle the TE (Ez) and TM (Hz) reflections differ in phase by a quarter wave, so
a broadband linear polarization becomes circular: compare the shapes of the two
pulses after the reflection.
"""

import math

import meep as mp

from common import Example


def build_simulation(
    theta: float = 48, lambda0: float = 1, resolution: int = 80
) -> mp.Simulation:
    """Build the prism simulation.

    Args:
        theta: Angle between the incident beam and the hypotenuse, in degrees.
        lambda0: Scales the wavelength, which is 2 * lambda0.
        resolution: Pixels per unit length.
    """
    w0 = math.pi / lambda0  # angular frequency
    th_1 = math.radians(theta)
    th_2 = math.pi / 2 - 2 * th_1

    geometry = [
        # Silicon parallelepiped
        mp.Block(
            center=mp.Vector3(2, 2),
            size=mp.Vector3(10, 10, mp.inf),
            e1=mp.Vector3(math.cos(th_2), math.sin(th_2)),
            e2=mp.Vector3(0, -1),
            material=mp.Medium(epsilon=11.63),
        ),
        # Block of air that cuts the hypotenuse
        mp.Block(
            center=mp.Vector3(2, 7),
            size=mp.Vector3(14.87, 10, mp.inf),
            e1=mp.Vector3(math.cos(th_1), -math.sin(th_1)),
            e2=mp.Vector3(0, -1),
            material=mp.air,
        ),
    ]

    def pulse(t: float) -> float:
        return math.exp(-(((t - 2) * w0 / 2) ** 2)) * math.cos(t * w0)

    def gauss(p: mp.Vector3) -> float:
        return math.exp(-((p.y / 3) ** 2))

    # Same pulse on Ez (TE) and Ey (TM)
    sources = [
        mp.Source(
            mp.CustomSource(src_func=pulse),
            component=component,
            center=mp.Vector3(-7, 2),
            size=mp.Vector3(0, 16),
            amp_func=gauss,
        )
        for component in (mp.Ez, mp.Ey)
    ]

    return mp.Simulation(
        cell_size=mp.Vector3(16, 16),
        geometry=geometry,
        sources=sources,
        boundary_layers=[mp.PML(1.0)],
        resolution=resolution,
    )


EXAMPLE = Example(
    name="prisme",
    title="Total internal reflection in a silicon prism",
    build=build_simulation,
    fields={"TE (Ez)": mp.Ez, "TM (Hz)": mp.Hz},
    run_time=48,
)
