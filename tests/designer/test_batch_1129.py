"""(2026-11-29b) Undoing a pick-up (its pictures placed by the person), steps / final pictures from a folder used in
place, the Planned outline off in Fabrication, the design's layer outlines invalid in the KLayout export, and the flake
outline continued with the 10x outline beyond the 100x pictures.
python3 -m pytest tests/designer/test_batch_1129.py -q"""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from flakeid_designer import stackdir as SD  # noqa: E402
from flakeid_designer import marks_to_klayout as MK  # noqa: E402
from test_server import server  # noqa: E402,F401

HTML = (ROOT / "flakeid_designer" / "index.html").read_text(encoding="utf-8")


# ---------------------------------------------------------------- 5: outline beyond the 100x pictures
def test_outline_continued_beyond_the_picture():
    import make_catalog_100x as MC
    # a 200 x 100 px flake at (20, 20) (src px); the picture covers x < 140 only: the 100x outline stops at its edge
    pic = [20, 20, 139, 20, 139, 120, 20, 120]
    p10 = [np.array([[20, 20], [220, 20], [220, 120], [20, 120]], float)]
    out, add = MC.outline_beyond([v + 0.5 for v in pic], p10, None, (140, 160), 0, 0, 1.0)
    P = np.array(out).reshape(-1, 2)
    assert add > 0 and P[:, 0].max() > 215 and P[:, 0].min() < 22           # (the whole flake)
    # all of it inside the picture: unchanged
    out2, add2 = MC.outline_beyond([v + 0.5 for v in pic], p10, None, (300, 160), 0, 0, 1.0)
    assert add2 == 0 and out2 == [v + 0.5 for v in pic]
    # a mosaic's covered area (cov) instead of the picture: the same, at the cut-out's scale (k = 0.5)
    cov = np.zeros((160, 300), bool)
    cov[:, :140] = True
    out3, add3 = MC.outline_beyond([round(v * 0.5 + 0.5, 1) for v in pic], p10, cov, (300, 160), 0, 0, 0.5)
    assert add3 > 0 and np.array(out3).reshape(-1, 2)[:, 0].max() > 107


# ---------------------------------------------------------------- 4: KLayout
def test_design_outlines_start_invalid():
    props = "".join(MK.own_props([(MK.LAYER_DESIGN, 0, "design 1", "#ff0000"), (MK.LAYER_CONTACT, 0, "shorts", "#00ff00")]))
    a, b = props.split("</properties>")[:2]
    assert "<valid>false</valid>" in a and "<valid>true</valid>" in b


# ---------------------------------------------------------------- 2: folders used in place
def test_objective_from_names():
    assert SD.objective_of("DQD12_tgetch_100x.jpg") == "100x"
    assert SD.objective_of("DQD12_tgetch_!00x.jpg") == "100x"
    assert SD.objective_of("final_stack_100x_2.jpg") == "100x"
    assert SD.objective_of("contacts_5x.jpg") == "5x"
    assert SD.objective_of("TMP8460.jpg") is None


def _stack(tmp_path):
    from PIL import Image
    dev = tmp_path / "DQD99"
    (dev / "tgetch").mkdir(parents=True)
    (dev / "02_slide").mkdir()
    (dev / "02_slide" / "step.json").write_text(json.dumps(dict(name="slide", taken=2000, photos=[])), encoding="utf-8")
    for o in ("5x", "100x"):
        Image.new("RGB", (64, 48), (90, 60, 120)).save(dev / "tgetch" / f"DQD99_tgetch_{o}.jpg")
    (dev / "DQD99.stack").write_text(json.dumps(dict(format="vdw-stack/1", name="DQD99")), encoding="utf-8")
    F = SD.Folders(lambda: {}, lambda c: None, lambda: "test")
    sid = SD.folder_id(dev)
    F.reg[sid] = (dev, "DQD99.stack")
    return F, sid, dev


def test_step_from_a_folder_in_place(tmp_path, monkeypatch):
    F, sid, dev = _stack(tmp_path)
    monkeypatch.setattr(F, "where", lambda s: F.reg.get(s))
    before = sorted(p.name for p in dev.iterdir())
    st = F.step_from_folder(sid, str(dev / "tgetch"), "", "top gate etch", "test")
    assert st["dir"] == "tgetch" and st["title"] == "tgetch"
    assert sorted(p["objective"] for p in st["photos"]) == ["100x", "5x"]
    assert {p["um_per_px"] for p in st["photos"]} == {SD.UM_PER_PX["5x"], SD.UM_PER_PX["100x"]}
    assert all(p["w"] == 64 and p["url"].startswith(f"/stackfile/{sid}/tgetch/") for p in st["photos"])
    assert sorted(p.name for p in dev.iterdir()) == before                      # (no new folder: nothing copied)
    assert sorted(p.name for p in (dev / "tgetch").iterdir()) == ["DQD99_tgetch_100x.jpg", "DQD99_tgetch_5x.jpg", "step.json"]
    names = [d for _, d in SD.step_dirs(dev)]
    assert set(names) == {"02_slide", "tgetch"}
    # a folder elsewhere: copied into a new NN_ step folder as before
    other = tmp_path / "elsewhere"
    other.mkdir()
    (other / "x_50x.jpg").write_bytes((dev / "tgetch" / "DQD99_tgetch_5x.jpg").read_bytes())
    st2 = F.step_from_folder(sid, str(other), "contacts", "", "test")
    assert st2["dir"].startswith("03_") and (other / "x_50x.jpg").is_file()


def test_final_pictures_from_a_folder(tmp_path, monkeypatch):
    F, sid, dev = _stack(tmp_path)
    monkeypatch.setattr(F, "where", lambda s: F.reg.get(s))
    pics = F.pictures_in(sid, str(dev / "tgetch"))
    assert [p["objective"] for p in pics] == ["100x", "5x"]
    assert all(p["url"].startswith(f"/stackfile/{sid}/tgetch/") for p in pics)
    assert not (dev / "final").exists()                                       # (used in place)


# ---------------------------------------------------------------- 1 and 3: the page
@pytest.fixture()
def page(server):  # noqa: F811
    pw = pytest.importorskip("playwright.sync_api")
    with pw.sync_playwright() as p:
        try:
            b = p.chromium.launch(headless=True)
        except Exception as e:                       # (no browser installed)
            pytest.skip(f"no headless Chromium: {e}")
        pg = b.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("dialog", lambda d: d.accept())
        pg.goto(server["url"] + "/")
        pg.wait_for_function("typeof markPicked==='function'&&typeof loadStack==='function'")
        pg.wait_for_load_state("networkidle")         # (the page's own start-up loads done: they would replace the stack)
        yield pg, errs
        b.close()


SETUP = """()=>{["draw","renderAll","computeOverlap","computeContacts","fit","setSimg","saveLocal","renderSteps","updateConfirmButtons","setDecision"].forEach(f=>window[f]=()=>{});
  $("bSave").onclick=async()=>{};
  const tids=["r:c-f0001.a","r:c-f0002.a","r:c-f0003.a"];tids.forEach(t=>TR[t]={t:{id:t,t:t},f:{id:t,terraces:[]}});
  const L=(u,t)=>({uid:u,tid:t,x:0,y:0,rot:0,mirror:false,color:"#3fa3e0",opacity:0.8,showImg:true,showOutline:true,inOverlap:true});
  const ph=(n,l)=>({url:"/stackfile/x/01_stacking/p"+n+".jpg",at:1000+n,layer:l,w:10,h:10});
  // pick-up order: bot (1), mid (2), top (3: marked one layer too early, one picture taken under it)
  const s={format:"vdw-stack/1",name:"DQD99",status:"stacking",plan:{layers:[L("top",tids[0]),L("mid",tids[1]),L("bot",tids[2])]},current:{},updated:1,
    steps:[{id:"s1",kind:"pickup",layer_uid:"bot",layer_uids:["bot"],at:1,photos:[ph(1,1)],poses:{bot:{}},confirmed:true},
           {id:"s2",kind:"pickup",layer_uid:"mid",layer_uids:["mid"],at:2,photos:[ph(2,2)],poses:{bot:{},mid:{}},confirmed:true},
           {id:"s3",kind:"pickup",layer_uid:"top",layer_uids:["top"],at:3,photos:[ph(3,3)],poses:{bot:{},mid:{},top:{}},confirmed:false}],
    final:{images:[],poses:{},shapes:{}}};
  loadStack("t-un",s,true);return layers.map(L=>[L.uid,!!L.picked])}"""


def test_undo_pickup_asks_where_its_pictures_go(page):
    pg, errs = page
    assert pg.evaluate(SETUP) == [["top", True], ["mid", True], ["bot", True]]
    pg.evaluate("()=>{window._p=markPicked([layerOfUid('top')],false)}")
    pg.wait_for_selector("#unpickDlg[open]")
    opts = pg.eval_on_selector("select[data-uph='0']", "s=>[...s.options].map(o=>o.value)")
    assert opts == ["next", "s:s1", "s:s2", "event", "off"]
    pg.select_option("select[data-uph='0']", "next")
    pg.click("#unpickOk")
    got = pg.evaluate("""async()=>{await window._p;return {steps:STACK.steps.map(s=>s.id),carry:(STACK.carry_photos||[]).map(p=>p.url),
      top:!!layerOfUid('top').picked,topPhotos:(layerOfUid('top').photos||[]).length,poses:STACK.steps.map(s=>Object.keys(s.poses||{}).sort().join())}}""")
    assert got == dict(steps=["s1", "s2"], carry=["/stackfile/x/01_stacking/p3.jpg"], top=False, topPhotos=0, poses=["bot", "bot,mid"])
    # the next pick-up takes the picture
    got = pg.evaluate("""()=>{const st=newPickupStep([layerOfUid('top')]);return {photos:st.photos.map(p=>[p.url,p.layer]),carry:STACK.carry_photos||null,
      layer:(layerOfUid('top').photos||[]).map(p=>p.url)}}""")
    assert got == dict(photos=[["/stackfile/x/01_stacking/p3.jpg", 3]], carry=None, layer=["/stackfile/x/01_stacking/p3.jpg"])
    assert not errs, errs


def test_undo_pickup_cancel_changes_nothing(page):
    pg, errs = page
    pg.evaluate(SETUP)
    pg.evaluate("()=>{window._p=markPicked([layerOfUid('top')],false)}")
    pg.wait_for_selector("#unpickDlg[open]")
    pg.click("#unpickNo")
    got = pg.evaluate("async()=>{await window._p;return {steps:STACK.steps.map(s=>s.id),top:!!layerOfUid('top').picked}}")
    assert got == dict(steps=["s1", "s2", "s3"], top=True)
    # the picture to an existing step instead
    pg.evaluate("()=>{window._p=markPicked([layerOfUid('top')],false)}")
    pg.wait_for_selector("#unpickDlg[open]")
    pg.select_option("select[data-uph='0']", "s:s2")
    pg.click("#unpickOk")
    got = pg.evaluate("async()=>{await window._p;return STACK.steps.map(s=>[s.id,s.photos.map(p=>p.url.split('/').pop()+':'+p.layer).join()])}")
    assert got == [["s1", "p1.jpg:1"], ["s2", "p2.jpg:2,p3.jpg:2"]]
    assert not errs, errs


def test_planned_outline_off_in_fabrication(page):
    pg, errs = page
    got = pg.evaluate("""()=>{const r=[];["stack","finalize","stack"].forEach(v=>{enterView(v);r.push([v,showPlanned,$("bPlanned").getAttribute("aria-pressed")])});
      enterView("finalize");$("bPlanned").click();r.push(["finalize on",showPlanned]);enterView("stack");enterView("finalize");r.push(["finalize again",showPlanned]);return r}""")
    assert got == [["stack", True, "true"], ["finalize", False, "false"], ["stack", True, "true"],
                   ["finalize on", True], ["finalize again", True]]
    assert not errs, errs


# ---------------------------------------------------------------- 5a: high-contrast terrace mosaics
def test_mosaic_c8():
    from flakeid import hundred as H
    tc = [600.0, 2400.0, 1600.0]
    img = np.ones((40, 80, 3), np.float32) * np.array(tc, np.float32)
    img[:, 40:] *= 1.04                                  # (a step of +4 % on the second field)
    w = np.ones((40, 80), np.float32)
    w[:, 75:] = 0                                        # (not covered)
    c8 = H.mosaic_c8(img, w, tc)
    assert abs(int(c8[20, 10, 0]) - 128) <= 2 and c8[20, 60, 0] > 180 and (c8[:, 76:] == 0).all()


def test_whole_terrace_high_contrast_url():
    assert 'function mosRef(f){return IMG.mosC8&&f.img_mos_c8?f.img_mos_c8:(f.img_mos_look||f.img_mos)}' in HTML
    assert 'img_mos_c8:f.img_mos_c8?ref(f.img_mos_c8):null' in HTML
    assert '("img_mos_c8", "mosc8")' in (ROOT / "flakeid_designer" / "offline.py").read_text(encoding="utf-8")


def test_whole_terrace_high_contrast_toggle(page):
    pg, errs = page
    got = pg.evaluate("""()=>{const f={img_mos:"m.jpg",img_mos_look:"ml.jpg",img_mos_c8:"mc.jpg"};IMG.f=f;IMG.mode="mos";IMG.mosC8=false;
      window.showImg=()=>{};const r=[mosRef(f)];$("imgC8").onclick();r.push(mosRef(f),IMG.mode);$("imgC8").onclick();r.push(mosRef(f));
      IMG.mosC8=true;r.push(mosRef({img_mos:"m2.jpg"}));return r}""")
    assert got == ["ml.jpg", "mc.jpg", "mos", "ml.jpg", "m2.jpg"]
    assert not errs, errs
