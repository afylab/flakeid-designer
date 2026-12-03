"""(2026-11-27) After an update: "Close the window and reopen the designer" (the restart in place did not work)."""
from pathlib import Path

HTML = (Path(__file__).resolve().parents[2] / "flakeid_designer" / "index.html").read_text(encoding="utf-8")


def test_no_restart():
    assert 'fetch("/api/update/restart"' not in HTML and "Restarting the designer" not in HTML
    assert "<b>Close the window and reopen the designer</b>" in HTML
    assert "Then close the window and reopen the designer." in HTML


def test_reopen_large_bright_centred():
    """(2026-12-02) The message after an update is large, bright green and centred in the Update window."""
    css = HTML.split("#updReopen{", 1)[1].split("}", 1)[0]
    assert "font-size:22px" in css and "text-align:center" in css and "margin:14px auto" in css
    assert "background:#18b45b" in css and "color:#fff" in css
    assert '$("updReopen").scrollIntoView({block:"center"})' in HTML
