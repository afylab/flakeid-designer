#!/usr/bin/env python3
"""Claude kept (2026-12-18a): the tools Claude Code uses when asked to go through a run and pick the flakes it would keep.

The picks go into Library › Show › Claude kept (a "Claude" badge on the card, the reason in its hover title).  They are
review docs "<flake>.claude" {claude: "keep", why} in <run>/_designer_data/review/Claude.jsonl: never a keep / discard
decision, never in kept/ or the screening counts.

  history PERSON_FOLDER --out DIR [--by NAME ...]
      Every run under the person's folder (Microscope Images/<Person>) with designer files, joined with that person's
      keep / discard decisions (any review folder of the run or of a folder above it).  DIR/history.csv (one row per
      decided flake), DIR/summary.txt (keep rates by material, thickness, size; a model's leave-one-run-out check) and
      DIR/sheets/<material>_<kept|discarded>_NN.jpg (the 100x pictures, to look at).
  run RUN_FOLDER --history DIR --out DIR2
      The run's flakes: DIR2/flakes.csv (features, the person's own decision if any, the model's keep probability),
      DIR2/sheets/run_NN.jpg (every flake, highest probability first, labelled with its number).
  write RUN_FOLDER PICKS.json [--yes]
      PICKS.json: [{"flake": "<flake id or number>", "why": "..."}].  Prints what changes; with --yes appends to the
      run's review/Claude.jsonl (earlier Claude picks not in the list are cleared).

Reading only, except write --yes.  Thickness in nm.
"""
import argparse
import csv
import glob
import json
import math
import os
import random
import sys
import time
from pathlib import Path

T_BINS = (0, 5, 10, 20, 30, 45, 60, 90, 1e9)


# ---------------------------------------------------------------- reading runs and decisions
def find_runs(root, depth=5):
    """Run folders (a designer/bundle.json) under root, at most `depth` levels down (no deep walk of a slow share)."""
    out = []
    for k in range(0, depth + 1):
        pat = os.path.join(glob.escape(str(root)), *(["*"] * k), "designer", "bundle.json")
        out += [Path(p).parent.parent for p in glob.glob(pat)]
    return sorted(set(out))


def review_files(run_dir, root):
    """The review jsonl files that can hold decisions about this run: its own, and of each folder above it up to root."""
    out, d = [], Path(run_dir)
    root = Path(root)
    while True:
        out += glob.glob(os.path.join(glob.escape(str(d / "_designer_data" / "review")), "*.jsonl"))
        if d == root or root not in d.parents:
            break
        d = d.parent
    return sorted(set(out))


def person_of(by, fname):
    """The person of a review entry: its "by" ("Avram", "avram@host"), else the file's name before "@"."""
    s = str(by or Path(fname).stem)
    return s.split("@")[0].strip().lower()


def latest_entries(files, people=None):
    """{id: (entry, person)}: the latest entry per id over the files; people (lower-case names): only theirs."""
    out = {}
    for p in files:
        try:
            fh = open(p, encoding="utf-8", errors="replace")
        except OSError:
            continue
        with fh:
            for line in fh:
                try:
                    e = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(e, dict) or not e.get("id"):
                    continue
                who = person_of(e.get("by"), p)
                if people is not None and who not in people:
                    continue
                k = e["id"]
                if k not in out or (e.get("updated") or 0) >= (out[k][0].get("updated") or 0):
                    out[k] = (e, who)
    return out


def flake_label(f, lat):
    """The flake's decision as the designer shows it: keep (any terrace kept or used), discard (all discarded), None."""
    ds = [((lat.get(t["id"]) or ({}, None))[0].get("body") or {}).get("decision") for t in f.get("terraces") or []]
    if any(d in ("keep", "used") for d in ds):
        return "keep"
    if ds and all(d == "discard" for d in ds):
        return "discard"
    return None


def num(x, d=None):
    try:
        v = float(x)
        return v if math.isfinite(v) else d
    except (TypeError, ValueError):
        return d


def features(f):
    """A flake's numbers (terrace a: the main one)."""
    ts = f.get("terraces") or [{}]
    a = ts[0]
    t100 = (a.get("t100x") or {}).get("t") if isinstance(a.get("t100x"), dict) else None
    df = a.get("defects") or {}
    return dict(
        material=f.get("material") or "", t=num(t100, num(a.get("t"))), t10=num(a.get("t")),
        area=num(a.get("area"), num(f.get("area"))), d=num(a.get("d"), num(f.get("d"))),
        L=num(a.get("L"), num(f.get("L"))), W=num(a.get("W"), num(f.get("W"))), n_ter=len(ts),
        score10=num(f.get("score")), p_keep=num(a.get("p_keep")), p_quality=num(a.get("p_quality")),
        clean_d=num(a.get("clean_d_um")), debris_n=num(a.get("debris_n")), steps=num(a.get("steps_um2")),
        defect_frac=num(df.get("defect_frac")), res_touch=num(df.get("res_touch_frac")), glue=num(a.get("glue")),
        cut=1.0 if a.get("cut_by_frame") or f.get("cropped") else 0.0,
        good=1.0 if str(a.get("quality") or "").split(";") == ["good"] else 0.0,
        tier=a.get("tier") or "", flake_area=num(f.get("area")))


def load_run(run_dir):
    with open(Path(run_dir) / "designer" / "bundle.json", encoding="utf-8") as fh:
        return json.load(fh)


def picture(run_dir, f):
    for k in ("img_look", "img", "img_c8"):
        if f.get(k) and isinstance(f[k], str):
            p = Path(run_dir) / "designer" / f[k]
            if p.is_file():
                return p
    return None


# ---------------------------------------------------------------- a small model (numpy only)
NUM = ("t", "area", "d", "L", "W", "n_ter", "score10", "p_keep", "p_quality", "clean_d", "debris_n", "steps",
       "defect_frac", "res_touch", "glue", "cut", "good")
LOG = {"area", "d", "L", "W", "clean_d", "debris_n", "steps", "flake_area"}


def design(rows, stats=None):
    import numpy as np
    cols = []
    for k in NUM:
        v = np.array([num(r.get(k), np.nan) for r in rows], float)
        if k in LOG:
            v = np.log1p(np.clip(v, 0, None))
        cols.append(v)
    X = np.stack(cols, 1) if rows else np.zeros((0, len(NUM)))
    if stats is None:
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)          # (a number no flake has: 0)
            med = np.nanmedian(X, 0)
        med = np.where(np.isfinite(med), med, 0)
        Xf = np.where(np.isnan(X), med, X)
        sd = Xf.std(0)
        stats = dict(med=med, mu=Xf.mean(0), sd=np.where(sd > 0, sd, 1))
    X = np.where(np.isnan(X), stats["med"], X)
    X = (X - stats["mu"]) / stats["sd"]
    tb = np.array([[1.0 if lo <= (num(r.get("t"), -1)) < hi else 0.0 for lo, hi in zip(T_BINS, T_BINS[1:])] for r in rows]).reshape(len(rows), -1)
    return np.hstack([X, tb, np.ones((len(rows), 1))]), stats


def fit(X, y, lam=1.0, it=600):
    import numpy as np
    w = np.zeros(X.shape[1])
    pos = max(y.mean(), 1e-3)
    sw = np.where(y > 0, 0.5 / pos, 0.5 / max(1 - pos, 1e-3))      # (kept flakes are few: balanced)
    for _ in range(it):
        p = 1 / (1 + np.exp(-X @ w))
        g = X.T @ (sw * (p - y)) / len(y) + lam * w / len(y)
        w -= 2.0 * g
    return w


def auc(p, y):
    pos, neg = [a for a, b in zip(p, y) if b], [a for a, b in zip(p, y) if not b]
    if not pos or not neg:
        return None
    s = sum((a > b) + 0.5 * (a == b) for a in pos for b in neg)
    return s / (len(pos) * len(neg))


def train(rows):
    import numpy as np
    X, st = design(rows)
    y = np.array([1.0 if r["label"] == "keep" else 0.0 for r in rows])
    return dict(w=fit(X, y), stats=st)


def predict(model, rows):
    import numpy as np
    X, _ = design(rows, model["stats"])
    return list(1 / (1 + np.exp(-X @ model["w"])))


# ---------------------------------------------------------------- pictures
def sheet(items, path, cols=6, tile=260):
    """items: [(picture path, label)] -> one jpg."""
    from PIL import Image, ImageDraw
    rows = max(1, math.ceil(len(items) / cols))
    im = Image.new("RGB", (cols * tile, rows * (tile + 22)), (24, 24, 24))
    dr = ImageDraw.Draw(im)
    for i, (p, lab) in enumerate(items):
        x, y = (i % cols) * tile, (i // cols) * (tile + 22)
        try:
            t = Image.open(p).convert("RGB")
            t.thumbnail((tile - 4, tile - 4))
            im.paste(t, (x + (tile - t.width) // 2, y + 22 + (tile - 4 - t.height) // 2))
        except OSError:
            pass
        dr.text((x + 4, y + 4), lab, fill=(255, 255, 255))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    im.save(path, quality=85)


def sheets(items, stem, per=36):
    out = []
    for k in range(0, len(items), per):
        p = f"{stem}_{k // per + 1:02d}.jpg"
        sheet(items[k:k + per], p)
        out.append(p)
    return out


def lab(f, r, p=None):
    s = f"#{f.get('rank')} {r['t']:.0f} nm d{r['d']:.0f}um" if r.get("t") is not None and r.get("d") is not None else f"#{f.get('rank')}"
    return s + (f" p{p:.2f}" if p is not None else "")


# ---------------------------------------------------------------- commands
def cmd_history(a):
    root = Path(a.root)
    people = {x.lower() for x in (a.by or [root.name])}
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    rows, pics = [], {}
    for rd in find_runs(root):
        try:
            b = load_run(rd)
        except (OSError, ValueError):
            continue
        lat = latest_entries(review_files(rd, root), people)
        if not lat:
            continue
        for f in b.get("flakes") or []:
            if f.get("manual"):
                continue
            L = flake_label(f, lat)
            if L is None:
                continue
            r = dict(run=b.get("run") or rd.name, run_dir=str(rd), flake=f["id"], rank=f.get("rank"), label=L,
                     **features(f))
            rows.append(r)
            pics[f["id"]] = (picture(rd, f), lab(f, r))
        print(f"{rd}: {sum(1 for r in rows if r['run_dir'] == str(rd))} decided flakes", file=sys.stderr)
    keys = ["run", "run_dir", "flake", "rank", "label"] + [k for k in features({}).keys()]
    with open(out / "history.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, keys)
        w.writeheader()
        w.writerows(rows)
    lines = [f"people: {', '.join(sorted(people))}; {len(rows)} decided flakes in {len({r['run_dir'] for r in rows})} runs", ""]
    for m in sorted({r["material"] for r in rows}):
        R = [r for r in rows if r["material"] == m]
        k = sum(r["label"] == "keep" for r in R)
        lines.append(f"== {m}: {k} kept of {len(R)} ({100 * k / max(len(R), 1):.0f}%)")
        for lo, hi in zip(T_BINS, T_BINS[1:]):
            B = [r for r in R if r["t"] is not None and lo <= r["t"] < hi]
            if B:
                kb = sum(r["label"] == "keep" for r in B)
                lines.append(f"   t {lo:g}-{hi:g} nm: {kb}/{len(B)} kept ({100 * kb / len(B):.0f}%)")
        for lo, hi in ((0, 10), (10, 20), (20, 40), (40, 1e9)):
            B = [r for r in R if r["d"] is not None and lo <= r["d"] < hi]
            if B:
                kb = sum(r["label"] == "keep" for r in B)
                lines.append(f"   d {lo:g}-{hi:g} um: {kb}/{len(B)} kept ({100 * kb / len(B):.0f}%)")
        for run in sorted({r["run"] for r in R}):
            B = [r for r in R if r["run"] == run]
            K = [r for r in B if r["label"] == "keep"]
            ts = sorted(r["t"] for r in K if r["t"] is not None)
            lines.append(f"   run {run}: {len(K)}/{len(B)} kept" + (f", kept t {ts[0]:.0f}-{ts[-1]:.0f} nm (median {ts[len(ts) // 2]:.0f})" if ts else ""))
        # leave-one-run-out check of the model
        P, Y = [], []
        runs = sorted({r["run_dir"] for r in R})
        for run in runs:
            tr = [r for r in R if r["run_dir"] != run]
            te = [r for r in R if r["run_dir"] == run]
            if len({r["label"] for r in tr}) < 2:
                continue
            P += predict(train(tr), te)
            Y += [r["label"] == "keep" for r in te]
        A = auc(P, Y)
        lines.append(f"   model, each run predicted from the others: AUC {A:.2f}" if A is not None else "   model: too few runs to check")
        random.seed(0)
        for lbl, name in (("keep", "kept"), ("discard", "discarded")):
            S = [r for r in R if r["label"] == lbl and pics.get(r["flake"], (None,))[0]]
            S = random.sample(S, min(len(S), a.n))
            S.sort(key=lambda r: (r["t"] or 0))
            for p in sheets([(pics[r["flake"]][0], f"{r['run'][:14]} {pics[r['flake']][1]}") for r in S], str(out / "sheets" / f"{m}_{name}")):
                lines.append(f"   sheet: {p}")
        lines.append("")
    (out / "summary.txt").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


def read_history(d):
    with open(Path(d) / "history.csv", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        for k in NUM:
            r[k] = num(r.get(k))
    return rows


def cmd_run(a):
    rd = Path(a.run)
    b = load_run(rd)
    root = Path(a.root) if a.root else rd.parent
    hist = read_history(a.history)
    lat = latest_entries(review_files(rd, root), {x.lower() for x in a.by} if a.by else None)
    mine = [f for f in b.get("flakes") or [] if not f.get("manual")]
    rows = [dict(flake=f["id"], rank=f.get("rank"), scan=f.get("scan"), decision=flake_label(f, lat) or "",
                 **features(f)) for f in mine]
    run_name = b.get("run") or rd.name
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    probs = [None] * len(rows)
    for m in {r["material"] for r in rows}:
        tr = [h for h in hist if h["material"] == m and h["run"] != run_name] or [h for h in hist if h["run"] != run_name]
        if len({h["label"] for h in tr}) < 2:
            continue
        idx = [i for i, r in enumerate(rows) if r["material"] == m]
        for i, p in zip(idx, predict(train(tr), [rows[i] for i in idx])):
            probs[i] = p
    for r, p in zip(rows, probs):
        r["p_model"] = round(p, 3) if p is not None else ""
    order = sorted(range(len(rows)), key=lambda i: -(probs[i] or 0))
    keys = ["flake", "rank", "scan", "decision", "p_model"] + list(features({}).keys())
    with open(out / "flakes.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, keys)
        w.writeheader()
        w.writerows([rows[i] for i in order])
    items = []
    for i in order:
        p = picture(rd, mine[i])
        if p:
            items.append((p, f"{mine[i].get('scan', '')[-4:]} {lab(mine[i], rows[i], probs[i])}"))
    for p in sheets(items, str(out / "sheets" / "run")):
        print("sheet:", p)
    print(f"{len(rows)} flakes; {sum(1 for r in rows if r['decision'])} already decided by the person; table {out / 'flakes.csv'}")


def resolve(b, x):
    ids = {f["id"]: f for f in b.get("flakes") or []}
    if x in ids:
        return x
    s = str(x)
    for f in ids.values():                                # "<chip>-fNNNN", or "<chip>#rank"
        if f["id"].endswith(":" + s) or f["id"].split(":")[-1] == s:
            return f["id"]
    raise SystemExit(f"no flake {x!r} in this run (give the flake id, e.g. BN22_27_1-f0003)")


def cmd_write(a):
    rd = Path(a.run)
    b = load_run(rd)
    run = b.get("run") or rd.name
    with open(a.picks, encoding="utf-8") as fh:
        picks = json.load(fh)
    want = {resolve(b, p["flake"]): str(p.get("why") or "") for p in picks}
    d = rd / "_designer_data" / "review"
    f = d / "Claude.jsonl"
    old = {k[:-len(".claude")]: e for k, (e, _) in latest_entries([str(f)] if f.is_file() else []).items()
           if k.endswith(".claude") and (e.get("body") or {}).get("claude") == "keep"}
    now = int(time.time() * 1000)
    lines = []
    for fid, why in want.items():
        if fid in old and (old[fid].get("body") or {}).get("why") == why:
            continue
        lines.append(dict(id=fid + ".claude", updated=now, by="Claude",
                          body=dict(claude="keep", why=why, flake=fid, run=run, updated=now)))
    for fid in old:
        if fid not in want:
            lines.append(dict(id=fid + ".claude", updated=now, by="Claude",
                              body=dict(claude=None, flake=fid, run=run, updated=now)))
    print(f"{run}: {len(want)} Claude kept; {sum(1 for x in lines if x['body']['claude'])} new or changed, "
          f"{sum(1 for x in lines if not x['body']['claude'])} cleared -> {f}")
    for x in lines:
        print("  ", x["body"]["flake"], x["body"]["claude"] or "cleared", x["body"].get("why", ""))
    if not a.yes:
        print("(dry run: --yes to write)")
        return
    d.mkdir(parents=True, exist_ok=True)
    with open(f, "a", encoding="utf-8") as fh:
        for x in lines:
            fh.write(json.dumps(x) + "\n")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    h = sp.add_parser("history")
    h.add_argument("root")
    h.add_argument("--out", required=True)
    h.add_argument("--by", action="append", help="a person's name in the decisions (default: the folder's name)")
    h.add_argument("--n", type=int, default=72, help="pictures per sheet set")
    r = sp.add_parser("run")
    r.add_argument("run")
    r.add_argument("--history", required=True)
    r.add_argument("--out", required=True)
    r.add_argument("--root", help="the person's folder (default: the run's parent)")
    r.add_argument("--by", action="append")
    w = sp.add_parser("write")
    w.add_argument("run")
    w.add_argument("picks")
    w.add_argument("--yes", action="store_true")
    a = ap.parse_args(argv)
    dict(history=cmd_history, run=cmd_run, write=cmd_write)[a.cmd](a)


if __name__ == "__main__":
    main()
