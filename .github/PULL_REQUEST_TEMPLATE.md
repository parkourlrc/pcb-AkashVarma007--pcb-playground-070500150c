<!-- Thanks for contributing! Keep hardware/ regenerated from tools/ — do not hand-edit KiCad files. -->

## What does this change?

<!-- One or two sentences. Link any related issue: Closes #123 -->

## Type of change

- [ ] Design change (edited `tools/design.py` / generators, ran `./build.sh`)
- [ ] Tooling / validator change
- [ ] Documentation only
- [ ] Other:

## Checklist

- [ ] I edited `tools/`, **not** the KiCad files by hand.
- [ ] `./build.sh` regenerates cleanly and `validate.py` prints `RESULT: ALL CHECKS PASSED`.
- [ ] I did **not** commit `venv/`, `__pycache__/`, KiCad backups/caches, or vendor datasheet PDFs.

## Safety impact (mains design)

- [ ] This change does **not** affect isolation, creepage/clearance, or mains-side protection.
- [ ] It does — I've explained the reasoning below and checked [`SECURITY.md`](../SECURITY.md).

<!-- Notes on safety impact, if any: -->
