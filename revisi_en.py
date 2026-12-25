"""Rule-based English rewrite that follows the communication context."""
import re

PHRASES = [
    (r"don't make excuses[.!]*", "Could you help me understand the situation?"),
    (r"you are useless|you're useless", "I'm having difficulty with this and would appreciate your help"),
    (r"why are you so slow[?!]*", "Could you let me know when this might be ready?"),
    (r"whatever you want", "I'm open to your preference"),
    (r"i(?:'ve| have) told you a hundred times", "as I mentioned earlier"),
    (r"\byou must\b", "could you please"),
    (r"^(send|give|fix|reply|change|call)\b", lambda m: "could you please " + m[1].lower()),
    (r"^when can i (?:meet|see) you", "when would be a convenient time to meet you"),
]
FORMAL = {"dosen": "Professor", "atasan": "Sir/Madam", "klien": "Sir/Madam"}


def revisi_en(text, context="umum"):
    out = text.strip()
    for pattern, new in PHRASES:
        out = re.sub(pattern, new, out, flags=re.IGNORECASE)
    if out.lower().startswith("could you") and out[-1] not in "?":
        out = out.rstrip(".!") + "?"
    out = re.sub(r"!+", ".", out)
    out = out[:1].upper() + out[1:]
    if context in FORMAL and out:
        for short, full in (("gonna", "going to"), ("wanna", "want to"), ("u", "you"), ("pls", "please")):
            out = re.sub(rf"\b{short}\b", full, out, flags=re.IGNORECASE)
        if not re.match(r"(dear|hello|hi\b|good (morning|afternoon|evening))", out, re.IGNORECASE):
            if re.match(r"(When|Could|Can|Would|What|Please)\b", out):
                out = out[0].lower() + out[1:]
            out = f"Dear {FORMAL[context]}, {out}"
        if "thank" not in out.lower():
            out += ("" if out[-1] in ".?" else ".") + " Thank you."
    return out