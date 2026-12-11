"""(2026-12-11c) Plan: a Rotation handle tick hides the selected layer's round handle (not drawn, not draggable;
remembered on the computer); the layer names give the thickness only (no layer count)."""
from pathlib import Path

HTML = (Path(__file__).resolve().parents[2] / "flakeid_designer" / "index.html").read_text(encoding="utf-8")


def test_rotation_handle_tick():
    assert '<input type="checkbox" id="rotHandle"> Rotation handle</label>' in HTML
    assert HTML.count("if(ROTH&&L&&TR[L.tid]&&!L.locked){const h=handlePos(L);") == 2
    assert 'ROTH=localStorage.getItem("fd_roth")!=="0"' in HTML


def test_layer_name_thickness_only():
    assert "e.t.layers} L`" not in HTML and "return `${m} ${t} nm${other}`}" in HTML
