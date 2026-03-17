from app.services.vocab import parse_vocab_upload


def test_parse_csv_utf8():
    data = "lemma_en,pos,gloss_zh\nabandon,v,放弃\n".encode("utf-8")
    parsed = parse_vocab_upload("vocab.csv", data)

    assert len(parsed.entries) == 1
    assert parsed.entries[0].lemmaEn == "abandon"
    assert parsed.entries[0].pos == "v"
    assert parsed.entries[0].glossZh == "放弃"


def test_parse_txt_gbk():
    text = "vivid|adj|生动\nissue|n|问题\n"
    parsed = parse_vocab_upload("vocab.txt", text.encode("gbk"))

    assert len(parsed.entries) == 2
    assert any("GBK" in warning for warning in parsed.warnings)


def test_parse_txt_invalid_line_warning():
    text = "onlyword\nproper,v,正确\n"
    parsed = parse_vocab_upload("vocab.txt", text.encode("utf-8"))

    assert len(parsed.entries) == 1
    assert parsed.warnings
