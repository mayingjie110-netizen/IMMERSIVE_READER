from app.schemas import TransformConfig, TransformRequest, VocabEntry
from app.services.transform import transform_text


def test_longest_span_priority_and_overlap_resolution():
    vocab = [
        VocabEntry(id="1", lemmaEn="like", pos="v", glossZh="喜欢", glossTokens=["喜欢"]),
        VocabEntry(id="2", lemmaEn="adore", pos="v", glossZh="非常喜欢", glossTokens=["非常", "喜欢"]),
    ]

    req = TransformRequest(
        text="我非常喜欢这本小说。",
        vocabEntries=vocab,
        config=TransformConfig(strength="aggressive", displayMode="english_only", phraseMaxN=4),
    )

    result = transform_text(req)

    assert len(result.replacements) >= 1
    assert result.replacements[0].sourceZh == "非常喜欢"
    assert result.replacements[0].targetEn == "adore"
