"""Smoke tests: every example builds, runs and gives a GIF on a coarse grid."""

from pathlib import Path

import meep as mp
import numpy as np
import pytest
from PIL import Image

from common import parse_parameters, record, save_gif
from make_gif import example_names, load_example

mp.verbosity(0)
SCHEME_DIR = Path(__file__).resolve().parents[1]


def test_every_scheme_script_has_a_port() -> None:
    assert {p.stem for p in SCHEME_DIR.glob("*.ctl")} <= set(example_names())


@pytest.mark.parametrize("name", example_names())
def test_example_gives_a_gif(name: str, tmp_path: Path) -> None:
    example = load_example(name)
    movie = record(example, example.build(resolution=10), run_time=9, frame_interval=1)
    assert all(np.abs(frames).max() > 0 for frames in movie.fields.values())
    with Image.open(save_gif(movie, tmp_path / "test.gif")) as gif:
        assert gif.n_frames > 1


def test_parse_parameters_converts_values() -> None:
    values = parse_parameters(load_example("prisme"), ["theta=50", "resolution=20"])
    assert values == {"theta": 50.0, "resolution": 20}


@pytest.mark.parametrize("assignment", ["theta", "unknown=1"])
def test_parse_parameters_rejects_bad_input(assignment: str) -> None:
    with pytest.raises(ValueError):
        parse_parameters(load_example("prisme"), [assignment])
