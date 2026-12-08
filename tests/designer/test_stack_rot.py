"""(2026-12-07a) The stack canvas has its own angle (stackRot, vdw:stackrot): turning the stack (Plan / Stack toolbar,
its chip overview, the live camera) no longer turns the Library's and View's pictures (viewRot, vdw:viewrot2)."""
from pathlib import Path

HTML = (Path(__file__).resolve().parents[2] / "flakeid_designer" / "index.html").read_text(encoding="utf-8")


def test_two_angles():
    assert 'let stackRot=viewRot;try{const v=localStorage.getItem("vdw:stackrot")' in HTML
    assert "const stCS=()=>vrCS(stackRot);" in HTML and "const vrBack=(u,v)=>{const [c,s]=stCS();" in HTML
    assert "function w2s(x,y){const r=cv.getBoundingClientRect(),[c,s]=stCS();" in HTML
    assert "ctx.rotate(stackRot*Math.PI/180)" in HTML and "function chipRot(){const L=CHIP.L;return normDeg(stackRot+" in HTML


def test_controls():
    assert 'b.onclick=()=>setStackRot(+b.dataset.vr)' in HTML and 'setStackRot(+$("vrSlide").value)' in HTML
    assert '(sl.dataset.vrsel==="stack"?setStackRot:setViewRot)(+sl.value)' in HTML
    i = HTML.index('<dialog id="chipDlg">')
    assert '<select data-vrsel="stack"' in HTML[i:i + 800]
    # turning the pictures no longer redraws the stack or the live camera
    j = HTML.index("function setViewRot(d){")
    assert "__liveRot" not in HTML[j:HTML.index("\n", j)] and "draw();" not in HTML[j:HTML.index("\nfunction ", j)]
