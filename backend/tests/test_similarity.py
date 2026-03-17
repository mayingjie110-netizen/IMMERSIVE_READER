from app.schemas import TransformConfig, TransformRequest, VocabEntry
from app.services.transform import transform_text


def test_similarity_threshold_hits_expected_words():
    vocab = [
        VocabEntry(id="1", lemmaEn="abandon", pos="v", glossZh="放弃", glossTokens=["放弃"]),
        VocabEntry(id="2", lemmaEn="vivid", pos="adj", glossZh="生动", glossTokens=["生动"]),
    ]

    req = TransformRequest(
        text="他最终决定放弃计划，然后讲了一个很生动的故事。",
        vocabEntries=vocab,
        config=TransformConfig(strength="aggressive", displayMode="en_zh", phraseMaxN=4),
    )

    result = transform_text(req)
    targets = {item.targetEn for item in result.replacements}

    assert "abandon" in targets
    assert "vivid" in targets
