from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


TEXT_GIVE_UP = "\u653e\u5f03"
TEXT_HE = "\u4ed6"
TEXT_AT_DOOR = "\u4ed6\u5728\u95e8\u53e3\u3002"
TEXT_DECIDE_GIVE_UP = "\u4ed6\u51b3\u5b9a\u653e\u5f03\u3002"


def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_parse_vocab_endpoint():
    payload = f"lemma_en,phonetic,pos,gloss_zh\nabandon,/abandon/,v,{TEXT_GIVE_UP}\n"
    resp = client.post(
        "/api/vocab/parse",
        files={"file": ("vocab.csv", payload.encode("utf-8"), "text/csv")},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["entries"]) == 1
    assert body["entries"][0]["lemmaEn"] == "abandon"


def test_transform_endpoint():
    resp = client.post(
        "/api/text/transform",
        json={
            "text": TEXT_DECIDE_GIVE_UP,
            "vocabEntries": [
                {
                    "id": "1",
                    "lemmaEn": "abandon",
                    "phonetic": "/abandon/",
                    "pos": "v",
                    "glossZh": TEXT_GIVE_UP,
                    "glossTokens": [TEXT_GIVE_UP],
                }
            ],
            "config": {"strength": "aggressive", "displayMode": "en_zh", "phraseMaxN": 4},
        },
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["stats"]["totalReplacements"] >= 1
    assert "abandon" in body["renderedText"]
    assert body["replacements"][0]["phonetic"] == "/abandon/"
    assert body["replacements"][0]["learningTier"] == "advanced"
    assert body["wordSummaries"][0]["english"] == "abandon"
    assert body["wordSummaries"][0]["glossZh"] == TEXT_GIVE_UP
    assert "suppressedLowValueCandidates" in body["stats"]
    assert "suppressedLowValueVocab" in body["stats"]
    assert "notices" in body


def test_preview_endpoint_returns_learning_notices():
    resp = client.post(
        "/api/text/preview",
        json={
            "text": TEXT_AT_DOOR,
            "vocabEntries": [
                {
                    "id": "1",
                    "lemmaEn": "he",
                    "pos": "pron",
                    "glossZh": TEXT_HE,
                    "glossTokens": [TEXT_HE],
                }
            ],
            "config": {"strength": "aggressive", "displayMode": "en_zh", "phraseMaxN": 4},
            "limit": 20,
        },
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["replacements"] == []
    assert body["stats"]["suppressedLowValueVocab"] == 1
    assert body["notices"]
