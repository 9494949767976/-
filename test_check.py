import os
import tempfile

import service
import store


def main():
    temp_db = os.path.join(tempfile.gettempdir(), "words_check.db")
    temp_json = os.path.join(tempfile.gettempdir(), "words_check_no.json")
    for path in (temp_db, temp_json):
        if os.path.exists(path):
            os.remove(path)

    store.DB_FILE = temp_db
    store.DATA_FILE = temp_json

    r = service.add_word("apple", "苹果", "I like apple.")
    assert r["ok"] is True

    r = service.add_word("banana", "香蕉", "She likes banana.")
    assert r["ok"] is True

    r = service.add_word("apple", "重复", "")
    assert r["ok"] is False

    r = service.query_word("apple")
    assert r["ok"] is True
    assert r["data"]["meaning"] == "苹果"

    r = service.query_word("not_exist")
    assert r["ok"] is False

    r = service.list_words("苹", 1, 10)
    assert r["ok"] is True
    assert r["data"]["total"] == 1

    r = service.list_words("", 1, 1)
    assert r["ok"] is True
    assert r["data"]["total"] == 2
    assert len(r["data"]["items"]) == 1

    r = service.draw_word()
    assert r["ok"] is True
    assert r["data"]["key"] in ("apple", "banana")
    key = r["data"]["key"]

    r = service.mark_mastered(key)
    assert r["ok"] is True

    r = service.get_stats()
    assert r["ok"] is True
    assert r["data"]["total"] == 2
    assert r["data"]["mastered"] == 1
    assert r["data"]["unmastered"] == 1

    r = service.set_mastered(key, False)
    assert r["ok"] is True

    r = service.show_answer("apple")
    assert r["ok"] is True

    if os.path.exists(temp_db):
        os.remove(temp_db)

    print("业务与数据层检查全部通过")


if __name__ == "__main__":
    main()