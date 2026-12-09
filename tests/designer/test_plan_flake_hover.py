"""(2026-12-06) Plan / Stack layer cards: the flake number shows the flake's 100x picture (natural colours) on hover and
opens the flake in View on click."""
from pathlib import Path

HTML = (Path(__file__).resolve().parents[2] / "flakeid_designer" / "index.html").read_text(encoding="utf-8")


def test_hover_and_click():
    assert '<b class="lfl${e?" lflk":""}" title="${e?escapeHtml(e.f.id)+" · click: View":""}">' in HTML
    assert "lk.onmouseenter=()=>flPrevShow(lk,e.f);lk.onmouseleave=flPrevHide;" in HTML
    assert 'lk.onclick=ev=>{ev.stopPropagation();flPrevHide();openImg(e.f,e.t,"nat")}' in HTML
    assert "function flPrevShow(el,f){if(!f||!f.frame)return;const F=f.frame,ref=f.img||null" in HTML   # (natural, not the look)
    assert 's.innerHTML="";flPrevHide();' in HTML and "rotate(${rot}deg)" in HTML


def test_view_button():
    # (2026-12-08g) on main: a View button on each card opens the flake in View (Edit outline, Draw terrace)
    assert '<button data-a="view" class="lview"' in HTML
    assert 'if(a==="view"){ev.stopPropagation();flPrevHide();if(e)openImg(e.f,e.t,"nat");return}' in HTML
