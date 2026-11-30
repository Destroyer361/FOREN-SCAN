"""SERVICE: Image Analysis & OCR – text, type, quality, recapture, properties, colors."""
from .base import Feature, item, find, collect, pairs, pct, level, nice, num, unexpected, ADVICE

ID, NAME, ICON, COLOR = "analysis", "Image Analysis & OCR", "📊", "--ok"
DESC = "Read text and check the type, quality and colors."


def ocr(resp):
    obj = resp.get("text", resp.get("ocr"))
    words = [s for k in ("content", "text", "value") for s in collect(obj, k) if isinstance(s, str) and s.strip()]
    if not words:
        return item("info", "No text found", "The image has no readable text.")
    txt = " ".join(dict.fromkeys(words))[:600]
    return item("info", "Text found", "Text read from the image:", facts=[("Extracted text", txt), ("Words", len(txt.split()))])


def itype(resp):
    t = resp.get("type") or {}
    p, i = t.get("photo"), t.get("illustration")
    if not (num(p) or num(i)):
        return unexpected(resp)
    photo = (p if num(p) else 1 - i) >= .5
    top = p if photo and num(p) else (1 - i if photo else (i if num(i) else 1 - p))
    return item("info", "Photograph" if photo else "Illustration / artwork",
                "Looks like a real camera photo." if photo else "Looks drawn or computer-made.",
                classes=[(k, v) for k, v in (("Photo", p), ("Illustration", i)) if num(v)])


def quality(resp):
    s = find(resp.get("quality", {}), "score")
    if s is None:
        return unexpected(resp)
    t = "Good quality" if s >= .75 else "Average quality" if s >= .5 else "Low quality"
    return item("info", t, "Quality score %d / 100. %s" % (pct(s), "Sharp and clear." if s >= .75 else "Some blur, noise or poor light may be present."), classes=[("Quality", s)])


def recapture(resp):
    s = find(resp.get("recapture", {}), "score")
    if s is None:
        return unexpected(resp)
    if s >= .5:
        return item("bad", "Photo of a screen or print", "The model is %d%% sure (%s confidence) this is a photo of another picture, not an original capture. %s" % (pct(s), level(s), ADVICE), classes=[("Recapture", s)])
    return item("ok", "Original photo", "Only a %d%% chance of being re-photographed — it looks like a direct capture." % pct(s), classes=[("Recapture", s)])


def _hexes(resp):
    out, seen = [], set()
    for h in collect(resp, "hex"):
        h = str(h)
        h = h if h.startswith("#") else "#" + h
        if h not in seen:
            seen.add(h)
            out.append((h, h.upper()))
    return out[:6]


def props(resp):
    facts = []
    for k in ("sharpness", "brightness", "contrast"):
        v = resp.get(k)
        if num(v):
            facts.append((nice(k), "%s (%d%%)" % ("Low" if v < .35 else "Normal" if v < .7 else "High", pct(v))))
    if not facts and not _hexes(resp):
        return unexpected(resp)
    return item("info", "Details read", "Basic technical details of the image.", facts=facts, swatches=_hexes(resp))


def colors(resp):
    sw = _hexes(resp)
    if not sw:
        return unexpected(resp)
    return item("info", "Main color: %s" % sw[0][1], "The colors that appear most in this image.", swatches=sw)


FEATURES = [
    Feature("ocr", "OCR", "Reads any text written in the image", ("ocr",), ocr),
    Feature("type", "Image Type", "Is it a photo or an illustration?", ("type",), itype),
    Feature("quality", "Image Quality", "How sharp and clear the image is", ("quality",), quality),
    Feature("props", "Image Properties", "Brightness, contrast and sharpness", ("properties",), props),
    Feature("colors", "Color Detection", "The main colors in the image", ("properties",), colors),
]
