import logging

import store
from store import WordStoreError


def _ok(msg, data=None):
    return {"ok": True, "msg": msg, "data": data}


def _fail(msg):
    return {"ok": False, "msg": msg, "data": None}


def normalize(word):
    return str(word).strip().lower()


def query_word(word):
    key = normalize(word)
    if not key:
        return _fail("单词不能为空")

    try:
        item = store.get_word(key)
    except WordStoreError as exc:
        return _fail(str(exc))

    if item is None:
        return _fail("单词不存在")
    return _ok("查询成功", item)


def add_word(word, meaning, example):
    key = normalize(word)
    if not key:
        return _fail("单词不能为空")
    if not str(meaning).strip():
        return _fail("释义不能为空")

    try:
        if store.word_exists(key):
            return _fail("单词已存在")

        meaning_text = str(meaning).strip()
        example_text = str(example).strip()
        store.add_word(key, meaning_text, example_text)
        item = {
            "word": key,
            "meaning": meaning_text,
            "example": example_text,
            "mastered": False,
        }
        logging.info("添加单词成功: %s", key)
        return _ok("添加成功", item)
    except WordStoreError as exc:
        return _fail(str(exc))


def draw_word():
    try:
        item = store.get_random_unmastered()
        pending = store.count_unmastered()
    except WordStoreError as exc:
        return _fail(str(exc))

    if item is None:
        return _ok("没有未掌握单词", None)

    return _ok(
        "抽取成功",
        {"key": item["word"], "item": item, "pending_count": pending},
    )


def show_answer(key):
    key = normalize(key)
    if not key:
        return _fail("请先抽取单词")

    try:
        item = store.get_word(key)
    except WordStoreError as exc:
        return _fail(str(exc))

    if item is None:
        return _fail("单词不存在")
    return _ok("获取成功", item)


def mark_mastered(key):
    key = normalize(key)
    if not key:
        return _fail("请先抽取单词")

    try:
        if store.get_word(key) is None:
            return _fail("单词不存在")
        store.update_mastered(key, True)
        logging.info("标记已掌握: %s", key)
        return _ok("标记成功")
    except WordStoreError as exc:
        return _fail(str(exc))


def list_words(keyword="", page=1, page_size=20):
    try:
        page = int(page)
        page_size = int(page_size)
    except (TypeError, ValueError):
        return _fail("分页参数错误")

    if page < 1:
        return _fail("页码不能小于1")
    if page_size < 1 or page_size > 200:
        return _fail("每页数量必须在1到200之间")

    try:
        items, total = store.list_words(keyword, page, page_size)
    except WordStoreError as exc:
        return _fail(str(exc))

    return _ok(
        "获取成功",
        {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
        },
    )


def set_mastered(key, mastered):
    key = normalize(key)
    if not key:
        return _fail("请选择单词")

    try:
        if not store.word_exists(key):
            return _fail("单词不存在")
        store.update_mastered(key, bool(mastered))
        return _ok("状态修改成功")
    except WordStoreError as exc:
        return _fail(str(exc))


def get_stats():
    try:
        data = store.get_stats()
        return _ok("获取成功", data)
    except WordStoreError as exc:
        return _fail(str(exc))