"""Generate one notebook per example from the scripts, and run them.

The scripts are the reference: edit them, then regenerate the notebooks. Running
a notebook also writes the GIF of the example.

Usage:
    python make_notebooks.py prisme
    python make_notebooks.py --all
    python make_notebooks.py --all --no-run
"""

import ast
import logging
from pathlib import Path

import nbformat
import typer
from nbclient import NotebookClient
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

from make_gif import HERE, example_names

logger = logging.getLogger(__name__)
app = typer.Typer(add_completion=False)
NOTEBOOK_DIR = HERE / "notebooks"

SETUP = """\
import sys

sys.path.insert(0, "..")

{imports}
from IPython.display import Image

from common import Example, plot_snapshots, record, save_gif
{local_imports}

mp.verbosity(0)"""

GEOMETRY = """\
sim = build_simulation()
sim.plot2D(eps_parameters={{"frequency": EXAMPLE.epsilon_frequency}});"""

RUN = """\
movie = record(EXAMPLE, sim)
plot_snapshots(movie);"""

GIF = """\
gif = save_gif(movie, "../gifs/{name}.gif")
Image(filename=str(gif))"""


def build_notebook(name: str) -> nbformat.NotebookNode:
    """Build the notebook of an example from its script.

    Args:
        name: Name of the example.

    Returns:
        The notebook, not yet run.
    """
    source = (HERE / f"{name}.py").read_text()
    tree = ast.parse(source)
    title, _, description = (ast.get_docstring(tree) or name).partition("\n")
    lines = source.splitlines()
    import_nodes = [n for n in tree.body if isinstance(n, ast.Import | ast.ImportFrom)]
    # Everything between the imports and EXAMPLE: constants, helpers, simulation
    example = tree.body[-1]
    first, last = import_nodes[-1].end_lineno, example.lineno - 1
    definitions = "\n".join(lines[first:last])
    imports = "\n".join(
        ast.get_source_segment(source, node)
        for node in import_nodes
        if isinstance(node, ast.Import)
    )
    local_imports = "\n".join(
        ast.get_source_segment(source, node)
        for node in import_nodes
        if isinstance(node, ast.ImportFrom) and node.module != "common"
    )
    links = f"Python script: [{name}.py](../{name}.py)."
    if (HERE.parent / f"{name}.ctl").exists():
        links += f" Original Scheme script: [{name}.ctl](../../{name}.ctl)."
    cells = [
        new_markdown_cell(f"# {title.rstrip('.')}\n\n{description.strip()}\n\n{links}"),
        new_code_cell(SETUP.format(imports=imports, local_imports=local_imports)),
        new_markdown_cell("## Simulation"),
        new_code_cell(definitions.strip()),
        new_code_cell(ast.get_source_segment(source, example)),
        new_markdown_cell(
            "## Geometry\n\nSources are in red, absorbing boundaries are hatched. "
            "To change a parameter, pass it to `build_simulation`; a lower "
            "`resolution` gives a quick preview."
        ),
        new_code_cell(GEOMETRY.format()),
        new_markdown_cell("## Run"),
        new_code_cell(RUN),
        new_markdown_cell("## Animation"),
        new_code_cell(GIF.format(name=name)),
        new_markdown_cell(f"![Animation of {name}](../gifs/{name}.gif)"),
    ]
    for index, cell in enumerate(cells):
        cell["id"] = f"cell-{index}"  # stable ids keep diffs small
    kernel = {"display_name": "Python 3", "language": "python", "name": "python3"}
    return new_notebook(cells=cells, metadata={"kernelspec": kernel})


def drop_embedded_gifs(notebook: nbformat.NotebookNode) -> None:
    """Remove GIF outputs, which the last cell shows from the gifs folder."""
    for cell in notebook.cells:
        if cell.cell_type == "code":
            cell.outputs = [
                o for o in cell.outputs if "image/gif" not in o.get("data", {})
            ]


@app.command()
def main(
    names: list[str] = typer.Argument(None, help="Examples, e.g. prisme."),
    run_all: bool = typer.Option(False, "--all", help="Process every example."),
    run: bool = typer.Option(True, help="Run the notebooks after creating them."),
) -> None:
    """Generate and run the notebooks."""
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    names = example_names() if run_all else names or []
    if not names or set(names) - set(example_names()):
        raise typer.BadParameter(f"choose from: {', '.join(example_names())}")
    NOTEBOOK_DIR.mkdir(exist_ok=True)
    for name in names:
        notebook = build_notebook(name)
        if run:
            logger.info("Running %s", name)
            resources = {"metadata": {"path": str(NOTEBOOK_DIR)}}
            NotebookClient(notebook, timeout=None, resources=resources).execute()
            drop_embedded_gifs(notebook)
        path: Path = NOTEBOOK_DIR / f"{name}.ipynb"
        nbformat.write(notebook, path)
        logger.info("Wrote %s", path)


if __name__ == "__main__":
    app()
