# How the autoscanner and the designer fit together

Two programs, two repositories:

| program | repository | runs on | does |
|---|---|---|---|
| the scan program (autoscanner) | [afylab/Flake-Finder](https://github.com/afylab/Flake-Finder) | the microscope PC | finds the chips, scans at 10x, images flakes at 100x, analyses them, copies the run to the share |
| the vdW Stack Designer | [afylab/flakeid-designer](https://github.com/afylab/flakeid-designer) (this one) | any computer, in the browser | screening (keep / discard), AFM lists, stack design, fabrication record, KLayout export |

They meet in the **run folder on the share**: the scan program writes it, the designer reads it and adds its own data
to it.

## Where each thing is documented

| you want to | read |
|---|---|
| scan chips, fix a scan problem, set up the microscope PC | Flake-Finder `docs/scan_guide.md` (also `.pdf`) |
| know how flakes, thickness and scores are computed | Flake-Finder `docs/manual.md` |
| see what changed in the scan program | Flake-Finder `CHANGELOG.md` |
| install the designer | this repository's `README.md` |
| use the designer (screening, stacks, stacker, KLayout, offline) | `flakeid_designer/README.txt` |
| take flakes to the AFM and back | [afm_runs.md](afm_runs.md) |
| have Claude pick flakes | [claude_kept.md](claude_kept.md) |
| stack files and fabrication steps (formats) | [stack_workflow.md](stack_workflow.md) |
| build the desktop app | `tools/designer_app/README.md` |
| understand the setup, data and builds (this page) | `docs/how_it_works.md` |

`docs/scan_guide.md` in this repository is an older copy: the current one is in Flake-Finder.

## From a scan to the designer

1. **Scan** (microscope PC). The run is written locally (`C:\FlakeScans`), then copied to the folder you chose on the
   share as `<name>_run_<n>`. The last file copied is `copy_done.json`.
2. **Build** (microscope PC). After each copy the scan program starts the designer installed on that PC in the
   background: `<its Python> <its flakeid_designer folder> --build <run folder>`. This writes the run's `designer/`
   folder (`bundle.json`, pictures). The scan program's **Designer files** window shows its progress.
3. **Show** (every computer). A designer lists the run once `designer/bundle.json` is there: **＋ Add run** in the
   Library, then tick it.

So the **designer must be installed on the microscope PC and kept up to date** (its **Update…**): the scan program
finds it through `~/.flakeid_designer_where.json`, which every designer start on that PC writes (else the scan
setting `designer_dir`).

When the microscope PC did not build a run:

- A run not built 20 minutes after its copy is built by any designer that has it in its list (a row "designer files"
  in the Library while it builds). An older run with no copy mark is built at once.
- While the microscope PC builds, other designers show its progress in %.
- A failed build writes `designer/build_failed.txt` in the run's folder (who, which computer, the error). It is tried
  again when a designer starts, or after an hour.
- By hand: **Build a run…** in the scan program's Designer files window (**Full rebuild**: all of it again), Library
  › a run › More… › **Rebuild** in the designer, or the `--build` command above (`--full` for all of it).

A piece with no 100x pictures is built with no flakes; the rest of the run is built as usual.

## The run folder on the share

| what | where | written by |
|---|---|---|
| each chip: viewer, 100x pictures, tables | `<chip>/` | scan program |
| the run's own file (chips, where it was copied to) | `<run>.json` | scan program |
| copy finished mark | `copy_done.json` | scan program |
| designer files | `designer/` | the designer's `--build` |
| keep / discard, stars, AFM centers, notes, Claude kept | `_designer_data/review/<person>.jsonl` | designer |
| AFM lists | `_designer_data/afm/<list id>/plan.json` | designer |
| AFM point files | `afm_pgm/` | designer |
| AFM images | `afm_scans/` | you (save the AFM's files here) |
| new pictures of changed flakes | `flakes_updated/` | you |
| kept flakes' pictures | `kept/` (`kept_flakes.csv`) | designer |

Decisions travel with the run: each person appends to their own file, and the latest entry per flake wins. Stacks,
drawn terraces and imported flakes are in the library's `_designer_data` (see `flakeid_designer/README.txt` and
[stack_workflow.md](stack_workflow.md)).

## People and settings

- **User ▾** (shown as **Who are you? ▾** until chosen): each person has a file in their own folder on the share,
  `Microscope Images/<Name>/flakeid_designer_user.json`, with their runs and the runs they loaded. It follows them to
  any computer, and their name goes on their decisions.
- This computer's settings: `~/.flakeid_designer.json`.
- The designer's log: `~/.flakeid_designer_log.txt`; the installer's: `~/.flakeid_designer_install_log.txt`.
- The scan program's settings: `C:\FlakeID\scan_settings.json` (Flake-Finder `docs/scan_guide.md`, "The settings
  file"); its logs: `C:\FlakeScans\`.

## Updating

- **Designer**: **Update…** (top bar) downloads the newest version from GitHub, backs up the old code
  (`~/.flakeid_designer_update_backups`, the last 3) and copies it over. Then **close and reopen the designer**. Do
  it on every computer, the microscope PC and the AFM PC included.
- **Scan program**: **Update...** on its start screen (Flake-Finder `docs/scan_guide.md`, "Installing or updating").
- The designer's version is `VERSION` in `flakeid_designer/__main__.py` (`YYYY-MM-DD<letter>`). The scan program's is in its window and logs (`py-YYYY-MM-DD<letter>`).

## Moving or renaming a run on the share

A run's folder can be moved, but several things remember its old path:

1. **Close every designer first**, on every computer. A designer left open writes its decisions back to the old path
   and makes the old folder again.
2. Move the folder. Its `_designer_data` (decisions, AFM lists) moves with it.
3. In the designer, add the run again from its new place (**＋ Add run**).
4. AFM lists made before the move hold the old path in `_designer_data/afm/<list id>/plan.json` (`folder`, and each
   linked file's `source`): change them to the new path.
5. The scan program remembers where it copied the run: `results_copied_to` in the run's file on the microscope PC
   (`C:\FlakeScans\<run>.json`; a copy is in the run folder). A later copy of that run (a re-image, `copyrun`) goes
   to that path and would make the old folder again: change it there.
6. Check that **every run touched** still builds and shows in the designer: the run moved, and the folder it was
   moved out of.

## For developers

- New work goes to `main` through a pull request. `VERSION` (`flakeid_designer/__main__.py`) and `PAGE_VERSION`
  (`flakeid_designer/index.html`) are bumped together and must be equal (`tests/designer/test_page_version.py`).
- **Update…** copies these folders from the repository: `flakeid_designer`, `flakeid`, `tools`, `docs`, `ml`, `tests`
  (`flakeid_designer/update.py`, `CODE_DIRS`).
- What the microscope PC and the AFM PC run must work on Windows 7 with Python 3.8 (see `README.md`, Development).
- `flakeid/` here is a copy of the analysis code, used to build runs. The scan program is developed in Flake-Finder:
  look there before deciding a scan feature does not exist.
- Tests: `python -m pytest tests`. Pages are checked in real browsers with Playwright, in light and dark.
- The designer's server is `flakeid_designer/__main__.py` (standard library only); the page is
  `flakeid_designer/index.html`. Other modules: `afmplan.py` (AFM lists, the calibration fit), `afmread.py` (Fill),
  `people.py` (users), `update.py`, `marks_to_klayout.py`. The builders are `tools/make_designer_bundle.py` and
  `tools/make_catalog_100x.py`.
