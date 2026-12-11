"""(2026-12-11a) View of an imported (manual) flake: no red AFM cross (nor orange / pink ones) and no "Clear all manual
AFM offsets…"; the AFM center is off whenever View opens (not remembered on the computer)."""
from pathlib import Path

HTML = (Path(__file__).resolve().parents[2] / "flakeid_designer" / "index.html").read_text(encoding="utf-8")


def test_imported_flakes_no_afm_cross():
    assert 'if(!f||!f.frame||f.manual){$("imgPtClr").hidden=true;return}' in HTML
    assert '$("imgRedShow").hidden=!ok;$("imgOffAll").hidden=!ok;' in HTML
    assert "const AF=f.manual?null:AFMRES[f.id];" in HTML


def test_afm_center_off_by_default():
    assert "showAfmCenter" not in HTML and "let SHOWRED=false;" in HTML
    assert 'if(!$("imgDlg").open){SHOWRED=false;$("imgDlg").showModal();' in HTML
