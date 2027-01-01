"""Simulation with charges that follow given trajectories.

A moving charge is an electric current at the position of the charge. Meep has no
moving sources, so the current is replaced at each time step. The motion is
imposed: the charge does not slow down when it radiates.
"""

import math
from collections.abc import Callable
from typing import Any

import meep as mp

# Returns the position of a charge at a given time
Trajectory = Callable[[float], mp.Vector3]
# Trajectory and value of a charge
Charge = tuple[Trajectory, float]


class MovingChargeSimulation(mp.Simulation):
    """Two-dimensional Meep simulation with moving charges."""

    def __init__(self, charges: list[Charge], radius: float, **kwargs: Any) -> None:
        """Create the simulation.

        Args:
            charges: Trajectory and value of each charge.
            radius: Standard deviation of the Gaussian charges. They do not radiate
                much at wavelengths shorter than about six times this radius.
            kwargs: Arguments of ``mp.Simulation``, without the sources.
        """
        super().__init__(sources=[], **kwargs)
        self.charges = charges
        self.radius = radius

    def _currents(self, time: float, step: float) -> list[mp.Source]:
        """Return the current of the charges between time and time + step."""

        def gauss(p: mp.Vector3) -> float:
            scaled = (p.x**2 + p.y**2) / (2 * self.radius**2)
            return math.exp(-scaled) / (2 * math.pi * self.radius**2)

        inside = self.cell_size.scale(0.5) - mp.Vector3(1, 1).scale(4 * self.radius)
        sources = []
        for trajectory, charge in self.charges:
            start, end = trajectory(time), trajectory(time + step)
            center = (start + end).scale(0.5)
            velocity = (end - start).scale(1 / step)
            if abs(center.x) > inside.x or abs(center.y) > inside.y:
                continue
            for component, speed in ((mp.Ex, velocity.x), (mp.Ey, velocity.y)):
                if speed != 0:
                    sources.append(
                        mp.Source(
                            mp.CustomSource(src_func=lambda t: 1),
                            component=component,
                            center=center,
                            size=mp.Vector3(8 * self.radius, 8 * self.radius),
                            amplitude=charge * speed,
                            amp_func=gauss,
                        )
                    )
        return sources

    def run(self, *step_funcs: Any, **kwargs: Any) -> None:
        """Run the simulation, like ``mp.Simulation.run``."""

        def move_charges(sim: mp.Simulation) -> None:
            step = sim.Courant / sim.resolution
            sim.change_sources(self._currents(sim.meep_time(), step))

        super().run(move_charges, *step_funcs, **kwargs)
