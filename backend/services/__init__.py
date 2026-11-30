"""Registry of services. To add a new service: create a file here and add it to ORDER."""
from . import moderation, ai_detection, people, image_analysis, exif_metadata

ORDER = [moderation, ai_detection, people, image_analysis, exif_metadata]
BY_ID = {s.ID: s for s in ORDER}
NEEDS_API = {s.ID: s is not exif_metadata for s in ORDER}


def get(sid):
    return BY_ID.get(sid)
