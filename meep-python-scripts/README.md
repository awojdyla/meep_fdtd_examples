# Python version of the examples

Python ports of the Scheme scripts of this repository, and two new examples:

- `total_external_reflection.py`: an X-ray mirror, below and above its critical angle
- `resonant_tunneling.py`: light crosses a double barrier that is opaque when it is in one piece

The other scripts have the same names as the `.ctl` files.

## Usage

Install [MEEP](https://meep.readthedocs.io/en/latest/Installation/) with conda (Linux, Mac, or Windows with WSL):

```
conda env create -f environment.yml
conda activate meep
```

Make an animated GIF of a simulation, in `gifs/`:

```
python make_gif.py prisme
python make_gif.py prisme -p theta=50 -p resolution=30   # change parameters
python make_gif.py --all                                 # every example
```

The parameters are the arguments of `build_simulation` in each script. A lower `resolution` gives a quick preview: halving it makes the run about 8 times faster.

Make a notebook with the explanation, the geometry, snapshots and the animation, in `notebooks/`:

```
python make_notebooks.py prisme
```

The GIFs and notebooks are not in the repository, because they are heavy.

Run the tests with `pytest`.

## Accuracy

The ports were compared with the Scheme scripts (MEEP 1.36 and 1.31, up to 20 pixels per unit): with the same constants, all the fields agree to 13 digits. The Scheme scripts convert degrees with 0.01745; the Python ones use the exact value, which slightly changes the examples with tilted interfaces.

The two new examples were compared with the Fresnel and transfer-matrix formulas, averaged over the angles and frequencies of the beams:

| | Theory | Simulation |
|---|---|---|
| X-ray mirror, reflectivity at 10 degrees | 98.3% | 97.5% |
| X-ray mirror, reflectivity at 20 degrees | 2.2% | 2.5% |
| Single barrier, transmission | 2.3% | 2.2% |
| Double barrier, transmission | 75% | 72% |
