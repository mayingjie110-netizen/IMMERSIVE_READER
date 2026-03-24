from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field


class StrengthMode(str, Enum):
    conservative = "conservative"
    balanced = "balanced"
    aggressive = "aggressive"


class DisplayMode(str, Enum):
    en_zh = "en_zh"
    english_only = "english_only"
    zh_highlight = "zh_highlight"


class VocabEntry(BaseModel):
    id: str
    lemmaEn: str = Field(min_length=1)
    phonetic: str = ""
    pos: str = ""
    glossZh: str = Field(min_length=1)
    glossTokens: list[str] = Field(default_factory=list)


class TransformConfig(BaseModel):
    strength: StrengthMode = StrengthMode.balanced
    displayMode: DisplayMode = DisplayMode.en_zh
    minConfidence: float | None = Field(default=None, ge=0.0, le=1.0)
    phraseMaxN: int = Field(default=4, ge=1, le=4)


class TransformRequest(BaseModel):
    text: str = Field(min_length=1)
    vocabEntries: list[VocabEntry] = Field(default_factory=list)
    config: TransformConfig = Field(default_factory=TransformConfig)


class PreviewRequest(TransformRequest):
    limit: int = Field(default=20, ge=1, le=200)


class Replacement(BaseModel):
    id: str
    start: int
    end: int
    sourceZh: str
    targetEn: str
    phonetic: str = ""
    pos: str
    learningTier: str = "intermediate"
    score: float
    renderMode: DisplayMode
    renderedText: str
    glossZh: str


class TextToken(BaseModel):
    type: Literal["plain", "replacement"]
    text: str
    replacementId: str | None = None


class TransformStats(BaseModel):
    totalCandidates: int
    totalReplacements: int
    averageConfidence: float
    suppressedLowValueCandidates: int
    suppressedLowValueVocab: int


class WordSummary(BaseModel):
    english: str = Field(min_length=1)
    phonetic: str = ""
    pos: str = ""
    glossZh: str = Field(min_length=1)


class TransformResult(BaseModel):
    tokens: list[TextToken]
    replacements: list[Replacement]
    wordSummaries: list[WordSummary] = Field(default_factory=list)
    stats: TransformStats
    notices: list[str] = Field(default_factory=list)
    renderedText: str
    originalText: str


class ParseVocabResponse(BaseModel):
    entries: list[VocabEntry]
    warnings: list[str]


class PreviewResponse(BaseModel):
    replacements: list[Replacement]
    stats: TransformStats
    notices: list[str] = Field(default_factory=list)
