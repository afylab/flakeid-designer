"""(2026-12-12e) Every window closes with the ✕ in its top right corner: no "Close" buttons."""
import re
from pathlib import Path

HTML = (Path(__file__).resolve().parents[2] / "flakeid_designer" / "index.html").read_text(encoding="utf-8")


def test_no_close_buttons():
    assert not re.search(r"<button[^>]*>\s*Close\s*</button>", HTML)


def test_close_buttons_are_crosses():
    for i in ("chipClose", "keysClose", "manClose", "ctxClose", "calClose", "impClose", "updClose", "runClose",
              "offClose", "klClose", "dclose", "stuckClose"):
        assert f'<button id="{i}" class="xclose" title="Close (Esc)" aria-label="Close">✕</button>' in HTML, i
    assert "dialog>.dlg{position:relative}.dhead:has(.xclose){padding-right:64px}" in HTML
