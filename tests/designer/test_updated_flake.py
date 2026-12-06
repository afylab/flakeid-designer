"""(2026-12-06a) Add layer › Add updated flake image: a new picture of a flake (e.g. from a run's flakes_updated folder),
its scale from two points a typed distance apart (default 10 µm, zoomable), then outline and thickness in the Import a
flake window; saved as an imported flake and added as the layer."""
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
    assert "P.um_per_px=k/P.f;MANE.picture=P;" in HTML and "MANE.addLayer={ri};" in HTML
    assert "if(MANE.updated)rec.updated_from=MANE.updated;" in HTML and "addLayer(tid,addL.ri)" in HTML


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
