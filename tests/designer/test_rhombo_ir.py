"""(2026-12-15a) Rhombohedral flakes (graphite on >= 200 nm SiO2) are never automatically discarded (page tierOf, build
make_catalog_100x), and the Library's "has IR image" filter (fIr: flakes with img_ir)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
HTML = (ROOT / "flakeid_designer" / "index.html").read_text(encoding="utf-8")


def test_page_rhombo_not_auto_discarded():
    assert "function isRhombo(f){return !!f&&/^graph/i.test(f.material||\"\")&&+f.oxide_nm>=RHOMBO_MIN_OX}" in HTML
    assert "const RHOMBO_MIN_OX=200;" in HTML
    assert "isRhombo(TR[t.id]&&TR[t.id].f)))return \"review\"" in HTML


def test_build_rhombo_never_screened_out():
    import make_catalog_100x as MC
    assert MC.rhombo("graphite", 285) and MC.rhombo("Graphite", 200.0) and MC.rhombo("graphene", 300)
    assert not MC.rhombo("graphite", 90) and not MC.rhombo("hbn", 285) and not MC.rhombo("graphite", None)
    src = (ROOT / "tools" / "make_catalog_100x.py").read_text(encoding="utf-8")
    assert "if not a.no_screen and not rhombo(mat, ox) and (" in src


def test_ir_filter():
    i, j = HTML.index('id="fClean"'), HTML.index('id="fIr"')
    assert i < j and "> has IR image</label>" in HTML[j:j + 60]
    assert 'fClean:false,fIr:false,fUsed:false' in HTML                       # (Reset filters clears it)
    assert '"fClean","fIr","fRev"' in HTML and 'ir:$("fIr").checked' in HTML
    assert "if(q.ir&&!f.img_ir)continue;" in HTML
    assert "clean:false,ir:false,review:\"every\"" in HTML                     # (the flake-number search ignores it)
