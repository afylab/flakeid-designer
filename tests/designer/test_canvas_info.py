"""(2026-12-08j) The canvas's help (drag, rotate, zoom, pan, keys) is an ⓘ above its top right corner, shown on hover,
instead of a box over the canvas; status messages are the toast only."""
from pathlib import Path

HTML = (Path(__file__).resolve().parents[2] / "flakeid_designer" / "index.html").read_text(encoding="utf-8")


def test_info_icon():
    assert 'id="hint"' not in HTML and '$("hint")' not in HTML
    assert '<span class="cvinfo" id="cvInfo" tabindex="0" role="note"' in HTML and 'data-tip="Drag a flake to move it' in HTML
    assert ".cvinfo:hover::after,.cvinfo:focus::after{content:attr(data-tip);" in HTML
    assert "function status2(t){toast(t);if(" in HTML
