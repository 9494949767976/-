import json
import logging
import os
import sqlite3
from contextlib import closing

from config import DATA_FILE, DB_FILE


class WordStoreError(Exception):
    pass


def _row_to_item(row):
    return {
        "word": row["word"],
        "meaning": row["meaning"],
        "example": row["example"],
        "mastered": bool(row["mastered"]),
    }


def _migrate_json(conn):
    if not os.path.exists(DATA_FILE):
        return

    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return

        for key, item in data.items():
            if not isinstance(item, dict):
                continue
            word = str(item.get("word", key)).strip().lower()
            if not word:
                continue
            conn.execute(
                "INSERT OR IGNORE INTO words(word, meaning, example, mastered) VALUES(?, ?, ?, ?)",
                (
                    word,
                    str(item.get("meaning", "")).strip(),
                    str(item.get("example", "")).strip(),
                    1 if item.get("mastered") else 0,
                ),
            )
        logging.info("旧词库数据迁移完成")
    except (OSError, json.JSONDecodeError) as exc:
        logging.warning("旧词库迁移失败: %s", exc)


def _connect():
    try:
        is_new = not os.path.exists(DB_FILE)
        conn = sqlite3.connect(DB_FILE)
        conn.row_factory = sqlite3.Row
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS words (
                word TEXT PRIMARY KEY,
                meaning TEXT NOT NULL,
                example TEXT NOT NULL DEFAULT '',
                mastered INTEGER NOT NULL DEFAULT 0
            )
            """
        )
       row = conn.execute("SELECT COUNT(*) AS cnt FROM words").fetchone()
if is_new or (row and int(row["cnt"]) == 0):
    _migrate_json(conn)
        conn.commit()
        return conn
    except sqlite3.Error as exc:
        logging.error("数据库连接失败: %s", exc)
        raise WordStoreError("数据库连接失败") from exc


def word_exists(word):
    try:
        with closing(_connect()) as conn:
            row = conn.execute(
                "SELECT 1 FROM words WHERE word = ?", (word,)
            ).fetchone()
            return row is not None
    except sqlite3.Error as exc:
        logging.error("查询数据库失败: %s", exc)
        raise WordStoreError("数据库查询失败") from exc


def get_word(word):
    try:
        with closing(_connect()) as conn:
            row = conn.execute(
                "SELECT word, meaning, example, mastered FROM words WHERE word = ?",
                (word,),
            ).fetchone()
            return _row_to_item(row) if row else None
    except sqlite3.Error as exc:
        logging.error("查询单词失败: %s", exc)
        raise WordStoreError("数据库查询失败") from exc


def list_words(keyword="", page=1, page_size=20):
    keyword = str(keyword or "").strip().lower()
    pattern = "%" + keyword + "%"
    offset = (page - 1) * page_size

    try:
        with closing(_connect()) as conn:
            total_row = conn.execute(
                "SELECT COUNT(*) AS total FROM words WHERE word LIKE ? OR meaning LIKE ?",
                (pattern, pattern),
            ).fetchone()
            total = int(total_row["total"]) if total_row else 0

            rows = conn.execute(
                """
                SELECT word, meaning, example, mastered
                FROM words
                WHERE word LIKE ? OR meaning LIKE ?
                ORDER BY word
                LIMIT ? OFFSET ?
                """,
                (pattern, pattern, page_size, offset),
            ).fetchall()
            return [_row_to_item(row) for row in rows], total
    except sqlite3.Error as exc:
        logging.error("查询列表失败: %s", exc)
        raise WordStoreError("数据库查询失败") from exc


def add_word(word, meaning, example):
    try:
        with closing(_connect()) as conn:
            conn.execute(
                "INSERT INTO words(word, meaning, example, mastered) VALUES(?, ?, ?, 0)",
                (word, meaning, example),
            )
            conn.commit()
    except sqlite3.Error as exc:
        logging.error("添加单词失败: %s", exc)
        raise WordStoreError("数据库写入失败") from exc


def update_mastered(word, mastered):
    try:
        with closing(_connect()) as conn:
            cur = conn.execute(
                "UPDATE words SET mastered = ? WHERE word = ?",
                (1 if mastered else 0, word),
            )
            conn.commit()
            return cur.rowcount > 0
    except sqlite3.Error as exc:
        logging.error("更新状态失败: %s", exc)
        raise WordStoreError("数据库写入失败") from exc


def get_random_unmastered():
    try:
        with closing(_connect()) as conn:
            row = conn.execute(
                """
                SELECT word, meaning, example, mastered
                FROM words
                WHERE mastered = 0
                ORDER BY RANDOM()
                LIMIT 1
                """
            ).fetchone()
            return _row_to_item(row) if row else None
    except sqlite3.Error as exc:
        logging.error("随机抽取失败: %s", exc)
        raise WordStoreError("数据库查询失败") from exc


def count_unmastered():
    try:
        with closing(_connect()) as conn:
            row = conn.execute(
                "SELECT COUNT(*) AS cnt FROM words WHERE mastered = 0"
            ).fetchone()
            return int(row["cnt"]) if row else 0
    except sqlite3.Error as exc:
        logging.error("统计未掌握失败: %s", exc)
        raise WordStoreError("数据库查询失败") from exc


def get_stats():
    try:
        with closing(_connect()) as conn:
            row = conn.execute(
                """
                SELECT
                    COUNT(*) AS total,
                    SUM(CASE WHEN mastered = 1 THEN 1 ELSE 0 END) AS mastered
                FROM words
                """
            ).fetchone()
            total = int(row["total"]) if row else 0
            mastered = int(row["mastered"]) if row and row["mastered"] is not None else 0
            return {
                "total": total,
                "mastered": mastered,
                "unmastered": total - mastered,
            }
    except sqlite3.Error as exc:
        logging.error("统计失败: %s", exc)
        raise WordStoreError("数据库查询失败") from exc