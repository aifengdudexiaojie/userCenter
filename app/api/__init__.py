"""HTTP 接口层包入口。

本文件职责：
    存放 FastAPI 路由与依赖，是外部请求进入系统的第一站。

数据流：
    上游：HTTP 请求。
    下游：app/api/v1/*.py（路由）-> app/services/*.py（业务）。
"""
