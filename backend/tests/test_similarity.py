from app.schemas import TransformConfig, TransformRequest, VocabEntry
from app.services.transform import transform_text


TEXT_GIVE_UP = "\u653e\u5f03"
TEXT_VIVID = "\u751f\u52a8"
TEXT_OBTAIN = "\u83b7\u5f97"
TEXT_IMPROVE = "\u63d0\u9ad8"
TEXT_STORY = "\u4ed6\u6700\u7ec8\u51b3\u5b9a\u653e\u5f03\u8ba1\u5212\uff0c\u7136\u540e\u8bb2\u4e86\u4e00\u4e2a\u5f88\u751f\u52a8\u7684\u6545\u4e8b\u3002"
TEXT_CHANCE = "\u4ed6\u7ec8\u4e8e\u83b7\u5f97\u673a\u4f1a\u3002"
TEXT_EFFICIENCY = "\u8fd9\u4e2a\u65b9\u6cd5\u80fd\u63d0\u9ad8\u6548\u7387\u3002"


def test_similarity_threshold_hits_expected_words():
    vocab = [
        VocabEntry(id="1", lemmaEn="abandon", pos="v", glossZh=TEXT_GIVE_UP, glossTokens=[TEXT_GIVE_UP]),
        VocabEntry(id="2", lemmaEn="vivid", pos="adj", glossZh=TEXT_VIVID, glossTokens=[TEXT_VIVID]),
    ]

    req = TransformRequest(
        text=TEXT_STORY,
        vocabEntries=vocab,
        config=TransformConfig(strength="aggressive", displayMode="en_zh", phraseMaxN=4),
    )

    result = transform_text(req)
    targets = {item.targetEn for item in result.replacements}

    assert "abandon" in targets
    assert "vivid" in targets
    assert result.stats.suppressedLowValueVocab == 0


def test_low_value_vocab_is_filtered_in_favor_of_better_word():
    vocab = [
        VocabEntry(id="1", lemmaEn="get", pos="v", glossZh=TEXT_OBTAIN, glossTokens=[TEXT_OBTAIN]),
        VocabEntry(id="2", lemmaEn="obtain", pos="v", glossZh=TEXT_OBTAIN, glossTokens=[TEXT_OBTAIN]),
    ]

    req = TransformRequest(
        text=TEXT_CHANCE,
        vocabEntries=vocab,
        config=TransformConfig(strength="aggressive", displayMode="english_only", phraseMaxN=4),
    )

    result = transform_text(req)

    assert len(result.replacements) == 1
    assert result.replacements[0].targetEn == "obtain"
    assert result.replacements[0].learningTier == "advanced"
    assert result.stats.suppressedLowValueVocab == 1


def test_advanced_tier_beats_intermediate_tier_for_same_gloss():
    vocab = [
        VocabEntry(id="1", lemmaEn="improve", pos="v", glossZh=TEXT_IMPROVE, glossTokens=[TEXT_IMPROVE]),
        VocabEntry(id="2", lemmaEn="enhance", pos="v", glossZh=TEXT_IMPROVE, glossTokens=[TEXT_IMPROVE]),
    ]

    req = TransformRequest(
        text=TEXT_EFFICIENCY,
        vocabEntries=vocab,
        config=TransformConfig(strength="aggressive", displayMode="english_only", phraseMaxN=4),
    )

    result = transform_text(req)

    assert len(result.replacements) == 1
    assert result.replacements[0].targetEn == "enhance"
    assert result.replacements[0].learningTier == "advanced"
