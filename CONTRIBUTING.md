# Contributing

Thanks for your interest in this project! It's a small, code-generated KiCad power-supply design,
so the contribution workflow is a little different from a typical software repo: **the KiCad files
are build artifacts — you change the design by editing Python, not by editing the board.**

## Golden rule

> Never hand-edit anything in `hardware/`. Edit `tools/design.py` (or the generators) and run
> `./build.sh`. A PR that modifies `hardware/*.kicad_*` by hand will be asked to move the change
> into `tools/`.

## Setup

```bash
git clone https://github.com/AkashVarma007/pcb-playground.git
cd pcb-playground
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Run the checks

```bash
./build.sh                    # regenerate the whole project, then validate
# or just the validator, from the tools/ directory:
cd tools && python validate.py
```

A change is only ready when `validate.py` prints **`RESULT: ALL CHECKS PASSED`** (exit code 0).
The same command runs in CI on every push and pull request.

## Project conventions

- **`tools/design.py` is the single source of truth.** Component list, pin→net maps, footprint
  sizes, and placement all live there.
- Primary (mains-referenced) nets go in `PRIMARY_NETS`; secondary (isolated) nets in
  `SECONDARY_NETS`. Anything else is treated as a barrier-bridging net. Getting this wrong will
  break the isolation check — that's intentional.
- Keep the standard library for `design.py`; only the KiCad emitters/validator use `kiutils`.
- Match the existing style: plain data structures, short helper functions, no new dependencies
  without discussion.

## How to add a part

1. Add a `dict(...)` entry to `COMPONENTS` in `tools/design.py` with `ref`, `value`, `desc`, `mpn`,
   `sym`, `fp`, and a `pins={pad: net}` map.
2. If it needs a new footprint, add a builder to `FP_BUILDERS` in `tools/gen_pcb.py` **and** its
   body size to `FP_SIZE` in `design.py`.
3. If it needs a new schematic symbol, add its pin layout to `SYM_PINS` in `tools/gen_sch.py`.
4. Run `./build.sh` and confirm all 7 checks still pass.

## Safety-critical changes

Anything that touches the isolation barrier, creepage/clearance, the bleeder, or a mains-side part
is **safety-critical**. Please describe the reasoning in the PR, and if it could make the design
*less* safe, read [`SECURITY.md`](SECURITY.md) first.

## Pull requests

- One logical change per PR; keep `hardware/` regenerated and validated.
- Fill in the PR template. CI must be green.
- By contributing you agree your work is licensed under the [MIT License](LICENSE).
