"""Undulator radiation: a relativistic electron that wiggles.

The electron oscillates with the period of the magnets. It runs after the light
that it emits forward, so the waves are compressed in front of it and stretched
behind it (Doppler effect). The wavelength at an angle theta from the axis is
period * (1 / beta - cos(theta)), where beta is the average speed along the axis.

To show the radiation alone, the field of an electron that goes straight is
subtracted: this removes the field that the electron carries along.

The electron has gamma = 3, against several thousands in a synchrotron, so that
the wavelength is not too small for the grid: it is shortened about 14 times on
the axis, instead of millions of times.

The grid slows light by 0.4%. This is enough to change the forward wavelength,
because the electron is only 7% slower than light: it is 0.553 in the simulation
and 0.583 in theory, and gets closer to theory with a higher resolution (0.571
with 48 pixels per unit).
"""

import math

import meep as mp

from common import Example
from moving_charge import MovingChargeSimulation


def axial_speed(gamma: float, k: float) -> float:
    """Return the average speed along the axis, relative to c."""
    steps = 1000
    speed2 = 1 - 1 / gamma**2
    phases = (2 * math.pi * (i + 0.5) / steps for i in range(steps))
    # Time to cross one period, at constant total speed
    times = (1 / math.sqrt(speed2 - (k / gamma * math.cos(p)) ** 2) for p in phases)
    return steps / sum(times)


def build_simulation(
    gamma: float = 3.0,
    k: float = 0.6,
    period: float = 8.0,
    periods: int = 5,
    radius: float = 0.08,
    resolution: int = 32,
) -> mp.Simulation:
    """Build the undulator simulation.

    Args:
        gamma: Energy of the electron, relative to its rest energy.
        k: Deflection parameter of the undulator.
        period: Period of the undulator.
        periods: Number of periods.
        radius: Radius of the electron.
        resolution: Pixels per unit length.
    """
    cell = mp.Vector3(68, 36)
    speed = math.sqrt(1 - 1 / gamma**2)
    start = -28.0
    end = start + int(periods) * period
    wavenumber = 2 * math.pi / period

    def slope(x: float) -> float:
        """Return the transverse speed, relative to c."""
        if not start < x < end:
            return 0.0
        # The field rises and falls over half a period, to stay around the axis
        return k / gamma * math.sin(wavenumber * (x - start)) * taper(x)

    def taper(x: float) -> float:
        edge = min(x - start, end - x) / (period / 2)
        return math.sin(math.pi / 2 * min(edge, 1)) ** 2

    # Tabulate the trajectory, with a step much smaller than a time step
    step = 0.002
    table = [mp.Vector3(-cell.x / 2 + 0.5, 0)]
    for _ in range(int(90 / step)):
        last = table[-1]
        vy = slope(last.x)
        vx = math.sqrt(speed**2 - vy**2)
        table.append(mp.Vector3(last.x + vx * step, last.y + vy * step))

    def wiggle(time: float) -> mp.Vector3:
        i = min(int(time / step), len(table) - 2)
        rest = time / step - i
        return table[i].scale(1 - rest) + table[i + 1].scale(rest)

    def go_straight(time: float) -> mp.Vector3:
        return mp.Vector3(wiggle(time).x, 0)

    return MovingChargeSimulation(
        charges=[(wiggle, 1), (go_straight, -1)],
        radius=radius,
        cell_size=cell,
        boundary_layers=[mp.PML(1.0)],
        resolution=resolution,
    )


EXAMPLE = Example(
    name="undulator",
    title="Undulator radiation",
    build=build_simulation,
    fields={"Hz": mp.Hz},
    run_time=70,
    frame_interval=0.25,
    saturation=0.08,
    max_pixels=1090,
)
