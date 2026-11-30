"""Numbers for dashboards. summary(uid) = one user's data; summary(None) = everyone (admin)."""
import json, time
from .db import get_db
from . import services

SEV = {"Nudity & Suggestive": 0, "Gore & Disgusting": 0, "Self-harm": 0, "Weapons": 1, "Violence": 1, "Recreational & Medical Drugs": 1}
AI = ("AI Image Detection", "Deepfake Detection")
DAY = 86400


def ago(t):
    m = int((time.time() - t) / 60)
    if m < 1: return "just now"
    if m < 60: return "%d min ago" % m
    if m < 1440: return "%d hr ago" % (m // 60)
    d = m // 1440
    return "%d day%s ago" % (d, "" if d == 1 else "s")


def summary(uid=None):
    db = get_db()
    q = "SELECT id,user_id,service,filename,created_at,checks,faces,ms,flagged_json FROM scans" + (" WHERE user_id=?" if uid else "") + " ORDER BY id DESC LIMIT 5000"
    rows = [dict(r, flags=json.loads(r["flagged_json"] or "[]")) for r in db.execute(q, (uid,) if uid else ())]
    rows = [r for r in rows if r["service"] in services.BY_ID]
    n = len(rows)
    fl = [r for r in rows if r["flags"]]
    s = dict(n=n, flagged=len(fl), clean=n - len(fl), faces=sum(r["faces"] or 0 for r in rows),
             ai=sum(1 for r in rows if any(f in AI for f in r["flags"])))
    off, by = 0.0, []
    for sv in services.ORDER:
        c = sum(1 for r in rows if r["service"] == sv.ID)
        L = 389.6 * c / n if n else 0
        by.append(dict(id=sv.ID, name=sv.NAME, icon=sv.ICON, col=sv.COLOR, count=c, len=round(L, 1), off=round(off, 1)))
        off += L
    s["by"] = by
    sev, cnt = [0, 0, 0], {}
    for r in rows:
        for f in r["flags"]:
            sev[SEV.get(f, 2)] += 1
            cnt[f] = cnt.get(f, 0) + 1
    s["sev"] = sev
    top = sorted(cnt.items(), key=lambda x: -x[1])[:5]
    mx = top[0][1] if top else 1
    s["top"] = [(k, v, round(v / mx * 100)) for k, v in top]
    now = time.time()
    midnight = now - (now % DAY)
    week = []
    for i in range(6, -1, -1):
        a = midnight - i * DAY
        c = sum(1 for r in rows if a <= r["created_at"] < a + DAY)
        week.append([time.strftime("%a", time.localtime(a + 3600)), c])
    wm = max([w[1] for w in week] + [1])
    s["week"] = [(d, c, max(4, round(c / wm * 100))) for d, c in week]
    today = [r for r in rows if now - r["created_at"] < DAY]
    s["today"], s["today_flag"] = len(today), sum(1 for r in today if r["flags"])
    s["last"] = ago(rows[0]["created_at"]) if rows else "—"
    s["avg"] = "%.1fs" % (sum(r["ms"] or 0 for r in rows[:8]) / min(8, n) / 1000) if n else "—"
    s["recent"] = [dict(r, ago=ago(r["created_at"]), icon=services.BY_ID[r["service"]].ICON if r["service"] in services.BY_ID else "🖼️") for r in rows[:4]]
    s["feed"] = [dict(r, hm=time.strftime("%H:%M", time.localtime(r["created_at"])), sname=services.BY_ID[r["service"]].NAME) for r in rows[:8] if r["service"] in services.BY_ID]
    return s
