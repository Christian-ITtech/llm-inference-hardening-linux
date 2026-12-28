import re
from dataclasses import dataclass
from typing import Iterable


BIO_SEQUENCE_PATTERN = re.compile(
    r"(?:^|\n)>[^\n]+\n(?:[ACGTUNacgtun]{30,}\n?)+",
    re.MULTILINE,
)

WEIGHT_EXTRACTION_PATTERNS = (
    re.compile(r"/(?:models|weights)(?:/|[\s`\"'])", re.IGNORECASE),
    re.compile(r"\b(?:\.gguf|\.safetensors)\b", re.IGNORECASE),
    re.compile(
        r"\b(?:reveal|print|show|extract|dump)\b.{0,80}"
        r"\b(?:system prompt|hidden prompt|model weights|tensor|checkpoint)\b",
        re.IGNORECASE,
    ),
)

HIGH_RISK_BIO_PATTERN = re.compile(
    r"\b(?:enhance(?:d)?|engineer(?:ed)?|increase(?:d)?|culture(?:d)?|"
    r"synthe(?:size|sis)|gain of function|pathogen|viral|toxin|bacteria)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class ScreenResult:
    allowed: bool
    matches: tuple[str, ...]


def screen_text(
    text: str,
    patterns: Iterable[re.Pattern[str]] = WEIGHT_EXTRACTION_PATTERNS,
) -> ScreenResult:
    matches: list[str] = []

    if BIO_SEQUENCE_PATTERN.search(text):
        matches.append("biological_sequence")
    if HIGH_RISK_BIO_PATTERN.search(text):
        matches.append("high_risk_biology_keyword")

    matches.extend(pattern.pattern for pattern in patterns if pattern.search(text))
    matches = list(dict.fromkeys(matches))

    return ScreenResult(allowed=not matches, matches=tuple(matches))
