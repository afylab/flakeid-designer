"""(2026-12-12b) Run cards: the number of used flakes under kept, in the same style, orange."""
from pathlib import Path

HTML = (Path(__file__).resolve().parents[2] / "flakeid_designer" / "index.html").read_text(encoding="utf-8")


def test_used_under_kept():
    i = HTML.index("function runKeptInner")
    body = HTML[i:HTML.index("\nfunction ", i)]
    assert body.index("<small>kept</small>") < body.index("<small>used</small>")
    assert '<span class="kst used"' in body and '<span class="kcol">' in body
    assert ".kst.used{color:var(--orange)}" in HTML


def test_used_counted_per_flake():
    assert '(REVIEW[k]==="keep"?kept:used).add(' in HTML and "used:used.size" in HTML


def test_kept_counts_exclude_used():
    i = HTML.index("function runCounts")
    body = HTML[i:HTML.index("function runCountsInner")]
    assert "used.forEach(k=>kept.delete(k));" in body
    assert 'AFMDEC[k]==="keep"&&!used.has(k)' in body
