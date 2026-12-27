"""Dispersion near a resonance.

The same pulse crosses three media. The one in the middle (eps = 7) has no
dispersion. The other two have a Lorentz resonance, above the center frequency
of the pulse (top, f = 1.5) or below it (bottom, f = 0.5), which spreads the
pulse in time.
"""

import math

import meep as mp

from common import Example


def build_simulation(
    f0: float = 1.0,
    df: float = 1.0,
    waist: float = 2.5,
    gamma: float = 0,
    resolution: int = 16,
) -> mp.Simulation:
    """Build the dispersive media simulation.

    Args:
        f0: Center frequency of the pulse.
        df: Bandwidth of the pulse.
        waist: Half-width of the beams, at 1/e in field.
        gamma: Damping rate of the resonances.
        resolution: Pixels per unit length.
    """

    def lorentz(frequency: float, sigma: float) -> mp.Medium:
        resonance = mp.LorentzianSusceptibility(
            frequency=frequency, gamma=gamma, sigma=sigma
        )
        return mp.Medium(epsilon=5.5, E_susceptibilities=[resonance])

    media = {8: lorentz(1.5, 0.5), 0: mp.Medium(epsilon=7), -8: lorentz(0.5, 2)}
    geometry = [
        mp.Block(center=mp.Vector3(-2, y), size=mp.Vector3(8, 8, mp.inf), material=m)
        for y, m in media.items()
    ]

    def gauss(p: mp.Vector3) -> float:
        return math.exp(-((p.y / waist) ** 2))

    sources = [
        mp.Source(
            mp.GaussianSource(frequency=f0, fwidth=df),
            component=mp.Ez,
            center=mp.Vector3(-9, y),
            size=mp.Vector3(0, 16),
            amp_func=gauss,
        )
        for y in (-8, 0, 8)
    ]

    return mp.Simulation(
        cell_size=mp.Vector3(20, 24),
        geometry=geometry,
        sources=sources,
        boundary_layers=[mp.PML(1.0)],
        resolution=resolution,
    )


EXAMPLE = Example(
    name="dispersion",
    title="Dispersion near a resonance",
    build=build_simulation,
    fields={"Ez": mp.Ez},
    run_time=48,
    frame_interval=0.25,
)
