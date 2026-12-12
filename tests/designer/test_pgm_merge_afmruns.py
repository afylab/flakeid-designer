"""(2026-12-12c) Merge .pgm files… is in the AFM runs window (bottom left), not in the Library's run list."""
from pathlib import Path

HTML = (Path(__file__).resolve().parents[2] / "flakeid_designer" / "index.html").read_text(encoding="utf-8")


def test_merge_in_afm_runs_footer():
    dlg = HTML.split('<dialog id="afmRunsDlg"', 1)[1].split("</dialog>", 1)[0]
    assert '<div class="afmrfoot"><span class="row" id="pgmMergeRow"><button id="pgmMerge"' in dlg
    assert "grid-template-rows:auto minmax(0,1fr) auto" in dlg
    assert HTML.count('id="pgmMerge"') == 1
    assert ".afmrfoot{display:flex;justify-content:flex-start;" in HTML
    assert '$("pgmMergeRow").hidden' not in HTML
