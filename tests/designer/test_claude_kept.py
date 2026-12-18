"""(2026-12-18a) Claude kept: tools/claude_screen.py writes "<flake>.claude" picks into the run's review/Claude.jsonl;
the designer lists them (Library › Show › Claude kept) and never takes them for keep / discard decisions."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import claude_screen as CS  # noqa: E402
import flakeid_designer.__main__ as D  # noqa: E402
from test_run_decisions import RUN, quiet, share, store_for  # noqa: E402,F401

HTML = (ROOT / "flakeid_designer" / "index.html").read_text(encoding="utf-8")


def bundle(run_dir, flakes):
    d = Path(run_dir) / "designer"
    d.mkdir(parents=True, exist_ok=True)
    (d / "bundle.json").write_text(json.dumps(dict(run=RUN, flakes=flakes)), encoding="utf-8")


def fl(n, t=60.0, d=40.0):
    fid = f"{RUN}:BN7_1-f{n:04d}"
    return dict(id=fid, scan="BN7_1", material="hbn", rank=n, score=0.9, area=2000.0, d=d,
                terraces=[dict(id=fid + ".a", t=t, area=1500.0, d=d, p_keep=0.5, quality="good")])


def test_flake_label_and_people(tmp_path):
    f = fl(1)
    f["terraces"].append(dict(id=f["id"] + ".b", t=30.0))
    rv = tmp_path / "r.jsonl"
    rows = [dict(id=f["id"] + ".a", updated=1, by="Avram", body=dict(decision="discard")),
            dict(id=f["id"] + ".b", updated=2, by="avram@mac", body=dict(decision="keep")),
            dict(id=f["id"] + ".a", updated=3, by="Jordan", body=dict(decision="keep"))]
    rv.write_text("".join(json.dumps(r) + "\n" for r in rows))
    lat = CS.latest_entries([str(rv)], {"avram"})
    assert CS.flake_label(f, lat) == "keep"                          # (any terrace kept; Jordan's left out)
    assert lat[f["id"] + ".a"][0]["body"]["decision"] == "discard"
    lat = CS.latest_entries([str(rv)], {"jordan"})
    assert CS.flake_label(f, lat) == "keep" and f["id"] + ".b" not in lat


def test_write_picks_and_designer_reads_them(tmp_path, monkeypatch, capsys):
    run_dir, lib_a, _ = share(tmp_path)
    bundle(run_dir, [fl(1), fl(2), fl(3)])
    a = store_for(lib_a, run_dir, "avram@mac", monkeypatch)
    a.put_review(f"{RUN}:BN7_1-f0001.a", dict(decision="discard", terrace=f"{RUN}:BN7_1-f0001.a"))
    picks = tmp_path / "p.json"
    picks.write_text(json.dumps([dict(flake="BN7_1-f0001", why="60 nm, flat"), dict(flake=f"{RUN}:BN7_1-f0002", why="big")]))
    CS.main(["write", str(run_dir), str(picks)])                    # (dry run: nothing written)
    assert not (run_dir / "_designer_data" / "review" / "Claude.jsonl").exists()
    CS.main(["write", str(run_dir), str(picks), "--yes"])
    st = a.review_state()[2]
    assert st[f"{RUN}:BN7_1-f0001.claude"]["body"] == dict(claude="keep", why="60 nm, flat", flake=f"{RUN}:BN7_1-f0001", run=RUN,
                                                           updated=st[f"{RUN}:BN7_1-f0001.claude"]["body"]["updated"])
    ids = {r["id"] for r in a.list_review()}
    assert {f"{RUN}:BN7_1-f0001.claude", f"{RUN}:BN7_1-f0002.claude"} <= ids
    assert st[f"{RUN}:BN7_1-f0001.a"]["body"]["decision"] == "discard"          # (the person's decision untouched)
    # again with one pick: the other is cleared (and leaves the page's list)
    picks.write_text(json.dumps([dict(flake="BN7_1-f0002", why="big")]))
    CS.main(["write", str(run_dir), str(picks), "--yes"])
    ids = {r["id"] for r in a.list_review()}
    assert f"{RUN}:BN7_1-f0001.claude" not in ids and f"{RUN}:BN7_1-f0002.claude" in ids
    out = capsys.readouterr().out
    assert "1 Claude kept; 0 new or changed, 1 cleared" in out


def test_unknown_flake_refused(tmp_path):
    run_dir = tmp_path / RUN
    bundle(run_dir, [fl(1)])
    picks = tmp_path / "p.json"
    picks.write_text(json.dumps([dict(flake="BN7_1-f0099")]))
    try:
        CS.main(["write", str(run_dir), str(picks), "--yes"])
    except SystemExit as e:
        assert "no flake" in str(e)
    else:
        raise AssertionError("an unknown flake must be refused")
    assert not (run_dir / "_designer_data").exists()


def test_model_ranks_like_the_history():
    import random
    random.seed(1)
    rows = []
    for k in range(200):
        t, d = random.uniform(5, 120), random.uniform(10, 70)
        rows.append(dict(material="hbn", t=t, d=d, area=d * d, label="keep" if 40 <= t <= 90 and d > 35 else "discard"))
    m = CS.train(rows)
    p = CS.predict(m, [dict(t=60, d=55, area=3000), dict(t=10, d=15, area=200)])
    assert p[0] > 0.7 > 0.3 > p[1]


def test_page_and_server():
    assert "claude" in D.REVIEW_KEYS
    assert '<option value="claude"' in HTML and ">Claude kept</option>" in HTML
    assert 'rv==="claude"?!CLAUDEK[f.id]' in HTML and 'if(d.id.endsWith(".claude"))' in HTML
    assert 'id="imgClaude"' in HTML and ".badge.claude{" in HTML
