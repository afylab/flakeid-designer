"""(2026-11-27) After an update: "Close the window and reopen the designer" (the restart in place did not work)."""
from pathlib import Path

HTML = (Path(__file__).resolve().parents[2] / "flakeid_designer" / "index.html").read_text(encoding="utf-8")


def test_no_restart():
    assert 'fetch("/api/update/restart"' not in HTML and "Restarting the designer" not in HTML
    assert 'id="updReopen" role="alert">Close the window and reopen the designer</div>' in HTML
    assert "Then close the window and reopen the designer." in HTML


def test_reopen_bright_left():
    """(2026-12-02) The message after an update is bright green; (2026-12-08) at the normal text size, not bold, on the
    left of the Update window."""
    css = HTML.split("#updReopen{", 1)[1].split("}", 1)[0]
    assert "font-size:inherit" in css and "font-weight:400" in css and "text-align:left" in css and "margin:12px 0 4px" in css
    assert 'role="alert">Close the window and reopen the designer</div>' in HTML
    assert "background:#18b45b" in css and "color:#fff" in css
    assert '$("updReopen").scrollIntoView({block:"center"})' in HTML
