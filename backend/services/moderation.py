"""SERVICE: Moderation – unsafe / restricted content in images."""
from .base import Feature, risk, texty, info_facts

ID, NAME, ICON, COLOR = "moderation", "Moderation", "🛡️", "--c1"
DESC = "Check an image for unsafe or restricted content."


def R(key, label, desc, models, keys, ok, bad, **kw):
    return Feature(key, label, desc, tuple(models), lambda resp: risk(resp, keys, ok, bad, **kw))


FEATURES = [
    R("nudity", "Nudity & Suggestive", "Explicit nudity, sexual content or suggestive poses", ["nudity-2.1"], ["nudity"],
      "No nudity found", "Sensitive content found", ignore=("suggestive", "mildly_suggestive")),
    R("gore", "Gore & Disgusting", "Blood, wounds, injuries or disturbing scenes", ["gore-2.0"], ["gore"], "No gore found", "Graphic content found"),
    R("weapons", "Weapons", "Firearms and threatening knives", ["weapon"], ["weapon"], "No weapons found", "Weapon found", ignore=("firearm_toy",)),
    R("violence", "Violence", "Fights, assaults and violent acts", ["violence"], ["violence"], "No violence found", "Violence found"),
    R("drugs", "Recreational & Medical Drugs", "Drugs, pills and drug equipment", ["recreational_drug", "medical"], ["recreational_drug", "medical"], "No drugs found", "Drug-related content found"),
    R("alcohol", "Alcohol", "Alcoholic drinks and drinking scenes", ["alcohol"], ["alcohol"], "No alcohol found", "Alcohol found"),
    R("hate", "Hate & Offensive", "Hate symbols, offensive flags and gestures", ["offensive-2.0"], ["offensive"], "No offensive symbols found", "Offensive content found"),
    R("gambling", "Gambling", "Casinos, slot machines and betting", ["gambling"], ["gambling"], "No gambling found", "Gambling found"),
    R("tobacco", "Smoking & Tobacco", "Cigarettes, cigars and tobacco products", ["tobacco"], ["tobacco"], "No tobacco found", "Tobacco found"),
    R("money", "Money & Cash", "Banknotes and displays of cash", ["money"], ["money"], "No cash found", "Cash found"),
    R("selfharm", "Self-harm", "Self-inflicted injuries", ["self-harm"], ["self-harm"], "No self-harm found", "Self-harm content found"),
    R("destruction", "Destruction & Fires", "Fires, explosions and destroyed buildings", ["destruction"], ["destruction"], "No destruction found", "Destruction or fire found"),
    R("military", "Military Scenes", "Soldiers, military vehicles and combat", ["military"], ["military"], "No military scene found", "Military scene found"),
    Feature("text", "Text in Image Moderation", "Unsafe or offensive words written in the image", ("text-content",),
            texty(["text"], "No unsafe text found", "Unsafe text found")),
    Feature("embedded", "Embedded Text & Watermarks", "Overlaid text, captions and watermarks", ("text",),
            info_facts(["text"], "Text layer checked", "Shows whether the image has overlaid (artificial) or natural text.")),
    Feature("qr", "QR Code Moderation", "QR codes and where they lead", ("qr-content",), texty(["qr"], "No QR code issue found", "QR code needs a look", "any QR code in this image")),
    Feature("url", "URL/Link Moderation", "Web links visible in the image", ("text-content", "qr-content"),
            texty(["text", "qr"], "No links found", "Links found", "the links in this image")),
]
