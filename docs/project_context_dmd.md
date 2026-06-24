# DMD Project Context

## Project purpose

This project controls a DMD-based optical projection system for a quantum gas / molecule experiment. The goal is to generate programmable 2D optical potentials using a Vialux DMD system, monitor the projected pattern with an IDS camera, calibrate the DMD-camera mapping, and run feedback correction loops for intensity uniformization.

The code is experimental and hardware-dependent. Some old scripts may look messy but may contain working parameters or useful calibration logic.

## Hardware

- DMD system: Vialux DLP V-9501 VIS
- DMD chip: DLP9500, 1920 × 1080, 0.95 inch
- Pixel pitch: 10.8 µm
- Mirror tilt: ±12°
- Typical usable central region: 1080 × 1080 pixels
- DMD control library: ALP4lib 4.3
- Camera: IDS U3-3682XLS-M
- Camera pixel size: 2.2 µm
- Typical camera full frame: 1944 × 2592
- Typical exposure: around 0.8 ms
- Typical gain: 1.0

## Optical paths

### Monitor path

DMD → 2 inch mirrors → f = 400 mm lens → f = 100 mm lens → IDS camera.

Magnification from DMD to camera is approximately 1/4.

The observed single-pixel PSF on the monitor camera is typically around:

- FWHM x ≈ 14.4 µm
- FWHM y ≈ 16.0 µm
- Mean FWHM ≈ 15.2 µm

### Atom / molecule projection path

The planned atom-plane projection uses:

- Stage 1 telescope: f = 400 mm to f = 30 mm, demagnification 13.33×
- Fourier-plane iris
- Stage 2 telescope: f = 500 mm to custom objective, EFL around 37.7–40 mm
- Overall DMD-to-atom demagnification around 1/133.3

The 462 nm DMD light is used for projection. The objective also has imaging-related wavelengths around 671 nm and 780 nm.

## DMD operation

Typical operation:

- 1-bit mode
- ALP_BIN_UNINTERRUPTED
- Minimum picture time where possible
- Threshold around 128
- Invert usually false
- Hold time often around 2 seconds during capture
- Sequences of 720–7200 frames have worked
- 14400 frames may exceed memory

Do not change DMD timing or ALP4lib upload logic unless explicitly requested.

## Calibration and mapping

Known post-map settings from previous calibration:

- POST_MAP_ROTATION_DEG = 90
- POST_MAP_FLIP_LR = False
- POST_MAP_FLIP_UD = False
- Best score around 0.512
- Correlation around 0.522
- IoU around 0.487

Earlier observation:

- DMD coordinate (0, 0) appeared near camera upper right before mapping correction.

Do not silently change calibration constants.

## Feedback loop

Typical feedback-loop parameters used previously:

- FLAT_LEVEL = 0.9
- BETA = 0.30
- EPS = 1e-7
- RATIO_SMOOTH_SIGMA = 0.9
- RATIO_MIN = 0.40 or later 0.80
- RATIO_MAX = 1.60 or later 1.20
- CORR_MIN = 0.50 or later 0.70
- CORR_MAX = 1.80 or later 1.30
- EDGE_EXCLUDE_PIX = 30

Later safer correction limits:

- RATIO_MIN = 0.80
- RATIO_MAX = 1.20
- CORR_MIN = 0.70
- CORR_MAX = 1.30

Important behavior:

- Global scale should be applied only at upload.
- Exported masks should usually remain unscaled.
- Auto upload during capture can cause timing conflicts; manual hold time was used to solve this.
- Bad pixels are handled.
- Dithering modes may include ordered and Floyd–Steinberg.
- Superpixel sizes include 3×3 for monitor testing and 6×6 for molecule-plane planning.

Do not change the numerical feedback algorithm unless explicitly requested.

## Dithering and superpixels

- Monitor path often uses 3×3 superpixels.
- Molecule plane may use 6×6 superpixels.
- Floyd–Steinberg dithering has been used.
- Truncation around 3 sigma has been used for Gaussian targets.
- Sequence randomization inside superpixels may be used.

## Data and generated files

The project may contain:

- Raw camera images
- Processed images
- CSV outputs
- NPY arrays
- TIFF files
- Generated masks
- DMD sequences
- Calibration outputs
- Logs
- Old result folders
- Exploratory scripts

Do not delete these. Move uncertain files to archive rather than deleting.

## Cleanup goals

A good project structure would separate:

- Source code
- Executable scripts
- Configuration files
- Calibration data
- Generated masks and sequences
- Raw and processed data
- Documentation
- Archived old scripts

Suggested structure:

```text
dmd_project/
  README.md
  AGENTS.md
  requirements.txt
  environment.yml
  .gitignore

  src/
    dmd_project/
      dmd/
      camera/
      calibration/
      feedback/
      analysis/
      utils/

  scripts/
    run_dmd_sequence.py
    capture_camera.py
    calibrate_mapping.py
    run_feedback_loop.py
    analyze_psf.py

  configs/
    dmd_settings.yaml
    camera_settings.yaml
    feedback_settings.yaml
    monitor_path.yaml
    atom_path.yaml

  data/
    raw/
    processed/
    calibration/
    masks/
    sequences/
    logs/

  notebooks/

  archive/
    old_scripts/
    old_results/
    manual_backups/

  docs/
    hardware_setup.md
    workflow.md
    alignment_notes.md
```

## Recommended first Codex prompt

After placing `AGENTS.md` and `docs/project_context_dmd.md` into the project root, use this prompt in Codex:

```text
Read AGENTS.md and docs/project_context_dmd.md first.

Then inspect the current project. Do not modify any files yet.

Produce a cleanup report:
1. Main runnable scripts.
2. Hardware-control scripts.
3. Calibration and feedback-loop scripts.
4. Generated data and output files.
5. Duplicated or obsolete-looking files.
6. Proposed safe folder structure.
7. Step-by-step cleanup plan.
```
