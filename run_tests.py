import subprocess
import sys


def run_one(script_name):
    print("开始执行：" + script_name)
    result = subprocess.run([sys.executable, script_name])
    if result.returncode != 0:
        print("失败：" + script_name)
        return False
    print("通过：" + script_name)
    return True


def main():
    scripts = ["test_check.py", "test_api.py"]
    for name in scripts:
        if not run_one(name):
            sys.exit(1)
    print("全部自动测试通过")


if __name__ == "__main__":
    main()