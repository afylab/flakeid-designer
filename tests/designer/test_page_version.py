"""(2026-12-15b) The page's PAGE_VERSION is the designer's VERSION: a page newer than the program running it (Update…
without reopening) shows "Updated: close the designer and open it again" instead of failing with "Make sure Z drive is
connected"; Take image says the same on an unknown request (404)."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import flakeid_designer.__main__ as D  # noqa: E402

HTML = (ROOT / "flakeid_designer" / "index.html").read_text(encoding="utf-8")


def test_page_version_is_the_program_version():
    m = re.search(r'const PAGE_VERSION="([^"]+)";', HTML)
    assert m and m.group(1) == D.VERSION, "bump PAGE_VERSION in index.html with VERSION in __main__.py"


def test_banner_and_snap_message():
    assert '<div id="verBanner" hidden role="alert"></div>' in HTML and "verCheck();" in HTML
    assert 'String(v)<PAGE_VERSION' in HTML
    assert 'r.status===404?{error:"the designer was updated: close it and open it again"}' in HTML
