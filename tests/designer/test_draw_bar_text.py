"""(2026-12-08l) Draw terrace / Edit outline: no instructions in the bar under the picture (they are its hover title);
the bar keeps Snap (when the crystal directions are known), the outline's size and the buttons."""
from pathlib import Path

HTML = (Path(__file__).resolve().parents[2] / "flakeid_designer" / "index.html").read_text(encoding="utf-8")


def test_no_instructions_shown():
    assert "<b>Drawing a terrace:</b>" not in HTML and "<b>Editing the flake's outline:</b>" not in HTML
    assert '(no crystal directions known for this flake: edges are not snapped)</span>' not in HTML
    assert 'b.title=(DRAW.kind==="outline"?"Drawing the flake\'s outline":"Drawing a terrace")+": click its corners' in HTML and "b.title=`Editing the flake's outline:" in HTML
    assert '<input type="checkbox" id="drawSnap" ${DRAW.snap?"checked":""}> Snap</label>' in HTML


def test_outline_only_outline():
    # (2026-12-08l) View: Outline draws the flake's outline only; the terraces have their own Terrace button
    assert '<input type="checkbox" id="imgTer"> Terrace</label>' in HTML and "ter:false," in HTML
    assert 'stroke-dasharray="8 6"/>`:"")+(IMG.ter?`<polygon points="${fp(t.poly)}"' in HTML
    assert 'if(IMG.ter)$("imgSvg").insertAdjacentHTML("beforeend",f.terraces.filter(o=>o.user' in HTML
    assert '$("imgTer").onchange=e=>{IMG.ter=e.target.checked;e.target.blur();showImg()};' in HTML
