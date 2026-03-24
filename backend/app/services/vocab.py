from __future__ import annotations

import csv
import io
import os
import re
from dataclasses import dataclass

import jieba

from app.schemas import VocabEntry


HEADER_ALIASES = {
    "lemma_en": ["lemma_en", "lemma", "english", "word", "en", "英文", "单词"],
    "phonetic": ["phonetic", "ipa", "pronunciation", "音标", "英标", "国际音标"],
    "pos": ["pos", "part_of_speech", "词性", "词类"],
    "gloss_zh": ["gloss_zh", "gloss", "meaning", "cn", "zh", "中文释义", "释义", "中文"],
}
INLINE_PATTERN = re.compile(
    r"^(?P<lemma>\S+)\s+(?:\[(?P<phonetic>[^\]]+)\]\s+)?(?P<pos>[a-zA-Z./]+)\s*(?P<gloss>.+)$"
)


@dataclass
class ParsedVocab:
    entries: list[VocabEntry]
    warnings: list[str]


def parse_vocab_upload(filename: str, content: bytes) -> ParsedVocab:
    text, encoding = _decode_bytes(content)
    warnings: list[str] = []
    if encoding.lower().startswith("gb"):
        warnings.append("检测到 GBK 编码，已自动转换为 UTF-8。")

    ext = os.path.splitext(filename.lower())[1]
    if ext == ".csv":
        entries = _parse_csv(text, warnings)
    else:
        entries = _parse_txt(text, warnings)

    if not entries:
        warnings.append("未解析到有效词条，请检查列顺序或分隔符。")

    return ParsedVocab(entries=entries, warnings=warnings)


def _decode_bytes(data: bytes) -> tuple[str, str]:
    for encoding in ("utf-8-sig", "utf-8", "gbk"):
        try:
            return data.decode(encoding), encoding
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace"), "utf-8-replace"


def _parse_csv(text: str, warnings: list[str]) -> list[VocabEntry]:
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None:
        warnings.append("CSV 缺少表头，已尝试按 TXT 规则解析。")
        return _parse_txt(text, warnings)

    header_map = _resolve_header_map(reader.fieldnames)
    if not header_map["lemma_en"] or not header_map["gloss_zh"]:
        warnings.append("CSV 表头缺少关键列（英文/中文释义），已尽量回退解析。")

    entries: list[VocabEntry] = []
    for row_idx, row in enumerate(reader, start=2):
        lemma = _get_row_value(row, header_map["lemma_en"])
        phonetic = _get_row_value(row, header_map["phonetic"])
        pos = _get_row_value(row, header_map["pos"])
        gloss = _get_row_value(row, header_map["gloss_zh"])

        if not (lemma and gloss):
            candidate_values = [v.strip() for v in row.values() if v and v.strip()]
            parsed = _parse_fallback_columns(candidate_values)
            if parsed is None:
                warnings.append(f"第 {row_idx} 行缺少必要字段，已跳过。")
                continue
            lemma, phonetic, pos, gloss = parsed

        entries.append(
            _build_entry(
                len(entries) + 1,
                lemma=lemma,
                phonetic=phonetic,
                pos=pos,
                gloss=gloss,
            )
        )

    return entries


def _parse_txt(text: str, warnings: list[str]) -> list[VocabEntry]:
    entries: list[VocabEntry] = []
    for line_no, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line:
            continue
        parts = [part.strip() for part in re.split(r"[\t,|]", line) if part.strip()]

        parsed = _parse_fallback_columns(parts)
        if parsed is None:
            parsed = _parse_inline_line(line)
        if parsed is None:
            warnings.append(
                "第 "
                f"{line_no}"
                " 行格式无效（需要 英文,音标,词性,中文释义 或 英文,词性,中文释义，"
                "或 英文 [音标] 词性.中文释义），已跳过。"
            )
            continue

        lemma, phonetic, pos, gloss = parsed
        entries.append(
            _build_entry(
                len(entries) + 1,
                lemma=lemma,
                phonetic=phonetic,
                pos=pos,
                gloss=gloss,
            )
        )

    return entries


def _parse_fallback_columns(values: list[str]) -> tuple[str, str, str, str] | None:
    if len(values) >= 4:
        return values[0], values[1], values[2], " ".join(values[3:])
    if len(values) == 3:
        return values[0], "", values[1], values[2]
    return None


def _parse_inline_line(line: str) -> tuple[str, str, str, str] | None:
    match = INLINE_PATTERN.match(line)
    if not match:
        return None
    lemma = match.group("lemma").strip()
    phonetic = (match.group("phonetic") or "").strip()
    pos = match.group("pos").strip()
    gloss = match.group("gloss").strip()
    if not lemma or not gloss:
        return None
    return lemma, phonetic, pos, gloss


def _resolve_header_map(fieldnames: list[str]) -> dict[str, str | None]:
    normalized = {name: _norm_header(name) for name in fieldnames}
    result: dict[str, str | None] = {}
    for canonical, aliases in HEADER_ALIASES.items():
        matched = None
        for original, norm in normalized.items():
            if norm in aliases:
                matched = original
                break
        result[canonical] = matched
    return result


def _norm_header(value: str) -> str:
    return re.sub(r"\s+", "", value.strip().lower().replace("-", "_")).replace("__", "_")


def _get_row_value(row: dict[str, str], key: str | None) -> str:
    if not key:
        return ""
    return (row.get(key) or "").strip()


def _build_entry(idx: int, lemma: str, phonetic: str, pos: str, gloss: str) -> VocabEntry:
    gloss_tokens = [token.strip() for token in jieba.lcut(gloss) if token.strip()]
    return VocabEntry(
        id=f"v-{idx}",
        lemmaEn=lemma.strip(),
        phonetic=phonetic.strip(),
        pos=pos.strip(),
        glossZh=gloss.strip(),
        glossTokens=gloss_tokens,
    )