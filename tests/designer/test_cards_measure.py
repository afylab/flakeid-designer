"""(2026-11-27g) Plan / Stack layer cards (flake number bold top left, run top right); measuring by press-drag-release,
a red "Clear measures" only while lines are drawn."""
from pathlib import Path

HTML = (Path(__file__).resolve().parents[2] / "flakeid_designer" / "index.html").read_text(encoding="utf-8")


def test_layer_card():
    assert '<div class="lhd"><b class="lfl" title=' in HTML and '<span class="lrun" title=' in HTML
    assert '<span class="lpar">${escapeHtml(fpar)}</span>' in HTML and '<span class="lrn">${escapeHtml(frun)}</span>' in HTML
    assert ".layer .lhd{display:flex;align-items:baseline;justify-content:space-between;" in HTML
    assert '<span class="lord" title="Pick-up order">${num(i)}</span>' in HTML


def test_measure_drag():
    assert '$("imgSvg").addEventListener("pointerup",measUp)' in HTML and "Math.hypot(e.clientX-D.x,e.clientY-D.y)>=4" in HTML
    assert 'if(!MEAS.a)MEAS.a=q;else{MEAS.lines.push' not in HTML           # (no click-click any more)
    assert '<button id="imgMeasClr" class="danger" hidden' in HTML and ">Clear measures</button>" in HTML
    assert '$("imgMeasClr").hidden=!(MEAS.lines.length||MEAS.al.length);' in HTML


def test_measure_on_afm_picture():           # (2026-12-02a) lengths on the AFM picture as on the optical one: Measure segments and the profile line
    assert '<canvas id="afmCv"></canvas><svg id="afmMeasSv" class="afmmeas"' in HTML
    assert 'if(MEAS.on){if(e.button!==0)return;MEAS.aa={k:K,a,b:null,x:e.clientX,y:e.clientY}' in HTML
    assert 'MEAS.al.push({k:K,a:m.a,b:at(e)})' in HTML and "u=(D.pixel_nm||0)/1000" in HTML and "${fmtUm(um)} µm</text>" in HTML
    assert 'const pr=AFMS.prof;if(pr&&pr.k===K&&pr.b)h+=lab(pr.a,pr.b);' in HTML and 'const prof=()=>{afmMeas();' in HTML
    assert '$("imgMeasClr").onclick=()=>{MEAS.lines=[];MEAS.al=[];' in HTML


def test_view_toolbar_groups():               # (2026-11-30b) View window: grouped segmented controls, star rating, Display ▾, ↗ on the picture
    assert '<span class="tgrp" role="group" aria-label="Picture"><button id="imgNat"' in HTML
    assert '<span class="stars" id="imgStars"' in HTML and '>★★★</button>' not in HTML
    assert '<button id="imgDispB" aria-haspopup="true"' in HTML and 'const IMGMENUS=[["imgAfmB","imgAfmMenu"],["imgDispB","imgDispMenu"]];' in HTML
    assert '<a id="imgOpen" class="picopen"' in HTML and HTML.index('<a id="imgOpen"') > HTML.index('<div class="iwrap" id="imgWrap">')


def test_copied_picture_has_scale_bar():      # (2026-12-02c) a copied flake picture always carries its scale bar
    assert "async function copyImage(url,fieldUm){" in HTML and "if(fieldUm>0)copyScaleBar(g,c.width,c.height,fieldUm/bm.width);" in HTML
    assert "function copyScaleBar(g,W,H,umPx){" in HTML and "function copyFieldUm(f,k){" in HTML
    assert 'encodeURIComponent(x.k),copyFieldUm(f,x.k));' in HTML
