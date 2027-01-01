一、项目定位
基于 Python 的本地单词背诵工具，采用前后端分离结构，支持单词查询、添加、随机背诵、状态管理、搜索分页和统计。

二、整体结构
界面层 Gradio 通过 HTTP 调用 FastAPI 后端，后端调用业务层和数据层，数据存储在本地 SQLite，同时兼容旧 words.json 自动迁移。

三、核心亮点

1. 分层清晰：配置、数据、业务、接口、界面各自独立。
2. 数据可靠：SQLite 参数化查询，写入临时文件原子替换，空库自动导入示例词。
3. 便于排查：统一日志、请求耗时统计、全局异常处理和明确状态码。
4. 交付规范：一键启动脚本、一键自动测试、Swagger 在线接口文档。

四、快速运行

1. 安装依赖：
   python -m pip install -r requirements.txt
2. 一键启动前后端：
   双击 start.bat，或执行 python run_all.py
3. 接口文档地址：
   http://127.0.0.1:8000/docs

五、自动测试
执行 python run_tests.py，依次检查业务层和接口层正常与异常场景。

六、目录说明
app.py：界面层
api.py：接口层
service.py：业务层
store.py：数据层
config.py：配置
run_all.py：一键启动
run_tests.py：一键测试
words.json：初始示例词库