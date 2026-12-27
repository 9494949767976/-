#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
本地单词背诵工具（Gradio 版）

功能：
    1. 单词查询
    2. 添加新单词
    3. 随机抽取未掌握单词背诵
    4. 修改掌握状态

数据存储在同目录下的 words.json，字段：
    word / meaning / example / mastered
"""

import json
import os
import random
from typing import Dict, Tuple

import gradio as gr

# ---------------------------------------------------------------------------
# 常量 & 异常
# ---------------------------------------------------------------------------

# 单词库文件路径：放在脚本所在目录
try:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
except NameError:
    # Jupyter Notebook 环境没有 __file__，使用当前工作目录
    BASE_DIR = os.getcwd()

WORDS_FILE = os.path.join(BASE_DIR, "words.json")

class WordStoreError(Exception):
    """单词库读写异常（文件损坏、权限不足、磁盘错误等）。"""


# ---------------------------------------------------------------------------
# 数据层：读写 JSON
# ---------------------------------------------------------------------------

def load_words() -> Dict[str, dict]:
    """
    读取单词库。

    返回:
        {小写单词: {"word":..., "meaning":..., "example":..., "mastered": bool}}

    异常:
        WordStoreError: 文件读取失败或 JSON 格式非法
    """
    if not os.path.exists(WORDS_FILE):
        return {}

    try:
        with open(WORDS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as exc:
        raise WordStoreError(f"单词库文件损坏（JSON 解析失败）：{exc}") from exc
    except OSError as exc:
        raise WordStoreError(f"读取单词库文件失败：{exc}") from exc

    if not isinstance(data, dict):
        raise WordStoreError("单词库格式错误：顶层必须是 JSON 对象")

    # 清洗数据，防止手工编辑导致字段缺失
    cleaned: Dict[str, dict] = {}
    for key, item in data.items():
        if not isinstance(item, dict):
            continue
        cleaned[str(key)] = {
            "word": str(item.get("word", key)),
            "meaning": str(item.get("meaning", "")),
            "example": str(item.get("example", "")),
            "mastered": bool(item.get("mastered", False)),
        }
    return cleaned


def save_words(words: Dict[str, dict]) -> None:
    """
    保存单词库。

    采用「先写临时文件再原子替换」的方式，避免写入中途被中断导致数据丢失。

    异常:
        WordStoreError: 写入失败
    """
    tmp_path = WORDS_FILE + ".tmp"
    try:
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(words, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, WORDS_FILE)
    except OSError as exc:
        raise WordStoreError(f"保存单词库文件失败：{exc}") from exc


def normalize(word: str) -> str:
    """统一单词格式：去首尾空格 + 转小写，作为字典的键。"""
    return word.strip().lower()


# ---------------------------------------------------------------------------
# 业务层
# ---------------------------------------------------------------------------

def query_word(word: str) -> str:
    """查询单词，返回 Markdown 文本。"""
    key = normalize(word)
    if not key:
        return "️ 请输入要查询的单词。"

    try:
        words = load_words()
    except WordStoreError as exc:
        return f" {exc}"

    item = words.get(key)
    if item is None:
        return f" 单词「{word.strip()}」不存在，可以使用「添加新单词」把它加进来。"

    status = "✅ 已掌握" if item["mastered"] else " 未掌握"
    example = item["example"] or "（暂无例句）"
    return (
        f"**单词：** {item['word']}\n\n"
        f"**释义：** {item['meaning'] or '（暂无释义）'}\n\n"
        f"**例句：** {example}\n\n"
        f"**状态：** {status}"
    )


def add_word(word: str, meaning: str, example: str) -> str:
    """添加新单词。单词重复或输入为空时给出提示。"""
    key = normalize(word)
    if not key:
        return "️ 单词不能为空。"
    if not meaning.strip():
        return "️ 释义不能为空。"

    try:
        words = load_words()
        if key in words:
            return f"️ 单词「{key}」已存在，无需重复添加。"
        words[key] = {
            "word": key,
            "meaning": meaning.strip(),
            "example": example.strip(),
            "mastered": False,
        }
        save_words(words)
    except WordStoreError as exc:
        return f" {exc}"

    return f"✅ 已添加单词「{key}」，当前词库共 {len(words)} 个单词。"


def draw_word() -> Tuple[str, str, str | None]:
    """
    随机抽取一个未掌握的单词。

    返回:
        (单词展示 Markdown, 答案区 Markdown, 当前单词 key)
    """
    try:
        words = load_words()
    except WordStoreError as exc:
        return f" {exc}", "", None

    pending = [k for k, v in words.items() if not v["mastered"]]
    if not pending:
        return " 太棒了！当前没有未掌握的单词（或词库为空）。", "", None

    key = random.choice(pending)
    item = words[key]
    return (
        f"## {item['word']}\n\n> 剩余未掌握单词：**{len(pending)}** 个",
        "（点击「查看答案」显示释义和例句）",
        key,
    )


def show_answer(current_key: str | None) -> str:
    """显示当前单词的释义和例句。"""
    if not current_key:
        return "️ 请先抽取一个单词。"

    try:
        words = load_words()
    except WordStoreError as exc:
        return f" {exc}"

    item = words.get(current_key)
    if item is None:
        return " 该单词已不存在，请重新抽取。"

    example = item["example"] or "（暂无例句）"
    return f"**释义：** {item['meaning'] or '（暂无释义）'}\n\n**例句：** {example}"


def mark_mastered(current_key: str | None) -> Tuple[str, str, str, str | None]:
    """
    把当前背诵的单词标记为已掌握，并自动抽取下一个。

    返回:
        (状态提示, 单词展示, 答案区, 新的当前单词 key)
    """
    if not current_key:
        return "️ 请先抽取一个单词。", "", "", None

    try:
        words = load_words()
    except WordStoreError as exc:
        return f" {exc}", "", "", current_key

    if current_key not in words:
        return f" 单词「{current_key}」不存在，请重新抽取。", "", "", None

    words[current_key]["mastered"] = True
    try:
        save_words(words)
    except WordStoreError as exc:
        return f" {exc}", "", "", current_key

    word_md, answer_md, next_key = draw_word()
    return (
        f"✅ 「{current_key}」已标记为已掌握，继续下一个吧！",
        word_md,
        answer_md,
        next_key,
    )


def refresh_manage() -> Tuple[dict, str]:
    """
    刷新「掌握状态管理」页面。

    返回:
        (下拉框更新对象, 统计信息 Markdown)
    """
    try:
        words = load_words()
    except WordStoreError as exc:
        return gr.update(choices=[], value=None), f" {exc}"

    choices = [
        (f"{k}　{'✅ 已掌握' if v['mastered'] else ' 未掌握'}", k)
        for k, v in sorted(words.items())
    ]
    total = len(words)
    mastered = sum(1 for v in words.values() if v["mastered"])
    stats = f"**统计：** 共 {total} 个单词，已掌握 {mastered} 个，未掌握 {total - mastered} 个。"
    return gr.update(choices=choices, value=None), stats


def set_mastered(word_key: str | None, mastered: bool) -> Tuple[str, dict, str]:
    """手动修改某个单词的掌握状态。"""
    if not word_key:
        return "️ 请先在下拉框中选择一个单词。", gr.update(), ""

    try:
        words = load_words()
    except WordStoreError as exc:
        return f" {exc}", gr.update(), ""

    if word_key not in words:
        return f" 单词「{word_key}」不存在。", gr.update(), ""

    words[word_key]["mastered"] = bool(mastered)
    try:
        save_words(words)
    except WordStoreError as exc:
        return f" {exc}", gr.update(), ""

    msg = f"✅ 已将「{word_key}」设为{'已掌握' if mastered else '未掌握'}。"
    dropdown_update, stats = refresh_manage()
    return msg, dropdown_update, stats


# ---------------------------------------------------------------------------
# 界面层
# ---------------------------------------------------------------------------

def build_ui() -> gr.Blocks:
    """构建 Gradio 界面。"""
    with gr.Blocks(title="本地单词背诵工具") as demo:
        gr.Markdown("# 📚 本地单词背诵工具\n数据保存在同目录的 `words.json` 中，纯本地运行。")

        # ---------------- 标签页 1：查询 ----------------
        with gr.Tab(" 查询单词"):
            query_input = gr.Textbox(label="单词", placeholder="例如：apple")
            query_btn = gr.Button("查询", variant="primary")
            query_output = gr.Markdown()

            query_btn.click(query_word, inputs=query_input, outputs=query_output)
            # 回车也能触发查询
            query_input.submit(query_word, inputs=query_input, outputs=query_output)

        # ---------------- 标签页 2：添加 ----------------
        with gr.Tab("➕ 添加新单词"):
            add_word_input = gr.Textbox(label="单词", placeholder="例如：apple")
            add_meaning_input = gr.Textbox(label="释义", placeholder="例如：n. 苹果")
            add_example_input = gr.Textbox(
                label="例句", placeholder="例如：I ate an apple this morning.", lines=2
            )
            add_btn = gr.Button("添加", variant="primary")
            add_output = gr.Markdown()

            add_btn.click(
                add_word,
                inputs=[add_word_input, add_meaning_input, add_example_input],
                outputs=add_output,
            )

        # ---------------- 标签页 3：随机背诵 ----------------
        with gr.Tab("🧠 随机背诵"):
            # 保存当前正在背的单词 key
            current_word_state = gr.State(None)

            draw_btn = gr.Button("🎲 抽一个未掌握的单词", variant="primary")
            word_display = gr.Markdown("点击上方按钮开始背诵～")

            answer_btn = gr.Button(" 查看答案")
            answer_display = gr.Markdown()

            mastered_btn = gr.Button("✅ 我记住了（标记为已掌握）", variant="secondary")
            status_display = gr.Markdown()

            draw_btn.click(
                draw_word,
                outputs=[word_display, answer_display, current_word_state],
            )
            answer_btn.click(
                show_answer,
                inputs=current_word_state,
                outputs=answer_display,
            )
            mastered_btn.click(
                mark_mastered,
                inputs=current_word_state,
                outputs=[status_display, word_display, answer_display, current_word_state],
            )

        # ---------------- 标签页 4：掌握状态管理 ----------------
        with gr.Tab("⚙️ 掌握状态管理"):
            word_selector = gr.Dropdown(label="选择单词", choices=[], value=None)
            refresh_btn = gr.Button("🔄 刷新列表")

            with gr.Row():
                set_mastered_btn = gr.Button("标记为已掌握")
                set_unmastered_btn = gr.Button("标记为未掌握")

            manage_output = gr.Markdown()
            stats_display = gr.Markdown()

            refresh_btn.click(
                refresh_manage,
                outputs=[word_selector, stats_display],
            )
            set_mastered_btn.click(
                lambda key: set_mastered(key, True),
                inputs=word_selector,
                outputs=[manage_output, word_selector, stats_display],
            )
            set_unmastered_btn.click(
                lambda key: set_mastered(key, False),
                inputs=word_selector,
                outputs=[manage_output, word_selector, stats_display],
            )
            # 页面加载时自动刷新一次
            demo.load(refresh_manage, outputs=[word_selector, stats_display])

    return demo


if __name__ == "__main__":
    build_ui().launch()