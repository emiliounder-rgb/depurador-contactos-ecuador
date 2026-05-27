from __future__ import annotations

import re
import unicodedata
from typing import Any


EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
LETTER_PATTERN = re.compile(r"[A-Za-z]")


def clean_name(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and str(value) == "nan":
        return ""

    text = str(value).strip()
    if text.lower() in {"nan", "none", "null"}:
        return ""

    text = re.sub(r"\s+", " ", text)
    return text.upper()


def normalize_header(value: Any) -> str:
    text = "" if value is None else str(value)
    text = unicodedata.normalize("NFKD", text)
    text = "".join(char for char in text if not unicodedata.combining(char))
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def normalize_ecuador_mobile(value: Any) -> tuple[str | None, str | None]:
    """Return normalized +5939XXXXXXXX phone or an exclusion reason."""
    if value is None:
        return None, "numero vacio"

    original = str(value).strip()
    if not original or original.lower() in {"nan", "none", "null"}:
        return None, "numero vacio"
    if re.fullmatch(r"\d+\.0", original):
        original = original[:-2]

    if EMAIL_PATTERN.match(original) or "@" in original:
        return None, "contiene correo"

    if LETTER_PATTERN.search(original):
        return None, "contiene letras"

    text = original.replace("\u00a0", " ")
    text = re.sub(r"[\s().-]+", "", text)

    if text.startswith("00"):
        text = "+" + text[2:]

    if text.count("+") > 1 or ("+" in text and not text.startswith("+")):
        return None, "formato internacional invalido"

    if text.startswith("+"):
        digits = text[1:]
    else:
        digits = text

    if not digits.isdigit():
        return None, "contiene caracteres invalidos"

    if text.startswith("+") and not digits.startswith("593"):
        return None, "numero extranjero"

    if digits.startswith("593"):
        national = digits[3:]
    elif digits.startswith("0"):
        national = digits[1:]
    else:
        national = digits

    if len(national) < 9:
        return None, "numero incompleto"
    if len(national) > 9:
        return None, "numero demasiado largo"
    if not national.startswith("9"):
        return None, "no es celular ecuatoriano"

    return f"+593{national}", None
