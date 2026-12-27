"""Goos-Hanchen shift and TE/TM phase in total internal reflection.

A pulse travels in silicon and is totally reflected by the surface, at 18.2 degrees,
just above the critical angle (17.05 degrees). It is launched with equal TE (Ez)
and TM (Hz) parts, in phase, so its polarization is linear.

Two things happen at the surface. The reflected beam comes out displaced along
the surface (Goos-Hanchen shift), about five times more in TM than in TE. The TM
part also slips by about a quarter of a period relative to the TE part, so the
polarization becomes nearly circular. The displacement is the derivative of the
reflection phase with respect to the angle. In prisme.py, at 42 degrees, the phase
is the same, but the displacement is too small to be seen.

The script make_goos_hanchen_gif.py follows the pulse and shows both effects.
"""

import cmath
import math

import meep as mp

from common import Example

EPSILON = 11.63  # silicon
SURFACE_Y = 7.5
DEPTH = 15.0  # distance between the source and the surface
PEAK_TIME = 35.0  # time at which the center of the source peaks
PULSE_WIDTH = 6.0
CUTOFF = 4.0  # the source starts and stops at this many widths from its peak
SEGMENTS = 50


def build_simulation(
    theta: float = 18.2, waist: float = 4.0, resolution: int = 48
) -> mp.Simulation:
    """Build the Goos-Hanchen simulation. The vacuum wavelength is 1.

    Args:
        theta: Angle of incidence, in degrees.
        waist: Half-width of the beam, at 1/e in field.
        resolution: Pixels per unit length.
    """
    angle = math.radians(theta)
    kx = 2 * math.pi * math.sqrt(EPSILON) * math.sin(angle)
    geometry = [
        # Vacuum above the surface
        mp.Block(
            center=mp.Vector3(0, SURFACE_Y + 5),
            size=mp.Vector3(mp.inf, 10, mp.inf),
            material=mp.air,
        )
    ]

    # The beam is tilted: fire the source line from left to right, in short
    # segments, so that the front of the pulse is perpendicular to the beam
    x_center = -DEPTH * math.tan(angle)
    length = 5 * waist
    segment = length / SEGMENTS
    slowness = math.sqrt(EPSILON) * math.sin(angle)
    sources = []
    for i in range(SEGMENTS):
        x = (i + 0.5) * segment - length / 2

        def amplitude(p: mp.Vector3, x: float = x) -> complex:
            envelope = math.exp(-(((x + p.x) * math.cos(angle) / waist) ** 2))
            return envelope * cmath.exp(1j * kx * p.x)

        pulse = mp.GaussianSource(
            frequency=1,
            width=PULSE_WIDTH,
            start_time=PEAK_TIME + slowness * x - CUTOFF * PULSE_WIDTH,
            cutoff=CUTOFF,
        )
        # Same pulse on Ez (TE) and Hz (TM)
        sources += [
            mp.Source(
                pulse,
                component=component,
                center=mp.Vector3(x_center + x, SURFACE_Y - DEPTH),
                size=mp.Vector3(segment),
                amp_func=amplitude,
            )
            for component in (mp.Ez, mp.Hz)
        ]

    return mp.Simulation(
        cell_size=mp.Vector3(32, 20),
        default_material=mp.Medium(epsilon=EPSILON),
        geometry=geometry,
        sources=sources,
        boundary_layers=[mp.PML(1.0)],
        resolution=resolution,
    )


EXAMPLE = Example(
    name="goos_hanchen",
    title="Goos-Hanchen shift and TE/TM phase",
    build=build_simulation,
    fields={"TE (Ez)": mp.Ez, "TM (Hz)": mp.Hz},
    run_time=145,
    frame_interval=1.0625,  # a bit more than a period, so the waves appear to crawl
    max_pixels=640,
)
