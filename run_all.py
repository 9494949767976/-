import subprocess
import sys
import time

import httpx

from config import API_BASE_URL, API_HOST, API_PORT


def wait_backend(timeout=15):
    start = time.time()
    while time.time() - start < timeout:
        try:
            resp = httpx.get(API_BASE_URL + "/health", timeout=1)
            if resp.status_code == 200:
                return True
        except httpx.HTTPError:
            pass
        time.sleep(0.5)
    return False


def main():
    cmd = [
        sys.executable,
        "-m",
        "uvicorn",
        "api:app",
        "--host",
        API_HOST,
        "--port",
        str(API_PORT),
    ]
    backend = subprocess.Popen(cmd)

    try:
        if not wait_backend():
    print("后端启动超时，请检查端口 " + str(API_PORT) + " 是否被占用")
    return

       print("后端已启动：" + API_BASE_URL)
print("接口文档地址：" + API_BASE_URL + "/docs")
import app as frontend

frontend.build_ui().launch(inbrowser=True)
    except KeyboardInterrupt:
        print("收到退出信号")
    finally:
        backend.terminate()
        try:
            backend.wait(timeout=5)
        except subprocess.TimeoutExpired:
            backend.kill()


if __name__ == "__main__":
    main()