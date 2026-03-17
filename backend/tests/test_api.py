from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_parse_vocab_endpoint():
    payload = "lemma_en,pos,gloss_zh\nabandon,v,放弃\n"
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
            "text": "他决定放弃。",
            "vocabEntries": [
                {
                    "id": "1",
                    "lemmaEn": "abandon",
                    "pos": "v",
                    "glossZh": "放弃",
                    "glossTokens": ["放弃"],
                }
            ],
            "config": {"strength": "aggressive", "displayMode": "en_zh", "phraseMaxN": 4},
        },
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["stats"]["totalReplacements"] >= 1
    assert "abandon" in body["renderedText"]
