"""Animate the blazed grating, with the light sent in each direction.

The left panel shows the field. The right panels show, for each grating, how the
light above the surface is distributed among directions.

Usage:
    python make_blazed_grating_gif.py
    python make_blazed_grating_gif.py --resolution 16
"""

import io
import logging
import math
from pathlib import Path

import matplotlib.pyplot as plt
import meep as mp
import numpy as np
import typer
from PIL import Image

from blazed_grating import EXAMPLE, OFFSET, build_simulation
from common import DKBLUERED
from make_gif import GIF_DIR

logger = logging.getLogger(__name__)
ALPHA, BETA, FREQUENCY = 30.0, 40.0, 2.0
COLORS = {1: "#1f6fd6", -1: "#e07b00"}
NAMES = {1: "Blazed (top)", -1: "Turned around (bottom)"}
BINS = np.arange(10, 80.5, 0.5)  # grazing exit angles, in degrees


def order_angles() -> list[float]:
    """Return the grazing angles of the diffraction orders, from order 0."""
    cosines = math.cos(math.radians(ALPHA)), math.cos(math.radians(BETA))
    step = cosines[0] - cosines[1]
    return [math.degrees(math.acos(cosines[0] - m * step)) for m in range(3)]


def powers_by_direction(sim: mp.Simulation) -> dict[int, np.ndarray]:
    """Return the energy in each exit direction, for the two gratings."""
    cell, resolution = sim.cell_size, sim.resolution
    ez, hx, hy = (
        sim.get_array(component=c, center=mp.Vector3(), size=cell)
        for c in (mp.Ez, mp.Hx, mp.Hy)
    )
    x = np.linspace(-cell.x / 2, cell.x / 2, ez.shape[0])[:, None]
    y = np.linspace(-cell.y / 2, cell.y / 2, ez.shape[1])[None]
    size = 2048
    kx = np.fft.fftfreq(size, 1 / resolution)[:, None]
    ky = kx.T
    norm = np.hypot(kx, ky) + 1e-9
    powers = {}
    for side in (1, -1):
        above = side * y > OFFSET + 0.7 + x * math.tan(math.radians(ALPHA))
        e, a, b = (np.fft.fft2(f * above, (size, size)) for f in (ez, hx, hy))
        # Keep, for each wavevector, the wave that travels along it
        wave = np.abs(e + ky / norm * a - kx / norm * b) ** 2
        wave = wave * (np.abs(norm - FREQUENCY) < 0.4)
        angle = np.degrees(np.arctan2(side * ky, kx)) - ALPHA
        # The incident beam is at -ALPHA, out of the bins
        powers[side] = np.histogram(angle, np.r_[-90, BINS], weights=wave)[0]
    return powers


def main(
    resolution: int = typer.Option(24, help="Pixels per unit length."),
    fps: int = typer.Option(15, help="GIF frames per second."),
    output: Path = typer.Option(GIF_DIR / "blazed_grating_orders.gif", help="GIF."),
) -> None:
    """Simulate the gratings and animate them."""
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    mp.verbosity(0)
    sim = build_simulation(alpha=ALPHA, beta=BETA, f0=FREQUENCY, resolution=resolution)
    frames = []
    step = max(1, resolution // 12)

    def grab(simulation: mp.Simulation) -> None:
        field = simulation.get_array(
            component=mp.Ez, center=mp.Vector3(), size=simulation.cell_size
        )
        image = field[::step, ::step].T.copy()
        frames.append((simulation.meep_time(), image, powers_by_direction(simulation)))

    recorder = mp.synchronized_magnetic(mp.at_every(0.5625, grab))
    sim.run(recorder, until=EXAMPLE.run_time)
    epsilon = np.real(
        sim.get_array(
            component=mp.Dielectric,
            center=mp.Vector3(),
            size=sim.cell_size,
            frequency=FREQUENCY,
        )
    )[::step, ::step].T
    if not mp.am_master():
        return

    # Incident energy: what travels along the beam, before the reflection
    incident = max(p[1][0] for _, _, p in frames)
    orders = order_angles()
    limits = [
        (orders[0] - 5, (orders[0] + orders[1]) / 2),
        ((orders[0] + orders[1]) / 2, (orders[1] + orders[2]) / 2),
    ]
    centers = (BINS[1:] + BINS[:-1]) / 2
    curves = {s: [100 * p[s][1:] / incident for _, _, p in frames] for s in COLORS}
    shares = {
        s: [[c[(centers > a) & (centers < b)].sum() for a, b in limits] for c in rows]
        for s, rows in curves.items()
    }
    for side, rows in shares.items():
        best = np.max(rows, axis=0)
        logger.info("%s: order 0 %.0f%%, order 1 %.0f%%", NAMES[side], *best)

    fig = plt.figure(figsize=(9.6, 7), dpi=100, layout="constrained")
    grid = fig.add_gridspec(2, 2, width_ratios=[1.05, 1])
    ax = fig.add_subplot(grid[:, 0])
    peak = 0.3 * max(np.abs(image).max() for _, image, _ in frames)
    style = {"origin": "lower", "extent": (-28, 28, -38, 38)}
    picture = ax.imshow(frames[0][1], cmap=DKBLUERED, vmin=-peak, vmax=peak, **style)
    ax.imshow(np.abs(epsilon - 1), cmap="gray_r", alpha=0.3, **style)
    ax.set(xticks=[], yticks=[])
    lines, axes = {}, {}
    top = 1.15 * max(c.max() for rows in curves.values() for c in rows)
    for row, side in enumerate(COLORS):
        axes[side] = panel = fig.add_subplot(grid[row, 1])
        lines[side] = panel.plot([], [], color=COLORS[side], lw=2)[0]
        for order, angle in enumerate(orders):
            panel.axvline(angle, color="gray", lw=1, ls="--")
            panel.text(angle + 0.8, 0.94 * top, f"order {order}", color="gray")
        panel.set(xlim=(20, 62), ylim=(0, top), yticks=[])
        panel.set_xlabel("exit angle from the surface (degrees)")

    pictures = []
    for index, (time, image, _) in enumerate(frames):
        if time < 12:
            continue
        picture.set_data(image)
        ax.set_title(f"Ez, t = {time:.0f}")
        for side in COLORS:
            lines[side].set_data(centers, curves[side][index])
            axes[side].set_title(
                f"{NAMES[side]}: {shares[side][index][1]:.0f}% in order 1",
                color=COLORS[side],
            )
        buffer = io.BytesIO()
        fig.savefig(buffer, format="png")
        pictures.append(Image.open(buffer).convert("RGB"))
    plt.close(fig)
    palette = pictures[len(pictures) // 2].quantize(255, dither=Image.Dither.NONE)
    images = [p.quantize(palette=palette, dither=Image.Dither.NONE) for p in pictures]
    durations = [round(1000 / fps)] * len(images)
    durations[-1] = 2000
    output.parent.mkdir(parents=True, exist_ok=True)
    images[0].save(
        output, save_all=True, append_images=images[1:], duration=durations, loop=0
    )
    logger.info("Wrote %s (%d frames)", output, len(images))


if __name__ == "__main__":
    typer.run(main)
