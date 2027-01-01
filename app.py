import logging
from urllib.parse import quote, urlencode

import gradio as gr
import httpx

from config import API_BASE_URL

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)


def api_get(path):
    try:
        resp = httpx.get(API_BASE_URL + path, timeout=5)
        return resp.json(), resp.status_code
    except httpx.HTTPError as exc:
        logging.error("请求后端失败: %s", exc)
        return {"ok": False, "msg": "后端未启动或连接失败", "data": None}, 0


def api_post(path, payload):
    try:
        resp = httpx.post(API_BASE_URL + path, json=payload, timeout=5)
        return resp.json(), resp.status_code
    except httpx.HTTPError as exc:
        logging.error("请求后端失败: %s", exc)
        return {"ok": False, "msg": "后端未启动或连接失败", "data": None}, 0


def api_put(path, payload):
    try:
        resp = httpx.put(API_BASE_URL + path, json=payload, timeout=5)
        return resp.json(), resp.status_code
    except httpx.HTTPError as exc:
        logging.error("请求后端失败: %s", exc)
        return {"ok": False, "msg": "后端未启动或连接失败", "data": None}, 0


def handle_query(word):
    key = quote(str(word).strip().lower(), safe="")
    res, _ = api_get("/words/" + key)
    if not res["ok"]:
        return "查询失败：" + res["msg"]

    item = res["data"]
    status = "已掌握" if item["mastered"] else "未掌握"
    example = item["example"] or "暂无例句"
    return (
        "单词：" + item["word"] + "\n\n"
        + "释义：" + (item["meaning"] or "暂无释义") + "\n\n"
        + "例句：" + example + "\n\n"
        + "状态：" + status
    )


def handle_add(word, meaning, example):
    res, _ = api_post(
        "/words",
        {"word": word, "meaning": meaning, "example": example},
    )
    return ("成功：" if res["ok"] else "失败：") + res["msg"]


def handle_draw():
    res, _ = api_get("/practice/next")
    if not res["ok"]:
        return res["msg"], "", None

    data = res["data"]
    if data is None:
        return res["msg"], "", None

    item = data["item"]
    word_md = "## " + item["word"] + "\n\n剩余未掌握：" + str(data["pending_count"])
    return word_md, "点击查看答案", data["key"]


def handle_answer(key):
    if not key:
        return "提示：请先抽取单词"

    safe_key = quote(str(key), safe="")
    res, _ = api_get("/practice/answer/" + safe_key)
    if not res["ok"]:
        return "提示：" + res["msg"]

    item = res["data"]
    return (
        "释义：" + (item["meaning"] or "暂无释义") + "\n\n"
        + "例句：" + (item["example"] or "暂无例句")
    )


def handle_mastered(key):
    if not key:
        return "提示：请先抽取单词", "", "", key

    safe_key = quote(str(key), safe="")
    res, _ = api_post("/practice/" + safe_key + "/master", {})
    if not res["ok"]:
        return "提示：" + res["msg"], "", "", key

    word_md, answer_md, next_key = handle_draw()
    return "成功：" + res["msg"], word_md, answer_md, next_key


def handle_refresh(keyword=""):
    params = urlencode({"keyword": keyword or "", "page": 1, "page_size": 200})
    res, _ = api_get("/words?" + params)
    if not res["ok"]:
        return gr.update(choices=[], value=None), "失败：" + res["msg"]

    rows = res["data"]["items"]
    choices = []
    for item in rows:
        key = item["word"]
        label = key + (" 已掌握" if item["mastered"] else " 未掌握")
        choices.append((label, key))

    stats_res, _ = api_get("/stats")
    if stats_res["ok"]:
        st = stats_res["data"]
        stats = (
            "共 " + str(st["total"]) + " 个，已掌握 " + str(st["mastered"])
            + " 个，未掌握 " + str(st["unmastered"]) + " 个"
        )
    else:
        stats = "统计获取失败"

    return gr.update(choices=choices, value=None), stats


def handle_set(key, mastered):
    if not key:
        dropdown, stats = handle_refresh()
        return "失败：请选择单词", dropdown, stats

    safe_key = quote(str(key), safe="")
    res, _ = api_put("/words/" + safe_key + "/status", {"mastered": mastered})
    dropdown, stats = handle_refresh()
    msg = ("成功：" if res["ok"] else "失败：") + res["msg"]
    return msg, dropdown, stats


def build_ui():
    with gr.Blocks(title="本地单词背诵工具") as demo:
        gr.Markdown("# 本地单词背诵工具")

        with gr.Tab("查询单词"):
            q_input = gr.Textbox(label="单词")
            q_btn = gr.Button("查询", variant="primary")
            q_out = gr.Markdown()
            q_btn.click(handle_query, inputs=q_input, outputs=q_out)
            q_input.submit(handle_query, inputs=q_input, outputs=q_out)

        with gr.Tab("添加新单词"):
            a_word = gr.Textbox(label="单词")
            a_meaning = gr.Textbox(label="释义")
            a_example = gr.Textbox(label="例句", lines=2)
            a_btn = gr.Button("添加", variant="primary")
            a_out = gr.Markdown()
            a_btn.click(handle_add, inputs=[a_word, a_meaning, a_example], outputs=a_out)

        with gr.Tab("随机背诵"):
            current_key = gr.State(None)
            draw_btn = gr.Button("抽取未掌握单词", variant="primary")
            word_md = gr.Markdown("点击按钮开始")
            answer_btn = gr.Button("查看答案")
            answer_md = gr.Markdown()
            mastered_btn = gr.Button("标记已掌握")
            status_md = gr.Markdown()

            draw_btn.click(handle_draw, outputs=[word_md, answer_md, current_key])
            answer_btn.click(handle_answer, inputs=current_key, outputs=answer_md)
            mastered_btn.click(
                handle_mastered,
                inputs=current_key,
                outputs=[status_md, word_md, answer_md, current_key],
            )

        with gr.Tab("掌握状态管理"):
            manage_search = gr.Textbox(label="搜索单词或释义")
            selector = gr.Dropdown(label="选择单词", choices=[])
            refresh_btn = gr.Button("刷新列表")
            set_yes = gr.Button("标记已掌握")
            set_no = gr.Button("标记未掌握")
            manage_out = gr.Markdown()
            stats_md = gr.Markdown()

            refresh_btn.click(
                handle_refresh,
                inputs=manage_search,
                outputs=[selector, stats_md],
            )
            manage_search.submit(
                handle_refresh,
                inputs=manage_search,
                outputs=[selector, stats_md],
            )
            set_yes.click(
                lambda key: handle_set(key, True),
                inputs=selector,
                outputs=[manage_out, selector, stats_md],
            )
            set_no.click(
                lambda key: handle_set(key, False),
                inputs=selector,
                outputs=[manage_out, selector, stats_md],
            )
            demo.load(handle_refresh, outputs=[selector, stats_md])

    return demo


if __name__ == "__main__":
    build_ui().launch()