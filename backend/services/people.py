"""SERVICE: People & Identity – faces, age group, people count, liveness."""
from .base import Feature, item, find, pairs, pct, level, unexpected, ADVICE

ID, NAME, ICON, COLOR = "people", "People & Identity", "🧑", "--c2"
DESC = "Faces, age group, people count and live-face checks."
SKIP = ("x1", "y1", "x2", "y2", "x3", "y3", "x4", "y4", "features")


def _faces(resp):
    return resp.get("faces") if isinstance(resp.get("faces"), list) else []


def face_facts(resp, limit=18):
    out = []
    for i, f in enumerate(_faces(resp)[:3], 1):
        for k, v in pairs(f.get("attributes", f), skip=SKIP, yesno=True):
            out.append(("Face %d · %s" % (i, k), v))
    return out[:limit]


def face_analysis(resp):
    n = len(_faces(resp))
    if not n:
        return item("info", "No face found", "No human face is visible in this image.", faces=0)
    return item("info", "%d face%s found" % (n, "s" if n > 1 else ""),
                "The details below describe how clear each face is (quality, angle, sunglasses, covering).", facts=face_facts(resp), faces=n)


def age(resp):
    n = len(_faces(resp))
    if not n:
        return item("info", "No face found", "Age can only be estimated when a face is visible.", faces=0)
    minor = find(resp, "minor")
    if minor is not None and minor >= .5:
        return item("bad", "Likely a minor (under 18)", "The model is %d%% sure (%s confidence) that a person under 18 is shown. %s" % (pct(minor), level(minor), ADVICE),
                    facts=face_facts(resp), faces=n)
    return item("ok", "Adults only", "Everyone shown appears to be an adult (18+).", facts=face_facts(resp), faces=n)


def presence(resp):
    n = len(_faces(resp))
    if not n:
        return item("info", "No face found", "There is no face to check.", faces=0)
    keep = [(k, v) for k, v in face_facts(resp, 60) if any(w in k.lower() for w in ("presence", "real", "artificial", "screen", "depict", "live"))]
    return item("info", "%d face%s checked" % (n, "" if n == 1 else "s"),
                "We checked whether each face belongs to a real person in the scene (not a photo of a photo).", facts=keep[:6], faces=n)


def _class_dict(obj):
    """find the dict that holds the classes 0,1,2,3,4,5+ (any depth)."""
    if isinstance(obj, dict):
        keys = {str(k) for k in obj}
        if len(keys & {"0", "1", "2", "3", "4", "5", "5+"}) >= 3:
            return obj
        for v in obj.values():
            r = _class_dict(v)
            if r:
                return r
    elif isinstance(obj, list):
        for v in obj:
            r = _class_dict(v)
            if r:
                return r
    return None


def counting(resp):
    cd = _class_dict({k: v for k, v in resp.items() if k not in ("status", "request", "media")})
    if cd:
        best = max(((str(k), v) for k, v in cd.items() if isinstance(v, (int, float))), key=lambda x: x[1])
        label = {"0": "No people found", "1": "1 person found", "5": "5 or more people", "5+": "5 or more people"}.get(best[0], "%s people found" % best[0])
        cls = sorted(((("%s person" % k) if str(k) == "1" else ("%s people" % k), v) for k, v in cd.items() if isinstance(v, (int, float)) and v >= .01), key=lambda x: -x[1])[:3]
        return item("info", label, "The model counted the people visible in the whole scene (not only faces), with %d%% confidence." % pct(best[1]), classes=cls)
    p, n = resp.get("people"), None
    if isinstance(p, (int, float)) and not isinstance(p, bool): n = int(p)
    elif isinstance(p, list): n = len(p)
    elif isinstance(p, dict): n = next((int(p[k]) for k in ("count", "number", "total") if isinstance(p.get(k), (int, float))), None)
    if n is None:
        return unexpected(resp)
    return item("info", "%d %s found" % (n, "person" if n == 1 else "people"), "Counted from the whole scene, not only faces.")


FEATURES = [
    Feature("faces", "Face Analysis", "Faces found and how clear they are", ("face-analysis",), face_analysis),
    Feature("age", "Age Estimation", "Age group of the people shown", ("face-age",), age),
    Feature("presence", "In-scene Presence", "Is the person really there?", ("face-presence", "face-analysis"), presence),
    Feature("count", "People Counting", "How many people are in the picture", ("people-counting",), counting),
]
