"""Shared building blocks for every service.

A service = a file in this folder with: ID, NAME, ICON, COLOR, DESC and FEATURES (a list of Feature).
Each Feature knows which Sightengine model(s) it needs and how to turn the API answer into a
plain-language "item" (title + explanation + details). Add or change a feature by editing ONE file.
"""
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Callable, Optional, Tuple
from .. import sightengine_client as se

META = {"status", "request", "media"}
ADVICE = "Please review this image before you use or share it."
ICON = dict(nudity="🔞", gore="🩸", weapons="🔫", violence="👊", drugs="💊", alcohol="🍺", hate="⚠️", gambling="🎰", tobacco="🚬",
            money="💵", selfharm="🆘", destruction="🔥", military="🪖", religious="🛐", text="🔤", embedded="🏷️", qr="🔳", url="🔗",
            genai="🤖", deepfake="🎭", faces="🙂", age="🎂", presence="🧍", count="👥", liveness="🧬", dup="🧬", disallow="🚫",
            spam="📨", ocr="🔤", type="🖼️", quality="✨", recapture="📱", props="🎚️", colors="🎨", camera="📷", time="🕒",
            gps="📍", software="🛠", details="📐", hash="🔑", raw="📄")


@dataclass
class Feature:
    key: str
    label: str
    desc: str
    models: Tuple[str, ...] = ()
    parse: Optional[Callable] = None     # parse(api_response) -> item
    custom: Optional[Callable] = None    # custom(data, filename, opts) -> item  (own API calls)


# ---------- tiny helpers ----------
def num(v): return isinstance(v, (int, float)) and not isinstance(v, bool)
def pct(p): return int(round(p * 100))
def nice(k): return str(k).replace("_", " ").replace("-", " ").strip().capitalize()
def level(p): return "Very low" if p < .2 else "Low" if p < .5 else "Medium" if p < .8 else "High"


def item(kind, title, text="", classes=None, facts=None, swatches=None, **kw):
    d = dict(kind=kind, title=title, text=text, classes=classes or [], facts=facts or [], swatches=swatches or [])
    d.update(kw)
    return d


def find(obj, key):
    """first numeric value stored under `key`, anywhere inside obj."""
    if isinstance(obj, dict):
        if num(obj.get(key)):
            return obj[key]
        for v in obj.values():
            r = find(v, key)
            if r is not None:
                return r
    elif isinstance(obj, list):
        for v in obj:
            r = find(v, key)
            if r is not None:
                return r
    return None


def collect(obj, key, out=None):
    """every value stored under `key` (any depth)."""
    out = [] if out is None else out
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == key:
                out.append(v)
            collect(v, key, out)
    elif isinstance(obj, list):
        for v in obj:
            collect(v, key, out)
    return out


def pairs(obj, skip=(), prefix="", depth=0, yesno=False):
    """flatten an API object into [(label, readable value)].
    A group of 0-1 scores (e.g. quality: low/medium/perfect) becomes ONE line with the winner."""
    out = []
    if isinstance(obj, dict):
        items = [(k, v) for k, v in obj.items() if k not in skip and k not in META]
        if prefix and len(items) >= 2 and all(num(v) and 0 <= v <= 1 for _, v in items):
            k, v = max(items, key=lambda x: x[1])
            name = {"true": "Yes", "false": "No"}.get(str(k).lower(), nice(k))
            return [(prefix, "%s (%d%%)" % (name, pct(v)))]
        for k, v in items:
            lab = (prefix + " · " if prefix else "") + nice(k)
            out += pairs(v, skip, lab, depth + 1, yesno) if isinstance(v, (dict, list)) and depth < 3 else [(lab, _val(v, yesno))]
    elif isinstance(obj, list):
        for i, v in enumerate(obj[:8], 1):
            lab = prefix + (" #%d" % i if len(obj) > 1 else "")
            out += pairs(v, skip, lab, depth + 1, yesno) if isinstance(v, (dict, list)) else [(lab, _val(v, yesno))]
    return [p for p in out if p[1] not in ("", None)]


def _val(v, yesno=False):
    if isinstance(v, bool): return "Yes" if v else "No"
    if num(v):
        if 0 <= v <= 1:
            return ("Yes (%d%%)" % pct(v) if v >= .5 else "No (%d%%)" % pct(v)) if yesno else "%d%%" % pct(v)
        return str(round(v, 3))
    return str(v)[:200]


def from_error(e):
    """plan limits are not 'errors' – show them calmly."""
    m = str(e).lower()
    if any(w in m for w in ("free plan", "restricted", "upgrade", "paid plan", "not available on")):
        return item("na", "Not on your plan", "This check is not included in your current Sightengine plan. "
                    "Upgrade at sightengine.com/pricing to use it. The other checks are not affected.")
    return item("err", "This check could not run", se.friendly(e))


def unexpected(resp):
    return item("info", "Result received", "The service answered, but in a format this page does not recognise yet. "
                "The admin can see the exact answer in Admin Panel → All scans.")


# ---------- generic "is it risky?" parser ----------
def risk(resp, keys, ok_title, bad_title, thr=.5, ignore=(), top=4):
    main, cls = None, {}
    for key in keys:
        obj = resp.get(key)
        if not isinstance(obj, dict):
            continue
        sub = obj["classes"] if isinstance(obj.get("classes"), dict) else {k: v for k, v in obj.items() if k not in ("prob", "none")}
        for k, v in sub.items():
            if num(v) and 0 <= v <= 1:
                cls[nice(k)] = max(v, cls.get(nice(k), 0))
        scored = [v for k, v in sub.items() if num(v) and k not in ignore]
        cand = obj["prob"] if num(obj.get("prob")) else (max(scored) if scored else None)
        if cand is not None:
            main = cand if main is None else max(main, cand)
    if main is None:
        return unexpected(resp)
    shown = [(k, v) for k, v in sorted(cls.items(), key=lambda x: -x[1])[:top] if v >= .01] or sorted(cls.items(), key=lambda x: -x[1])[:1]
    P = pct(main)
    if main >= thr:
        why = (" Strongest signal: %s." % shown[0][0]) if shown else ""
        return item("bad", bad_title, "The model is %d%% sure (%s confidence).%s %s" % (P, level(main), why, ADVICE), classes=shown, score=main)
    return item("ok", ok_title, "Nothing found. The highest signal is only %d%% — below the 50%% alert level, so this check passed." % P, classes=shown, score=main)


def lists_in(obj, found=None, skip=()):
    """non-empty lists of values inside obj (e.g. profanity matches, links)."""
    found = {} if found is None else found
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in skip:
                continue
            if isinstance(v, list) and v:
                found[nice(k)] = ", ".join(str(x.get("text") or x.get("match") or x.get("value") or x) if isinstance(x, dict) else str(x) for x in v[:8])
            elif isinstance(v, dict):
                lists_in(v, found, skip)
    return found


def texty(keys, ok_title, bad_title, what="the text of this image"):
    def parse(resp):
        objs = [resp[k] for k in keys if isinstance(resp.get(k), dict)]
        if not objs:
            return unexpected(resp)
        found, facts = {}, []
        for o in objs:
            lists_in(o, found)
            facts += [(k, v) for k, v in pairs(o) if k not in found]
        if found:
            return item("bad", bad_title, "Something worth checking was found in %s. " % what + ADVICE,
                        facts=list(found.items()) + facts[:8])
        return item("ok", ok_title, "No problem found in %s." % what, facts=facts[:8])
    return parse


def info_facts(keys, title, text):
    def parse(resp):
        objs = {k: resp[k] for k in keys if k in resp}
        if not objs:
            return unexpected(resp)
        facts = []
        for o in objs.values():
            facts += pairs(o)
        return item("info", title, text, facts=facts[:16])
    return parse


# ---------- runners ----------
ORDER = {"bad": 0, "info": 1, "ok": 2, "na": 3, "err": 4}


def _custom(f, data, filename, opts):
    try:
        return f.custom(data, filename, opts)
    except se.SightengineError as e:
        return from_error(e)
    except Exception as e:
        return item("err", "Could not read the result", "%s: %s" % (type(e).__name__, e))


def run_api(svc, keys, data, filename, opts):
    """All API calls run IN PARALLEL (one per model group), so a scan takes about as long as the slowest call."""
    t0 = time.time()
    feats = [f for f in svc.FEATURES if f.key in keys]
    groups = sorted({tuple(sorted(f.models)) for f in feats if f.parse and not f.custom})

    def call(models):
        try:
            return models, se.check(data, filename, list(models), timeout=45), None
        except se.SightengineError as e:
            return models, None, e

    got, cust = {}, {}
    with ThreadPoolExecutor(max_workers=8) as ex:
        gf = [ex.submit(call, m) for m in groups]
        cf = {f.key: ex.submit(_custom, f, data, filename, opts) for f in feats if f.custom}
        for fu in gf:
            m, r, e = fu.result()
            got[m] = (r, e)
        for k, fu in cf.items():
            cust[k] = fu.result()
    items = []
    for f in feats:
        if f.custom:
            it = cust[f.key]
        else:
            r, e = got[tuple(sorted(f.models))]
            if e:
                it = from_error(e)
            else:
                try:
                    it = f.parse(r)
                except Exception as ex2:
                    it = item("err", "Could not read the result", "%s: %s" % (type(ex2).__name__, ex2))
        it.update(name=f.label, desc=f.desc, key=f.key)
        items.append(it)
    raw = {",".join(m): r for m, (r, e) in got.items() if r}
    return report(svc, filename, items, raw or None, t0)


def report(svc, filename, items, raw, t0):
    for i in items:
        i.setdefault("icon", ICON.get(i.get("key"), "•"))
        if i.get("score") is None and i["kind"] in ("ok", "bad") and i["classes"]:
            i["score"] = max(p for _, p in i["classes"])
    items.sort(key=lambda i: ORDER.get(i["kind"], 9))
    flagged = [i["name"] for i in items if i["kind"] == "bad"]
    n = len(items)
    done = [i for i in items if i["kind"] in ("ok", "bad", "info")]
    skipped = n - len(done)
    note = (" %d check%s could not run (see the grey/yellow cards)." % (skipped, "" if skipped == 1 else "s")) if skipped else ""
    if flagged:
        ov = dict(kind="warn", title="%d of %d checks need attention" % (len(flagged), n),
                  text="Flagged: " + ", ".join(flagged) + ". Review the red items below before you use or share this image." + note)
    elif not done:
        ov = dict(kind="err" if any(i["kind"] == "err" for i in items) else "info", title="Nothing could be checked",
                  text="None of the selected checks could run. Read the message on each card — often it is a plan limit or a missing setting.")
    elif any(i["kind"] == "ok" for i in items):
        ov = dict(kind="ok", title="Looks good — nothing flagged", text="None of the %d checks that ran found a problem in this image." % len(done) + note)
    else:
        ov = dict(kind="info", title="Analysis complete", text="Here is what we found in your image, explained in plain words." + note)
    scored = [i["score"] for i in items if i["kind"] in ("ok", "bad") and i.get("score") is not None]
    if scored:
        v = pct(max(scored))
        ring = dict(mode="risk", v=v, label="highest risk signal", tone=("bad" if v >= 80 else "warn") if flagged else "ok",
                    verdict="Needs attention" if flagged else "All clear")
    else:
        ring = dict(mode="count", v=len(done), label="findings", tone="info", verdict="Report ready" if done else "Nothing ran")
    todo = []
    for i in items:
        for t in i.get("todo", []):
            if t not in todo:
                todo.append(t)
    if flagged and not todo:
        todo = ["Look at the flagged items yourself before you use or share this image.",
                "If something looks illegal or threatening, do not publish it and consider reporting it."]
    return dict(service=svc.ID, service_name=svc.NAME, filename=filename, results=items, flagged=flagged, checks=n,
                faces=sum(i.get("faces", 0) for i in items), overall=ov, ring=ring, todo=todo[:5],
                ms=int((time.time() - t0) * 1000), raw=raw)


def run_service(svc, keys, data, filename, opts):
    keys = keys or [f.key for f in svc.FEATURES]
    if hasattr(svc, "RUN"):
        return svc.RUN(keys, data, filename, opts)
    return run_api(svc, keys, data, filename, opts)
