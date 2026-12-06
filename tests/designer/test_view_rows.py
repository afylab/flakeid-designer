"""(2026-12-06d, experimental) View window in rows: header (run, Copy ▾ with its export icon, stars right) · Edit outline,
Draw outline, Draw terrace, then ticks (Wrinkles, Outline, Terrace, Show grid, Cursor grid) · view tools (◀ ▶ first,
Optical / Optical + AFM icons) · AFM (center and offset only for Auto AFM runs; ＋ AFM scan always) · picture kinds and the
thickness cursor icon (on by default), nearest the picture."""
import re
from pathlib import Path

HTML = (Path(__file__).resolve().parents[2] / "flakeid_designer" / "index.html").read_text(encoding="utf-8")
DLG = HTML[HTML.index('<dialog id="imgDlg"'):HTML.index('<div class="dfilters" id="imgInfo">')]


def test_row_order():
    order = [DLG.index(k) for k in ('id="imgHdr"', 'id="imgRowEdit"', 'id="imgRowView"', 'id="imgTools"', 'id="imgRowPic"')]
    assert order == sorted(order)
    hdr = DLG[DLG.index('id="imgHdr"'):DLG.index('id="imgRowEdit"')]
    assert hdr.index('id="imgHdrRun"') < hdr.index('id="imgCopy"') < hdr.index('id="imgStars"') and ">Copy ▾</button>" in hdr
    ed = DLG[DLG.index('id="imgRowEdit"'):DLG.index('id="imgRowView"')]
    assert [ed.index(k) for k in ('id="imgOutEdit"', 'id="imgOutDraw"', 'id="imgDraw"', 'id="imgWr"', 'id="imgOut"', 'id="imgTer"', 'id="imgGridOn"', 'id="imgCurOn"')] == \
        sorted(ed.index(k) for k in ('id="imgOutEdit"', 'id="imgOutDraw"', 'id="imgDraw"', 'id="imgWr"', 'id="imgOut"', 'id="imgTer"', 'id="imgGridOn"', 'id="imgCurOn"'))
    assert '<input type="checkbox" id="imgWr">' in ed and '<input type="checkbox" id="imgOut">' in ed and '<input type="checkbox" id="imgTer">' in ed
    pic = DLG[DLG.index('id="imgRowPic"'):]
    assert pic.index('id="imgNat"') < pic.index('id="imgMos"') < pic.index('id="imgThk"')
    assert 'id="imgRowView"><span class="row seg" id="imgNavB"' in DLG and 'class="icob" aria-pressed="false" aria-label="Optical"' in DLG


def test_thickness_icon_on_by_default():
    assert '<button id="imgThk" class="thkico" aria-pressed="true" aria-label="Thickness cursor"' in DLG and '<span class="dt">Δt</span>' in DLG
    assert 'localStorage.getItem("fd_thk2")!=="0"' in HTML
    assert '#imgDlg .thkico[aria-pressed="false"]{border-color:var(--rule);color:var(--muted);opacity:.45}' in HTML


def test_outline_terrace_split_and_draw_outline():
    assert '+(IMG.ter?`<polygon points="${fp(t.poly)}"' in HTML and 'if(IMG.ter)$("imgSvg").insertAdjacentHTML' in HTML
    assert 'const v=!(IMG.outline||IMG.ter);IMG.outline=v;IMG.ter=v;showImg()' in HTML
    assert '$("imgOutDraw").onclick=()=>DRAW.on&&DRAW.kind==="outline"?drawStop():drawStart("outline");' in HTML
    assert '$("drawSave").onclick=()=>saveOutline(f,poly,drawStop);' in HTML and "return saveOutline(f,oedPoly(),oedStop)" in HTML


def test_auto_afm():
    assert '<span class="row afmrow"><button id="imgAfmAdd"' in DLG and '<span class="row" id="imgAfmAuto"><button id="imgRedShow"' in DLG
    for k in ("imgCtrNav", "imgScanBox", "imgOffBox", "imgOffAll", "imgPtClr"):
        a = DLG.index('id="imgAfmAuto"')
        assert a < DLG.index(f'id="{k}"')
    assert "function afmVis(f){return !!f&&(!!AUTOAFM[f.run]||!!(IMG.nav&&IMG.nav.afm))}" in HTML
    assert "const redHidden=()=>!SHOWRED||!afmVis(IMG.f);" in HTML and '$("imgAfmAuto").classList.toggle("off",!afmVis(f));' in HTML
    assert 'data-autoafm="${escapeHtml(R.run||id)}" aria-pressed="${!!AUTOAFM[R.run||id]}"' in HTML
    assert re.search(r'e\.shiftKey\|\|!afmVis\(IMG\.f\)\)return;', HTML)
