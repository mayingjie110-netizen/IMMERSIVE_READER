from app.schemas import TransformConfig, TransformRequest, VocabEntry
from app.services.transform import transform_text


TEXT_LIKE = "\u559c\u6b22"
TEXT_ADORE = "\u975e\u5e38\u559c\u6b22"
TEXT_HE = "\u4ed6"
TEXT_AT = "\u5728"
TEXT_BOOK = "\u6211\u975e\u5e38\u559c\u6b22\u8fd9\u672c\u5c0f\u8bf4\u3002"
TEXT_DOOR = "\u4ed6\u5728\u95e8\u53e3\u3002"
TEXT_VIVID = "\u751f\u52a8"
TEXT_REPEAT = "\u6211\u975e\u5e38\u559c\u6b22\u8fd9\u672c\u5c0f\u8bf4\uff0c\u540e\u9762\u8fd8\u6709\u4e00\u4e2a\u5f88\u751f\u52a8\u7684\u7ed3\u5c3e\uff0c\u6211\u4f9d\u7136\u975e\u5e38\u559c\u6b22\u3002"


def test_longest_span_priority_and_overlap_resolution():
    vocab = [
        VocabEntry(id="1", lemmaEn="like", pos="v", glossZh=TEXT_LIKE, glossTokens=[TEXT_LIKE]),
        VocabEntry(
            id="2",
            lemmaEn="adore",
            pos="v",
            glossZh=TEXT_ADORE,
            glossTokens=["\u975e\u5e38", TEXT_LIKE],
        ),
    ]

    req = TransformRequest(
        text=TEXT_BOOK,
        vocabEntries=vocab,
        config=TransformConfig(strength="aggressive", displayMode="english_only", phraseMaxN=4),
    )

    result = transform_text(req)

    assert len(result.replacements) >= 1
    assert result.replacements[0].sourceZh == TEXT_ADORE
    assert result.replacements[0].targetEn == "adore"


def test_sparse_result_returns_learning_notice():
    vocab = [
        VocabEntry(id="1", lemmaEn="he", pos="pron", glossZh=TEXT_HE, glossTokens=[TEXT_HE]),
        VocabEntry(id="2", lemmaEn="in", pos="prep", glossZh=TEXT_AT, glossTokens=[TEXT_AT]),
    ]

    req = TransformRequest(
        text=TEXT_DOOR,
        vocabEntries=vocab,
        config=TransformConfig(strength="aggressive", displayMode="en_zh", phraseMaxN=4),
    )

    result = transform_text(req)

    assert result.replacements == []
    assert result.stats.suppressedLowValueVocab == 2
    assert any("\u5b66\u4e60\u4f18\u5148\u6a21\u5f0f" in notice for notice in result.notices)


def test_word_summaries_are_unique_and_keep_first_appearance_order():
    vocab = [
        VocabEntry(
            id="1",
            lemmaEn="adore",
            phonetic="/adore/",
            pos="v",
            glossZh=TEXT_ADORE,
            glossTokens=["\u975e\u5e38", TEXT_LIKE],
        ),
        VocabEntry(
            id="2",
            lemmaEn="vivid",
            phonetic="/vivid/",
            pos="adj",
            glossZh=TEXT_VIVID,
            glossTokens=[TEXT_VIVID],
        ),
    ]

    req = TransformRequest(
        text=TEXT_REPEAT,
        vocabEntries=vocab,
        config=TransformConfig(strength="aggressive", displayMode="english_only", phraseMaxN=4),
    )

    result = transform_text(req)

    assert [item.english for item in result.wordSummaries] == ["adore", "vivid"]
    assert result.wordSummaries[0].phonetic == "/adore/"
    assert result.wordSummaries[0].pos == "v"
    assert result.wordSummaries[0].glossZh == TEXT_ADORE
