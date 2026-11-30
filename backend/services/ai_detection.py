"""SERVICE: AI Content Detection – AI-generated images and deepfakes."""
from .base import Feature, item, find, pct, level, nice, num, unexpected, ADVICE

ID, NAME, ICON, COLOR = "ai", "AI Content Detection", "🤖", "--c3"
DESC = "Find out if an image was made or edited by AI."


def _score(label_bad, label_ok, key, bad_text):
    def parse(resp):
        s = find(resp, key)
        if s is None:
            return unexpected(resp)
        gens = (resp.get("type") or {}).get("ai_generators") or {}
        cls = [(nice(k), v) for k, v in sorted(gens.items(), key=lambda x: -x[1] if num(x[1]) else 0)[:4] if num(v) and v >= .01] if isinstance(gens, dict) else []
        if s >= .5:
            return item("bad", label_bad, "The model is %d%% sure (%s confidence) %s %s" % (pct(s), level(s), bad_text, ADVICE), classes=cls, score=s)
        return item("ok", label_ok, "Only a %d%% chance — far below the 50%% alert level, so this looks genuine." % pct(s), classes=cls, score=s)
    return parse


FEATURES = [
    Feature("genai", "AI Image Detection", "Was this picture created by an AI tool?", ("genai",),
            _score("Likely AI-generated", "Likely a real photo", "ai_generated", "that this image was created or heavily edited by an AI tool (Midjourney, DALL·E, Stable Diffusion…).")),
    Feature("deepfake", "Deepfake Detection", "Has a face been swapped or faked?", ("deepfake",),
            _score("Face looks manipulated", "No face manipulation found", "deepfake", "that a face in this image was swapped or faked.")),
]
