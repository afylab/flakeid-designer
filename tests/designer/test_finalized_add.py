"""(2026-11-29a) Adding a flake to a stack that is already assembled asks first.

On 2026-11-23 the flakes for a new device (DQD13) went into finished DQD11 because it was still the open stack in
Plan: a finalized stack now asks every time (Cancel keeps it as it was), a stack being stacked asks once.
python3 -m pytest tests/designer/test_finalized_add.py -q"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from test_server import server  # noqa: E402,F401

HTML = (ROOT / "flakeid_designer" / "index.html").read_text(encoding="utf-8")


def test_add_layer_checks_the_stack():
    assert "if(!(replaceIdx!=null&&layers[replaceIdx])&&!addToStackOk())return;" in HTML
    assert 'if(st==="finalized")return confirm(' in HTML


@pytest.fixture()
def page(server):  # noqa: F811
    pw = pytest.importorskip("playwright.sync_api")
    with pw.sync_playwright() as p:
        try:
            b = p.chromium.launch(headless=True)
        except Exception as e:                       # (no browser installed)
            pytest.skip(f"no headless Chromium: {e}")
        pg = b.new_page()
        errs, asked = [], []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        answer = {"ok": False}

        def dialog(d):
            asked.append(d.message)
            d.accept() if answer["ok"] else d.dismiss()
        pg.on("dialog", dialog)
        pg.goto(server["url"] + "/")
        pg.wait_for_function("typeof addLayer==='function'&&typeof loadStack==='function'")
        yield pg, errs, asked, answer
        b.close()


SETUP = """(status)=>{["draw","renderAll","computeOverlap","computeContacts","fit","setSimg","saveLocal"].forEach(f=>window[f]=()=>{});
  const tids=["r:c-f0001.a","r:c-f0002.a","r:c-f0003.a"];
  tids.forEach(t=>TR[t]={t:{id:t,t:t},f:{id:t,terraces:[]}});
  const lay=[{uid:"top",tid:tids[0],x:0,y:0,rot:0,mirror:false,color:"#3fa3e0",opacity:0.8,showImg:true,showOutline:true,inOverlap:true}];
  const s={format:"vdw-stack/1",name:"DQD99",status,plan:{layers:lay},current:{},updated:1,
    steps:status==="planning"?[]:[{id:"s1",kind:"pickup",layer_uid:"top",layer_uids:["top"],poses:{}}],
    final:status==="finalized"?{images:[{url:"x.jpg",w:10,h:10}],poses:{},shapes:{}}:{images:[],poses:{},shapes:{}}};
  loadStack("t-"+status,s,true);return layers.length}"""


def add(pg, tid):
    return pg.evaluate("(t)=>{try{addLayer(t)}catch(e){}return layers.map(L=>L.tid)}", tid)


def test_finalized_stack_asks_every_time(page):
    pg, errs, asked, answer = page
    assert pg.evaluate(SETUP, "finalized") == 1
    assert pg.evaluate("stackStatus()") == "finalized"
    assert add(pg, "r:c-f0002.a") == ["r:c-f0001.a"]          # Cancel: the stack stays as it was
    assert len(asked) == 1 and "DQD99 is finalized" in asked[0]
    answer["ok"] = True
    assert add(pg, "r:c-f0002.a")[0] == "r:c-f0002.a"         # OK: added on top
    answer["ok"] = False
    assert add(pg, "r:c-f0003.a")[0] == "r:c-f0002.a" and len(asked) == 3   # asked again


def test_stacking_asks_once(page):
    pg, errs, asked, answer = page
    pg.evaluate(SETUP, "stacking")
    assert pg.evaluate("stackStatus()") == "stacking"
    assert add(pg, "r:c-f0002.a") == ["r:c-f0001.a"] and "is being stacked" in asked[0]
    answer["ok"] = True
    assert add(pg, "r:c-f0002.a")[0] == "r:c-f0002.a"
    answer["ok"] = False
    assert add(pg, "r:c-f0003.a")[0] == "r:c-f0003.a" and len(asked) == 2   # not asked again for this stack


def test_planning_does_not_ask(page):
    pg, errs, asked, answer = page
    pg.evaluate(SETUP, "planning")
    assert pg.evaluate("stackStatus()") == "planning"
    assert add(pg, "r:c-f0002.a")[0] == "r:c-f0002.a" and not asked
