"""Run one or several examples and save each as an animated GIF.

Usage:
    python make_gif.py prisme
    python make_gif.py prisme -p theta=50 -p resolution=30
    python make_gif.py --all
"""

import importlib
import logging
from pathlib import Path

import meep as mp
import typer

from common import Example, parse_parameters, record, save_gif

logger = logging.getLogger(__name__)
app = typer.Typer(add_completion=False)

HERE = Path(__file__).resolve().parent
GIF_DIR = HERE / "gifs"
NOT_EXAMPLES = {
    "common",
    "make_blazed_grating_gif",
    "make_gif",
    "make_goos_hanchen_gif",
    "make_notebooks",
    "moving_charge",
    "test_examples",
}


def example_names() -> list[str]:
    """Return the names of all examples in this folder."""
    return sorted(p.stem for p in HERE.glob("*.py") if p.stem not in NOT_EXAMPLES)


def load_example(name: str) -> Example:
    """Import an example by name."""
    return importlib.import_module(name).EXAMPLE


@app.command()
def main(
    names: list[str] = typer.Argument(None, help="Examples to run, e.g. prisme."),
    run_all: bool = typer.Option(False, "--all", help="Run every example."),
    param: list[str] = typer.Option(
        [], "--param", "-p", help="Parameter override, e.g. -p theta=50. Repeatable."
    ),
    run_time: float = typer.Option(None, help="Simulation duration (a/c)."),
    frame_interval: float = typer.Option(None, help="Time between frames (a/c)."),
    fps: int = typer.Option(20, help="GIF frames per second."),
    output_dir: Path = typer.Option(GIF_DIR, "--output-dir", "-o", help="GIF folder."),
) -> None:
    """Run examples and save an animated GIF of each."""
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    mp.verbosity(0)
    names = example_names() if run_all else names or []
    unknown = set(names) - set(example_names())
    if unknown or not names:
        raise typer.BadParameter(f"choose from: {', '.join(example_names())}")
    for name in names:
        example = load_example(name)
        try:
            values = parse_parameters(example, param)
        except ValueError as e:
            raise typer.BadParameter(str(e)) from e
        logger.info("Running %s", name)
        movie = record(example, example.build(**values), run_time, frame_interval)
        if mp.am_master():
            save_gif(movie, output_dir / f"{name}.gif", fps)


if __name__ == "__main__":
    app()
