# AFM runs: from kept flakes to AFM images

How the designer takes the flakes of a scan run to the AFM and brings the AFM images back. Everything here is in
**Library › a run's card › AFM runs…** (and **Screen AFM scans** for the last step). Thickness is in nm, positions in
µm.

## The idea

The scan program knows where every flake is on the microscope's stage. The AFM has its own stage coordinates. An
**AFM list** is a set of flakes plus a **calibration**: a few spots whose position is known in both frames. From the
calibration the designer works out every flake's AFM position and writes a point file the AFM scans by itself.

## 1. AFM runs window

**AFM runs…** on a run's card lists the run's AFM lists: name, chip, points, when it was made, whether the AFM scan is
complete, and how many AFM images are linked.

- **＋ New AFM list** adds a list ("List n"; type in the Name column to rename it).
  - A run of separate chips: one list per chip (choose it under *for chip*).
  - A **polygon run** (areas of one sample, scanned in one stage frame) and a block of mounted chips: **one list for
    all polygons / all chips of the block**. A polygon with no flakes at 100x is left out.
- **Choose flakes… / Open** opens the list (below). Clicking the row does the same.
- **AFM scan complete…**: the AFM has scanned the list. Choose the folder with its images; they are read and matched
  to the points in file-name order. **Remove complete mark** lets the list be changed again.
- **Redo…**: a new list offering the same flakes and the same calibration points, to scan again.
- **Merge .pgm files…** (bottom left): two point files as one.

## 2. The AFM list window

### 1. Scan sites

*Flakes* chooses what goes in the list:

| choice | flakes |
|---|---|
| kept (screening) | flakes with a kept terrace |
| groups: kept / stars… | flakes in any of the ticked groups (kept, ★, ★★, ★★★) |
| not discarded | everything not discarded |
| all in the catalog | every flake of the chip |
| list: … | a saved flake list, or another AFM list |

- *minus any of* leaves out flakes of the ticked groups, whatever *Flakes* chose.
- *List for* (polygon runs, blocks): all polygons / the whole block, or this one only.
- *scan size* is the AFM scan square in µm; *Z offset* is added to every Z.
- **Show the N flakes in the list** lists them in scan order; **Map** and **100x** open each flake, and ✕ takes one
  out of the list.
- Each flake is scanned at its **AFM center**: the red cross on its 100x picture (the picture's center unless you
  moved it).
- **Manual AFM**: scan the flakes by hand instead. No calibration and no point file; link the AFM files to the flakes
  afterwards (**AFM file assignment**).

### 2. Calibrate: microscope → AFM

Add calibration points, then type the AFM's X, Y (and Z) for each:

- **📍 Add a point on the map**: put the AFM's crosshair on a spot you can recognise (a chip corner, a flake, a
  scratch), zoom in on the map and click that spot.
- **＋ Reference flake**: a flake of the list as the point (a sharp corner of it). **Another corner** and **Another
  flake** change it.

How many points:

| points | what is fitted |
|---|---|
| 1 | the shift only (the chip taken as not turned) |
| 2, far apart | the shift and the turn |
| 3 or more | shift, turn and scale, with a misfit to check |

- Each point typed in suggests the AFM X, Y of the others (orange); **Use** takes the suggestion.
- **Polygon runs**: *Calibration* is **one for all polygons** (a point anywhere counts for all) or **each polygon**
  (each polygon needs its own points: use it when the sample moved between them). Point cards are titled
  **Polygon N**, with the points numbered within the polygon.
- **Fill** (on the AFM PC only, Windows): reads X, Y, Z from the NanoScope window's status bar into the point, so
  they need not be typed. The piece of the status bar that was read is shown under the numbers: check it.
- The X, Y, Z typed are saved as you type and come back after a reload.

**Check the points in 3D…** shows every point (white, numbered in scan order) and the calibration points (pink).
Confirm there, then **Generate AFM file**.

### 3. The AFM list

**Generate AFM file** saves the point list as `.pgm` and `.csv`, named with the time, in the run's `afm_pgm` folder.
**Save the list to a folder…** saves a copy elsewhere. Load the `.pgm` in the AFM (NanoScope: Programmed move) and
scan the points in order.

If the scans land beside the flakes by the same amount, measure the **tip offset** on an imported image (section 4):
the AFM picture is matched to the 100x picture (drag it onto the same features if the match is not sure; **Turn /
mirror** tries the other ways round). **Apply to the list** takes that offset off every point; save the list to the
AFM again and go on from the next point. **Remove the tip offset** undoes it.

### 4. AFM images

The AFM's files (`.spm`, or NanoScope's numbered files `.001`, `.002`, …) are read from the run's `afm_scans` folder;
**Change folder…** chooses another. Three ways to link them to the flakes:

1. **Import AFM images**: the folder's files in name order, the first to the point given in *first image = point*.
2. **Assign by name**: type a Python expression of `n`, the flake's number in this list, that gives the first part of
   its files' names (before the first "."). With `"M"+str(n)`, `M3.001` and `M3.002` belong to flake 3. Also
   `f"M{n:03d}"`, `str(n).zfill(2)`, `n+100`. The line next to the box says how many files match before you press it.
3. **＋ Assign manually…** on a flake's row: a list of the folder's files; click the ones of this flake (it stays open
   for several). **Other file…** takes a file from anywhere.

Each flake's row shows its 100x picture and every AFM file linked to it. The first file is the flake's default; ✕
unlinks one.

## 3. AFM screening

**Screen AFM scans** (run card) goes through the flakes with their AFM images next to the 100x picture: **K** keeps,
**D** discards, **U** marks used. These are the *AFM* decisions, apart from the 100x keep / discard: Library › Show ›
**AFM screened and kept** / **AFM screened and discarded**.

## 4. The chip map's numbers

On **Chip map**, `#n` next to a flake is its place in the AFM list (the list open in the AFM window, else the one the
AFM window would make), so the numbers match the AFM's point order.

## Where it is kept

| what | where |
|---|---|
| an AFM list (flakes, calibration points, linked files) | `<run>/_designer_data/afm/<list id>/plan.json` |
| the point files for the AFM | `<run>/afm_pgm/` |
| the AFM's images | `<run>/afm_scans/` (or the folder chosen) |
| AFM centers, AFM keep / discard | with the run's decisions, `<run>/_designer_data/review/<person>.jsonl` |

A list holds absolute paths (its own folder, the files linked). If a run's folder is moved on the share, see
[how_it_works.md](how_it_works.md#moving-or-renaming-a-run-on-the-share).
