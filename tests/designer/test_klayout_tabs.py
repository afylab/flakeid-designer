"""(2026-11-29) KLayout "Replace in": the pictures go into the exported device's tab of a session with several.
python3 -m pytest tests/designer/test_klayout_tabs.py -q"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from flakeid_designer import marks_to_klayout as MK  # noqa: E402


# ---------------------------------------------------------------- KLayout: a session with several devices' tabs
LYS2 = """<?xml version="1.0" encoding="utf-8"?>
<session>
 <current-view>0</current-view>
 <layout>
  <name>DQD14.gds</name>
  <file-path>/x/DQD14.gds</file-path>
 </layout>
 <layout>
  <name>DQD15.gds</name>
  <file-path>/x/DQD15.gds</file-path>
 </layout>
 <view>
  <title>DQD14 (aligned)</title>
  <cellviews><cellview><layout-ref>DQD14.gds</layout-ref></cellview></cellviews>
  <annotations>
   <annotation>
    <class>img::Object</class>
    <value>DQD14_old.jpg</value>
   </annotation>
  </annotations>
 </view>
 <view>
  <title>DQD15 (aligned)</title>
  <cellviews><cellview><layout-ref>DQD15.gds</layout-ref></cellview></cellviews>
  <annotations>
   <annotation>
    <class>img::Object</class>
    <value>DQD15_old.jpg</value>
   </annotation>
  </annotations>
 </view>
</session>
"""


def test_replace_pictures_in_the_devices_tab(tmp_path, monkeypatch):
    lys = tmp_path / "DQD14.lys"
    lys.write_text(LYS2, encoding="utf-8")
    monkeypatch.setattr(MK, "image_annotations", lambda imgs: ["   <annotation>\n    <class>img::Object</class>\n    <value>NEW</value>\n   </annotation>"])
    _, n = MK.replace_session_pictures(str(lys), [object()], "DQD15")
    t = lys.read_text(encoding="utf-8")
    v14, v15 = t.split("<view>")[1:]
    assert n == 1 and "DQD14_old.jpg" in v14 and "NEW" not in v14 and "NEW" in v15 and "DQD15_old.jpg" not in v15
    # no tab of that device: an error, the session as it was
    before = lys.read_text(encoding="utf-8")
    with pytest.raises(ValueError, match="no tab showing DQD16.gds"):
        MK.replace_session_pictures(str(lys), [object()], "DQD16")
    assert lys.read_text(encoding="utf-8") == before
    # without a device (the command line as before): the session's own tab
    lys.write_text(LYS2, encoding="utf-8")
    MK.replace_session_pictures(str(lys), [object()])
    v14, v15 = lys.read_text(encoding="utf-8").split("<view>")[1:]
    assert "NEW" in v14 and "DQD15_old.jpg" in v15
