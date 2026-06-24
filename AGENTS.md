# AGENTS.md

This is a DMD control, IDS camera acquisition, calibration, and feedback-loop project for an optical experiment.

Before modifying code, read:

- docs/project_context_dmd.md
- README.md, if present

## Safety rules

- Do not delete raw data.
- Do not modify hardware-control timing unless explicitly requested.
- Do not change ALP4lib calls without explaining why.
- Do not change IDS camera exposure, gain, ROI, trigger, or acquisition logic unless explicitly requested.
- Do not silently modify calibration constants.
- Do not assume old scripts are obsolete.
- When uncertain, move files to `archive/` instead of deleting them.
- Prefer small, reviewable changes.
- For cleanup tasks, first produce a report before moving or editing files.

## Project goals

- Separate source code, scripts, configs, data, and archived files.
- Keep main experimental workflows easy to run.
- Make user-editable parameters visible in top-level config files.
- Preserve reproducibility of previous calibration and feedback-loop results.

## Preferred workflow for Codex

For any major cleanup or refactor:

1. Inspect only.
2. Produce a report.
3. Propose changes.
4. Make small changes.
5. Summarize all moved or edited files.
6. Do not delete files.
7. Preserve current behavior unless explicitly asked to change it.
