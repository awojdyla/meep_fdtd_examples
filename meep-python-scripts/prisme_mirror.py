"""Total internal reflection in a silicon prism, coarse grid.

Same prism as prisme.py, on a coarser grid (30 pixels per unit instead of 80),
so it runs about 20 times faster. The original script differs from prisme.ctl
only by this resolution.
"""

import meep as mp

import prisme
from common import Example


def build_simulation(
    theta: float = 48, lambda0: float = 1, resolution: int = 30
) -> mp.Simulation:
    """Build the prism simulation of prisme.py on a coarser grid.

    Args:
        theta: Angle between the incident beam and the hypotenuse, in degrees.
        lambda0: Scales the wavelength, which is 2 * lambda0.
        resolution: Pixels per unit length.
    """
    return prisme.build_simulation(theta, lambda0, resolution)


EXAMPLE = Example(
    name="prisme_mirror",
    title="Total internal reflection in a silicon prism, coarse grid",
    build=build_simulation,
    fields={"TE (Ez)": mp.Ez, "TM (Hz)": mp.Hz},
    run_time=48,
)
