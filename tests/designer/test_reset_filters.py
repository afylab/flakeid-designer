"""(2026-12-12d) Library / Add layer: Reset filters, left of Search comments, clears every filter but Show."""
from pathlib import Path

HTML = (Path(__file__).resolve().parents[2] / "flakeid_designer" / "index.html").read_text(encoding="utf-8")


def test_button_left_of_search():
    i = HTML.index('<span class="dright"><button id="fReset"')
    assert i < HTML.index('id="noteFindW"', i) and "#fReset{white-space:nowrap;flex:none}" in HTML and "flex:0 1 240px" in HTML


def test_resets_filters_not_show():
    line = next(l for l in HTML.splitlines() if l.startswith("const FDEF="))
    for k in ("fStar", "fFind", "fMat", "fT0", "fT1", "fD", "fA", "fScan", "fClean", "fUsed"):
        assert k + ":" in line
    for k in ("fRev", "fSort", "fAfmX", "fOutl"):
        assert k + ":" not in line
    assert '$("fReset").disabled=fIsDef();' in HTML
