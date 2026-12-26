"""Rule-based English message revision.
Free, bilingual-compatible, and suitable for deployment without an API.
"""
import re


def revisi_en(text, context="umum"):
    if not isinstance(text, str) or not text.strip():
        return text

    hasil = text.strip()
    konteks = (context or "umum").strip().lower()

    # Normalize context aliases
    aliases = {
        "message to lecturer": "dosen",
        "message to supervisor": "atasan",
        "message to client": "klien",
        "message to friend": "teman",
        "general communication": "umum",
    }
    konteks = aliases.get(konteks, konteks)

    formal = konteks in ("dosen", "atasan", "klien")

    # Remove existing greetings to prevent duplicated greetings
    hasil = re.sub(
        r"^(?:dear\s+(?:professor|sir|madam|mr\.?|mrs\.?|ms\.?)|"
        r"hello(?:\s+(?:professor|sir|madam))?|"
        r"hi(?:\s+(?:professor|sir|madam))?|"
        r"hey(?:\s+(?:professor|sir|madam))?)\s*[,.:!]?\s*",
        "",
        hasil,
        flags=re.IGNORECASE
    )

    # Remove an existing closing to prevent duplication
    hasil = re.sub(
        r"\s*(?:thank you(?:\s+for your time)?|thanks)"
        r"[.!]*$",
        "",
        hasil,
        flags=re.IGNORECASE
    ).strip()

    # Improve common expressions
    replacements = [
        (
            r"\bi need to talk to you\b",
            "I would like to discuss something with you"
        ),
        (
            r"\bi want to talk to you\b",
            "I would like to speak with you"
        ),
        (
            r"\bmay i know\b", 
            "Could you please let me know"),
        (
            r"\bare you free today\b",
            "would you be available today"
        ),
        (
            r"\bare you free\b",
            "would you be available"
        ),
        (
            r"\bcan you help me\b",
            "could you please help me"
        ),
        (
            r"\bi want to ask\b",
            "I would like to ask"
        ),
        (
            r"\byou must\b",
            "please"
        ),
        (
            r"\bASAP\b",
            "as soon as possible"
        ),
    ]

    for pattern, replacement in replacements:
        hasil = re.sub(
            pattern,
            replacement,
            hasil,
            flags=re.IGNORECASE
        )

    # Formal vocabulary adjustments
    if formal:
        informal_words = {
            r"\bgonna\b": "going to",
            r"\bwanna\b": "want to",
            r"\bgotta\b": "have to",
            r"\bu\b": "you",
            r"\bpls\b": "please",
            r"\bthx\b": "thank you",
        }

        for pattern, replacement in informal_words.items():
            hasil = re.sub(
                pattern,
                replacement,
                hasil,
                flags=re.IGNORECASE
            )
    # Normalize spacing and punctuation
    hasil = re.sub(r"\s+", " ", hasil).strip()
    hasil = re.sub(r"\s+([,.?!])", r"\1", hasil)

    # Capitalize the first letter of every sentence
    hasil = re.sub(
        r"(^|(?<=[.!?])\s+)([a-z])",
        lambda m: m.group(1) + m.group(2).upper(),
        hasil
    )

    # Add one appropriate greeting and closing
    if formal:
        if konteks == "dosen":
            greeting = "Hello, Professor."
        elif konteks == "atasan":
            greeting = "Hello."
        else:
            greeting = "Hello."

        if hasil:
            hasil = f"{greeting} {hasil}"
        else:
            hasil = greeting

        if not re.search(r"[.!?]$", hasil):
            hasil += "."

        hasil += " Thank you for your time."

    return hasil