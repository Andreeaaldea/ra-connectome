# CLAUDE.md — Project Context for Claude Code

## Project

PhD project (Andreea Aldea, Kornfeld Lab, MRC LMB Cambridge): developmental
connectomics of the zebra finch RA (robust nucleus of the arcopallium) vocal
motor circuit using LICONN expansion microscopy at P25, P50, P70, P90.

University supervisor: Guillaume Hennequin (Cambridge Engineering, CBL).
Lab supervisor: Joergen Kornfeld (MRC LMB).

## Hypothesis

RA inhibitory interneurons (INs) undergo disproportionate pruning of LMAN
inputs vs HVC inputs during sensorimotor learning, creating an HVC-driven
inhibitory gate that suppresses LMAN-mediated motor variability on PN dendrites.
Full hypothesis with falsification conditions:
docs/hypothesis_document_RA_inhibitory_gating.md

## Code conventions

- Python 3.12+ with type hints on every function signature.
- Tests live in tests/, mirroring the src/ structure.
- src/ is for pipeline code; notebooks/ is for exploration only.
- Format with `ruff format`; lint with `ruff check`.
- One feature per commit. Imperative commit messages
  ("Add three-regime generator", not "Added").

## Critical never-dos

- Never invent a citation or biological number. If uncertain, flag with
  `# CITATION_NEEDED` rather than guessing.
- Never call external APIs or download data without my explicit instruction.
- Never modify data/real/ — gitignored, contains actual LICONN data.
- Never `pip install` directly; update pyproject.toml and use
  `uv pip install -e ".[dev]"`.

## Current phase

Phase 0: foundation. Phase 1 next: three-regime synthetic connectome generator
(hypothesis-true, null, opposite) with cell-type × timepoint structure.

## Two-week goal

Power-analysis figure across three regimes, plus working minimal biophysical
model, for supervisor meeting late May 2026.

## Always-check-before-using rule

Before writing any code that imports from another module in this project,
read the imported module first to verify exact function and column names.
Do not invent shorter or "more natural" names than what is in the source.

## Effect-size calibration note

LICONN measures structural synapse counts; published literature (Garst-Orozco
2014, Stark & Perkel 1999) measures functional EPSC currents. Structural and
functional effect sizes are related but not identical. Default delta_PN = -0.6
is a conservative planning value derived from functional priors with downward
adjustment for the structural-vs-functional mapping.