"""SERVICE: EXIF Metadata – camera, date, GPS + Google Map, software, hashes. Runs locally (no API needed)."""
import hashlib, io, sys, time
from PIL import Image, ExifTags
from .base import item, report, nice

ID, NAME, ICON, COLOR = "exif", "EXIF Metadata", "📍", "--teal2"
DESC = "See everything hidden inside a photo: camera, date, GPS location on a map, editing software and file fingerprints."


class _F:  # tiny stand-in so the UI can list the features
    def __init__(self, key, label, desc): self.key, self.label, self.desc = key, label, desc


FEATURES = [
    _F("camera", "Camera & Device", "Phone or camera that took the photo"),
    _F("time", "Date & Time", "When the photo was taken"),
    _F("gps", "GPS Location & Map", "Where the photo was taken, shown on Google Maps"),
    _F("software", "Editing Software", "Programs that touched the file"),
    _F("details", "Image Details", "Size, format, resolution and color"),
    _F("hash", "File Fingerprints", "MD5, SHA-1 and SHA-256 hashes"),
    _F("raw", "All Raw Tags", "Every metadata tag found in the file"),
]
EDITORS = ("photoshop", "lightroom", "gimp", "canva", "snapseed", "picsart", "facetune", "affinity", "paint.net", "pixelmator")


def _fmt(v):
    if isinstance(v, bytes):
        try:
            return v.decode("utf-8", "ignore").strip("\x00 ")[:120] or None
        except Exception:
            return None
    if isinstance(v, (tuple, list)):
        return ", ".join(str(_fmt(x)) for x in v[:6])
    try:
        f = float(v)
        return str(int(f)) if f == int(f) else str(round(f, 4))
    except Exception:
        return str(v)[:160]


def _deg(dms, ref):
    try:
        d = float(dms[0]) + float(dms[1]) / 60 + float(dms[2]) / 3600
        return -d if ref in ("S", "W") else d
    except Exception:
        return None


def read(data):
    im = Image.open(io.BytesIO(data))
    ex = im.getexif()
    base, sub, gps = {}, {}, {}
    for k, v in ex.items():
        base[ExifTags.TAGS.get(k, str(k))] = v
    try:
        for k, v in ex.get_ifd(0x8769).items():
            sub[ExifTags.TAGS.get(k, str(k))] = v
        for k, v in ex.get_ifd(0x8825).items():
            gps[ExifTags.GPSTAGS.get(k, str(k))] = v
    except Exception:
        pass
    lat = lon = None
    if gps.get("GPSLatitude") and gps.get("GPSLongitude"):
        lat, lon = _deg(gps["GPSLatitude"], gps.get("GPSLatitudeRef")), _deg(gps["GPSLongitude"], gps.get("GPSLongitudeRef"))
    return im, {**base, **sub}, gps, lat, lon


def _facts(src, names):
    return [(nice(n), _fmt(src[n])) for n in names if src.get(n) not in (None, b"", "") and _fmt(src[n])]


def RUN(keys, data, filename, opts):
    t0 = time.time()
    try:
        im, tags, gps, lat, lon = read(data)
    except Exception as e:
        return report(sys.modules[__name__], filename, [dict(item("err", "Could not read the file", str(e)), name="EXIF", desc="")], None, t0)
    out = {}
    cam = _facts(tags, ["Make", "Model", "LensMake", "LensModel", "BodySerialNumber", "FNumber", "ExposureTime", "ISOSpeedRatings", "PhotographicSensitivity", "FocalLength", "Flash", "WhiteBalance"])
    out["camera"] = item("info", ("%s %s" % (_fmt(tags.get("Make")) or "", _fmt(tags.get("Model")) or "")).strip() or "Camera info found", "The device and settings used for this photo.", facts=cam) if cam else \
        item("info", "No camera details", "This image has no camera data. It may be a screenshot, a download from social media or an edited copy where metadata was removed.")
    tm = _facts(tags, ["DateTimeOriginal", "DateTimeDigitized", "DateTime", "OffsetTimeOriginal", "SubsecTimeOriginal"]) + _facts(gps, ["GPSDateStamp", "GPSTimeStamp"])
    out["time"] = item("info", tm[0][1] if tm else "No date found", "Date and time stored by the camera (it can be changed by the owner)." if tm else "No date or time is stored in this image.", facts=tm)
    if lat is not None and lon is not None:
        gf = [("Latitude", "%.6f" % lat), ("Longitude", "%.6f" % lon)] + _facts(gps, ["GPSAltitude", "GPSImgDirection", "GPSSpeed", "GPSMapDatum"])
        out["gps"] = item("info", "Location found", "This photo reveals where it was taken. Share it carefully — anyone can read this.", facts=gf,
                          todo=["Remove the location (GPS) before sharing photos you want to keep private."],
                          map=dict(lat=lat, lon=lon, link="https://www.google.com/maps?q=%.6f,%.6f" % (lat, lon),
                                   embed="https://maps.google.com/maps?q=%.6f,%.6f&z=15&output=embed" % (lat, lon)))
    else:
        out["gps"] = item("ok", "No location stored", "This image has no GPS data, so it does not reveal where it was taken.")
    sw = _facts(tags, ["Software", "ProcessingSoftware", "HostComputer", "Artist", "Copyright", "ImageDescription", "XPAuthor"])
    sname = " ".join(v for _, v in sw).lower()
    ed = next((e for e in EDITORS if e in sname), None)
    out["software"] = item("bad", "Edited with %s" % ed.title(), "An editing program is listed in the file, so the picture may have been changed. Treat it with care.", facts=sw,
                                        todo=["The file says it was edited — ask for the original photo if it matters."]) if ed else \
        (item("info", "Software listed", "Programs or authors written into the file.", facts=sw) if sw else item("ok", "No editing software listed", "Nothing in the metadata says this image was edited."))
    w, h = im.size
    det = [("Format", im.format), ("Size", "%d × %d px" % (w, h)), ("Megapixels", "%.1f MP" % (w * h / 1e6)), ("Color mode", im.mode), ("File size", "%.1f KB" % (len(data) / 1024))]
    if im.info.get("dpi"):
        det.append(("Resolution", "%s dpi" % _fmt(im.info["dpi"])))
    if tags.get("Orientation"):
        det.append(("Orientation", _fmt(tags["Orientation"])))
    det.append(("Color profile", "Embedded (ICC)" if im.info.get("icc_profile") else "None"))
    out["details"] = item("info", "%s · %d × %d" % (im.format, w, h), "Basic technical details of the file.", facts=det)
    out["hash"] = item("info", "File fingerprints", "Unique codes for this exact file. Two files with the same hash are identical.",
                       facts=[("MD5", hashlib.md5(data).hexdigest()), ("SHA-1", hashlib.sha1(data).hexdigest()), ("SHA-256", hashlib.sha256(data).hexdigest())])
    allt = [(nice(k), _fmt(v)) for k, v in {**tags, **{"GPS " + k: v for k, v in gps.items()}}.items() if _fmt(v) and k not in ("MakerNote", "UserComment", "PrintImageMatching")]
    out["raw"] = item("info", "%d tags found" % len(allt) if allt else "No tags", "Every readable metadata tag in this file." if allt else "The file carries no EXIF tags.", facts=allt[:80])
    items = []
    for f in FEATURES:
        if f.key in keys:
            it = out[f.key]
            it.update(name=f.label, desc=f.desc, key=f.key)
            items.append(it)
    return report(sys.modules[__name__], filename, items, None, t0)
