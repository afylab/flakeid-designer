"""(2026-12-16a) Runs are built on the microscope PC: the scan program runs `<designer> --build <run folder>` after each
copy to the share.  A designer builds nothing by itself (only Library › Rebuild); --build waits for another computer's
build, skips a run whose files are newer than its copy, and ~/.flakeid_designer_where.json says how to run it."""
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import flakeid_designer.__main__ as D  # noqa: E402

HTML = (ROOT / "flakeid_designer" / "index.html").read_text(encoding="utf-8")


def run_dir(tmp_path, name="20261216_run_1", built=False, copy_later=True, source="2026-12-16 10:00:00"):
    d = tmp_path / name
    d.mkdir()
    (d / "copy_done.json").write_text(json.dumps({"time": "2026-12-16 10:00:00"}))
    if built:
        (d / "designer").mkdir()
        (d / "designer" / "bundle.json").write_text("{}")
        (d / "designer" / "run.json").write_text(json.dumps({"source": source}))
        t = time.time()
        os.utime(d / "designer" / "bundle.json", (t - 100, t - 100) if copy_later else (t + 100, t + 100))
    return d


def test_designer_waits_for_the_microscope_pc(tmp_path, monkeypatch):
    # (2026-12-16b) a fresh copy is left to the microscope PC for WAIT_PC_S; then, or an older run without a copy mark at
    # once, built here (BN20_23: copied by a scan program without --build, never built anywhere)
    b = D.Builder()
    called = []
    monkeypatch.setattr(b, "want", lambda d, full=False: called.append(Path(d).name))
    fresh, old = run_dir(tmp_path, "fresh"), run_dir(tmp_path, "old")
    t = time.time() - D.Builder.WAIT_PC_S - 5
    os.utime(old / "copy_done.json", (t, t))
    nomark = tmp_path / "nomark"
    nomark.mkdir()
    b.consider(None, [fresh, old], [nomark])
    assert called == ["old", "nomark"]
    assert b.state[str(fresh)]["state"] == "waiting" and "microscope PC" in b.state[str(fresh)]["msg"]
    locked = run_dir(tmp_path, "locked")
    os.utime(locked / "copy_done.json", (t, t))
    (locked / "designer").mkdir()
    (locked / "designer" / ".building").write_text(json.dumps({"by": "scanpc"}))
    b.consider(None, [locked], [])
    assert "locked" not in called and b.state[str(locked)]["msg"] == "being built by scanpc"


def test_rebuild_still_builds(tmp_path, monkeypatch):
    b = D.Builder()
    done = []
    monkeypatch.setattr(b, "_build", lambda d, full=False: (done.append((Path(d).name, full)), b._set(d, state="done", msg="built")))
    b.want(run_dir(tmp_path), full=True)
    t0 = time.time()
    while b.thread.is_alive() and time.time() - t0 < 5:
        time.sleep(0.02)
    assert done == [("20261216_run_1", True)]


def test_build_cli(tmp_path, monkeypatch, capsys):
    calls = []

    def fake(d, full=False):
        calls.append((Path(d).name, full))
        D.BUILDER._set(d, state="done", msg="built")
    monkeypatch.setattr(D.BUILDER, "_build", fake)
    monkeypatch.setattr(D, "WHERE", tmp_path / "where.json")
    new, fresh = run_dir(tmp_path, "new"), run_dir(tmp_path, "fresh", built=True, copy_later=False)
    stale = run_dir(tmp_path, "stale", built=True, copy_later=True)
    assert D.main(["--build", str(new), str(fresh), str(stale), "--workers", "1"]) == 0
    assert calls == [("new", False), ("stale", False)]               # (fresh: newer than its copy, nothing to do)
    assert D.BUILDER.BUILD_WORKERS == 1
    out = capsys.readouterr().out
    assert "fresh: designer files up to date" in out and "new: done: built" in out
    calls.clear()
    assert D.main(["--build", str(fresh), "--full"]) == 0 and calls == [("fresh", True)]
    assert D.main(["--build", str(tmp_path / "nothing")]) == 1


def test_copy_during_a_build_is_built(tmp_path):
    # (the next chip's copy written while a build ran: that build's files are newer, but made from the copy before)
    assert D.up_to_date(run_dir(tmp_path, "a", built=True, copy_later=False))
    assert not D.up_to_date(run_dir(tmp_path, "b", built=True, copy_later=False, source="2026-12-16 09:00:00"))
    assert not D.up_to_date(run_dir(tmp_path, "c"))


def test_build_cli_waits_for_another_computer(tmp_path, monkeypatch):
    d = run_dir(tmp_path)
    n = []

    def fake(dd, full=False):
        n.append(full)
        D.BUILDER._set(dd, state="elsewhere" if len(n) == 1 else "done", msg="being built by X" if len(n) == 1 else "built")
    monkeypatch.setattr(D.BUILDER, "_build", fake)
    monkeypatch.setattr(D.time, "sleep", lambda s: None)
    assert D.build_cli([str(d)], full=True) == 0
    assert n == [True, False]                                          # (then only what is new)


def test_build_cli_failure(tmp_path, monkeypatch):
    def fake(dd, full=False):
        raise RuntimeError("no numpy")
    monkeypatch.setattr(D.BUILDER, "_build", fake)
    assert D.build_cli([str(run_dir(tmp_path))]) == 1


def test_where_file(tmp_path, monkeypatch):
    monkeypatch.setattr(D, "WHERE", tmp_path / ".flakeid_designer_where.json")
    D.note_where()
    w = json.loads((tmp_path / ".flakeid_designer_where.json").read_text())
    assert w["cmd"] == [D.child_python(), str(D.HERE)] and w["version"] == D.VERSION


def test_page_builds_rows():
    for gone in ('id="buildBanner"', "share slow from here", "BUILD_LABEL", "SLOWSEEN"):
        assert gone not in HTML
    assert 'L.innerHTML=`<div id="buildList"></div>`' in HTML and "function renderBuildList()" in HTML
    assert "data-rebuild=" in HTML and 'const t="Rebuilding…"' in HTML and 'sm.textContent=t' in HTML
