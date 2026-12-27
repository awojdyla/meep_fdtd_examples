"""Shared helpers: record a Meep simulation, then turn it into a GIF or snapshots."""

import inspect
import logging
import math
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import meep as mp
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.figure import Figure
from PIL import Image, ImageDraw, ImageFont

logger = logging.getLogger(__name__)

# Same look as h5topng's "-Zc dkbluered": white is exactly zero field.
DKBLUERED = LinearSegmentedColormap.from_list(
    "dkbluered", ["#00004c", "#0000ff", "#ffffff", "#ff0000", "#4c0000"]
)
FIELD_LEVELS = 61  # odd, so that zero field has its own (white) level
EPS_LEVELS = 4  # FIELD_LEVELS * EPS_LEVELS + 2 text colors fit in a GIF palette
EPS_DARKENING = 0.3  # same strength as h5topng's "-a gray:0.3"


@dataclass
class Example:
    """One example: how to build the simulation and how to film it.

    Attributes:
        name: File name of the example, without extension.
        title: Human-readable title.
        build: Function returning the simulation; its arguments are the parameters.
        fields: Field components to record, by label.
        run_time: Simulation duration, in Meep units (a/c).
        frame_interval: Time between two frames, in Meep units.
        saturation: Color scale limit, as a fraction of the peak field.
        per_frame_scale: Rescale each frame separately (for slowly growing fields).
        max_pixels: Longest side of a GIF panel.
        epsilon_frequency: Frequency at which to draw the permittivity.
    """

    name: str
    title: str
    build: Callable[..., mp.Simulation]
    fields: dict[str, int]
    run_time: float
    frame_interval: float = 0.25
    saturation: float = 0.5
    per_frame_scale: bool = False
    max_pixels: int = 480
    epsilon_frequency: float = 0


@dataclass
class Movie:
    """Recorded fields, stored as (frame, y, x) with y increasing upwards."""

    title: str
    extent: tuple[float, float, float, float]
    epsilon: np.ndarray
    saturation: float
    per_frame_scale: bool
    times: list[float] = field(default_factory=list)
    fields: dict[str, np.ndarray] = field(default_factory=dict)

    def normalized(self, label: str) -> np.ndarray:
        """Return the frames of one field, scaled and clipped to [-1, 1]."""
        data = self.fields[label]
        axis = (1, 2) if self.per_frame_scale else None
        peak = np.abs(data).max(axis=axis, keepdims=True)
        scale = self.saturation * np.where(peak > 0, peak, 1)
        return np.clip(data / scale, -1, 1)


def _resize(array: np.ndarray, max_pixels: int) -> np.ndarray:
    """Block-average (or repeat) an (x, y) array to about max_pixels, as (y, x)."""
    longest = max(array.shape)
    if longest <= max_pixels:
        zoom = max(1, max_pixels // longest)
        return np.repeat(np.repeat(array, zoom, 0), zoom, 1).T.astype(np.float32)
    # The Yee grid returns a couple of extra edge pixels; ignore them here.
    step = max(1, math.ceil((longest - 4) / max_pixels))
    nx, ny = (n // step for n in array.shape)
    blocks = array[: nx * step, : ny * step].reshape(nx, step, ny, step)
    return blocks.mean(axis=(1, 3)).T.astype(np.float32)


def record(
    example: Example,
    sim: mp.Simulation,
    run_time: float | None = None,
    frame_interval: float | None = None,
) -> Movie:
    """Run a simulation and record its fields.

    Args:
        example: Example the simulation belongs to.
        sim: Simulation returned by ``example.build()``.
        run_time: Overrides the duration of the example.
        frame_interval: Overrides the time between two frames.

    Returns:
        The recorded movie.
    """
    cell = sim.cell_size
    recorded: dict[str, list[np.ndarray]] = {label: [] for label in example.fields}

    def grab(component: int, frequency: float = 0) -> np.ndarray:
        data = sim.get_array(
            component=component, center=mp.Vector3(), size=cell, frequency=frequency
        )
        if component == mp.Dielectric:
            data = 1 + np.abs(data - 1)  # also shows absorbers and indices below 1
        return _resize(data, example.max_pixels)

    sim.init_sim()
    movie = Movie(
        title=example.title,
        extent=(-cell.x / 2, cell.x / 2, -cell.y / 2, cell.y / 2),
        epsilon=grab(mp.Dielectric, example.epsilon_frequency),
        saturation=example.saturation,
        per_frame_scale=example.per_frame_scale,
    )

    def store_frame(simulation: mp.Simulation) -> None:
        movie.times.append(simulation.meep_time())
        for label, component in example.fields.items():
            recorded[label].append(grab(component))

    interval = frame_interval or example.frame_interval
    sim.run(mp.at_every(interval, store_frame), until=run_time or example.run_time)
    movie.fields = {label: np.stack(frames) for label, frames in recorded.items()}
    if not all(np.isfinite(data).all() for data in movie.fields.values()):
        raise RuntimeError(f"{example.name}: the fields diverged")
    return movie


def _palette() -> list[int]:
    """Build the GIF palette: field colors at each epsilon level, black and white."""
    colors = DKBLUERED(np.linspace(0, 1, FIELD_LEVELS))[:, :3]
    shades = 1 - EPS_DARKENING * np.linspace(0, 1, EPS_LEVELS)
    table = np.concatenate([colors * shade for shade in shades] + [[[0] * 3, [1] * 3]])
    return np.round(255 * table).astype(int).ravel().tolist()


def save_gif(movie: Movie, path: Path | str, fps: int = 20) -> Path:
    """Write a movie to an animated GIF, one panel per field.

    Args:
        movie: Recorded movie.
        path: Output file.
        fps: Frames per second.

    Returns:
        Path of the GIF.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    black = FIELD_LEVELS * EPS_LEVELS
    white = black + 1

    eps = movie.epsilon - 1  # vacuum stays white
    eps_level = np.rint((EPS_LEVELS - 1) * eps / max(eps.max(), 1e-9)).astype(np.uint8)
    panels = {
        label: np.rint((movie.normalized(label) + 1) * (FIELD_LEVELS - 1) / 2).astype(
            np.uint8
        )
        + FIELD_LEVELS * eps_level
        for label in movie.fields
    }
    height, width = eps.shape
    bar, gap = 22, 6
    stacked = width > 1.5 * height
    count = len(panels)
    size = (
        (width, count * (height + bar))
        if stacked
        else (count * width + (count - 1) * gap, height + bar)
    )
    font = ImageFont.load_default(size=13)
    palette = _palette()

    images = []
    for index, time in enumerate(movie.times):
        image = Image.new("P", size, white)
        image.putpalette(palette)
        draw = ImageDraw.Draw(image)
        draw.fontmode = "1"  # no antialiasing: only palette colors
        for position, (label, frames) in enumerate(panels.items()):
            x = 0 if stacked else position * (width + gap)
            y = position * (height + bar) if stacked else 0
            draw.text((x + 4, y + 3), label, fill=black, font=font)
            if position == 0:
                text = f"t = {time:.1f}"
                draw.text((x + width - 70, y + 3), text, fill=black, font=font)
            # Row 0 of an image is at the top, so flip y.
            image.paste(Image.fromarray(frames[index, ::-1]), (x, y + bar))
        images.append(image)
    images[0].save(
        path,
        save_all=True,
        append_images=images[1:],
        duration=round(1000 / fps),
        loop=0,
        optimize=False,
    )
    logger.info("Wrote %s (%d frames)", path, len(images))
    return path


def plot_snapshots(movie: Movie, count: int = 4) -> Figure:
    """Plot a few evenly spaced frames of a movie.

    Args:
        movie: Recorded movie.
        count: Number of frames.

    Returns:
        The figure, with one row per field.
    """
    picks = np.linspace(0, len(movie.times) - 1, count + 1).round().astype(int)[1:]
    aspect = movie.epsilon.shape[0] / movie.epsilon.shape[1]
    rows = len(movie.fields)
    fig, axes = plt.subplots(
        rows,
        count,
        figsize=(3.6 * count, rows * (3.6 * aspect + 0.6)),
        squeeze=False,
        sharex=True,
        sharey=True,
        layout="constrained",
    )
    for row, label in zip(axes, movie.fields):
        data = movie.normalized(label)
        for ax, pick in zip(row, picks):
            style: dict[str, Any] = {"origin": "lower", "extent": movie.extent}
            ax.imshow(data[pick], cmap=DKBLUERED, vmin=-1, vmax=1, **style)
            ax.imshow(movie.epsilon - 1, cmap="gray_r", alpha=EPS_DARKENING, **style)
            ax.set_title(f"{label}, t = {movie.times[pick]:.1f}", fontsize=10)
    return fig


def parse_parameters(example: Example, assignments: list[str]) -> dict[str, float]:
    """Convert ``name=value`` strings to keyword arguments of ``example.build``.

    Args:
        example: Example whose parameters are being set.
        assignments: Strings such as ``"theta=50"``.

    Returns:
        Values by parameter name.

    Raises:
        ValueError: If a string is malformed or names an unknown parameter.
    """
    known = inspect.signature(example.build).parameters
    values: dict[str, float] = {}
    for assignment in assignments:
        name, separator, value = assignment.partition("=")
        if not separator or name not in known:
            raise ValueError(f"'{assignment}': expected name=value, name in {[*known]}")
        values[name] = int(value) if name == "resolution" else float(value)
    return values
