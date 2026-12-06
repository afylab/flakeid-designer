"""Export to KLayout: "Place by hand" (2026-12-05, after DQD16's finalstack 100x: its marks under flakes, nothing to
match it to).  A picture the export cannot place is offered in the result panel; the person clicks 2 or more mark
centres and picks the layout mark each one is; the export runs again with --manual-marks and fits the picture on these
points (how: "manual marks").  Synthetic pictures of pads_template.gds with every mark under an opaque flake.
python3 -m pytest tests/designer -q"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "flakeid_designer"))
sys.path.insert(0, str(ROOT))

cv2 = pytest.importorskip("cv2")
gdstk = pytest.importorskip("gdstk")
from test_marks_scale import picture, template  # noqa: E402
from test_server import server  # noqa: E402,F401
import flakeid_designer.__main__ as D  # noqa: E402

SCRIPT = ROOT / "flakeid_designer" / "marks_to_klayout.py"
UM, DEG, SHIFT, W, H = 0.1086, 0.5, (30, 10), 1376, 1038
MARKS = [(-45, 45), (45, 45), (-45, -45), (45, -45)]


def px_of(lx, ly):
    """Where picture() draws layout point (lx, ly): file pixel (x right, y down)."""
    z = complex(lx, ly) * np.exp(1j * np.radians(DEG)) / UM
    return W / 2.0 + SHIFT[0] + z.real, H / 2.0 + SHIFT[1] - z.imag


@pytest.fixture(scope="module")
def chip(tmp_path_factory):
    d = tmp_path_factory.mktemp("manual")
    gds = d / "pads_template.gds"
    template(gds)
    pics = d / "pics"
    pics.mkdir()
    im = picture(gds, UM, DEG, SHIFT, covered=MARKS, cover_alpha=1.0, w=W, h=H)
    cv2.imwrite(str(pics / "chip_100x.jpg"), im, [cv2.IMWRITE_JPEG_QUALITY, 92])
    return d, gds, pics


def run(*args):
    p = subprocess.run([sys.executable, str(SCRIPT)] + [str(a) for a in args], stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, timeout=240)
    out = p.stdout.decode("utf-8", "replace")
    res = json.loads([ln for ln in out.splitlines() if ln.startswith("RESULT ")][-1][7:])
    return res, out


def test_not_placed_reports_what_the_picker_needs(chip):
    d, gds, pics = chip
    res, out = run(pics, "--gds", gds, "-o", d / "none" / "chip")
    assert not res["ok"] and "could not be placed" in out
    p = res["pictures"][0]
    assert p["name"] == "chip_100x.jpg" and not p["placed"] and (p["w"], p["h"]) == (W, H) and p["rot"] == 0
    assert sorted((m["x"], m["y"]) for m in res["layout_marks"] if m["kind"] == "mark") == sorted(map(tuple, map(
        lambda t: (float(t[0]), float(t[1])), MARKS)))


@pytest.mark.parametrize("n", [3, 2])
def test_manual_marks_place_the_picture(chip, n):
    d, gds, pics = chip
    clicks = [list(px_of(*m)) + list(m) for m in MARKS[:n]]
    mm = d / ("mm%d.json" % n)
    mm.write_text(json.dumps({"chip_100x.jpg": clicks}), encoding="utf-8")
    out_p = d / ("hand%d" % n) / "chip"
    res, out = run(pics, "--gds", gds, "-o", out_p, "--manual-marks", mm)
    assert res["ok"], out
    p = res["pictures"][0]
    assert p["placed"] and p["how"] == "manual marks" and p["n_marks"] == n
    assert abs(p["um_per_px"] / UM - 1) < 0.002 and abs(p["rotation_deg"] + DEG) < 0.05
    assert (p["warning"] or "").startswith("placed by hand on 2 marks") == (n == 2)
    assert "chip_100x" in Path(res["lys"]).read_text(encoding="utf-8")          # in the session ...
    assert Path(res["check_jpg"]).stat().st_size > 1000                          # ... and the check picture
    fj = json.loads(Path(res["fit_json"]).read_text(encoding="utf-8"))["pictures"][0]
    assert fj["how"] == "manual marks" and len(fj["manual_marks"]) == n and len(fj["marks_used"]) == n


def test_bad_manual_marks():
    import marks_to_klayout as MK
    with pytest.raises(SystemExit):
        MK.read_manual_marks('{"a.jpg": [[1, 2, 3]]}')
    assert MK.read_manual_marks('{"x/a.jpg": [[1, 2, 3, 4], [5, 6, 7, 8]]}') == {"a.jpg": [[1, 2, 3, 4], [5, 6, 7, 8]]}
    assert D.kl_manual_marks({"a.jpg": [[1, 2, 3, 4]]}, ["a.jpg"])[1]               # (one point: refused)
    assert D.kl_manual_marks({"b.jpg": [[1, 2, 3, 4]]}, ["a.jpg"]) == ({}, None)     # (a picture not exported: dropped)


def test_place_by_hand_in_the_browser(chip, server, monkeypatch, tmp_path):  # noqa: F811
    pw = pytest.importorskip("playwright.sync_api")
    d, gds, pics = chip
    monkeypatch.setattr(D, "CONFIG", tmp_path / "cfg.json")         # (never this computer's settings)
    with pw.sync_playwright() as p:
        try:
            b = p.chromium.launch(headless=True)
        except Exception as e:                       # (no browser installed)
            pytest.skip(f"no headless Chromium: {e}")
        pg = b.new_page(viewport={"width": 1300, "height": 1000})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(server["url"] + "/")
        pg.wait_for_function("typeof klOpen==='function'")
        pg.evaluate("klOpen()")
        pg.fill("#klGds", str(gds))
        pg.fill("#klOut", str(tmp_path / "out"))
        pg.evaluate("KL.outAuto=false")
        pg.fill("#klDir", str(pics))
        pg.evaluate("$('klDir').blur()")          # (listed now: a later blur re-lists, moving Export under the click)
        pg.wait_for_selector(".klpic")
        pg.wait_for_timeout(300)
        pg.click("#klGo")
        pg.wait_for_selector("#klRes table", timeout=240000)
        assert "left out" in pg.inner_text("#klRes tbody")
        pg.click("[data-klman='chip_100x.jpg']")
        pg.wait_for_function("(()=>{const i=document.getElementById('klManImg');return i&&i.complete&&i.clientWidth>0})()")
        assert pg.is_disabled("#klManGo")
        pg.click("[data-klz='1']")                   # (zoomed in: the clicks still land on the picture's pixels)
        for k, m in enumerate(MARKS[:3]):
            x, y = px_of(*m)
            pg.evaluate("()=>document.getElementById('klManV').scrollIntoView({block:'center'})")
            pg.evaluate("([x,y,w,h])=>{const V=document.getElementById('klManV'),i=document.getElementById('klManImg');"
                        "V.scrollLeft=(x+0.5)/w*i.clientWidth-V.clientWidth/2;V.scrollTop=(y+0.5)/h*i.clientHeight-V.clientHeight/2}",
                        [x, y, W, H])
            bx = pg.eval_on_selector("#klManImg", "e=>{const b=e.getBoundingClientRect();return [b.left,b.top,b.width,b.height]}")
            pg.mouse.click(bx[0] + (x + 0.5) * bx[2] / W, bx[1] + (y + 0.5) * bx[3] / H)
            # the layout mark chosen for it by default: the nearest under the guess (no scale known: the marks' spread
            # over the picture, then the clicks before it)
            got = pg.evaluate(f"(()=>{{const c=KL.man.clicks[{k}],m=KL.man.marks[c.mark];return [c.x,c.y,m.x,m.y]}})()")
            assert abs(got[0] - x) < 1.5 and abs(got[1] - y) < 1.5 and tuple(got[2:]) == m, (k, got)
            if k == 1:
                assert "nothing checks the clicks" in pg.inner_text("#klManW")
        assert "agree within" in pg.inner_text("#klManW") and not pg.is_disabled("#klManGo")
        pg.click("#klManGo")
        pg.wait_for_function("document.getElementById('klGo').disabled===false&&!!document.querySelector('#klRes table')"
                             "&&KL.last&&KL.last.result&&KL.last.result.ok", timeout=240000)
        r = pg.evaluate("KL.last.result")
        p0 = r["pictures"][0]
        assert p0["placed"] and p0["how"] == "manual marks" and abs(p0["um_per_px"] / UM - 1) < 0.005
        assert "chip_100x" in Path(r["lys"]).read_text(encoding="utf-8") and Path(r["check_jpg"]).is_file()
        assert pg.query_selector("[data-klman='chip_100x.jpg']").inner_text() == "Change marks"
        assert list((tmp_path / "out").glob("*_manual_marks.json"))
        assert not errs, errs
        b.close()
