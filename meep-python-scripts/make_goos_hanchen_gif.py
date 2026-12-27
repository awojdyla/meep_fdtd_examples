"""Animate the Goos-Hanchen shift and the TE/TM phase during the reflection.

The top panels show the TE and TM fields. The bottom panels follow the pulse:
its waveforms, its polarization, and the relative phase of its two parts.

Usage:
    python make_goos_hanchen_gif.py
    python make_goos_hanchen_gif.py --theta 25 --resolution 32
"""

import io
import logging
import math
from dataclasses import dataclass
from pathlib import Path

import matplotlib.pyplot as plt
import meep as mp
import numpy as np
import typer
from PIL import Image
from scipy.ndimage import map_coordinates
from scipy.signal import hilbert

from common import DKBLUERED
from goos_hanchen import DEPTH, EPSILON, EXAMPLE, PEAK_TIME, SURFACE_Y, build_simulation
from make_gif import GIF_DIR

logger = logging.getLogger(__name__)
INDEX = math.sqrt(EPSILON)
COLORS = {"TE": "#1f6fd6", "TM": "#e07b00"}
WINDOW = 1.6  # half-length of the waveforms, in vacuum wavelengths
ACROSS = np.linspace(-9, 9, 361)  # positions across the beam
WAIST = 4.0


@dataclass
class Frame:
    """Fields at one time: maps for display, waveforms and beam profiles."""

    time: float
    maps: dict[str, np.ndarray]
    waves: dict[str, np.ndarray]
    profiles: dict[str, np.ndarray]


def reflect_in_theory(theta: float, waist: float) -> tuple[float, dict[str, float]]:
    """Reflect a Gaussian beam with the Fresnel formulas, angle by angle.

    Args:
        theta: Angle of incidence, in degrees.
        waist: Half-width of the beam, at 1/e in field.

    Returns:
        The TE/TM phase, in degrees, and the shift of each beam.
    """
    k = 2 * math.pi * INDEX
    tilt = np.linspace(-0.12, 0.12, 2001)
    angle = math.radians(theta) + tilt
    cosine = np.cos(angle)
    outside = np.sqrt(1 - (INDEX * np.sin(angle)) ** 2 + 0j)
    reflection = {
        "TE": (INDEX * cosine - outside) / (INDEX * cosine + outside),
        "TM": (cosine / INDEX - outside) / (cosine / INDEX + outside),
    }
    spectrum = np.exp(-((k * waist * np.sin(tilt) / 2) ** 2))
    waves = np.exp(1j * k * np.outer(ACROSS, np.sin(tilt)))
    beams = {p: waves @ (spectrum * r) for p, r in reflection.items()}
    phase = np.angle((beams["TE"] * np.conj(beams["TM"])).sum())
    shifts = {p: centroid(np.abs(beam) ** 2) for p, beam in beams.items()}
    return float(np.degrees(phase)), shifts


def record_frames(theta: float, resolution: int) -> list[Frame]:
    """Run the simulation and extract what the animation needs.

    Args:
        theta: Angle of incidence, in degrees.
        resolution: Pixels per unit length.

    Returns:
        One entry per frame.
    """
    sim = build_simulation(theta=theta, waist=WAIST, resolution=resolution)
    cell = sim.cell_size
    sine, cosine = math.sin(math.radians(theta)), math.cos(math.radians(theta))
    # Position along the geometrical ray, 0 at the surface
    along = np.linspace(-WINDOW, WINDOW, 400)
    frames: list[Frame] = []

    def sample(field: np.ndarray, x: np.ndarray, y: np.ndarray) -> np.ndarray:
        nx, ny = field.shape
        coords = [
            (x + cell.x / 2) * resolution + (nx - cell.x * resolution - 1) / 2,
            (y + cell.y / 2) * resolution + (ny - cell.y * resolution - 1) / 2,
        ]
        return map_coordinates(field, coords, order=3)

    def grab(simulation: mp.Simulation) -> None:
        time = simulation.meep_time()
        ez, hx, hz, ex = (
            simulation.get_array(component=c, center=mp.Vector3(), size=cell)
            for c in (mp.Ez, mp.Hx, mp.Hz, mp.Ex)
        )
        # Split each polarization into its upward and downward waves
        ratio = INDEX * cosine
        up = {"TE": (ez + hx / ratio) / 2, "TM": (hz - ex * INDEX / cosine) / 2}
        down = {"TE": (ez - hx / ratio) / 2, "TM": (hz + ex * INDEX / cosine) / 2}
        center = (time - PEAK_TIME) / INDEX - DEPTH / cosine
        s = center + along
        x, y = s * sine, SURFACE_Y - np.abs(s) * cosine
        waves = {
            k: np.where(s < 0, sample(up[k], x, y), sample(down[k], x, y)) for k in up
        }
        # Energy across the beam, summed over the length of the pulse
        profiles = {}
        lengths = np.arange(-2, 2, 0.04)
        side = 1 if center > 0 else -1  # reflected or incident beam
        for k in down:
            ray = (center + lengths)[:, None]
            px = ray * sine + ACROSS * cosine
            py = SURFACE_Y + side * (ACROSS * sine - ray * cosine)
            values = sample(down[k] if center > 0 else up[k], px, py)
            values = values * (py < SURFACE_Y)
            profiles[k] = (values**2).sum(0)
        step = max(1, resolution // 16)
        maps = {"TE": ez[::step, ::step].T.copy(), "TM": hz[::step, ::step].T.copy()}
        frames.append(Frame(time, maps, waves, profiles))

    step_function = mp.synchronized_magnetic(mp.at_every(EXAMPLE.frame_interval, grab))
    sim.run(step_function, until=EXAMPLE.run_time)

    # The two sources do not have the same strength: normalize with the pulse
    # halfway to the surface
    halfway = PEAK_TIME + 0.5 * DEPTH / cosine * INDEX
    reference = min(frames, key=lambda f: abs(f.time - halfway))
    for k in ("TE", "TM"):
        peak = np.abs(hilbert(reference.waves[k])).max()
        for frame in frames:
            frame.maps[k] = frame.maps[k] / peak
            frame.waves[k] = frame.waves[k] / peak
            frame.profiles[k] = frame.profiles[k] / peak**2
    return frames


def relative_phase(waves: dict[str, np.ndarray]) -> float:
    """Return the average lead of TM over TE along the pulse, in degrees."""
    product = hilbert(waves["TE"]) * np.conj(hilbert(waves["TM"]))
    return float(np.degrees(np.angle(product.sum())))


def centroid(profile: np.ndarray) -> float:
    """Return the center of a profile sampled at ACROSS."""
    return float((ACROSS * profile).sum() / max(profile.sum(), 1e-30))


def measure_shifts(frames: list[Frame], theta: float) -> dict[str, float]:
    """Return the displacement of the reflected beams.

    The grid slightly bends the beams. This drift is measured on the incident
    beam, extrapolated, and subtracted.
    """
    start = -DEPTH / math.cos(math.radians(theta))
    centers = np.array([(f.time - PEAK_TIME) / INDEX + start for f in frames])
    incident = (centers > start + 3.5) & (centers < -5)
    reflected = (centers > 8) & (centers < 11)
    shifts = {}
    for k in ("TE", "TM"):
        position = np.array([centroid(f.profiles[k]) for f in frames])
        drift = np.polyfit(centers[incident], position[incident], 1)
        excess = position[reflected] - np.polyval(drift, centers[reflected])
        logger.info("%s: raw shift %.2f", k, position[reflected].mean())
        shifts[k] = float(excess.mean())
    return shifts


def render(frames: list[Frame], theta: float, path: Path, fps: int) -> None:
    """Draw the animation.

    Args:
        frames: Recorded frames.
        theta: Angle of incidence, in degrees.
        path: Output GIF.
        fps: Frames per second.
    """
    sine, cosine = math.sin(math.radians(theta)), math.cos(math.radians(theta))
    extent = (-16, 16, -10, 10)
    center = [(f.time - PEAK_TIME) / INDEX - DEPTH / cosine for f in frames]
    # Keep the frames where the pulse has fully left the source
    shown = [i for i, c in enumerate(center) if -DEPTH / cosine + 2 < c < 12.5]
    phases = {i: relative_phase(frames[i].waves) for i in shown}
    last = frames[shown[-1]]
    shifts = measure_shifts(frames, theta)
    expected, theory = reflect_in_theory(theta, WAIST)
    for k, shift in shifts.items():
        logger.info("%s shift: %.2f (theory: %.2f)", k, shift, theory[k])
    logger.info("Phase: %.1f deg (theory: %.1f)", phases[shown[-1]], expected)

    plt.rcParams.update({"font.size": 11, "axes.titlesize": 12})
    fig = plt.figure(figsize=(9.6, 7.6), dpi=100, layout="constrained")
    grid = fig.add_gridspec(2, 12, height_ratios=[1.12, 1])
    along = np.linspace(-WINDOW, WINDOW, len(last.waves["TE"]))
    middle = np.abs(along) < 0.51 / INDEX  # one period

    images = {}
    for column, k in ((slice(0, 6), "TE"), (slice(6, 12), "TM")):
        ax = fig.add_subplot(grid[0, column])
        images[k] = ax.imshow(
            last.maps[k], cmap=DKBLUERED, vmin=-1, vmax=1, origin="lower", extent=extent
        )
        ax.axhspan(-10, SURFACE_Y, color="black", alpha=0.12, lw=0)
        ray = np.array([-DEPTH, 0, DEPTH]) / cosine
        ax.plot(ray * sine, SURFACE_Y - abs(ray) * cosine, "k--", lw=0.9)
        # Axis of the reflected beam, as measured at the end
        x0 = shifts[k] / cosine
        end = DEPTH * sine / cosine
        ax.plot([x0, x0 + end], [SURFACE_Y, SURFACE_Y - DEPTH], color=COLORS[k], lw=2)
        ax.set(xlim=(-14, 14), ylim=(-8.5, 9.5), xticks=[], yticks=[])
        name = "Ez" if k == "TE" else "Hz"
        ax.set_title(f"{k} ({name}): beam shifted by {shifts[k]:.1f}", color=COLORS[k])
        ax.text(-13.6, 8.3, "vacuum", fontsize=9)
        ax.text(-13.6, 6.2, "silicon", fontsize=9)

    ax_wave = fig.add_subplot(grid[1, 0:5])
    lines = {k: ax_wave.plot([], [], color=COLORS[k], lw=2, label=k)[0] for k in COLORS}
    surface = ax_wave.axvline(99, color="black", lw=1.2, ls=":")
    ax_wave.set(xlim=(-1, 1), ylim=(-1.15, 1.45), yticks=[])
    ax_wave.set(
        xlabel="position along the pulse (vacuum wavelengths)",
        title="Waveforms, following the pulse",
    )
    ax_wave.legend(loc="upper right", ncols=2, frameon=False)

    ax_pol = fig.add_subplot(grid[1, 5:8])
    trail = ax_pol.plot([], [], color="#7a3fb0", lw=2.5)[0]
    ax_pol.set(xlim=(-1.15, 1.15), ylim=(-1.15, 1.15), xticks=[], yticks=[])
    ax_pol.set(aspect="equal", xlabel="TE", ylabel="TM", title="Polarization")

    ax_phase = fig.add_subplot(grid[1, 8:12])
    ax_phase.axhline(expected, color="gray", lw=1, ls="--")
    ax_phase.text(frames[shown[0]].time + 3, expected + 3, "theory", color="gray")
    curve = ax_phase.plot([], [], color="#7a3fb0", lw=2.5)[0]
    dot = ax_phase.plot([], [], "o", color="#7a3fb0")[0]
    ax_phase.set(xlim=(frames[shown[0]].time, last.time), ylim=(-12, 125))
    ax_phase.set(yticks=[0, 45, 90], yticklabels=["0°", "45°", "90°"], xlabel="time")

    pictures = []
    for count, i in enumerate(shown, start=1):
        frame = frames[i]
        for k in COLORS:
            images[k].set_data(frame.maps[k])
            lines[k].set_data(along, frame.waves[k])
        surface.set_xdata([-center[i], -center[i]])
        trail.set_data(frame.waves["TE"][middle], frame.waves["TM"][middle])
        done = shown[:count]
        curve.set_data([frames[j].time for j in done], [phases[j] for j in done])
        dot.set_data([frame.time], [phases[i]])
        ax_phase.set_title(f"TE/TM phase: {phases[i]:.0f}°")
        buffer = io.BytesIO()
        fig.savefig(buffer, format="png")
        pictures.append(Image.open(buffer).convert("RGB"))
    plt.close(fig)

    palette = pictures[len(pictures) // 3].quantize(255, dither=Image.Dither.NONE)
    images_p = [p.quantize(palette=palette, dither=Image.Dither.NONE) for p in pictures]
    durations = [round(1000 / fps)] * len(images_p)
    durations[-1] = 2000  # pause on the result
    path.parent.mkdir(parents=True, exist_ok=True)
    images_p[0].save(
        path, save_all=True, append_images=images_p[1:], duration=durations, loop=0
    )
    logger.info("Wrote %s (%d frames)", path, len(images_p))


def main(
    theta: float = typer.Option(18.2, help="Angle of incidence, in degrees."),
    resolution: int = typer.Option(48, help="Pixels per unit length."),
    fps: int = typer.Option(12, help="GIF frames per second."),
    output: Path = typer.Option(GIF_DIR / "goos_hanchen_phase.gif", help="GIF."),
) -> None:
    """Simulate the reflection and animate it."""
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    mp.verbosity(0)
    frames = record_frames(theta, resolution)
    if mp.am_master():
        render(frames, theta, output, fps)


if __name__ == "__main__":
    typer.run(main)
