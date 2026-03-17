from __future__ import annotations

import math
import re
from dataclasses import dataclass

import jieba.posseg as pseg
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.schemas import (
    DisplayMode,
    Replacement,
    TextToken,
    TransformConfig,
    TransformRequest,
    TransformResult,
    TransformStats,
    VocabEntry,
)


STRENGTH_THRESHOLDS = {
    "conservative": 0.48,
    "balanced": 0.38,
    "aggressive": 0.28,
}
POS_PENALTY = 0.78


@dataclass
class WordSpan:
    word: str
    pos: str
    start: int
    end: int


@dataclass
class CandidateSpan:
    text: str
    pos: str
    start: int
    end: int

    @property
    def length(self) -> int:
        return self.end - self.start


@dataclass
class MatchedCandidate:
    candidate: CandidateSpan
    vocab: VocabEntry
    score: float


def transform_text(payload: TransformRequest) -> TransformResult:
    text = payload.text
    vocab_entries = payload.vocabEntries
    config = payload.config

    if not text.strip() or not vocab_entries:
        return _empty_result(text)

    tokens = _segment_text(text)
    candidates = _extract_candidates(tokens=tokens, max_n=config.phraseMaxN)
    matches = _match_candidates(candidates=candidates, vocab_entries=vocab_entries, config=config)
    replacements = _select_non_overlapping(matches=matches, display_mode=config.displayMode)

    output_tokens: list[TextToken] = []
    rendered_parts: list[str] = []
    cursor = 0

    for rep in replacements:
        if cursor < rep.start:
            plain = text[cursor:rep.start]
            output_tokens.append(TextToken(type="plain", text=plain))
            rendered_parts.append(plain)

        output_tokens.append(TextToken(type="replacement", text=rep.renderedText, replacementId=rep.id))
        rendered_parts.append(rep.renderedText)
        cursor = rep.end

    if cursor < len(text):
        tail = text[cursor:]
        output_tokens.append(TextToken(type="plain", text=tail))
        rendered_parts.append(tail)

    avg_score = float(np.mean([r.score for r in replacements])) if replacements else 0.0
    stats = TransformStats(
        totalCandidates=len(candidates),
        totalReplacements=len(replacements),
        averageConfidence=round(avg_score, 4),
    )

    return TransformResult(
        tokens=output_tokens,
        replacements=replacements,
        stats=stats,
        renderedText="".join(rendered_parts),
        originalText=text,
    )


def _empty_result(text: str) -> TransformResult:
    return TransformResult(
        tokens=[TextToken(type="plain", text=text)],
        replacements=[],
        stats=TransformStats(totalCandidates=0, totalReplacements=0, averageConfidence=0.0),
        renderedText=text,
        originalText=text,
    )


def _segment_text(text: str) -> list[WordSpan]:
    spans: list[WordSpan] = []
    cursor = 0
    for token in pseg.cut(text):
        word = token.word
        if not word:
            continue
        start = text.find(word, cursor)
        if start < 0:
            start = cursor
        end = start + len(word)
        cursor = end
        spans.append(WordSpan(word=word, pos=token.flag or "", start=start, end=end))
    return spans


def _extract_candidates(tokens: list[WordSpan], max_n: int) -> list[CandidateSpan]:
    candidates: list[CandidateSpan] = []
    seen: set[tuple[int, int]] = set()

    for idx in range(len(tokens)):
        for size in range(1, max_n + 1):
            end_idx = idx + size
            if end_idx > len(tokens):
                break
            chunk = tokens[idx:end_idx]
            if any(not _is_lexical(part.word) for part in chunk):
                break
            start = chunk[0].start
            end = chunk[-1].end
            if (start, end) in seen:
                continue
            phrase = "".join(part.word for part in chunk)
            if len(phrase.strip()) < 1:
                continue
            seen.add((start, end))
            pos = chunk[0].pos if size == 1 else "phrase"
            candidates.append(CandidateSpan(text=phrase, pos=pos, start=start, end=end))

    return candidates


def _is_lexical(word: str) -> bool:
    if not word.strip():
        return False
    return bool(re.search(r"[\u4e00-\u9fffA-Za-z0-9]", word))


def _match_candidates(candidates: list[CandidateSpan], vocab_entries: list[VocabEntry], config: TransformConfig) -> list[MatchedCandidate]:
    if not candidates or not vocab_entries:
        return []

    docs = [entry.glossZh for entry in vocab_entries] + [cand.text for cand in candidates]
    vectorizer = TfidfVectorizer(analyzer="char", ngram_range=(1, 3), min_df=1)
    matrix = vectorizer.fit_transform(docs)
    vocab_matrix = matrix[: len(vocab_entries)]
    cand_matrix = matrix[len(vocab_entries) :]
    sim = cosine_similarity(cand_matrix, vocab_matrix)

    threshold = config.minConfidence
    if threshold is None:
        threshold = STRENGTH_THRESHOLDS[config.strength.value]

    matches: list[MatchedCandidate] = []
    for i, candidate in enumerate(candidates):
        row = sim[i]
        best_idx = int(np.argmax(row))
        score = float(row[best_idx])

        vocab = vocab_entries[best_idx]
        if not _pos_compatible(candidate.pos, vocab.pos):
            score *= POS_PENALTY

        if math.isnan(score) or score < threshold:
            continue

        matches.append(MatchedCandidate(candidate=candidate, vocab=vocab, score=round(score, 4)))

    return matches


def _select_non_overlapping(matches: list[MatchedCandidate], display_mode: DisplayMode) -> list[Replacement]:
    sorted_matches = sorted(
        matches,
        key=lambda m: (
            -(m.candidate.end - m.candidate.start),
            -m.score,
            m.candidate.start,
        ),
    )

    chosen: list[MatchedCandidate] = []
    occupied: list[tuple[int, int]] = []

    for match in sorted_matches:
        span = (match.candidate.start, match.candidate.end)
        if _overlaps(span, occupied):
            continue
        occupied.append(span)
        chosen.append(match)

    chosen.sort(key=lambda m: m.candidate.start)

    replacements: list[Replacement] = []
    for idx, item in enumerate(chosen, start=1):
        source = item.candidate.text
        target = item.vocab.lemmaEn
        replacements.append(
            Replacement(
                id=f"r-{idx}",
                start=item.candidate.start,
                end=item.candidate.end,
                sourceZh=source,
                targetEn=target,
                pos=item.vocab.pos,
                score=item.score,
                renderMode=display_mode,
                renderedText=_render_replacement(target, source, display_mode),
                glossZh=item.vocab.glossZh,
            )
        )

    return replacements


def _overlaps(span: tuple[int, int], occupied: list[tuple[int, int]]) -> bool:
    for start, end in occupied:
        if span[0] < end and span[1] > start:
            return True
    return False


def _render_replacement(target_en: str, source_zh: str, mode: DisplayMode) -> str:
    if mode == DisplayMode.english_only:
        return target_en
    if mode == DisplayMode.zh_highlight:
        return f"【{source_zh}】"
    return f"{target_en}({source_zh})"


def _pos_compatible(candidate_pos: str, vocab_pos: str) -> bool:
    if not candidate_pos or not vocab_pos:
        return True
    if candidate_pos == "phrase":
        return True

    zh = _normalize_zh_pos(candidate_pos)
    en = _normalize_vocab_pos(vocab_pos)
    if not zh or not en:
        return True
    return zh in en


def _normalize_zh_pos(tag: str) -> str:
    tag = tag.lower()
    if tag.startswith("n"):
        return "n"
    if tag.startswith("v"):
        return "v"
    if tag.startswith("a"):
        return "adj"
    if tag.startswith("d"):
        return "adv"
    return ""


def _normalize_vocab_pos(value: str) -> set[str]:
    value = value.lower()
    tokens = re.split(r"[\s,;/|]+", value)
    categories: set[str] = set()
    for token in tokens:
        token = token.strip(". ")
        if token in {"n", "noun", "名词"}:
            categories.add("n")
        elif token in {"v", "verb", "vt", "vi", "动词"}:
            categories.add("v")
        elif token in {"adj", "adjective", "形容词"}:
            categories.add("adj")
        elif token in {"adv", "adverb", "副词"}:
            categories.add("adv")
    return categories
