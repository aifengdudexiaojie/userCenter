# userCenter 改造执行手册（分步 · 可验证）

- 版本：v1.0（2026-12-09）
- 适用仓库：`D:\project\userCenter`
- 目标读者：本项目的执行者（你自己或接手的工程师）
- 使用方式：**从 Phase 0 开始按顺序执行，每完成一步就跑该步的「验证」，输出符合「期望」再进入下一步。**

> 本手册对"完成"的定义只有一个：**该步的验证命令跑出了预期输出**。代码写完、看起来对、我觉得没问题，都不算完成。

---

## 0. 现状与目标

### 现状（实测）

| 项目 | 事实 |
| --- | --- |
| 代码规模 | 21 个文件，Python 17 个，最大文件 144 行 |
| 技术栈 | FastAPI 0.165.2 / SQLAlchemy 2.1.10 / Alembic 1.20.1 / psycopg 3.3.9 / pydantic-settings 2.16.4 / passlib 1.9.6 + bcrypt 5.1.0 / python-jose 3.5.0 |
| 数据库 | PostgreSQL 18.6，UTF8，时区 Asia/Shanghai，`postgres` 为超级用户 |
| 数据 | 6 张业务表存在，全部 0 行；`alembic_version = 46ae31d5fc7c` |
| 已实现 | 6 个 ORM 模型、engine/session、Settings、`GET /health` |
| 未实现 | 路由、DTO、service、repository、认证、RBAC 校验、真正的测试 |
| 版本控制 | **无 git 仓库** |
| 依赖清单 | **无** requirements.txt / pyproject |
| 工具 | 有 git 2.55、uv；**没有** psql / createdb / pg_dump / pytest / ruff |
| 当前故障 | `connection.py:33` 用了 `Generator`/`Session` 但未导入，`import app.models` 与 `alembic` 全部 `NameError` |

### 改完之后外部可见的变化

1. 新人克隆仓库后，`alembic upgrade head` 一条命令即可从空库建出全部 6 张表；`alembic downgrade base` 可完整回退。
2. 能注册、登录、拿 token、按权限访问接口；密码只存哈希，接口永不返回 `password_hash`。
3. 每改一次表结构都有对应迁移，`alembic check` 能把"改了模型忘写迁移"挡在提交前。
4. 一条 `scripts/check.ps1` 跑完 lint、测试、迁移一致性检查。

### 本期不做

- 不做前端、不做网关、不做多租户（模型里没有 `tenant_id`）。
- 不做 RBAC 的缓存层（Redis）与权限树接口。
- 不改表名、列名（改就属于数据迁移，单独排期）。
- 不引入 async SQLAlchemy（若后续要上，见附录 D）。

---

## 1. 执行前检查（5 分钟）

| 检查项 | 命令 | 期望 |
| --- | --- | --- |
| 在正确目录 | `pwd` | `D:\project\userCenter` |
| git 可用 | `git --version` | `git version 2.55.x` |
| Python 可用 | `.\.venv\Scripts\python.exe -V` | `Python 3.12.x` |
| 数据库可达 | `.\.venv\Scripts\python.exe -m app.test_models` | 能打印 6 张表（当前会报 NameError，Phase 0.5 修复后恢复） |
| 当前迁移版本 | `.\.venv\Scripts\alembic.exe current` | `46ae31d5fc7c`（Phase 0.5 之后） |

> 说明：`.\.venv\Scripts\python.exe` 必须从项目根目录执行；`app` 是包，用 `-m` 方式运行脚本，不要用 `python app\test_models.py`（会 `ModuleNotFoundError`）。

---

## 2. 全局规则

### Git 规则

- `main` 永远保持可运行；**每个阶段一个分支**，该阶段门禁通过后 `git merge --no-ff` 回 `main`。
- **一小步一提交**：一次提交只做一件事，出问题能单独 `git revert`。
- 提交信息格式：`类型(范围): 中文说明`，类型取 `chore | fix | refactor | feat | test | docs`。
- 每阶段开始打标签 `phase-N-start`；整体回退用 `git reset --hard phase-N-start`。
- 本机 `core.autocrlf=true`，靠 `.gitattributes` 统一换行，不改全局配置。

### 回滚速查

| 场景 | 命令 |
| --- | --- |
| 改了没提交，想全部还原 | `git restore .` |
| 只想还原某个文件 | `git restore app\models\user.py` |
| 已提交、要撤销这次提交（保留改动） | `git reset --soft HEAD~1` |
| 已提交、要彻底撤销 | `git revert <sha>` |
| 整个阶段作废 | `git reset --hard phase-N-start` |
| 合并后发现不对 | `git revert -m 1 <merge-sha>` |

### 红线（违反任何一条就停下）

1. **Phase 2 开始到 Phase 4.8 之间，禁止运行 `alembic revision --autogenerate` 和 `alembic check`**。此期间模型已改、库还是旧结构，任何 autogenerate 都会产出破坏性差异。唯一一次 `alembic check` 在步骤 4.8。
2. 永远不调用 `Base.metadata.create_all()`（会和 Alembic 打架，导致"库里有表但迁移不知道"）。
3. 不在模型里写查询、不写业务规则、不写 `commit()`。
4. 任何一步验证失败，停下来按「失败处理」排查；**不删测试、不跳过、不放宽断言**。
5. 提交前 `git status` 必须干净以外的内容只剩你本次要提交的文件；`.env` 永远不出现。

### 默认决策（可改，改了按附录 D 调整）

| 决策 | 默认选择 | 影响 |
| --- | --- | --- |
| A. 权限粒度 | 保持「模块 × view/query/operate」唯一（现状） | Phase 3.8 不改 `uk_permission_module_type` |
| B. 事务提交位置 | service 层 `commit()`，`get_db` 只 rollback/close | Phase 2.2、5.4 |
| C. 软删除语义 | 允许注销后重新注册（部分唯一索引） | Phase 3.9 必做 |

---

## Phase 0 · 可回滚起点

- 分支：直接在 `main`
- 预估：0.5 天
- 完成标志：git 仓库建立，代码可运行，口令已轮换，`.env` 未入库。

### 0.1 初始化仓库

**目的**：让后续每一步都有回退点。

**操作**
```powershell
git init -b main
```

**验证**
```powershell
git rev-parse --is-inside-work-tree
git branch --show-current
```

**期望**：`true` / `main`（本机 `init.defaultBranch=master`，所以必须显式 `-b main`）

**失败处理**：报 `not a git repository` 说明不在项目根目录，`cd D:\project\userCenter` 重试。

**提交**：无（还没有可提交的保护网）

---

### 0.2 写 `.gitignore`

**目的**：把虚拟环境、字节码、**真实口令文件**挡在版本库外。

**操作**：新建 `.gitignore`，内容为：
```gitignore
.venv/
__pycache__/
*.py[cod]
*.egg-info/
.pytest_cache/
.ruff_cache/
.env
.env.*
!.env.example
backup/
*.log
```

**验证**
```powershell
git check-ignore -v .env .venv __pycache__
git status --porcelain
```

**期望**：第一条输出 3 行（分别匹配到规则）；第二条的输出里**不出现** `.venv/`、`__pycache__/`、`.env`。

**失败处理**：若 `.env` 仍出现在 `git status`，检查是否有 `!` 规则把它重新包含进来。

**提交**：无

---

### 0.3 写 `.gitattributes`

**目的**：本机 `core.autocrlf=true`，统一换行属性，避免后续每个文件都显示"整文件改动"。

**操作**：新建 `.gitattributes`，内容为：
```gitattributes
* text=auto
*.py text eol=lf
*.md text eol=lf
```

**验证**
```powershell
git check-attr text -- app/main.py
```

**期望**：`app/main.py: text: auto`

**提交**：无

---

### 0.4 写 `.env.example`

**目的**：给后来者一个"要配什么"的模板，同时保证真实口令不入库。

**操作**：新建 `.env.example`，内容为：
```dotenv
# 复制为 .env 后填写真实值；.env 已被 .gitignore 忽略
DATABASE_URL=postgresql://postgres:CHANGE_ME@localhost:5432/userCenter
```

**验证**
```powershell
git check-ignore .env
git check-ignore .env.example
```

**期望**：第一条输出 `.env`；第二条**无输出**且退出码为 1（表示未被忽略）。

**提交**：无

---

### 0.5 修复当前导入错误（先复现，再修）

**目的**：`connection.py` 第 33 行用了 `Generator`/`Session` 但没导入，整个项目现在 `import` 就崩，任何验证都跑不了。

**操作 1：复现**
```powershell
.\.venv\Scripts\python.exe -c "import app.models"
```

**期望（复现成功）**：`NameError: name 'Generator' is not defined`

**操作 2：修改** `app/database/connection.py` 顶部导入区，改成：
```python
from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings
```

并删除 `get_db` 里那行残留注释：
```python
        db.commit()          # 现在的版本缺这一行
```
改为：
```python
        db.commit()
```

> 说明：此刻先补上 commit 让行为正确；Phase 2 会把 commit 移到 service 层，届时这里只保留 rollback/close。

**验证**
```powershell
.\.venv\Scripts\python.exe -c "import app.models; print('models ok')"
.\.venv\Scripts\python.exe -m app.test_models
.\.venv\Scripts\alembic.exe current
```

**期望**：`models ok`；打印 6 张表与字段；`46ae31d5fc7c`

**失败处理**：若 `Session` 仍报未定义，确认是 `from sqlalchemy.orm import ... Session`（不是 `sqlalchemy.Session`）。

**提交**
```powershell
git add -A
git commit -m "fix(db): 补 Generator/Session 导入，修复 get_db 注解导致的 NameError"
```

---

### 0.6 固化基线快照并打标签

**目的**：把"可运行的现状"固定成回退点。

**操作**
```powershell
git tag pre-refactor
git log --oneline
```

**验证**
```powershell
git status --porcelain
git ls-files | Measure-Object -Line
git ls-files | Select-String "\.env$|\.venv"
git tag -l
```

**期望**：工作区干净；文件数约 20；搜索 `.env`/`.venv` **无结果**；标签列表含 `pre-refactor`。

**失败处理**：若 `git ls-files` 出现 `.env`，立刻 `git rm --cached .env` 并检查 `.gitignore`。

**提交**：无（0.5 已提交）

---

### 0.7 轮换数据库口令

**目的**：`.env` 里的明文口令已经裸放了一段时间，且接下来要长期使用，先换掉。

**操作 1：改口令**（用一个临时脚本执行，注意 `ALTER USER` 需要超级用户，本机 `postgres` 是超级用户）

```powershell
$env:PYTHONPATH="D:\project\userCenter"
$code = @'
import psycopg
DSN = "postgresql://postgres:<旧口令>@localhost:5432/postgres"
with psycopg.connect(DSN, autocommit=True) as conn:
    conn.execute("ALTER USER postgres WITH PASSWORD %s", ("<新口令>",))
    print("password rotated")
'@
$code | .\.venv\Scripts\python.exe -
```

**操作 2：同步 `.env`**
```dotenv
DATABASE_URL=postgresql://postgres:<新口令>@localhost:5432/userCenter
```

**验证**

```powershell
.\.venv\Scripts\alembic.exe current
```
再用旧口令连一次，应报认证失败：
```powershell
$code = @'
import psycopg
try:
    psycopg.connect("postgresql://postgres:<旧口令>@localhost:5432/userCenter", connect_timeout=3)
    print("STILL VALID")
except Exception as e:
    print("rejected:", type(e).__name__)
'@
$code | .\.venv\Scripts\python.exe -
```

**期望**：`alembic current` 仍输出 `46ae31d5fc7c`；旧口令输出 `rejected: OperationalError`

**失败处理**：口令含 `@`、`#`、`/` 等字符时，必须 URL 编码后再写进 DSN，否则会被解析成别的字段。

**提交**：无（`.env` 被忽略）

---

### 0.8 确认口令从未进入版本库

**目的**：轮换只解决"以后"，还要确认历史里没有。

**操作**

```powershell
git log --all --stat -- .env
git grep -n "postgres:" $(git rev-list --all)
```

**期望**：两条命令都**没有任何输出**（说明 `.env` 从未被追踪）。

**失败处理**：若第一条有输出，说明 0.2 的忽略规则之前就提交过 `.env`；用 `git filter-repo` 清理历史后再继续（这一步需要单独确认）。

---

### 0.9 Phase 0 门禁

**操作**

```powershell
.\.venv\Scripts\python.exe -m app.test_models
.\.venv\Scripts\python.exe -m app.test_relationships
.\.venv\Scripts\alembic.exe current
git status --porcelain
```

**期望**：前两条正常打印（表数量 6、关系 7 条）；`46ae31d5fc7c`；工作区干净。

**完成标志**：以上全部符合，可以进入 Phase 1。

---

## Phase 1 · 依赖与工具链

- 分支：`chore/tooling`
- 预估：0.5 天
- 完成标志：依赖可复现安装，ruff 与 pytest 可运行，配置就位。

### 1.1 建分支

```powershell
git switch -c chore/tooling
git branch --show-current
```
**期望**：`chore/tooling`

---

### 1.2 固化运行时依赖

**操作**
```powershell
.\.venv\Scripts\python.exe -m pip freeze > requirements.txt
```

**验证**
```powershell
.\.venv\Scripts\python.exe -m pip check
Select-String -Path requirements.txt -Pattern "^(SQLAlchemy|fastapi|alembic|psycopg|pydantic-settings|passlib|bcrypt|python-jose)=="
```

**期望**：`No broken requirements found.`；匹配到 8 行且版本号精确（如 `SQLAlchemy==2.1.10`）。

**失败处理**：`pip freeze` 会把开发依赖也写进去，属正常；Phase 1.3 再单独拆开发依赖。

---

### 1.3 安装开发工具

**操作**
```powershell
.\.venv\Scripts\python.exe -m pip install pytest ruff httpx
```

**验证**
```powershell
.\.venv\Scripts\python.exe -m pytest --version
.\.venv\Scripts\python.exe -m ruff --version
.\.venv\Scripts\python.exe -c "import httpx; print(httpx.__version__)"
```

**期望**：三个版本号都能打印。

**失败处理**：若离线导致安装失败，**记录报错原文**，跳过 1.3–1.5，先做 Phase 2；Phase 7 之前必须补上（否则没有自动化测试）。

---

### 1.4 拆分开发依赖清单

**操作**：新建 `requirements-dev.txt`，写入（版本号用 1.3 实际装到的版本）：
```text
pytest==<实际版本>
ruff==<实际版本>
httpx==<实际版本>
```

**验证**
```powershell
.\.venv\Scripts\python.exe -m pip install --dry-run -r requirements.txt -r requirements-dev.txt
```

**期望**：`Would install ...` 或无变更提示，无冲突报错。

---

### 1.5 配置 ruff 与 pytest

**操作**：新建 `pyproject.toml`：
```toml
[tool.ruff]
line-length = 100
target-version = "py312"
extend-exclude = [".venv", "alembic/versions"]

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B"]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["."]
```

**验证**
```powershell
.\.venv\Scripts\python.exe -m ruff check app --statistics
.\.venv\Scripts\python.exe -m pytest --collect-only
```

**期望**：ruff 输出统计表（**把当前告警条数记下来，作为基线**）；pytest 无测试，退出码 5（`no tests ran`）属预期。

**失败处理**：`pytest` 报 `unrecognized arguments` 时，说明版本过低，升级到 8.x。

---

### 1.6 提交并跑阶段门禁

```powershell
git add -A
git commit -m "chore: 锁定依赖并接入 ruff/pytest 配置"
git status --porcelain
.\.venv\Scripts\python.exe -m app.test_models
```

**期望**：提交成功、工作区干净、表仍为 6 张（无回归）。

---

## Phase 2 · 拆 Base 与 Session

- 分支：`refactor/db-layer`
- 预估：1 天
- 完成标志：模型不再依赖 `.env` 与 engine；alembic 与两个脚本仍可用。

> 本阶段起进入**冻结期**：禁止 `autogenerate` / `alembic check`，直到 4.8。

### 2.1 建分支

```powershell
git switch -c refactor/db-layer
```

---

### 2.2 新建 `app/db/base.py`（只有基类与命名约定）

**目的**：模型只需要"表结构基类"，不该顺带创建 engine、读取口令。

**操作**：新建 `app/db/__init__.py`（空文件）与 `app/db/base.py`：
```python
from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

# 统一约束命名：以后 autogenerate 生成的迁移可读、可回滚
NAMING_CONVENTION = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)
```

> 注意：`ck` 约定会拼接 `%(constraint_name)s`，所以 Phase 3 里 `CheckConstraint` 的 `name` 只能写短词根（如 `status`），不能写 `ck_sys_user_status`，否则会变成 `ck_sys_user_ck_sys_user_status`。

**验证**
```powershell
.\.venv\Scripts\python.exe -c "from app.db.base import Base; print(sorted(Base.metadata.naming_convention))"
```

**期望**：`['ck', 'fk', 'ix', 'pk', 'uq']`

---

### 2.3 新建 `app/db/session.py`

**操作**：
```python
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings

engine = create_engine(
    settings.DATABASE_URL,
    echo=settings.SQL_ECHO,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)


def get_db() -> Generator[Session, None, None]:
    """只负责会话生命周期；提交由 service 层负责。"""
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
```

**验证**
```powershell
.\.venv\Scripts\python.exe -c "from app.db.session import engine, SessionLocal; print(engine.echo, SessionLocal.kw['expire_on_commit'])"
```

**期望**：`False False`

**失败处理**：`KeyError: 'expire_on_commit'` 说明 sessionmaker 参数没传进去，检查拼写。

---

### 2.4 同一提交内切换所有 `Base` 导入方

**目的**：`Base` 搬家会同时打断 6 个模型、Alembic、两个验证脚本，必须一次改完。

**操作**：把下列文件的 `from app.database.connection import Base` 改为 `from app.db.base import Base`：

| 文件 | 位置 |
| --- | --- |
| `app/models/user.py` | 第 17 行 |
| `app/models/role.py` | 第 18 行 |
| `app/models/permission.py` | 第 18 行 |
| `app/models/user_role.py` | 第 16 行 |
| `app/models/role_permission.py` | 第 17 行 |
| `app/models/user_session.py` | 第 21 行 |
| `alembic/env.py` | 第 5 行 |
| `app/test_models.py` | 第 1 行 |
| `app/test_relationships.py` | 第 4 行 |

**验证**
```powershell
Select-String -Path app,alembic -Pattern "database\.connection" -Recurse
.\.venv\Scripts\python.exe -c "import app.models; print('ok')"
.\.venv\Scripts\python.exe -m app.test_models
.\.venv\Scripts\python.exe -m app.test_relationships
.\.venv\Scripts\alembic.exe current
```

**期望**：第一条无命中；`ok`；两个脚本正常；`46ae31d5fc7c`

**失败处理**：`cannot import name 'Base'` 说明还有文件没改，重新跑第一条搜索。

---

### 2.5 验证"模型与配置解耦"

**目的**：这是本次拆分唯一真正要证明的事——导入模型不再需要 `.env`。

**操作**
```powershell
Rename-Item .env .env.bak
.\.venv\Scripts\python.exe -c "import app.models; print('no-env ok')"
Rename-Item .env.bak .env
```

**期望**：中间那条输出 `no-env ok`；最后 `.env` 已还原（`Test-Path .env` 为 True）。

**失败处理**：若报 `DATABASE_URL Field required`，说明 `app/db/base.py` 仍间接 import 了 `app.core.config`（常见于把 `Base` 和 `engine` 留在同一文件）。改法：确认 `app/db/base.py` 只 import `sqlalchemy`。

---

### 2.6 扩展 Settings

**操作**：`app/core/config.py` 改为：
```python
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).parent.parent.parent


class Settings(BaseSettings):
    ENV: str = "dev"
    SQL_ECHO: bool = False

    DATABASE_URL: str
    SECRET_KEY: str = "change-me-in-env"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
```

**验证**
```powershell
.\.venv\Scripts\python.exe -c "from app.core.config import settings; print(settings.ENV, settings.SQL_ECHO, settings.ACCESS_TOKEN_EXPIRE_MINUTES)"
```

**期望**：`dev False 30`

**配套**：生成一个随机密钥写进 `.env` 与 `.env.example`（两者都加，示例里留空值即可）：
```powershell
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
```
```dotenv
SECRET_KEY=<粘贴上一步输出>
SQL_ECHO=false
```

**失败处理**：`.env` 里若有 `ENV=` 冲突值会覆盖默认，属预期。

---

### 2.7 删除旧的 `app/database/connection.py`

**操作**
```powershell
git rm app\database\connection.py
Remove-Item -Recurse -Force app\database\__pycache__ -ErrorAction SilentlyContinue
Remove-Item -Recurse -Force app\database -ErrorAction SilentlyContinue
```

**验证**
```powershell
Select-String -Path app,alembic -Pattern "database\.connection" -Recurse
.\.venv\Scripts\python.exe -m app.test_models
.\.venv\Scripts\alembic.exe current
```

**期望**：搜索无命中；脚本正常；`46ae31d5fc7c`

---

### 2.8 提交并跑阶段门禁

```powershell
git add -A
git commit -m "refactor(db): 拆分 Base 与 Session 工厂，模型不再依赖 engine"
.\.venv\Scripts\python.exe -m app.test_models
.\.venv\Scripts\python.exe -m app.test_relationships
.\.venv\Scripts\alembic.exe current
.\.venv\Scripts\python.exe -m ruff check app
```

**期望**：全部通过（ruff 告警数不超过 1.5 记录的基线）。

---

## Phase 3 · 模型收敛与语义修订

- 分支：`refactor/models`
- 预估：1.5 天
- 完成标志：6 个模型共用 Mixin，约束/索引符合设计，快照差异与预期完全一致。

> **冻结期**：本阶段禁止 `autogenerate` 与 `alembic check`。验证一律用 `scripts/schema_snapshot.py` 的快照对比。

### 3.1 建分支与快照工具

**操作**：`git switch -c refactor/models`，然后新建 `scripts/schema_snapshot.py`：
```python
"""只读导出 ORM 元数据，用于改造前后等价性对比。

用法（项目根目录）：
    .\\.venv\\Scripts\\python.exe scripts\\schema_snapshot.py > backup\\schema_before.txt
输出纯 ASCII，按名称排序，避免控制台编码与列顺序造成噪声。
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.db.base import Base  # noqa: E402
import app.models  # noqa: E402,F401  确保所有表已注册


def yes_no(value: bool) -> str:
    return "YES" if value else "NO"


def main() -> None:
    for table in sorted(Base.metadata.tables.values(), key=lambda t: t.name):
        print(f"TABLE {table.name} columns={len(table.columns)}")
        for col in sorted(table.columns, key=lambda c: c.name):
            default = "-" if col.server_default is None else str(col.server_default.arg)
            print(
                f"  COL {col.name} type={col.type} nullable={yes_no(col.nullable)} default={default}"
            )
        for con in sorted(table.constraints, key=lambda c: (type(c).__name__, c.name or "")):
            cols = getattr(con, "columns", None)
            cols_text = ",".join(c.name for c in cols) if cols else "-"
            print(
                f"  CON {type(con).__name__} name={con.name or '-'} "
                f"cols={cols_text} expr={getattr(con, 'sqltext', '-')}"
            )
        for idx in sorted(table.indexes, key=lambda i: i.name or ""):
            where = idx.dialect_options["postgresql"].get("where")
            print(
                f"  IDX {idx.name} unique={yes_no(idx.unique)} "
                f"cols={','.join(c.name for c in idx.columns)} where={where if where is not None else '-'}"
            )


if __name__ == "__main__":
    main()
```

**验证**
```powershell
New-Item -ItemType Directory -Force -Path backup | Out-Null
.\.venv\Scripts\python.exe scripts\schema_snapshot.py > backup\schema_before.txt
(Select-String -Path backup\schema_before.txt -Pattern "^TABLE").Count
(Select-String -Path backup\schema_before.txt -Pattern "^  COL").Count
```

**期望**：`6`；`54`（user 14 / role 10 / permission 8 / user_role 5 / role_permission 5 / session 12）

**失败处理**：列数不是 54 说明基线已被改动，先 `git status` 确认模型没被改过，再重跑。

---

### 3.2 新增 Mixin

**操作**：新建 `app/models/base.py`：
```python
from __future__ import annotations

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, SmallInteger, func, text
from sqlalchemy.orm import Mapped, mapped_column


class PKMixin:
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)


class CreatedAtMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )


class TimestampMixin(CreatedAtMixin):
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
        onupdate=func.now(),
    )


class SoftDeleteMixin:
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class StatusMixin:
    status: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, default=1, server_default=text("1")
    )
```

**验证**
```powershell
.\.venv\Scripts\python.exe -c "from app.models.base import PKMixin, CreatedAtMixin, TimestampMixin, SoftDeleteMixin, StatusMixin; print('ok')"
```

**期望**：`ok`

---

### 3.3 改造 `sys_user`（一个提交）

**操作**：`app/models/user.py` 改为继承 `PKMixin, TimestampMixin, SoftDeleteMixin, StatusMixin, Base`，删除文件中重复的 `id`、`status`、`created_at`、`updated_at`、`deleted_at` 五处定义。改造后结构：

```python
class SysUser(PKMixin, TimestampMixin, SoftDeleteMixin, StatusMixin, Base):
    __tablename__ = "sys_user"

    username: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    email: Mapped[str | None] = mapped_column(String(100), nullable=True, unique=True)
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True, unique=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    nickname: Mapped[str | None] = mapped_column(String(50), nullable=True)
    real_name: Mapped[str | None] = mapped_column(String(50), nullable=True)
    avatar: Mapped[str | None] = mapped_column(String(255), nullable=True)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_login_ip: Mapped[str | None] = mapped_column(String(45), nullable=True)

    user_roles: Mapped[list["SysUserRole"]] = relationship(
        "SysUserRole", foreign_keys="SysUserRole.user_id", back_populates="user"
    )
    sessions: Mapped[list["SysUserSession"]] = relationship(
        "SysUserSession", back_populates="user"
    )
```

**验证**

```powershell
.\.venv\Scripts\python.exe scripts\schema_snapshot.py > backup\schema_tmp.txt
Compare-Object (Get-Content backup\schema_before.txt) (Get-Content backup\schema_tmp.txt)
```

**期望**：**无输出**（纯重构，DDL 完全等价）

**失败处理**：若出现 `COL ... default=` 差异，说明 `server_default` 写法变了；若出现 `COL created_at` 缺失，说明 Mixin 没被继承（MRO 顺序写成 `Base` 在前）。

**提交**：`refactor(models): sys_user 改用 Mixin`

---

### 3.4 改造 `sys_role`

**操作**：同样继承 `PKMixin, TimestampMixin, SoftDeleteMixin, StatusMixin`，删除重复的 `id/status/created_at/updated_at/deleted_at`；保留 `role_code/role_name/description/role_type/sort_order`。

**验证**：同 3.3（快照无差异）

**提交**：`refactor(models): sys_role 改用 Mixin`

---

### 3.5 改造 `sys_permission`

**操作**：继承 `PKMixin, CreatedAtMixin, StatusMixin`（本表**没有** `updated_at`/`deleted_at`，所以**不要**用 `TimestampMixin` 和 `SoftDeleteMixin`）；把原有约束名改成短词根：
```python
    __table_args__ = (
        CheckConstraint("permission_type IN ('view', 'query', 'operate')", name="permission_type"),
        UniqueConstraint("module", "permission_type"),
    )
```

**验证**：快照差异应只有约束名变化（`ck_permission_type` → `ck_sys_permission_permission_type`），列定义不变。

**提交**：`refactor(models): sys_permission 改用 Mixin 并规范约束名`

---

### 3.6 改造 `sys_user_role`

**操作**：继承 `PKMixin, CreatedAtMixin`（本表只有 `created_at`，没有 `updated_at`/`deleted_at`/`status`）；`UniqueConstraint("user_id", "role_id")` 去掉手写名（让约定生成）。

**验证**：快照差异仅约束名（`uk_user_role` → `uq_sys_user_role_user_id_role_id`）

**提交**：`refactor(models): sys_user_role 改用 Mixin`

---

### 3.7 改造 `sys_role_permission`

**操作**：同 3.6；`UniqueConstraint("role_id", "permission_id")` 去掉手写名。

**验证**：同 3.6

**提交**：`refactor(models): sys_role_permission 改用 Mixin`

---

### 3.8 改造 `sys_user_session`

**操作**：继承 `PKMixin, CreatedAtMixin, StatusMixin`；保留自己的 `expires_at/last_active_at/revoked_at` 以及设备、IP、token 字段；索引改成列级 `index=True`，删掉 `__table_args__` 里两条手写 `Index`。

**验证**
```powershell
.\.venv\Scripts\python.exe -m app.test_models
```
**期望**：`sys_user_session` 仍为 12 列

**提交**：`refactor(models): sys_user_session 改用 Mixin`

---

### 3.9 状态枚举 + CHECK 约束

**目的**：库里存 `smallint`，代码里不写魔数；DB 层同时拦住非法值。

**操作 1**：新建 `app/models/enums.py`：

```python
from enum import IntEnum


class UserStatus(IntEnum):
    DISABLED = 0
    ACTIVE = 1


class RoleStatus(IntEnum):
    DISABLED = 0
    ACTIVE = 1


class PermissionStatus(IntEnum):
    DISABLED = 0
    ACTIVE = 1


class SessionStatus(IntEnum):
    REVOKED = 0
    ACTIVE = 1
```

**操作 2**：四张表各加一条约束（`name` 只用短词根）：
```python
    __table_args__ = (
        CheckConstraint("status IN (0, 1)", name="status"),
    )
```
> 若该表已有 `__table_args__`（如 permission 有 unique），把这条并进元组。

**操作 3**：在 `app/models/__init__.py` 追加导出，方便业务层直接引用：
```python
from app.models.enums import PermissionStatus, RoleStatus, SessionStatus, UserStatus
```
并把四个名字加进 `__all__`。

**验证**
```powershell
.\.venv\Scripts\python.exe scripts\schema_snapshot.py > backup\schema_tmp.txt
Compare-Object (Get-Content backup\schema_before.txt) (Get-Content backup\schema_tmp.txt)
```

**期望**：差异**只有** 4 行新增 `CON CheckConstraint name=ck_sys_user_status ...` 这类记录

**失败处理**：约束名变成 `ck_sys_user_ck_sys_user_status` 说明 `name` 写了全名，按 2.2 的说明改成 `status`。

**提交**：`refactor(models): 状态字段增加 CHECK 约束并引入 IntEnum`

---

### 3.10 软删除与唯一键：改部分唯一索引

**目的**：注销（软删）后账号可以重新注册，同时未注销时仍然唯一。

**操作**：三张表的 `unique=True` 去掉，`__table_args__` 加：

```python
    __table_args__ = (
        Index(
            "uq_sys_user_username_active",
            "username",
            unique=True,
            postgresql_where=text("deleted_at IS NULL"),
        ),
        Index(
            "uq_sys_user_email_active",
            "email",
            unique=True,
            postgresql_where=text("deleted_at IS NULL"),
        ),
        Index(
            "uq_sys_user_phone_active",
            "phone",
            unique=True,
            postgresql_where=text("deleted_at IS NULL"),
        ),
        CheckConstraint("status IN (0, 1)", name="status"),
    )
```
`sys_role.role_code` 同理加 `uq_sys_role_role_code_active`。

**验证**
```powershell
.\.venv\Scripts\python.exe scripts\schema_snapshot.py > backup\schema_tmp.txt
Select-String -Path backup\schema_tmp.txt -Pattern "WHERE deleted_at IS NULL"
(Select-String -Path backup\schema_tmp.txt -Pattern "CON UniqueConstraint .*cols=username").Count
```

**期望**：4 行部分索引；`username` 的列级唯一约束计数为 `0`

**提交**：`refactor(models): 软删除改用部分唯一索引`

---

### 3.11 外键删除语义

**操作**：
- `sys_user_role.user_id` → `ForeignKey("sys_user.id", ondelete="CASCADE")`
- `sys_user_role.role_id` → `ForeignKey("sys_role.id", ondelete="RESTRICT")`
- `sys_user_role.created_by` → `ForeignKey("sys_user.id", ondelete="SET NULL")`
- `sys_role_permission.role_id` → `CASCADE`，`permission_id` → `CASCADE`，`created_by` → `SET NULL`
- `sys_user_session.user_id` → `CASCADE`
- 对应关系加 `passive_deletes=True`（`SysUser.user_roles`、`SysUser.sessions`、`SysRole.user_roles`、`SysRole.role_permissions`、`SysPermission.role_permissions`）

**验证**
```powershell
.\.venv\Scripts\python.exe scripts\schema_snapshot.py > backup\schema_tmp.txt
Select-String -Path backup\schema_tmp.txt -Pattern "ondelete"
```

**期望**：出现 `CASCADE`、`RESTRICT`、`SET NULL` 三种

**提交**：`refactor(models): 明确外键删除语义`

---

### 3.12 补索引

**操作**：`role_id`（user_role）、`permission_id`（role_permission）、`created_by`（两张关联表）在 `mapped_column` 上加 `index=True`。

**验证**
```powershell
.\.venv\Scripts\python.exe scripts\schema_snapshot.py > backup\schema_tmp.txt
Select-String -Path backup\schema_tmp.txt -Pattern "IDX ix_sys_"
```

**期望**：新增 `ix_sys_user_role_role_id`、`ix_sys_role_permission_permission_id`、`ix_sys_user_role_created_by`、`ix_sys_role_permission_created_by` 等

**提交**：`refactor(models): 补齐外键反向查询索引`

---

### 3.13 关系加载策略

**操作**：
- `SysUser.user_roles`、`SysUser.sessions`、`SysRole.role_permissions` 设 `lazy="selectin"`
- 其余保持默认（repository 里用 `selectinload` 显式控制）

**验证**
```powershell
.\.venv\Scripts\python.exe -m app.test_relationships
.\.venv\Scripts\python.exe -c "from app.models import SysUser; print(SysUser.user_roles.property.lazy)"
```

**期望**：关系全部可配置；输出 `selectin`

**提交**：`refactor(models): 认证链路关系改为 selectin 预加载`

---

### 3.14 阶段门禁

```powershell
.\.venv\Scripts\python.exe -m app.test_models
.\.venv\Scripts\python.exe -m app.test_relationships
.\.venv\Scripts\python.exe -c "import app.models; print('ok')"
.\.venv\Scripts\python.exe -m ruff check app
git status --porcelain
```

**期望**：全部通过；工作区干净（除 `backup/` 被忽略）。

> 此时**不要**跑 `alembic check`——它一定红，属预期。

---

## Phase 4 · 重建迁移基线

- 分支：`chore/baseline`
- 预估：0.5 天
- 完成标志：空库 → `upgrade head` → 6 张表；`downgrade base` 能回退；`alembic check` 干净。

### 4.1 建分支

```powershell
git switch -c chore/baseline
```

### 4.2 建两个空库

**目的**：本机没有 `createdb`，用 psycopg 建；**库名必须带引号**，否则会被折成小写，而连接串是大小写敏感的。

**操作**：新建 `scripts/create_databases.py`：
```python
"""一次性建库脚本（本机无 createdb/psql）。"""
import psycopg

DSN = "postgresql://postgres:<新口令>@localhost:5432/postgres"

with psycopg.connect(DSN, autocommit=True) as conn:
    for name in ("userCenter_dev", "userCenter_test"):
        exists = conn.execute(
            "select 1 from pg_database where datname = %s", (name,)
        ).fetchone()
        if exists:
            print(f"skip {name}: exists")
            continue
        conn.execute(f'CREATE DATABASE "{name}" ENCODING \'UTF8\' TEMPLATE template0')
        print(f"created {name}")
```

**验证**
```powershell
$env:PYTHONPATH="D:\project\userCenter"
.\.venv\Scripts\python.exe scripts\create_databases.py
$code = @'
import psycopg
with psycopg.connect("postgresql://postgres:<新口令>@localhost:5432/postgres") as c:
    print([r[0] for r in c.execute("select datname from pg_database where datname like 'userCenter%' order by 1")])
'@
$code | .\.venv\Scripts\python.exe -
```

**期望**：`created userCenter_dev` / `created userCenter_test`；查询输出 `['userCenter', 'userCenter_dev', 'userCenter_test']`（大小写精确）

**失败处理**：报 `database "userCenter_dev" does not exist` 说明建库时没加引号，删掉小写库重建。

---

### 4.3 切换 `.env` 到新库（必须在 autogenerate 之前）

**目的**：autogenerate 比的是"模型 vs 当前连接库"，连着旧库只会生成差异，不会生成 `create_table`。

**操作**：`.env` 改为：
```dotenv
DATABASE_URL=postgresql://postgres:<新口令>@localhost:5432/userCenter_dev
```

**验证**
```powershell
.\.venv\Scripts\alembic.exe current
.\.venv\Scripts\python.exe -c "import sqlalchemy as sa; from app.core.config import settings; print(sa.inspect(sa.create_engine(settings.DATABASE_URL)).get_table_names())"
```

**期望**：`current` 无输出（空库）；表列表为 `[]`

---

### 4.4 删除旧迁移

**操作**
```powershell
git rm alembic\versions\46ae31d5fc7c_create_core_tables.py
```

**验证**
```powershell
.\.venv\Scripts\alembic.exe heads
.\.venv\Scripts\alembic.exe history
```

**期望**：两条都没有 revision 输出（空），避免新旧两个 baseline 造成多 head

---

### 4.5 生成基线迁移

**操作**
```powershell
.\.venv\Scripts\alembic.exe revision --autogenerate -m "baseline: rbac schema"
```

**验证**
```powershell
$f = Get-ChildItem alembic\versions\*.py | Sort-Object LastWriteTime -Descending | Select-Object -First 1
$f.Name
(Select-String -Path $f.FullName -Pattern "op.create_table" -SimpleMatch).Count
(Select-String -Path $f.FullName -Pattern "op.drop_|op.alter_" -SimpleMatch).Count
.\.venv\Scripts\alembic.exe heads
```

**期望**：文件名形如 `xxxx_baseline_rbac_schema.py`；`create_table` 计数 **6**；`drop_/alter_` 计数 **0**；恰好 1 个 head

**失败处理**：
- 计数为 0 → 说明 `.env` 还连着旧库，回到 4.3。
- 出现 `alter_column` → 说明模型与生成结果不一致，检查是否漏了 Phase 3 的某一步。

---

### 4.6 人工审查迁移内容

**操作**：打开生成的迁移文件，逐项核对：

| 检查项 | 期望 |
| --- | --- |
| 6 个 `op.create_table` | `sys_user`、`sys_role`、`sys_permission`、`sys_user_role`、`sys_role_permission`、`sys_user_session` |
| 主键 | `sa.BigInteger(), autoincrement=True`（PG 下渲染为 BIGSERIAL，与原库 identity 语义等价） |
| 状态约束 | 4 条 `CheckConstraint(..., name='ck_*_status')` |
| 部分唯一索引 | 4 条 `op.create_index(..., postgresql_where=sa.text('deleted_at IS NULL'))` |
| 外键 ondelete | 出现 `ondelete='CASCADE'`、`ondelete='RESTRICT'`、`ondelete='SET NULL'` |
| 索引 | `ix_sys_*` 系列齐全 |
| downgrade | `drop_table` 按外键依赖倒序，能跑通 |

**验证**
```powershell
$f = Get-ChildItem alembic\versions\*.py | Sort-Object LastWriteTime -Descending | Select-Object -First 1
Select-String -Path $f.FullName -Pattern "create_table|CheckConstraint|postgresql_where|ondelete|create_index" | Measure-Object -Line
```
**期望**：行数覆盖上表所有项（人工逐条看，不只看总数）

**提交**：暂不提交，4.9 一起

---

### 4.7 在空库上执行

**操作**
```powershell
.\.venv\Scripts\alembic.exe upgrade head
```

**验证**
```powershell
.\.venv\Scripts\alembic.exe current
.\.venv\Scripts\python.exe -c "import sqlalchemy as sa; from app.core.config import settings; print(sorted(sa.inspect(sa.create_engine(settings.DATABASE_URL)).get_table_names()))"
```

**期望**：`current` 输出新 revision；表名列表含 7 项（6 业务表 + `alembic_version`）

---

### 4.8 验证可逆性

**操作**
```powershell
.\.venv\Scripts\alembic.exe downgrade base
.\.venv\Scripts\python.exe -c "import sqlalchemy as sa; from app.core.config import settings; print(sorted(sa.inspect(sa.create_engine(settings.DATABASE_URL)).get_table_names()))"
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\alembic.exe check
```

**期望**：downgrade 后只剩 `['alembic_version']`；再 upgrade 回到 7 张；`alembic check` 输出 `No new upgrade operations detected.`

**失败处理**：downgrade 报外键依赖错误 → 说明迁移里 `drop_table` 顺序需要手动调整（先删关联表）。改迁移文件后重跑本步。

---

### 4.9 提交基线

```powershell
git add -A
git commit -m "refactor(db): 重建 RBAC 迁移基线（可正向/可逆）"
```

---

### 4.10 旧库处置

**操作**：旧库 `userCenter` **不改名、不删除**，只保留、不再连接。

**注意**：旧库的 `alembic_version` 指向已删除的 `46ae31d5fc7c`，如果把 `.env` 切回去，Alembic 会报 `Can't locate revision identified by '46ae31d5fc7c'`。要么永远别切回，要么对它执行 `alembic stamp` 前先确认。

**验证**
```powershell
.\.venv\Scripts\alembic.exe current
git status --porcelain
```
**期望**：仍是新 revision；工作区干净

**完成标志**：`alembic check` 干净 + 可逆 + 已提交。

---

## Phase 5 · 分层骨架（第一个可用接口）

- 分支：`feat/api-skeleton`
- 预估：2 天
- 完成标志：`POST /api/v1/users` 返回 201，且**新 session 能查到这条数据**。

### 5.1 建分支与目录

```powershell
git switch -c feat/api-skeleton
New-Item -ItemType Directory -Force -Path app\api\v1, app\schemas, app\repositories, app\services, tests | Out-Null
New-Item -ItemType File -Force -Path app\api\__init__.py, app\api\v1\__init__.py, app\schemas\__init__.py, app\repositories\__init__.py, app\services\__init__.py | Out-Null
```

---

### 5.2 DTO 层：`app/schemas/user.py`

**目的**：API 契约与表结构解耦；`password_hash` 永不出现在出参里。

**操作**
```python
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=8, max_length=72)  # bcrypt 上限 72 字节
    email: str | None = Field(default=None, max_length=100)
    phone: str | None = Field(default=None, max_length=20)
    nickname: str | None = Field(default=None, max_length=50)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: str | None = None
    phone: str | None = None
    nickname: str | None = None
    status: int
    created_at: datetime
```

**验证**
```powershell
.\.venv\Scripts\python.exe -c "from app.schemas.user import UserOut; print('password_hash' in UserOut.model_fields)"
```

**期望**：`False`

---

### 5.3 密码哈希（提前到本阶段）

**目的**：5.5 的 service 要用它；放在 Phase 6 会顺序冲突。

**操作**：`app/core/security.py`：
```python
from passlib.context import CryptContext

_pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(raw: str) -> str:
    return _pwd.hash(raw)


def verify_password(raw: str, hashed: str) -> bool:
    return _pwd.verify(raw, hashed)
```

**验证**
```powershell
.\.venv\Scripts\python.exe -c "from app.core.security import hash_password, verify_password as v; h=hash_password('demo1234'); print(h != 'demo1234', v('demo1234', h), v('wrong', h))"
```

**期望**：`True True False`

---

### 5.4 Repository 层

**操作 1**：`app/repositories/base.py`
```python
from typing import Generic, TypeVar

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.base import Base

ModelT = TypeVar("ModelT", bound=Base)


class BaseRepository(Generic[ModelT]):
    model: type[ModelT]

    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, pk: int) -> ModelT | None:
        return self.db.get(self.model, pk)

    def list_all(self) -> list[ModelT]:
        stmt = select(self.model)
        deleted_at = getattr(self.model, "deleted_at", None)
        if deleted_at is not None:
            stmt = stmt.where(deleted_at.is_(None))
        return list(self.db.execute(stmt).scalars())
```

**操作 2**：`app/repositories/user_repo.py`
```python
from sqlalchemy import select

from app.models import SysUser
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[SysUser]):
    model = SysUser

    def get_by_username(self, username: str) -> SysUser | None:
        stmt = select(SysUser).where(SysUser.username == username)
        return self.db.execute(stmt).scalar_one_or_none()
```

**验证**
```powershell
.\.venv\Scripts\python.exe -c "from app.repositories.user_repo import UserRepository; print('ok')"
```

**期望**：`ok`

---

### 5.5 Service 层（事务边界）

**操作 1**：`app/core/exceptions.py`
```python
class AppError(Exception):
    status_code = 400

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


class ConflictError(AppError):
    status_code = 409


class NotFoundError(AppError):
    status_code = 404


class UnauthorizedError(AppError):
    status_code = 401


class ForbiddenError(AppError):
    status_code = 403
```

**操作 2**：`app/services/user_service.py`
```python
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError
from app.core.security import hash_password
from app.models import SysUser
from app.repositories.user_repo import UserRepository
from app.schemas.user import UserCreate


class UserService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.users = UserRepository(db)

    def create(self, payload: UserCreate) -> SysUser:
        if self.users.get_by_username(payload.username) is not None:
            raise ConflictError("用户名已存在")
        user = SysUser(
            username=payload.username,
            email=payload.email,
            phone=payload.phone,
            nickname=payload.nickname,
            password_hash=hash_password(payload.password),
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def list_users(self) -> list[SysUser]:
        return self.users.list_all()
```

**验证**
```powershell
.\.venv\Scripts\python.exe -c "from app.services.user_service import UserService; print('ok')"
```

**期望**：`ok`

---

### 5.6 依赖与路由

**操作 1**：`app/api/deps.py`
```python
from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.db.session import get_db

DbSession = Annotated[Session, Depends(get_db)]
```

**操作 2**：`app/api/v1/users.py`
```python
from fastapi import APIRouter, status

from app.api.deps import DbSession
from app.schemas.user import UserCreate, UserOut
from app.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["用户"])


@router.post("", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(payload: UserCreate, db: DbSession) -> UserOut:
    return UserService(db).create(payload)


@router.get("", response_model=list[UserOut])
def list_users(db: DbSession) -> list[UserOut]:
    return UserService(db).list_users()
```

**操作 3**：`app/api/v1/__init__.py`
```python
from fastapi import APIRouter

from app.api.v1 import users

api_router = APIRouter()
api_router.include_router(users.router)
```

**操作 4**：`app/main.py`
```python
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.v1 import api_router
from app.core.exceptions import AppError

app = FastAPI(title="userCenter", description="用户管理中心", version="1.0.0")
app.include_router(api_router, prefix="/api/v1")


@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
```

**验证**
```powershell
.\.venv\Scripts\uvicorn.exe app.main:app --port 8000
# 另开一个窗口
Invoke-RestMethod http://127.0.0.1:8000/health
Invoke-RestMethod http://127.0.0.1:8000/openapi.json | ConvertTo-Json -Depth 3 | Select-String "/api/v1/users"
```

**期望**：`status: ok`；openapi 里出现 `/api/v1/users`

---

### 5.7 写入落库验收（本阶段最关键）

**目的**：证明 service 的 `commit()` 真的生效，而不是"接口 200、库里没数据"。

**操作**：保持服务运行，执行：
```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/users `
  -ContentType "application/json" `
  -Body '{"username":"alice","password":"demo1234","nickname":"Alice"}'
```

**验证**（**另开一个进程**查询，不要用接口的会话）
```powershell
$code = @'
import sqlalchemy as sa
from app.core.config import settings
e = sa.create_engine(settings.DATABASE_URL)
with e.connect() as c:
    print(c.execute(sa.text("select username, password_hash from sys_user where username='alice'")).fetchall())
'@
$env:PYTHONPATH="D:\project\userCenter"
$code | .\.venv\Scripts\python.exe -
```

**期望**：返回 201 且 body 含 `id/username`；查询返回一行，`password_hash` **不等于** `demo1234`

**失败处理**：查询为空 → `commit()` 没执行或连接的不是 `userCenter_dev`。

---

### 5.8 阶段门禁与提交

```powershell
.\.venv\Scripts\python.exe -m ruff check app
.\.venv\Scripts\alembic.exe check
git status --porcelain
```
**期望**：ruff 无新增告警；`alembic check` 干净（本阶段没改模型）；工作区干净后提交：
```powershell
git add -A
git commit -m "feat(api): 引入 DTO/repository/service 分层与用户创建接口"
```

---

## Phase 6 · 认证与 RBAC

- 分支：`feat/auth`
- 预估：2 天
- 完成标志：注册/登录/刷新/登出闭环；无 token 401、无权限 403。

### 6.1 JWT 工具

**操作**：`app/core/security.py` 追加：
```python
from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt

from app.core.config import settings
from app.core.exceptions import UnauthorizedError

ALGORITHM = "HS256"


def create_access_token(subject: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )
    payload = {"sub": subject, "exp": expire, "type": "access"}
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=ALGORITHM)


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError as exc:
        raise UnauthorizedError("token 无效或已过期") from exc
```

**验证**
```powershell
.\.venv\Scripts\python.exe -c "from app.core.security import create_access_token, decode_token; t=create_access_token('1'); print(decode_token(t)['sub'])"
```

**期望**：`1`

---

### 6.2 认证接口

**操作**：`app/services/auth_service.py` 实现：
- `register(payload)`：复用 `UserService.create`
- `login(username, password)`：校验密码 → 生成 access token + refresh token（`secrets.token_urlsafe(48)`）→ 把 refresh 的 **sha256 哈希**写入 `sys_user_session`（`expires_at` = 现在 + `REFRESH_TOKEN_EXPIRE_DAYS`）
- `refresh(refresh_token)`：按哈希查会话 → 校验未过期未吊销 → 吊销旧会话（`revoked_at`）→ 发新 refresh（轮换）
- `logout(refresh_token)`：把对应会话 `status=0`、`revoked_at=now`

`app/api/v1/auth.py` 暴露 `POST /auth/register`、`/auth/login`、`/auth/refresh`、`/auth/logout`，并在 `api_router` 注册。

**验证**
```powershell
# 登录
$r = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/auth/login -ContentType "application/json" -Body '{"username":"alice","password":"demo1234"}'
$r.access_token; $r.refresh_token
# 用旧 refresh 刷新两次，第二次必须失败
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/auth/refresh -ContentType "application/json" -Body ('{"refresh_token":"' + $r.refresh_token + '"}')
```

**期望**：登录返回两个 token；第一次 refresh 成功并返回新 token；**用同一个旧 token 再刷一次返回 401**

**失败处理**：第二次仍成功 → 轮换没做，检查是否在 refresh 时更新了旧会话的 `revoked_at`。

---

### 6.3 当前用户依赖

**操作**：`app/api/deps.py` 增加：
```python
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import decode_token
from app.models import SysUser
from app.models.enums import UserStatus

bearer = HTTPBearer(auto_error=False)


def get_current_user(db: DbSession, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> SysUser:
    if credentials is None:
        raise UnauthorizedError("缺少认证信息")
    payload = decode_token(credentials.credentials)
    user = db.get(SysUser, int(payload["sub"]))
    if user is None or user.deleted_at is not None:
        raise UnauthorizedError("用户不存在")
    if user.status != UserStatus.ACTIVE:
        raise ForbiddenError("账号已被禁用")
    return user


CurrentUser = Annotated[SysUser, Depends(get_current_user)]
```

**验证**
```powershell
# 无 token
Invoke-WebRequest http://127.0.0.1:8000/api/v1/users -SkipHttpErrorCheck | Select-Object StatusCode
# 有 token
$h = @{ Authorization = "Bearer " + $r.access_token }
Invoke-WebRequest http://127.0.0.1:8000/api/v1/users -Headers $h -SkipHttpErrorCheck | Select-Object StatusCode
```
（先把 `GET /users` 改成依赖 `CurrentUser`）

**期望**：`401` / `200`

---

### 6.4 权限校验依赖

**操作**：`app/api/deps.py` 增加：
```python
def require_permission(code: str):
    def checker(user: CurrentUser) -> SysUser:
        granted = {
            rp.permission.permission_code
            for ur in user.user_roles
            for rp in ur.role.role_permissions
            if rp.role.status == 1 and rp.permission.status == 1
        }
        if code not in granted:
            raise ForbiddenError(f"缺少权限：{code}")
        return user

    return Depends(checker)
```

**验证**：手工在库里插入一个角色、一条权限、关联后：
```powershell
# 无授权
Invoke-WebRequest http://127.0.0.1:8000/api/v1/admin/ping -SkipHttpErrorCheck | Select-Object StatusCode   # 期望 403
# 授权后再请求                                                                            # 期望 200
```

**期望**：403 → 授权后 200

---

### 6.5 门禁与提交

```powershell
.\.venv\Scripts\python.exe -m ruff check app
.\.venv\Scripts\alembic.exe check
git add -A
git commit -m "feat(auth): JWT 认证、会话轮换与 RBAC 权限校验"
```

---

## Phase 7 · 测试与门禁

- 分支：`chore/quality`
- 预估：1 天
- 完成标志：`scripts/check.ps1` 一键全绿。

### 7.1 测试夹具

**操作**：`tests/conftest.py`
```python
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

TEST_DATABASE_URL = "postgresql://postgres:<新口令>@localhost:5432/userCenter_test"


@pytest.fixture()
def db() -> Session:
    engine = create_engine(TEST_DATABASE_URL, echo=False)
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(
        bind=connection,
        join_transaction_mode="create_savepoint",
        expire_on_commit=False,
    )
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()
        engine.dispose()
```

**验证**：写一个用例插入一行再断言，跑两次，测试库行数不增长：
```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

**期望**：通过；测试库里没有残留数据

---

### 7.2 把脚本转成真断言

**操作**：新建 `tests/test_schema.py`：
```python
from app.db.base import Base
import app.models  # noqa: F401


def test_table_names() -> None:
    assert set(Base.metadata.tables) == {
        "sys_user",
        "sys_role",
        "sys_permission",
        "sys_user_role",
        "sys_role_permission",
        "sys_user_session",
    }


def test_column_counts() -> None:
    counts = {t.name: len(t.columns) for t in Base.metadata.tables.values()}
    assert counts == {
        "sys_user": 14,
        "sys_role": 10,
        "sys_permission": 8,
        "sys_user_role": 5,
        "sys_role_permission": 5,
        "sys_user_session": 12,
    }


def test_partial_unique_indexes() -> None:
    names = {i.name for t in Base.metadata.tables.values() for i in t.indexes}
    assert "uq_sys_user_username_active" in names
    assert "uq_sys_role_role_code_active" in names
```
然后删除 `app/test_models.py`、`app/test_relationships.py`（它们的职责已被覆盖）：
```powershell
git rm app\test_models.py app\test_relationships.py
```

**验证**
```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

**期望**：3 个用例全部通过

---

### 7.3 一键门禁脚本

**操作**：`scripts/check.ps1`
```powershell
$ErrorActionPreference = "Stop"
$py = ".\.venv\Scripts\python.exe"

& $py -m ruff check app tests scripts
if ($LASTEXITCODE -ne 0) { Write-Host "ruff failed"; exit 1 }

& $py -m pytest -q
if ($LASTEXITCODE -ne 0) { Write-Host "pytest failed"; exit 1 }

& .\.venv\Scripts\alembic.exe check
if ($LASTEXITCODE -ne 0) { Write-Host "alembic check failed"; exit 1 }

Write-Host "all checks passed"
exit 0
```

**验证**
```powershell
powershell -NoProfile -File scripts\check.ps1
$LASTEXITCODE
```

**期望**：`all checks passed` / `0`

**失败处理**：`alembic check` 失败说明模型改了没写迁移；`ruff` 失败按提示修，不加 `# noqa` 糊弄。

---

### 7.4 提交

```powershell
git add -A
git commit -m "test: 接入测试库夹具、schema 断言与一键门禁"
```

---

## Phase 8 · 收尾

- 预估：0.5 天

### 8.1 逐个合入主干

```powershell
git switch main
git merge --no-ff chore/tooling -m "merge: 依赖与工具链"
powershell -NoProfile -File scripts\check.ps1
git merge --no-ff refactor/db-layer -m "merge: Base/Session 拆分"
git merge --no-ff refactor/models -m "merge: 模型收敛"
git merge --no-ff chore/baseline -m "merge: 迁移基线"
git merge --no-ff feat/api-skeleton -m "merge: 分层骨架"
git merge --no-ff feat/auth -m "merge: 认证与 RBAC"
git merge --no-ff chore/quality -m "merge: 测试门禁"
powershell -NoProfile -File scripts\check.ps1
```

**验证**：每次 merge 后门禁为 0；最终 `git log --graph --oneline -20` 结构清晰

---

### 8.2 打版本标签

```powershell
git tag v0.1.0
git describe --tags
```
**期望**：`v0.1.0`

---

### 8.3 写 README

**操作**：新建 `README.md`，至少包含：项目简介、目录结构、起库步骤（建库 → 改 `.env` → `alembic upgrade head`）、跑测试（`scripts/check.ps1`）、禁止事项（不要用 `create_all`）。

**验证**：按 README 从零走一遍，能起服务并跑通门禁。

---

### 8.4 清理分支

```powershell
git branch --merged main
git branch -d chore/tooling refactor/db-layer refactor/models chore/baseline feat/api-skeleton feat/auth chore/quality
```

---

## 附录 A · 分支与提交总表

| 阶段 | 分支 | 关键提交 |
| --- | --- | --- |
| 0 | main | `fix(db): 补 Generator/Session 导入` |
| 1 | chore/tooling | `chore: 锁定依赖并接入 ruff/pytest 配置` |
| 2 | refactor/db-layer | `refactor(db): 拆分 Base 与 Session 工厂` |
| 3 | refactor/models | 每模型一个 `refactor(models): ...`，共 8~12 个 |
| 4 | chore/baseline | `refactor(db): 重建 RBAC 迁移基线` |
| 5 | feat/api-skeleton | `feat(api): 分层与用户创建接口` |
| 6 | feat/auth | `feat(auth): JWT 与 RBAC` |
| 7 | chore/quality | `test: 夹具与门禁` |
| 8 | main | merge 提交 + `v0.1.0` |

## 附录 B · 常用验证命令速查

```powershell
# 导入是否健康
.\.venv\Scripts\python.exe -c "import app.models; print('ok')"

# 表结构快照
.\.venv\Scripts\python.exe scripts\schema_snapshot.py

# 迁移一致性（Phase 4.8 之后才可用）
.\.venv\Scripts\alembic.exe check

# 当前库版本
.\.venv\Scripts\alembic.exe current

# 库里的表
.\.venv\Scripts\python.exe -c "import sqlalchemy as sa; from app.core.config import settings; print(sorted(sa.inspect(sa.create_engine(settings.DATABASE_URL)).get_table_names()))"

# 一键门禁
powershell -NoProfile -File scripts\check.ps1
```

## 附录 C · 故障排查

| 现象 | 原因 | 处理 |
| --- | --- | --- |
| `ModuleNotFoundError: No module named 'app'` | 用 `python app\xxx.py` 运行 | 改用 `python -m app.xxx` 或 `python scripts\xxx.py`（脚本内已加 sys.path） |
| `NameError: name 'Generator' is not defined` | 注解缺导入 | 见 0.5 |
| `alembic check` 报 7 条差异 | 阶段 2–3 期间模型已改 | 属预期，Phase 4.8 后应干净 |
| autogenerate 生成 0 个 create_table | `.env` 还连着旧库 | 见 4.3 |
| `database "usercenter_dev" does not exist` | 建库时没加引号 | 见 4.2 |
| `Can't locate revision ... 46ae31d5fc7c` | 切回了旧库 | 切回 `userCenter_dev`，旧库不再使用 |
| 中文输出乱码 | 控制台 GBK | 验证改用断言或 `$env:PYTHONIOENCODING='utf-8'` |
| 接口 201 但库里没数据 | service 没 commit | 见 5.7 |

## 附录 D · 决策变更预案

| 若改选 | 需要调整的地方 |
| --- | --- |
| A②（动作级权限） | Phase 3.8 拆掉 `UniqueConstraint("module","permission_type")`，`permission_type` 改为自由枚举；Phase 4 基线随之变化；`require_permission` 语义不变 |
| B②（依赖层提交） | Phase 2.3 `get_db` 加 `db.commit()`；Phase 5.5 service 去掉 `commit()`；5.7 的验收保持不变（仍然要能查到） |
| C②（账号永久占用） | 跳过 Phase 3.10 的部分唯一索引，保留列级 `unique=True`；`sys_role.role_code` 同理 |
| 改用 async | 需把 engine/Session 换成 async 版本，Phase 2 之后所有 repository/service 签名变化，成本较高，建议单独排期 |

## 附录 E · 进度勾选表

| 步骤 | 内容 | 状态 |
| --- | --- | --- |
| 0.1 | git init | ☐ |
| 0.2 | .gitignore | ☐ |
| 0.3 | .gitattributes | ☐ |
| 0.4 | .env.example | ☐ |
| 0.5 | 修复导入错误 | ☐ |
| 0.6 | 基线快照 + tag | ☐ |
| 0.7 | 轮换口令 | ☐ |
| 0.8 | 确认无泄露 | ☐ |
| 0.9 | Phase 0 门禁 | ☐ |
| 1.1–1.6 | 依赖与工具链 | ☐ |
| 2.1–2.8 | Base/Session 拆分 | ☐ |
| 3.1–3.14 | 模型收敛 | ☐ |
| 4.1–4.10 | 迁移基线 | ☐ |
| 5.1–5.8 | 分层骨架 | ☐ |
| 6.1–6.5 | 认证与 RBAC | ☐ |
| 7.1–7.4 | 测试门禁 | ☐ |
| 8.1–8.4 | 收尾合并 | ☐ |
