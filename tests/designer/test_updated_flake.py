"""(2026-12-06a) Add layer › Add updated flake image: a new picture of a flake (e.g. from a run's flakes_updated folder),
its scale from two points a typed distance apart (default 10 µm, zoomable), then outline and thickness in the Import a
flake window; saved as an imported flake and added as the layer.  (2026-12-06e) no window: the flake and its terrace
found automatically (manual.auto_find), saved and added; redrawn in View."""
from pathlib import Path
from types import SimpleNamespace

import flakeid_designer.__main__ as M

HTML = (Path(__file__).resolve().parents[2] / "flakeid_designer" / "index.html").read_text(encoding="utf-8")


def test_markup():
    assert '<div class="dfoot"><button id="updAddB" class="updadd"' in HTML and "＋ Add updated flake image</button>" in HTML
    assert '<input type="number" id="ucalUm" value="10"' in HTML
    assert '<button id="ucalIn"' in HTML and '<button id="ucalFit"' in HTML and 'addEventListener("wheel"' in HTML


def test_scale_and_layer():
    assert "function ucalScale(){const um=+$(\"ucalUm\").value,px=ucalPx();return um>0&&px>0?um/px:0}" in HTML
    # (2026-12-06e) no form: the flake found, saved and added at once; the form only when nothing is found
    assert 'post("/api/manual/outline",{auto:true})' in HTML and 'post("/api/manual/outline",{seed:o.seed,mode:"terrace"})' in HTML
    assert "outline:o.outline,terrace:ter," in HTML and "if(TR[tid]){addLayer(tid,ri);" in HTML
    assert "catch(err){ucalForm(k,F,ri,e,name,P," in HTML and "MANE.addLayer=lib?null:{ri};" in HTML
    assert "if(MANE.updated&&typeof MANE.updated===\"object\")rec.updated_from=MANE.updated;" in HTML and "addLayer(tid,addL.ri)" in HTML
    # the terrace is the layer's shape; Edit outline also for imported flakes
    assert "poly:tp||o," in HTML and '$("imgOutEdit").hidden=!!f.manual' not in HTML


def _picture(big=False):
    import numpy as np
    img = np.full((600, 800, 3), (150, 120, 130), np.uint8)              # substrate
    if big:
        img[40:560, 60:740] = (90, 40, 60)                                # a flake larger than the bare substrate
    else:
        img[200:420, 250:560] = (90, 40, 60)                              # the flake ...
        img[200:420, 420:560] = (70, 25, 45)                              # ... with a thicker part
        img[30:90, 30:120] = (230, 230, 240)                              # and a thick piece far from the centre
    return img


def test_auto_find():
    import cv2
    import numpy as np
    from flakeid_designer import manual as MN
    o = MN.auto_find(_picture())
    poly = np.asarray(o["outline"], np.float32).reshape(-1, 1, 2)
    assert abs(o["area_px"] - 220 * 310) < 0.05 * 220 * 310 and cv2.pointPolygonTest(poly, (400.0, 300.0), False) > 0
    t = MN.auto_outline(_picture(), o["seed"], mode="terrace")
    assert t["area_px"] < 0.8 * o["area_px"]                              # one terrace of it
    o = MN.auto_find(_picture(big=True))
    assert o["area_px"] > 0.9 * 520 * 680


def test_pick_remembers_and_names_run(tmp_path, monkeypatch):
    d = tmp_path / "Microscope Images" / "Someone" / "GR1" / "run_1" / "flakes_updated"
    d.mkdir(parents=True)
    f = d / "F012.png"
    f.write_bytes(b"\x89PNG")
    monkeypatch.setitem(M.PERSON, "home", str(tmp_path / "Microscope Images" / "Someone"))
    seen = {}

    def pick(prompt, exts, start=None):
        seen.update(start=start, exts=exts)
        return str(f)
    monkeypatch.setattr(M, "pick_file", pick)
    S = SimpleNamespace(store=SimpleNamespace(library=None), upd_files=set())
    r = M.updated_pick(S)
    assert r == dict(picked=str(f), name="F012.png", run="run_1") and str(f) in S.upd_files
    assert seen["start"] == str(tmp_path / "Microscope Images" / "Someone") and "tif" in seen["exts"]
    monkeypatch.setattr(M, "pick_file", lambda *a, **k: None)
    assert M.updated_pick(S) == dict(picked=None)


def test_tiff_as_png(tmp_path):
    from PIL import Image
    import io
    import numpy as np
    f = tmp_path / "a.tif"
    Image.fromarray((np.arange(64 * 48, dtype=np.uint16).reshape(48, 64) * 20)).save(f)
    im = Image.open(io.BytesIO(M.tiff_png(str(f))))
    assert im.format == "PNG" and im.size == (64, 48) and im.mode == "L"


def test_import_flake_same_flow():
    # (2026-12-08a) Library › + Import flake… = the same picture, scale and run steps (saved, no layer); the Add updated
    # flake image footer only in the Add layer window; the run chosen in the scale step
    assert '$("bManual").onclick=()=>ucalPick($("bManual"),null,true);' in HTML
    assert '$("updAddB").onclick=()=>ucalPick($("updAddB"),replaceIdx,false);' in HTML
    assert "#libFlakes .dfoot{display:none}" in HTML and '<select id="ucalRun"></select>' in HTML
    assert '$("ucalOk").disabled=!k||(UCAL.xv?!$("ucalName").value.trim():!$("ucalRun").value)' in HTML
    assert "if(lib){status2(" in HTML and "MANE.addLayer=lib?null:{ri};" in HTML


def test_share_not_connected(tmp_path, monkeypatch):
    # (2026-12-08c) the share (Z drive) not reachable: no file window, the message instead; and no bare "unknown" anywhere
    monkeypatch.setitem(M.PERSON, "home", str(tmp_path / "gone" / "Microscope Images" / "Someone"))
    monkeypatch.setattr(M, "images_folder", lambda store: str(tmp_path / "gone" / "Microscope Images"))
    monkeypatch.setattr(M, "pick_file", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no file window")))
    S = SimpleNamespace(store=SimpleNamespace(library=str(tmp_path)), upd_files=set())
    assert M.updated_pick(S) == dict(error="Make sure Z drive is connected")
    src = (Path(M.__file__)).read_text(encoding="utf-8")
    assert 'error="unknown"' not in src and src.count("dict(error=ZDRIVE)") >= 7
