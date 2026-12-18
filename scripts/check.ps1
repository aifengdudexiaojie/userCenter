# 一键门禁：lint -> 测试 -> 模型与迁移一致性
# 用法（项目根目录）：powershell -NoProfile -File scripts\check.ps1
$ErrorActionPreference = "Stop"
$py = ".\.venv\Scripts\python.exe"

& $py -m ruff check app tests
if ($LASTEXITCODE -ne 0) { Write-Host "ruff failed"; exit 1 }

& $py -m pytest -q
if ($LASTEXITCODE -ne 0) { Write-Host "pytest failed"; exit 1 }

& .\.venv\Scripts\alembic.exe check
if ($LASTEXITCODE -ne 0) { Write-Host "alembic check failed"; exit 1 }

Write-Host "all checks passed"
exit 0
