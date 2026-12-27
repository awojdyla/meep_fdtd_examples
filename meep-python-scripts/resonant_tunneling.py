"""Resonant tunnelling through a double barrier.

Two continuous beams travel in glass (n = 2) and meet gaps of air at 45 degrees,
beyond the critical angle (30 degrees): for them, air is a barrier. The top beam
meets a single gap of thickness 0.4 and is almost totally reflected. The bottom
beam meets the same thickness of air, but split into two gaps of 0.2 with a layer
of glass in between. This layer is a cavity: light builds up inside until most of
the beam goes through.

This is the optical analog of the resonant tunnelling diode. For these beams,
theory gives a transmission of 2% for the single barrier and 75% for the double
one; the simulation gives 2% and 72%. With a well of 0.32, off resonance, the
double barrier falls back to 2%.
"""

import math

import meep as mp

from common import Example


def build_simulation(
    gap: float = 0.2, well: float = 0.4975, waist: float = 5.0, resolution: int = 40
) -> mp.Simulation:
    """Build the resonant tunnelling simulation.

    Args:
        gap: Thickness of each barrier; the single barrier is twice as thick.
        well: Thickness of the glass between the two barriers. The resonances
            are at 0.144 and 0.4975 for gaps of 0.2.
        waist: Half-width of the beams, at 1/e in field.
        resolution: Pixels per unit length.
    """
    glass = mp.Medium(index=2)
    up = mp.Vector3(1, 1).unit()  # direction of the top barrier
    down = mp.Vector3(1, -1).unit()  # direction of the bottom barriers
    length = 20 * math.sqrt(2)

    def barrier(center: mp.Vector3, along: mp.Vector3, thickness: float) -> mp.Block:
        return mp.Block(
            center=center,
            size=mp.Vector3(length, thickness, mp.inf),
            e1=along,
            e2=mp.Vector3(-along.y, along.x),
            material=mp.air,
        )

    offset = up.scale((well + gap) / 2)  # up is also normal to the bottom barriers
    bottom = mp.Vector3(0, -10)
    geometry = [
        barrier(mp.Vector3(0, 10), up, 2 * gap),
        barrier(bottom - offset, down, gap),
        barrier(bottom + offset, down, gap),
    ]

    def gauss(p: mp.Vector3) -> float:
        return math.exp(-((p.y / waist) ** 2))

    sources = [
        mp.Source(
            mp.ContinuousSource(frequency=1, width=3),
            component=mp.Ez,
            center=mp.Vector3(-17, y),
            size=mp.Vector3(0, 20),
            amp_func=gauss,
        )
        for y in (10, -10)
    ]

    return mp.Simulation(
        cell_size=mp.Vector3(36, 40),
        default_material=glass,
        geometry=geometry,
        sources=sources,
        boundary_layers=[mp.PML(1.0)],
        resolution=resolution,
    )


EXAMPLE = Example(
    name="resonant_tunneling",
    title="Resonant tunnelling through a double barrier",
    build=build_simulation,
    fields={"Ez": mp.Ez},
    run_time=120,
    frame_interval=0.3,
    saturation=0.6,
    max_pixels=540,
)
