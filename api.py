import logging
import time

from fastapi import FastAPI, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

import service
from store import WordStoreError


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)

app = FastAPI(
    title="本地单词背诵工具后端",
    version="1.1.0",
    description="提供单词查询、搜索分页、随机抽取、状态管理和统计接口。",
)


class AddWordRequest(BaseModel):
    word: str
    meaning: str
    example: str = ""


class SetStatusRequest(BaseModel):
    mastered: bool


def make_response(ok, msg, data=None, status_code=200):
    return JSONResponse(
        status_code=status_code,
        content={"ok": ok, "msg": msg, "data": data},
    )


def fail_status(msg):
    if "不存在" in msg:
        return 404
    if "不能为空" in msg or "已存在" in msg or "请选择" in msg or "请先" in msg or "不能小于" in msg or "必须" in msg:
        return 400
    return 500


@app.middleware("http")
async def log_request(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    cost_ms = (time.perf_counter() - start) * 1000
    logging.info(
        "%s %s -> %s %.1fms",
        request.method,
        request.url.path,
        response.status_code,
        cost_ms,
    )
    return response


@app.exception_handler(WordStoreError)
async def handle_store_error(request: Request, exc: WordStoreError):
    logging.error("词库异常: %s", exc)
    return make_response(False, str(exc), None, 500)


@app.exception_handler(Exception)
async def handle_unknown_error(request: Request, exc: Exception):
    logging.exception("未处理异常")
    return make_response(False, "服务器内部错误", None, 500)


@app.get("/")
def index():
    return make_response(True, "单词背诵工具后端运行中", {"version": "1.1.0"})


@app.get("/health")
def health():
    return make_response(True, "服务正常", {"status": "up"})


@app.get("/words")
def get_words(
    keyword: str = "",
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=200),
):
    res = service.list_words(keyword, page, page_size)
    if not res["ok"]:
        return make_response(False, res["msg"], None, 500)
    return make_response(True, res["msg"], res["data"])


@app.get("/words/{word}")
def get_word(word: str):
    res = service.query_word(word)
    if not res["ok"]:
        return make_response(False, res["msg"], None, fail_status(res["msg"]))
    return make_response(True, res["msg"], res["data"])


@app.post("/words")
def create_word(req: AddWordRequest):
    res = service.add_word(req.word, req.meaning, req.example)
    if not res["ok"]:
        return make_response(False, res["msg"], None, fail_status(res["msg"]))
    return make_response(True, res["msg"], res["data"], 201)


@app.put("/words/{word}/status")
def update_status(word: str, req: SetStatusRequest):
    res = service.set_mastered(word, req.mastered)
    if not res["ok"]:
        return make_response(False, res["msg"], None, fail_status(res["msg"]))
    return make_response(True, res["msg"], None)


@app.get("/stats")
def get_stats():
    res = service.get_stats()
    if not res["ok"]:
        return make_response(False, res["msg"], None, 500)
    return make_response(True, res["msg"], res["data"])


@app.get("/practice/next")
def practice_next():
    res = service.draw_word()
    if not res["ok"]:
        return make_response(False, res["msg"], None, 500)
    return make_response(True, res["msg"], res["data"])


@app.get("/practice/answer/{word}")
def practice_answer(word: str):
    res = service.show_answer(word)
    if not res["ok"]:
        return make_response(False, res["msg"], None, fail_status(res["msg"]))
    return make_response(True, res["msg"], res["data"])


@app.post("/practice/{word}/master")
def practice_master(word: str):
    res = service.mark_mastered(word)
    if not res["ok"]:
        return make_response(False, res["msg"], None, fail_status(res["msg"]))
    return make_response(True, res["msg"], None)


if __name__ == "__main__":
    import uvicorn
    from config import API_HOST, API_PORT

    uvicorn.run("api:app", host=API_HOST, port=API_PORT, reload=True)