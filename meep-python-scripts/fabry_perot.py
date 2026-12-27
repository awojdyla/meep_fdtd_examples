"""Fabry-Perot cavity on and off resonance.

Two narrow-band beams hit a plate of index n = 5 and thickness 1, which
resonates every 1 / (2n) = 0.1 in frequency. The top beam (f = 1) is on
resonance; the bottom one (f = 1.05) is halfway between two resonances.

The sources are so narrow-band that they peak at t = 500, long after the end of
the run (t = 64). The fields are still growing, so the color scale is adjusted
to each frame. The cavity also lags behind: at the end of the run, the plate
transmits 35% of the intensity of the top beam and 16% of the bottom one, against
100% and 15% in steady state.
"""

import math

import meep as mp

from common import Example


def build_simulation(resolution: int = 64) -> mp.Simulation:
    """Build the Fabry-Perot simulation.

    Args:
        resolution: Pixels per unit length.
    """
    geometry = [
        mp.Block(
            center=mp.Vector3(),
            size=mp.Vector3(1, mp.inf, mp.inf),
            material=mp.Medium(epsilon=25),
        )
    ]

    def gauss(p: mp.Vector3) -> float:
        return math.exp(-((p.y / 3) ** 2))

    sources = [
        mp.Source(
            mp.GaussianSource(frequency=frequency, fwidth=0.01),
            component=mp.Ez,
            center=mp.Vector3(-3, y),
            size=mp.Vector3(0, 16),
            amp_func=gauss,
        )
        for frequency, y in ((1, 4), (1.05, -4))
    ]

    return mp.Simulation(
        cell_size=mp.Vector3(8, 16),
        geometry=geometry,
        sources=sources,
        boundary_layers=[mp.PML(1.0)],
        resolution=resolution,
    )


EXAMPLE = Example(
    name="fabry_perot",
    title="Fabry-Perot cavity on and off resonance",
    build=build_simulation,
    fields={"Ez": mp.Ez},
    run_time=64,
    frame_interval=0.2,
    per_frame_scale=True,
    saturation=0.9,
    max_pixels=384,
)
