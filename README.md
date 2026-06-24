# DMD Feedback and Rotating Optical Tweezer Project

This project controls a Vialux DMD, an IDS camera, and the associated optical monitoring/calibration workflow. It has two main experimental goals:

1. Use camera feedback to learn a spatial correction mask that produces a flatter optical potential.
2. Apply the feedback-derived `mask_float.npy` to rotating Gaussian optical tweezer patterns, then generate the 1-bit image sequences required by the DMD.

The project has been reorganized into a portable layout. Notebooks should no longer depend on the original `E:` drive or on absolute paths from a previous computer. Instead, they locate the project root using `.dmd_project_root`. If the entire `DMD_code/` folder is moved while its internal structure is preserved, the data, scripts, notebooks, and driver paths should remain valid.

## Directory layout

```text
DMD_code/
  README.md
  AGENTS.md
  .dmd_project_root

  docs/
    project_context_dmd.md

  notebooks/
    01_hardware/       DMD upload and standalone IDS capture
    02_calibration/    DMD-camera mapping and one-time calibration
    03_feedback/       Main flat-field feedback workflow
    04_tweezer/        Rotating tweezer generation with feedback mask
    05_analysis/       PSF, rectangle-pattern, and camera analysis
    archive/           Old driver examples

  scripts/hardware/
    dmd_upload_worker.py

  vendor/alp4/
    alp4395.dll
    x64/alp4395.dll

  data/
    raw/               Raw camera captures
    captures/latest/   Current capture used by automatic feedback
    mapped/            Camera images mapped into DMD coordinates
    calibration/       Coordinate and orientation calibration outputs
    feedback/          Correction maps and feedback iteration logs
    masks/             Exported feedback masks
    sequences/         1-bit sequences for DMD upload
    control/           Temporary worker command JSON files
    reports/           Analysis reports

  archive/
    exact_duplicates/  Confirmed duplicate old copies
    legacy_environments/
    legacy_shortcuts/
    placeholders/
```

Files under `archive/` are not part of the current recommended workflow. Use them only when you need to recover or compare historical behavior.

## Runtime environment

Main Python dependencies include:

- `numpy`
- `scipy`
- `matplotlib`
- `Pillow`
- `numba`, optional, used to speed up some dithering routines
- IDS peak Python API: `ids_peak`, `ids_peak_ipl_extension`
- Vialux ALP4 Python wrapper: `ALP4`

The ALP4 DLLs are stored in `vendor/alp4/` and loaded through project-relative paths.

If the IDS camera and DMD use different Python environments, set the DMD-side Python interpreter before starting Jupyter:

```powershell
$env:DMD_ENV_PYTHON = "C:\path\to\dmd_env\python.exe"
```

If `DMD_ENV_PYTHON` is not set, the automatic feedback notebook uses the current kernel's `sys.executable`. This only works when the current environment can load both the IDS and ALP4 libraries.

Start VS Code or Jupyter from the project root:

```powershell
cd <path-to-project>\DMD_code
jupyter lab
```

## Important safety rules before running

- Do not casually modify ALP4 calls, bit depth, binary mode, or DMD timing.
- Do not change IDS exposure, gain, ROI, trigger, or acquisition logic unless the current experiment requires it and the change is recorded.
- Do not silently change `POST_MAP_ROTATION_DEG`, flip settings, or other calibration constants.
- The currently known orientation calibration is:

```text
POST_MAP_ROTATION_DEG = 90
POST_MAP_FLIP_LR = False
POST_MAP_FLIP_UD = False
```

- Keep notebook-generated metadata and parameter snapshots for formal experimental runs.
- New raw experimental data under `data/raw/` should not be overwritten.

## Recommended usage order

### 0. Confirm hardware and environment

1. Confirm that the DMD, IDS camera, and optical path are connected.
2. Confirm that `ALP4` can find `vendor/alp4/alp4395.dll`.
3. Confirm that the IDS peak Python API can be imported.
4. If the DMD uses a separate environment, set `DMD_ENV_PYTHON`.
5. Start Jupyter from the project root.

### 1. Check DMD projection

Open:

```text
notebooks/01_hardware/dmd_upload.ipynb
```

This notebook supports:

- `center_square`: central square test pattern.
- `corner_blocks`: orientation and corner test pattern.
- `upload_sequence`: upload a sequence from `data/sequences/`.

For a new optical setup, first use test patterns to verify the active DMD region, orientation, and bright/dark polarity. Do not tune the feedback algorithm at this stage.

### 2. Check IDS camera acquisition independently

Open:

```text
notebooks/01_hardware/ids_capture.ipynb
```

Capture results are written to:

```text
data/raw/<capture_name>_<timestamp>/
```

Each capture batch usually contains selected frames, an average frame, previews, and `metadata.json`. Exposure and gain must be confirmed manually for the current experimental condition.

### 3. Calibrate the DMD-camera coordinate mapping

Recommended notebook:

```text
notebooks/02_calibration/post_map_rotation_manual_upload_auto_capture.ipynb
```

This workflow generates asymmetric test patterns, uploads them to the DMD, captures camera images automatically, and compares rotation/flip candidates. Results are written to:

```text
data/calibration/post_map_rotation/
```

If you only need to map an existing camera image into DMD coordinates, use:

```text
notebooks/02_calibration/map_camera_image_to_dmd_region.ipynb
```

Default input:

```text
data/captures/latest/average_frame.npy
```

Default output:

```text
data/mapped/mapped_measured_1080.npy
```

Confirm the mapping before running feedback. Recalibrate if the camera orientation, crop region, magnification, or optical path changes.

## Goal 1: generate a flat optical potential feedback mask

### Recommended method: integrated automatic feedback

Open:

```text
notebooks/03_feedback/feedback_loop_current.ipynb
```

Run the notebook in this conceptual order:

```text
Initialize correction map
  -> generate flat-field DMD sequence
  -> start DMD worker
  -> capture with IDS camera
  -> map image into 1080 x 1080 DMD coordinates
  -> detect and repair bad pixels
  -> update feedback correction
  -> repeat iterations
  -> export mask_float.npy
```

The notebook has a top-level feedback mode switch:

```python
FEEDBACK_MODE = "center_roi_900"      # new recommended mode
# FEEDBACK_MODE = "legacy_full_region"  # old full-1080 feedback behavior
```

Available modes:

- `legacy_full_region`: the original behavior. The mapped `1080 x 1080` DMD region is used for target evaluation, ratio calculation, correction update, and normalization.
- `center_roi_900`: the full `1080 x 1080` DMD region is still used as the optical support during feedback, but only the center `900 x 900` region is monitored and optimized. The outer 90-pixel border is treated as a flat guard band; it does not enter the feedback target, ratio, or normalization.

In `center_roi_900` mode, the center ROI is defined after the camera image has already been mapped and rotated into DMD-region coordinates. This means it corresponds to the center of the tilted/diamond-shaped `1080 x 1080` DMD image seen by the camera, not to an axis-aligned square in the raw camera frame.

Default center-ROI settings:

```python
CENTER_ROI_SIZE_PIX = 900
CENTER_ROI_TARGET_STAT = "median"  # "median", "mean", or "trimmed_mean"
CENTER_ROI_GUARD_CORRECTION_VALUE = 1.0
CENTER_ROI_EXPORT_OUTSIDE_VALUE = 0.0
```

For the current `SUPERPIXEL_SIZE = 3`, this corresponds to:

```text
region-pixel ROI: x = 90:990,  y = 90:990
coarse-grid ROI:  x = 30:330,  y = 30:330
```

During feedback, the outer guard band is projected at flat correction value `1.0` so the full `1080 x 1080` support remains illuminated. During mask export, values outside the center ROI are set to `0.0`, so future tweezer masks/images use only the center `900 x 900` experimental region.

The current experimental data folders have been cleared. For the first fresh run, keep:

```python
USE_INITIAL_MASK = False
```

This starts from an all-ones correction map. Set it to `True` only if a trusted old mask has been placed at:

```text
data/masks/initial/mask_float.npy
```

Main automatic feedback outputs:

```text
data/feedback/correction_map_coarse.npy
data/feedback/feedback_params_<timestamp>.json
data/feedback/iteration_log_<timestamp>.json
data/masks/feedback_export/mask_float.npy
data/masks/feedback_export/mask_float_metadata.json
```

`correction_map_coarse.npy` is the 3 x 3 superpixel coarse correction map. The final mask used by the tweezer generator is `mask_float.npy`.

In `center_roi_900` mode, `mask_float.npy` remains a full `1080 x 1080` array for compatibility, but the non-ROI border is zeroed on export.

### Debug method: run the feedback workflow step by step

If you need to debug each stage separately, run:

1. `notebooks/03_feedback/steps/01_initialization_correction_map.ipynb`
2. `notebooks/03_feedback/steps/02_generate_flat_sequence_feedback.ipynb`
3. `notebooks/01_hardware/dmd_upload.ipynb`
4. `notebooks/01_hardware/ids_capture.ipynb`
5. `notebooks/02_calibration/map_camera_image_to_dmd_region.ipynb`
6. `notebooks/03_feedback/steps/03_feedback_update.ipynb`
7. Repeat steps 2-6 as needed.
8. `notebooks/03_feedback/steps/04_export_feedback_mask.ipynb`

The split workflow is useful for checking array shapes, orientation, and intermediate outputs. It should not replace the automatic workflow until timing and handoff behavior have been verified.

The `center_roi_900` feedback mode is implemented in the integrated automatic notebook. If you use the split debug notebooks, treat them as manual diagnostics unless their feedback settings have been explicitly matched to the integrated notebook.

## Goal 2: generate rotating optical tweezer images with flat-field compensation

Recommended notebook:

```text
notebooks/04_tweezer/generate_sequences_with_mask.ipynb
```

Default mask input:

```text
data/masks/feedback_export/mask_float.npy
```

This notebook has two main modes:

- `MODE = "flat_1080"`: regenerate a flat-field test pattern using the final feedback mask.
- `MODE = "stirring"`: generate a masked rotating/stirring optical tweezer sequence.

Processing order:

```text
Ideal Gaussian tweezer
  -> move center along a circular trajectory
  -> multiply by feedback correction mask
  -> convert to superpixel coarse grid
  -> Floyd-Steinberg dithering
  -> expand to 1-bit DMD image
  -> embed into full 1920 x 1080 DMD frame
```

Default output folders:

```text
data/sequences/flat_masked/
data/sequences/tweezer_masked/
```

For 6 x 6 superpixel tests, molecule-plane demagnification assumptions, and coarse-domain mask generation, use:

```text
notebooks/04_tweezer/generate_stirring_sequence_superpixel_masked.ipynb
```

Its default output folder is:

```text
data/sequences/tweezer_masked_superpixel/
```

The 3 x 3 and 6 x 6 superpixel modes correspond to different optical paths or experimental design assumptions. Do not interchange them without rechecking the physical scale conversion.

### Upload the generated tweezer sequence

Return to:

```text
notebooks/01_hardware/dmd_upload.ipynb
```

Set:

```python
MODE = "upload_sequence"
IMAGE_DIR = str(DATA_ROOT / "sequences" / "tweezer_masked")
```

Then verify threshold, invert mode, resize mode, and picture time before running with hardware connected.

## Data flow

```text
data/raw/.../average_frame.npy
          -> mapping
data/mapped/mapped_measured_1080.npy
          -> feedback update
data/feedback/correction_map_coarse.npy
          -> export
data/masks/feedback_export/mask_float.npy
          -> rotating tweezer generation
data/sequences/tweezer_masked/*.png
          -> DMD upload
Vialux DMD
```

## Historical versions

`notebooks/03_feedback/archive/` contains older experimental versions of the feedback algorithm, including global/ring/corner targets, export toggles, and old camera worker variants. Their parameters differ significantly from the current default workflow, so they should not be treated as the current recommended entry point.

Current recommended entry points:

```text
notebooks/03_feedback/feedback_loop_current.ipynb
notebooks/04_tweezer/generate_sequences_with_mask.ipynb
```

If you need to recover a function from an older version, compare the parameters and algorithm first. Do not overwrite the current notebooks directly.

## Moving the project

When moving the project, move the entire `DMD_code/` folder rather than copying a single notebook. Keep these items together:

- `.dmd_project_root`
- `vendor/alp4/`
- `scripts/hardware/`
- `data/`
- `notebooks/`

Drive letters, user names, and parent folders may change. The only external path that may need to be reset is the optional DMD Python interpreter path through `DMD_ENV_PYTHON`.
