"""(2026-12-08e) Plan: a layer card dragged to another place in the stack list changes the pick-up order (on release,
one undo step); clicks and the card's buttons still work; only in Plan."""
from pathlib import Path

HTML = (Path(__file__).resolve().parents[2] / "flakeid_designer" / "index.html").read_text(encoding="utf-8")


def test_drag_reorder():
    assert 'd.dataset.i=i;const ro=roleOf(L);' in HTML
    assert '$("stack").addEventListener("pointerdown",e=>{if(VIEW!=="plan"||e.button!==0||LDRAG.d)return;' in HTML
    assert 'e.target.closest("button,input,select,textarea,a")' in HTML
    assert "pushUndo();layers.splice(0,layers.length,...ord);sel=layers.indexOf(L);changed()" in HTML
    assert 'document.addEventListener("pointercancel",e=>ldragEnd(e,true));' in HTML
    assert ".layer.ldrag{" in HTML
