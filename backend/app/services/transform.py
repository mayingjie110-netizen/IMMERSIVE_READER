from __future__ import annotations

import math
import re
from dataclasses import dataclass
from collections import Counter

import jieba.posseg as pseg

from app.schemas import (
    DisplayMode,
    Replacement,
    TextToken,
    TransformConfig,
    TransformRequest,
    TransformResult,
    TransformStats,
    VocabEntry,
    WordSummary,
)


STRENGTH_THRESHOLDS = {
    "conservative": 0.48,
    "balanced": 0.38,
    "aggressive": 0.28,
}
POS_PENALTY = 0.78
SPARSE_REPLACEMENT_THRESHOLD = 2

ZH_FUNCTION_POS_PREFIXES = ("r", "p", "m", "c", "u", "q", "w", "xc")
PRIORITY_PHRASE_PATTERNS = {
    ("adv", "v"),
    ("adv", "adj"),
    ("adj", "n"),
    ("n", "n"),
    ("v", "n"),
    ("v", "adj"),
    ("adv", "v", "n"),
    ("adv", "adj", "n"),
    ("adj", "n", "n"),
    ("v", "n", "n"),
    ("adv", "v", "n", "n"),
    ("adv", "adj", "n", "n"),
    ("v", "n", "n", "n"),
}
FUNCTION_VOCAB_CATEGORIES = {"prep", "pron", "num", "conj", "det", "aux", "modal", "interj"}
EN_FUNCTION_LEMMAS = {
    "a", "an", "the", "and", "or", "but", "if", "because", "while", "when", "that", "this", "these", "those",
    "to", "of", "in", "on", "at", "for", "from", "with", "by", "into", "onto", "about", "over", "under",
    "before", "after", "between", "through", "during",
    "he", "she", "it", "they", "we", "you", "i", "me", "him", "her", "them", "my", "your", "his", "their",
    "our", "mine", "yours", "hers", "ours", "theirs",
    "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
    "be", "am", "is", "are", "was", "were", "been", "being", "do", "does", "did", "have", "has", "had",
    "can", "could", "may", "might", "must", "shall", "should", "will", "would",
    "oh", "ah", "hey",
}
EN_LOW_VALUE_LEMMAS = {
    "good", "bad", "big", "small", "go", "come", "make", "get", "see", "look", "thing", "people", "day", "time",
    "man", "woman", "boy", "girl", "nice", "happy", "sad", "walk", "run", "say", "tell", "ask", "use", "find",
    "need", "want", "try", "keep", "feel", "show", "leave",
}
ADVANCED_PRIORITY_LEMMAS = {
    "abandon", "acquire", "accumulate", "acknowledge", "adapt", "adept", "adore", "adversity", "allocate", "ambiguous",
    "anxious", "apt", "assert", "assume", "attain", "attribute", "authentic", "compile", "conceal", "confront",
    "convey", "crucial", "depict", "derive", "disclose", "dread", "elegant", "elusive", "emerge", "endure", "enhance",
    "establish", "evoke", "explicit", "foster", "fragile", "genuine", "grasp", "hesitate", "highlight", "illustrate",
    "immerse", "imply", "inevitable", "interpret", "intense", "obscure", "obtain", "overwhelm", "perceive", "persist",
    "precise", "profound", "prompt", "pursue", "reveal", "rigid", "significant", "subtle", "sustain", "vivid",
}
INTERMEDIATE_PRIORITY_LEMMAS = {
    "admire", "annoy", "approach", "arrange", "compare", "confirm", "connect", "consider", "decide", "deliver",
    "describe", "develop", "discover", "encourage", "explain", "imagine", "improve", "increase", "mention", "notice",
    "prepare", "protect", "realize", "reduce", "reflect", "remain", "replace", "respect", "review", "settle",
    "support", "survive", "wonder",
}
ADVANCED_SUFFIXES = ("tion", "sion", "ment", "ity", "ous", "ive", "ance", "ence", "ship", "less", "ful")

ZH_NOUN = "\u540d\u8bcd"
ZH_VERB = "\u52a8\u8bcd"
ZH_ADJ = "\u5f62\u5bb9\u8bcd"
ZH_ADV = "\u526f\u8bcd"
ZH_PREP = "\u4ecb\u8bcd"
ZH_PRON = "\u4ee3\u8bcd"
ZH_NUM = "\u6570\u8bcd"
ZH_CONJ = "\u8fde\u8bcd"
ZH_ARTICLE = "\u51a0\u8bcd"
ZH_DETERMINER = "\u9650\u5b9a\u8bcd"
ZH_AUX = "\u52a9\u52a8\u8bcd"
ZH_MODAL = "\u60c5\u6001\u52a8\u8bcd"
ZH_INTERJ = "\u611f\u53f9\u8bcd"
NOTICE_NO_MATCH = "\u5f53\u524d\u6bb5\u843d\u5728\u5b66\u4e60\u4f18\u5148\u6a21\u5f0f\u4e0b\u6ca1\u6709\u5408\u9002\u66ff\u6362\uff0c\u8bf7\u5c1d\u8bd5\u66f4\u9ad8\u9636\u8bcd\u8868\u6216\u66f4\u5177\u5185\u5bb9\u6027\u7684\u6587\u672c\u3002"
NOTICE_SPARSE = "\u5f53\u524d\u6bb5\u843d\u88ab\u4e25\u683c\u8fc7\u6ee4\u540e\u53ef\u5b66\u8bcd\u8f83\u5c11\uff0c\u8fd9\u662f\u5b66\u4e60\u4f18\u5148\u6a21\u5f0f\u7684\u6b63\u5e38\u7ed3\u679c\u3002"
NOTICE_ADVANCED = "\u7cfb\u7edf\u4f1a\u4f18\u5148\u5c55\u793a\u66f4\u9002\u5408\u80cc\u8bcd\u7684\u8fdb\u9636\u8bcd\u548c\u8868\u8fbe\u3002"
NOTICE_FILTERED_CANDIDATES = "\u5df2\u8fc7\u6ee4 {count} \u4e2a\u4f4e\u5b66\u4e60\u4ef7\u503c\u5019\u9009\u7247\u6bb5\u3002"
NOTICE_FILTERED_VOCAB = "\u5df2\u8fc7\u6ee4 {count} \u4e2a\u4f4e\u5b66\u4e60\u4ef7\u503c\u8bcd\u8868\u9879\u3002"
NOTICE_LOW_VALUE_VOCAB = "\u5f53\u524d\u8bcd\u8868\u5728\u5b66\u4e60\u4f18\u5148\u6a21\u5f0f\u4e0b\u5927\u591a\u5c5e\u4e8e\u4f4e\u5b66\u4e60\u4ef7\u503c\u8bcd\uff0c\u6682\u65e0\u5408\u9002\u66ff\u6362\u9879\u3002"


@dataclass(frozen=True)
class WordSpan:
    word: str
    pos: str
    start: int
    end: int


@dataclass(frozen=True)
class CandidateSpan:
    text: str
    pos: str
    start: int
    end: int
    words: tuple[WordSpan, ...]
    learning_value: float

    @property
    def length(self) -> int:
        return self.end - self.start


@dataclass(frozen=True)
class MatchedCandidate:
    candidate: CandidateSpan
    vocab: VocabEntry
    semantic_score: float
    learning_score: float
    learning_tier: str
    score: float


def transform_text(payload: TransformRequest) -> TransformResult:
    text = payload.text
    vocab_entries = payload.vocabEntries
    config = payload.config

    if not text.strip() or not vocab_entries:
        return _empty_result(text)

    filtered_vocab, suppressed_vocab = _filter_vocab_entries(vocab_entries)
    if not filtered_vocab:
        return _empty_result(text, suppressed_low_value_vocab=suppressed_vocab, notices=[NOTICE_LOW_VALUE_VOCAB])

    tokens = _segment_text(text)
    candidates, suppressed_candidates = _extract_candidates(tokens=tokens, max_n=config.phraseMaxN)
    matches = _match_candidates(candidates=candidates, vocab_entries=filtered_vocab, config=config)
    replacements = _select_non_overlapping(matches=matches, display_mode=config.displayMode)
    word_summaries = _build_word_summaries(replacements)
    notices = _build_notices(replacements, suppressed_candidates, suppressed_vocab)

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

    avg_score = sum(r.score for r in replacements) / len(replacements) if replacements else 0.0
    stats = TransformStats(
        totalCandidates=len(candidates) + suppressed_candidates,
        totalReplacements=len(replacements),
        averageConfidence=round(avg_score, 4),
        suppressedLowValueCandidates=suppressed_candidates,
        suppressedLowValueVocab=suppressed_vocab,
    )

    return TransformResult(
        tokens=output_tokens,
        replacements=replacements,
        wordSummaries=word_summaries,
        stats=stats,
        notices=notices,
        renderedText="".join(rendered_parts),
        originalText=text,
    )


def _empty_result(
    text: str,
    suppressed_low_value_candidates: int = 0,
    suppressed_low_value_vocab: int = 0,
    notices: list[str] | None = None,
) -> TransformResult:
    return TransformResult(
        tokens=[TextToken(type="plain", text=text)],
        replacements=[],
        wordSummaries=[],
        stats=TransformStats(
            totalCandidates=suppressed_low_value_candidates,
            totalReplacements=0,
            averageConfidence=0.0,
            suppressedLowValueCandidates=suppressed_low_value_candidates,
            suppressedLowValueVocab=suppressed_low_value_vocab,
        ),
        notices=notices or [],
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


def _extract_candidates(tokens: list[WordSpan], max_n: int) -> tuple[list[CandidateSpan], int]:
    candidates: list[CandidateSpan] = []
    seen: set[tuple[int, int]] = set()
    suppressed = 0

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
            seen.add((start, end))
            candidate = _build_candidate(tuple(chunk))
            if candidate is None:
                suppressed += 1
                continue
            candidates.append(candidate)

    return candidates, suppressed


def _build_candidate(words: tuple[WordSpan, ...]) -> CandidateSpan | None:
    text = "".join(item.word for item in words).strip()
    if not text:
        return None

    start = words[0].start
    end = words[-1].end
    if len(words) == 1:
        pos = words[0].pos
        if not _is_content_pos(pos):
            return None
        return CandidateSpan(
            text=text,
            pos=pos,
            start=start,
            end=end,
            words=words,
            learning_value=_single_candidate_learning_value(words[0]),
        )

    categories = tuple(_normalize_zh_pos(item.pos) for item in words)
    if not _is_priority_phrase(categories):
        return None
    return CandidateSpan(
        text=text,
        pos="phrase",
        start=start,
        end=end,
        words=words,
        learning_value=_phrase_learning_value(text, categories),
    )


def _is_lexical(word: str) -> bool:
    if not word.strip():
        return False
    return bool(re.search(r"[\u4e00-\u9fffA-Za-z0-9]", word))


def _is_content_pos(tag: str) -> bool:
    normalized = _normalize_zh_pos(tag)
    return normalized in {"n", "v", "adj", "adv"}


def _is_priority_phrase(categories: tuple[str, ...]) -> bool:
    if len(categories) < 2 or len(categories) > 4:
        return False
    if any(category not in {"n", "v", "adj", "adv"} for category in categories):
        return False
    return categories in PRIORITY_PHRASE_PATTERNS


def _single_candidate_learning_value(word: WordSpan) -> float:
    category = _normalize_zh_pos(word.pos)
    base = {
        "n": 0.1,
        "v": 0.12,
        "adj": 0.13,
        "adv": 0.07,
    }.get(category, 0.0)
    if len(word.word) >= 2:
        base += 0.02
    return round(base, 4)


def _phrase_learning_value(text: str, categories: tuple[str, ...]) -> float:
    score = 0.18 + 0.04 * len(categories)
    if categories[:2] in {("adv", "v"), ("adv", "adj"), ("adj", "n"), ("v", "n")}:
        score += 0.05
    if categories[-1] == "n":
        score += 0.03
    if len(text) >= 4:
        score += 0.02
    return round(score, 4)


def _filter_vocab_entries(vocab_entries: list[VocabEntry]) -> tuple[list[VocabEntry], int]:
    filtered: list[VocabEntry] = []
    suppressed = 0
    for entry in vocab_entries:
        lemma = _normalize_lemma(entry.lemmaEn)
        categories = _normalize_vocab_pos(entry.pos)
        if lemma in EN_FUNCTION_LEMMAS or categories & FUNCTION_VOCAB_CATEGORIES:
            suppressed += 1
            continue
        if lemma in EN_LOW_VALUE_LEMMAS:
            suppressed += 1
            continue
        filtered.append(entry)
    return filtered, suppressed


def _match_candidates(candidates: list[CandidateSpan], vocab_entries: list[VocabEntry], config: TransformConfig) -> list[MatchedCandidate]:
    if not candidates or not vocab_entries:
        return []

    # Pre-calculate TF-IDF for vocab glosses
    vocab_docs = [v.glossZh for v in vocab_entries]
    idf = _calculate_idf(vocab_docs)
    vocab_vectors = [_get_tfidf_vector(doc, idf) for doc in vocab_docs]

    threshold = config.minConfidence
    if threshold is None:
        threshold = STRENGTH_THRESHOLDS[config.strength.value]

    matches: list[MatchedCandidate] = []
    for i, candidate in enumerate(candidates):
        cand_vector = _get_tfidf_vector(candidate.text, idf)
        best_match: MatchedCandidate | None = None

        for idx, vocab_vector in enumerate(vocab_vectors):
            semantic_score = _calculate_cosine_similarity(cand_vector, vocab_vector)
            vocab = vocab_entries[idx]
            
            if not _pos_compatible(candidate.pos, vocab.pos):
                semantic_score *= POS_PENALTY

            if math.isnan(semantic_score) or semantic_score < threshold:
                continue

            learning_tier = _learning_tier(vocab)
            learning_score = round(candidate.learning_value + _vocab_learning_value(vocab), 4)
            combined_score = round(min(0.9999, semantic_score + learning_score + _learning_tier_bonus(learning_tier)), 4)
            current = MatchedCandidate(
                candidate=candidate,
                vocab=vocab,
                semantic_score=round(semantic_score, 4),
                learning_score=learning_score,
                learning_tier=learning_tier,
                score=combined_score,
            )
            if best_match is None or _match_priority(current) > _match_priority(best_match):
                best_match = current

        if best_match is not None:
            matches.append(best_match)

    return matches


def _get_char_ngrams(text: str, n_range=(1, 3)) -> list[str]:
    ngrams = []
    for n in range(n_range[0], n_range[1] + 1):
        for i in range(len(text) - n + 1):
            ngrams.append(text[i : i + n])
    return ngrams


def _calculate_idf(docs: list[str]) -> dict[str, float]:
    total_docs = len(docs)
    df = Counter()
    for doc in docs:
        unique_ngrams = set(_get_char_ngrams(doc))
        for ngram in unique_ngrams:
            df[ngram] += 1
    
    idf = {}
    for ngram, count in df.items():
        idf[ngram] = math.log((1 + total_docs) / (1 + count)) + 1
    return idf


def _get_tfidf_vector(text: str, idf: dict[str, float]) -> dict[str, float]:
    ngrams = _get_char_ngrams(text)
    counts = Counter(ngrams)
    vector = {}
    for ngram, count in counts.items():
        if ngram in idf:
            vector[ngram] = count * idf[ngram]
    
    # L2 Normalization
    norm = math.sqrt(sum(v * v for v in vector.values()))
    if norm > 0:
        for ngram in vector:
            vector[ngram] /= norm
    return vector


def _calculate_cosine_similarity(v1: dict[str, float], v2: dict[str, float]) -> float:
    intersect = set(v1.keys()) & set(v2.keys())
    numerator = sum(v1[k] * v2[k] for k in intersect)
    # Vectors are already L2 normalized, so denominator is 1.0
    return float(numerator)


def _vocab_learning_value(entry: VocabEntry) -> float:
    lemma = _normalize_lemma(entry.lemmaEn)
    score = 0.08
    tier = _learning_tier(entry)
    if tier == "advanced":
        score += 0.12
    elif tier == "intermediate":
        score += 0.05
    if " " in lemma or "-" in lemma:
        score += 0.12
    if len(lemma) >= 7:
        score += 0.04
    if any(lemma.endswith(suffix) for suffix in ADVANCED_SUFFIXES):
        score += 0.04
    gloss_len = len(re.sub(r"\s+", "", entry.glossZh))
    if gloss_len >= 4:
        score += 0.03
    categories = _normalize_vocab_pos(entry.pos)
    if categories & {"adj", "adv"}:
        score += 0.02
    if categories & {"v", "n"}:
        score += 0.01
    return round(score, 4)


def _learning_tier(entry: VocabEntry) -> str:
    lemma = _normalize_lemma(entry.lemmaEn)
    if lemma in ADVANCED_PRIORITY_LEMMAS:
        return "advanced"
    if lemma in INTERMEDIATE_PRIORITY_LEMMAS:
        return "intermediate"
    if " " in lemma or "-" in lemma:
        return "advanced"
    if len(lemma) >= 8 or any(lemma.endswith(suffix) for suffix in ADVANCED_SUFFIXES):
        return "advanced"
    if len(lemma) >= 6:
        return "intermediate"
    return "core"


def _learning_tier_bonus(tier: str) -> float:
    return {"advanced": 0.08, "intermediate": 0.03, "core": 0.0}.get(tier, 0.0)


def _learning_tier_rank(tier: str) -> int:
    return {"advanced": 3, "intermediate": 2, "core": 1}.get(tier, 0)



def _match_priority(match: MatchedCandidate) -> tuple[float, int, float, int]:
    return (
        match.score,
        _learning_tier_rank(match.learning_tier),
        match.learning_score,
        match.candidate.length,
    )
def _select_non_overlapping(matches: list[MatchedCandidate], display_mode: DisplayMode) -> list[Replacement]:
    sorted_matches = sorted(
        matches,
        key=lambda m: (
            -_learning_tier_rank(m.learning_tier),
            -m.learning_score,
            -m.candidate.length,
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
                phonetic=item.vocab.phonetic,
                pos=item.vocab.pos,
                learningTier=item.learning_tier,
                score=item.score,
                renderMode=display_mode,
                renderedText=_render_replacement(target, source, display_mode),
                glossZh=item.vocab.glossZh,
            )
        )

    return replacements


def _build_word_summaries(replacements: list[Replacement]) -> list[WordSummary]:
    summaries: list[WordSummary] = []
    seen: set[tuple[str, str, str, str]] = set()

    for item in replacements:
        key = (
            _normalize_lemma(item.targetEn),
            item.phonetic.strip(),
            item.pos.strip(),
            item.glossZh.strip(),
        )
        if key in seen:
            continue
        seen.add(key)
        summaries.append(
            WordSummary(
                english=item.targetEn.strip(),
                phonetic=item.phonetic.strip(),
                pos=item.pos.strip(),
                glossZh=item.glossZh.strip(),
            )
        )

    return summaries


def _build_notices(replacements: list[Replacement], suppressed_candidates: int, suppressed_vocab: int) -> list[str]:
    notices: list[str] = []
    if not replacements:
        notices.append(NOTICE_NO_MATCH)
    elif len(replacements) < SPARSE_REPLACEMENT_THRESHOLD:
        notices.append(NOTICE_SPARSE)
    else:
        notices.append(NOTICE_ADVANCED)

    if suppressed_candidates > 0:
        notices.append(NOTICE_FILTERED_CANDIDATES.format(count=suppressed_candidates))
    if suppressed_vocab > 0:
        notices.append(NOTICE_FILTERED_VOCAB.format(count=suppressed_vocab))
    return notices


def _overlaps(span: tuple[int, int], occupied: list[tuple[int, int]]) -> bool:
    for start, end in occupied:
        if span[0] < end and span[1] > start:
            return True
    return False


def _render_replacement(target_en: str, source_zh: str, mode: DisplayMode) -> str:
    if mode == DisplayMode.english_only:
        return target_en
    if mode == DisplayMode.zh_highlight:
        return f"\u3010{source_zh}\u3011"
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
    if any(tag.startswith(prefix) for prefix in ZH_FUNCTION_POS_PREFIXES):
        return ""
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
        if token in {"n", "noun", ZH_NOUN}:
            categories.add("n")
        elif token in {"v", "verb", "vt", "vi", ZH_VERB}:
            categories.add("v")
        elif token in {"adj", "adjective", ZH_ADJ}:
            categories.add("adj")
        elif token in {"adv", "adverb", ZH_ADV}:
            categories.add("adv")
        elif token in {"prep", "preposition", ZH_PREP}:
            categories.add("prep")
        elif token in {"pron", "pronoun", ZH_PRON}:
            categories.add("pron")
        elif token in {"num", "number", "numeral", ZH_NUM}:
            categories.add("num")
        elif token in {"conj", "conjunction", ZH_CONJ}:
            categories.add("conj")
        elif token in {"art", "article", "det", "determiner", ZH_ARTICLE, ZH_DETERMINER}:
            categories.add("det")
        elif token in {"aux", "auxiliary", ZH_AUX}:
            categories.add("aux")
        elif token in {"modal", ZH_MODAL}:
            categories.add("modal")
        elif token in {"interj", "int", ZH_INTERJ}:
            categories.add("interj")
    return categories


def _normalize_lemma(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().lower())




