"""(2026-12-11b) View: Outline ☐ Edit outline · Terrace ☐ Draw terrace · Wrinkles ☐ as ticks in the header line, always top
right; imported pictures: no Thickness cursor, no Manually set thickness, no thickness above the picture."""
import re
from pathlib import Path

HTML = (Path(__file__).resolve().parents[2] / "flakeid_designer" / "index.html").read_text(encoding="utf-8")


def test_ticks_top_right_in_order():
    hdr = HTML.split('<div id="imgHdr">', 1)[1].split("</div>", 1)[0]
    ids = re.findall(r'id="(imgOut|imgOutEdit|imgTer|imgDraw|imgWr)"', hdr)
    assert ids == ["imgOut", "imgOutEdit", "imgTer", "imgDraw", "imgWr"]
    for k in ("imgOut", "imgTer", "imgWr"):
        assert f'<input type="checkbox" id="{k}">' in hdr
    assert "#imgDrawG{margin-left:auto;" in HTML


def test_wrinkles_handler_live():
    # (the 2026-12-08 comment had swallowed the Wrinkles handler)
    line = next(l for l in HTML.splitlines() if l.startswith('$("imgOut").onchange='))
    assert line.index('$("imgWr").onchange=') < line.index("//")


def test_imported_no_thickness():
    assert '$("imgThk").style.display=man?"none":"";$("imgThkSet").style.display=man?"none":"";' in HTML
    assert "v=f.manual?null:h?h.t:" in HTML


def test_draw_outline_on_main():
    hdr = HTML.split('<div id="imgHdr">', 1)[1].split("</div>", 1)[0]
    assert re.findall(r'id="(imgOut|imgOutEdit|imgOutDraw|imgTer|imgDraw|imgWr)"', hdr) == \
        ["imgOut", "imgOutEdit", "imgOutDraw", "imgTer", "imgDraw", "imgWr"]
    assert '$("imgOutDraw").onclick=()=>DRAW.on&&DRAW.kind==="outline"?drawStop():drawStart("outline");' in HTML
    assert "async function saveOutline(f,poly,stop){" in HTML and "return saveOutline(f,oedPoly(),oedStop)}" in HTML


def test_imported_no_keep_discard():
    assert '$("imgRev").hidden=!!f.manual;' in HTML and "const imgDecide=v=>{if(IMG.f&&IMG.f.manual)return;" in HTML
