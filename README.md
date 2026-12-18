# userCenter

用户中心服务：账号、角色、权限（RBAC）与登录会话。基于 FastAPI + SQLAlchemy 2 + PostgreSQL。

## 技术栈

- Python 3.12、FastAPI、SQLAlchemy 2.x、Alembic、psycopg 3
- 认证：Access Token（JWT HS256）+ Refresh Token（数据库存 SHA-256 哈希，支持轮换/吊销）
- 密码：bcrypt（`passlib`）
- 测试：pytest、httpx TestClient；代码检查：ruff

## 目录结构

```
app/
├── main.py              # 装配路由、异常处理器、/health
├── api/                 # HTTP 层
│   ├── deps.py          # DbSession / CurrentUser / require_permission
│   └── v1/              # users.py、auth.py、admin.py 路由
├── core/                # config.py 配置、security.py 密码与 JWT、exceptions.py 业务异常
├── db/                  # base.py（Base+命名约定）、session.py（engine/Session/get_db）
├── models/              # 6 张表的 ORM 映射 + base.py 公共 Mixin + enums.py 状态枚举
├── schemas/             # Pydantic DTO（入参校验 / 出参裁剪）
├── repositories/        # 查询封装（base.py 通用 + user_repo.py / session_repo.py）
├── services/            # 业务规则与事务边界（user_service.py、auth_service.py）
└── scripts/             # 建库、schema 快照等一次性/只读脚本
alembic/                 # 迁移环境与 versions/
tests/                   # pytest 用例与夹具
scripts/check.ps1        # 一键门禁：ruff -> pytest -> alembic check
```

## 请求数据流

```
HTTP -> app/api/v1/*.py -> app/services/*.py -> app/repositories/*.py
     -> app/models/*.py -> PostgreSQL（app/db/session.py 提供连接）
app/schemas/*.py 在入口校验请求、在出口序列化响应；
异常由 app/core/exceptions.py 抛出，app/main.py 统一转 JSON。
```

## 快速开始

```powershell
# 1. 安装依赖（虚拟环境已存在时跳过创建）
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-dev.txt

# 2. 准备环境变量：复制 .env.example 为 .env，填写 DATABASE_URL 和 SECRET_KEY
Copy-Item .env.example .env   # 已有 .env 则直接编辑

# 3. 创建 userCenter_dev / userCenter_test 两个空库（本机无需 psql）
.\.venv\Scripts\python.exe app\scripts\create_databases.py

# 4. 执行迁移（默认连 .env 里的 userCenter_dev）
.\.venv\Scripts\alembic.exe upgrade head

# 5. 启动服务
.\.venv\Scripts\uvicorn.exe app.main:app --reload
# 打开 http://127.0.0.1:8000/docs
```

测试库迁移（仅首次或迁移变更后）：

```powershell
$env:DATABASE_URL = "<把 .env 里的 userCenter_dev 换成 userCenter_test>"
.\.venv\Scripts\alembic.exe upgrade head
Remove-Item Env:DATABASE_URL
```

## 接口一览

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/health` | 探活 |
| POST | `/api/v1/auth/register` | 注册 |
| POST | `/api/v1/auth/login` | 登录，返回 access/refresh token |
| POST | `/api/v1/auth/refresh` | 刷新令牌（旧 refresh 立即失效） |
| POST | `/api/v1/auth/logout` | 吊销 refresh token |
| GET/POST | `/api/v1/users` | 用户列表（需登录）/ 创建用户 |
| GET | `/api/v1/admin/ping` | 需 `admin:ping` 权限的探针接口 |

## 开发约定

- 分层方向：`api -> services -> repositories -> models`；DTO 只在 api 与 service 边界使用。
- 只有 service 层调用 `commit()`；repository 只查询/添加，不提交。
- 模型只描述表结构；查询写在 repository；业务规则写在 service。
- 禁止用 `Base.metadata.create_all()` 建表，必须走 Alembic。
- 禁止把 `.env` 提交到仓库；`DATABASE_URL` 只通过环境变量/`.env` 提供。
- 每次改动后跑门禁：

```powershell
powershell -NoProfile -File scripts\check.ps1
```

## 门禁内容

1. `ruff check app tests`
2. `pytest -q`（使用 `userCenter_test`，每用例事务回滚）
3. `alembic check`（模型与迁移一致）
