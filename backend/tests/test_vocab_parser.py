from app.services.vocab import parse_vocab_upload


TEXT_GIVE_UP = "\u653e\u5f03"
TEXT_VIVID = "\u751f\u52a8"
TEXT_ISSUE = "\u95ee\u9898"
TEXT_PROPER = "\u6b63\u786e"
TEXT_INLINE = "\u4e22\u5f03\uff1b\u653e\u5f03\uff0c\u629b\u5f03"


def test_parse_csv_utf8_with_phonetic():
    data = f"lemma_en,phonetic,pos,gloss_zh\nabandon,/abandon/,v,{TEXT_GIVE_UP}\n".encode("utf-8")
    parsed = parse_vocab_upload("vocab.csv", data)

    assert len(parsed.entries) == 1
    assert parsed.entries[0].lemmaEn == "abandon"
    assert parsed.entries[0].phonetic == "/abandon/"
    assert parsed.entries[0].pos == "v"
    assert parsed.entries[0].glossZh == TEXT_GIVE_UP


def test_parse_txt_gbk_with_phonetic():
    text = f"vivid|/vivid/|adj|{TEXT_VIVID}\nissue|/issue/|n|{TEXT_ISSUE}\n"
    parsed = parse_vocab_upload("vocab.txt", text.encode("gbk", errors="ignore"))

    assert len(parsed.entries) == 2
    assert parsed.entries[0].phonetic
    assert any("GBK" in warning for warning in parsed.warnings)


def test_parse_txt_legacy_three_columns_still_works():
    text = f"proper,v,{TEXT_PROPER}\n"
    parsed = parse_vocab_upload("vocab.txt", text.encode("utf-8"))

    assert len(parsed.entries) == 1
    assert parsed.entries[0].lemmaEn == "proper"
    assert parsed.entries[0].phonetic == ""
    assert parsed.entries[0].pos == "v"
    assert parsed.entries[0].glossZh == TEXT_PROPER


def test_parse_txt_inline_dictionary_format():
    text = f"abandon [abandon] vt.{TEXT_INLINE}\n"
    parsed = parse_vocab_upload("vocab.txt", text.encode("utf-8"))

    assert len(parsed.entries) == 1
    assert parsed.entries[0].lemmaEn == "abandon"
    assert parsed.entries[0].phonetic == "abandon"
    assert parsed.entries[0].pos == "vt."
    assert parsed.entries[0].glossZh == TEXT_INLINE


def test_parse_txt_invalid_line_warning():
    text = f"onlyword\nproper,v,{TEXT_PROPER}\n"
    parsed = parse_vocab_upload("vocab.txt", text.encode("utf-8"))

    assert len(parsed.entries) == 1
    assert parsed.warnings

