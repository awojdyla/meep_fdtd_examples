# Python version of the examples

Python ports of the Scheme scripts of this repository, and nine new examples:

- `total_external_reflection.py`: an X-ray mirror, below and above its critical angle
- `resonant_tunneling.py`: light crosses a double barrier that is opaque when it is in one piece
- `blazed_grating.py`: an X-ray grating used in the right and in the wrong direction
- `zone_plate.py`: a one-dimensional X-ray zone plate with ten zones, which shift the phase
- `zone_plate_binary.py`: the same zone plate with opaque and transparent zones
- `elliptical_mirror.py`: elliptical X-ray mirrors that send a pulse from one focus to the other
- `undulator.py`: radiation of a relativistic electron in an undulator
- `cherenkov.py`: a charge faster than light in glass, and a slower one
- `goos_hanchen.py`: total reflection displaces the beam and shifts the TE/TM phase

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

Follow the TE/TM phase and the polarization of the pulse during the Goos-Hanchen shift (about 15 minutes, or 3 with `--resolution 24`):

```
python make_goos_hanchen_gif.py
```

Show how much light the blazed grating sends in each direction:

```
python make_blazed_grating_gif.py
```

Make a notebook with the explanation, the geometry, snapshots and the animation, in `notebooks/`:

```
python make_notebooks.py prisme
```

The GIFs and notebooks are not in the repository, because they are heavy.

Run the tests with `pytest`.

## Accuracy

The ports were compared with the Scheme scripts (MEEP 1.36 and 1.31, up to 20 pixels per unit): with the same constants, all the fields agree to 13 digits. The Scheme scripts convert degrees with 0.01745; the Python ones use the exact value, which slightly changes the examples with tilted interfaces.

The new examples were compared with the Fresnel and transfer-matrix formulas, averaged over the angles and frequencies of the beams:

| | Theory | Simulation |
|---|---|---|
| X-ray mirror, reflectivity at 10 degrees | 98.3% | 97.5% |
| X-ray mirror, reflectivity at 20 degrees | 2.2% | 2.5% |
| Single barrier, transmission | 2.3% | 2.2% |
| Double barrier, transmission | 75% | 72% |
| Goos-Hanchen shift, TE (wavelengths) | 0.30 | 0.32 |
| Goos-Hanchen shift, TM (wavelengths) | 1.49 | 1.56 |
| Goos-Hanchen example, TE/TM phase | 88.7 degrees | 87.6 degrees |
| Blazed grating, first order | 63% | 64% |
| Same grating turned around, first order | 15% | 16% |
| Zone plate, size of the focus (wavelengths) | 0.97 | 1.05 |
| Zone plate, light in the focus | 41% | 37% |
| Binary zone plate, size of the focus (wavelengths) | 1.16 | 1.16 |
| Binary zone plate, intensity at the focus (relative to the beam) | 5.7 | 5.8 |
| Elliptical mirrors, size of the focus (wavelengths) | 0.68 | 0.66 |
| Cherenkov radiation, angle of the light | 42.2 degrees | 42.4 degrees |
| Undulator, wavelength forward | 0.583 | 0.553 (0.571 with a finer grid) |
| Undulator, wavelength backward | 16.6 | 16.4 |

For the grating, the theory is a separate calculation of one groove with periodic boundaries.
