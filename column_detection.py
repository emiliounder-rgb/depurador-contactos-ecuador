from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd

from .normalization import clean_name, normalize_ecuador_mobile, normalize_header


NAME_KEYWORDS = {
    "nombre": 0.8,
    "nombres": 0.8,
    "apellido": 0.7,
    "apellidos": 0.7,
    "nombre apellido": 1.0,
    "nombre completo": 1.0,
    "cliente": 0.55,
    "inscrito": 0.55,
    "participante": 0.55,
    "estudiante": 0.45,
}

PHONE_KEYWORDS = {
    "telefono": 0.9,
    "celular": 1.0,
    "movil": 1.0,
    "whatsapp": 1.0,
    "numero": 0.65,
    "phone": 0.85,
    "mobile": 0.9,
    "contacto": 0.55,
}


@dataclass(frozen=True)
class ColumnDetection:
    name_column: Any | None
    phone_column: Any | None
    name_confidence: float
    phone_confidence: float


def _header_score(column: Any, keywords: dict[str, float]) -> float:
    header = normalize_header(column)
    score = 0.0
    for keyword, weight in keywords.items():
        if keyword in header:
            score = max(score, weight)
    return score


def _phone_value_score(series: pd.Series) -> float:
    values = series.dropna().astype(str).head(100)
    if values.empty:
        return 0.0
    valid = sum(1 for value in values if normalize_ecuador_mobile(value)[0] is not None)
    return valid / len(values)


def _name_value_score(series: pd.Series) -> float:
    values = series.dropna().astype(str).head(100)
    if values.empty:
        return 0.0

    likely = 0
    for value in values:
        cleaned = clean_name(value)
        if not cleaned:
            continue
        has_alpha = any(char.isalpha() for char in cleaned)
        digit_count = sum(char.isdigit() for char in cleaned)
        word_count = len(cleaned.split())
        if has_alpha and digit_count == 0 and word_count <= 6:
            likely += 1
    return likely / len(values)


def _best_column(df: pd.DataFrame, kind: str) -> tuple[str | None, float]:
    best_column = None
    best_score = 0.0

    for column in df.columns:
        if kind == "phone":
            score = 0.65 * _header_score(column, PHONE_KEYWORDS) + 0.35 * _phone_value_score(df[column])
        else:
            score = 0.7 * _header_score(column, NAME_KEYWORDS) + 0.3 * _name_value_score(df[column])

        if score > best_score:
            best_column = str(column)
            best_score = score

    if best_score < 0.35:
        return None, best_score
    return best_column, round(best_score, 2)


def detect_columns(df: pd.DataFrame) -> ColumnDetection:
    name_column, name_confidence = _best_column(df, "name")
    phone_column, phone_confidence = _best_column(df, "phone")
    return ColumnDetection(name_column, phone_column, name_confidence, phone_confidence)
