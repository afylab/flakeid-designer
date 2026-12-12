"""(2026-12-12f) The "also open on" warning has a ✕ (dismissed until the warning changes); Library: Hide all where
"9 runs · 3 loaded (ticked)" was."""
from pathlib import Path

HTML = (Path(__file__).resolve().parents[2] / "flakeid_designer" / "index.html").read_text(encoding="utf-8")


def test_banner_dismiss():
    assert "if(info&&html&&html===BANNER_X)html=\"\";" in HTML
    assert '<button class="bnx" title="Dismiss" aria-label="Dismiss">✕</button>' in HTML
    assert "#stackBanner .bnx{margin-left:auto;" in HTML


def test_hide_all_replaces_count():
    assert "loaded (ticked)`" not in HTML
    assert HTML.count('id="runNone"') == 1
    i = HTML.index('$("runHelp").innerHTML=')
    assert HTML.index('id="runNone"', i) < HTML.index("\n", HTML.index("\n", i) + 1)


def test_material_unticks_other_runs():
    assert 'if(x.dataset.rf==="mat"&&x.value){if(!RUNSEL.on)RUNSEL.on=new Set(Object.keys(RUNS).filter(k=>runOn(k)));const off=[...RUNSEL.on].filter(k=>RUNS[k]&&!runMats(k).includes(x.value));' in HTML


def test_material_default_all():
    assert 'sel("mat","All materials",' in HTML
