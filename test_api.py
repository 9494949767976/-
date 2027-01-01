import os
import tempfile

from fastapi.testclient import TestClient

import api
import store


def main():
    temp_db = os.path.join(tempfile.gettempdir(), "words_api_test.db")
    temp_json = os.path.join(tempfile.gettempdir(), "words_api_test_no.json")
    for path in (temp_db, temp_json):
        if os.path.exists(path):
            os.remove(path)

    store.DB_FILE = temp_db
    store.DATA_FILE = temp_json
    client = TestClient(api.app)

    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["ok"] is True

    r = client.post(
        "/words",
        json={"word": "apple", "meaning": "苹果", "example": "I like apple."},
    )
    assert r.status_code == 201

    r = client.post(
        "/words",
        json={"word": "banana", "meaning": "香蕉", "example": "She likes banana."},
    )
    assert r.status_code == 201

    r = client.post(
        "/words",
        json={"word": "apple", "meaning": "重复", "example": ""},
    )
    assert r.status_code == 400

    r = client.post("/words", json={"word": "", "meaning": "空", "example": ""})
    assert r.status_code == 400

    r = client.post("/words", json={"word": "only_word"})
    assert r.status_code == 422

    r = client.get("/words/apple")
    assert r.status_code == 200
    assert r.json()["data"]["meaning"] == "苹果"

    r = client.get("/words/not_exist")
    assert r.status_code == 404

    r = client.get("/words?keyword=apple&page=1&page_size=10")
    assert r.status_code == 200
    assert r.json()["data"]["total"] == 1

    r = client.get("/words?page=1&page_size=1")
    assert r.status_code == 200
    assert r.json()["data"]["total"] == 2
    assert len(r.json()["data"]["items"]) == 1

    r = client.get("/words?page=0")
    assert r.status_code == 422

    r = client.get("/stats")
    assert r.status_code == 200
    assert r.json()["data"]["total"] == 2

    r = client.get("/practice/next")
    assert r.status_code == 200
    assert r.json()["data"]["key"] in ("apple", "banana")

    r = client.get("/practice/answer/apple")
    assert r.status_code == 200
    assert "苹果" in r.json()["data"]["meaning"]

    r = client.post("/practice/apple/master")
    assert r.status_code == 200

    r = client.get("/words/apple")
    assert r.json()["data"]["mastered"] is True

    r = client.put("/words/apple/status", json={"mastered": False})
    assert r.status_code == 200

    r = client.put("/words/not_exist/status", json={"mastered": True})
    assert r.status_code == 404

    r = client.get("/stats")
    assert r.json()["data"]["mastered"] == 0

    if os.path.exists(temp_db):
        os.remove(temp_db)

    print("接口与边界检查全部通过")


if __name__ == "__main__":
    main()