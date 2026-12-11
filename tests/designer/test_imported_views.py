"""(2026-12-11d) Imported flakes: Add image (more pictures of the flake, e.g. black and white): the file window where the
first picture was, its scale from two points and a name; a button per picture next to B/W green."""
import types
from pathlib import Path

import flakeid_designer.__main__ as M

HTML = (Path(__file__).resolve().parents[2] / "flakeid_designer" / "index.html").read_text(encoding="utf-8")


def test_pick_starts_in_given_folder(tmp_path, monkeypatch):
    seen = {}
    monkeypatch.setattr(M, "pick_file", lambda title, exts, start: seen.setdefault("start", start) and None)
    monkeypatch.setattr(M, "PERSON", {})
    S = types.SimpleNamespace(store=types.SimpleNamespace(library=str(tmp_path), roots=[str(tmp_path)]), upd_files=set())
    monkeypatch.setattr(M, "images_folder", lambda store: None)
    d = tmp_path / "flakes_updated"
    d.mkdir()
    assert M.updated_pick(S, str(d)) == dict(picked=None) and seen["start"] == str(d)
    seen.clear()
    M.updated_pick(S, str(tmp_path / "gone"))                 # (a folder that is not there: the usual start)
    assert seen["start"] == str(tmp_path)


def test_page():
    assert '<button id="imgXvAdd"' in HTML and HTML.index('id="imgSg"') < HTML.index('id="imgXv"') < HTML.index('id="imgXvAdd"')
    assert "function xvFlake(f,i){" in HTML and "async function xvSave(){" in HTML
    assert "status2(`The new image is ${name}`)" in HTML
    assert "if(MANE.views)rec.views=MANE.views;" in HTML
    assert '$("imgNat").onclick=()=>{if(IMG.f&&IMG.f.xvOf){' in HTML


def test_keys_work_when_view_opens():
    assert '&&!(e.target.type==="checkbox"&&e.key!==" "))return;' in HTML
    assert 'showModal();const a=document.activeElement;if(a&&a!==document.body&&$("imgDlg").contains(a))a.blur()}' in HTML
