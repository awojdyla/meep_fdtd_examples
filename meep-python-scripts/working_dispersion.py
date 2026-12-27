"""Normal and anomalous sides of a resonance.

The same pulse crosses three media with the same background (eps = 2.25). The
one in the middle has no dispersion. The other two have a Lorentz resonance,
below the center frequency of the pulse (top, f = 1) or above it (bottom,
f = 3), at the same distance.
"""

import math

import meep as mp

from common import Example


def build_simulation(
    f0: float = 2.0,
    df: float = 2.0,
    fc: float = 3,
    waist: float = 1.33,
    resolution: int = 32,
) -> mp.Simulation:
    """Build the dispersive media simulation.

    Args:
        f0: Center frequency of the pulse.
        df: Bandwidth of the pulse.
        fc: Resonance of the bottom medium; the top one is at 2 * f0 - fc.
        waist: Half-width of the beams, at 1/e in field.
        resolution: Pixels per unit length.
    """

    def lorentz(frequency: float) -> mp.Medium:
        resonance = mp.LorentzianSusceptibility(frequency=frequency, gamma=0, sigma=2)
        return mp.Medium(epsilon=2.25, E_susceptibilities=[resonance])

    media = {-8: lorentz(fc), 0: mp.Medium(epsilon=2.25), 8: lorentz(2 * f0 - fc)}
    geometry = [
        mp.Block(center=mp.Vector3(0, y), size=mp.Vector3(8, 8, mp.inf), material=m)
        for y, m in media.items()
    ]

    def gauss(p: mp.Vector3) -> float:
        return math.exp(-((p.y / waist) ** 2))

    sources = [
        mp.Source(
            mp.GaussianSource(frequency=f0, fwidth=df),
            component=mp.Ez,
            center=mp.Vector3(-15, y),
            size=mp.Vector3(0, 16),
            amp_func=gauss,
        )
        for y in (-8, 0, 8)
    ]

    return mp.Simulation(
        cell_size=mp.Vector3(32, 24),
        geometry=geometry,
        sources=sources,
        boundary_layers=[mp.PML(1.0)],
        resolution=resolution,
    )


EXAMPLE = Example(
    name="working_dispersion",
    title="Normal and anomalous sides of a resonance",
    build=build_simulation,
    fields={"Ez": mp.Ez},
    run_time=48,
    frame_interval=0.25,
    max_pixels=640,
)
