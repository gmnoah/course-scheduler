#!/usr/bin/env bash
# 一键启动脚本：初始化数据库 + 启动后端 + 启动前端
set -e
cd "$(dirname "$0")"

echo "========================================"
echo "  院系智能排课系统 - 启动脚本"
echo "========================================"

# 1. 初始化 Python 环境
if [ ! -d "backend/.venv" ]; then
  echo "[1/4] 创建 Python 虚拟环境..."
  python3 -m venv backend/.venv
  backend/.venv/bin/pip install -q -r backend/requirements.txt || \
    backend/.venv/bin/pip install -q fastapi "uvicorn[standard]" "sqlalchemy>=2.0.36" \
      "pydantic>=2.11" pydantic-settings bcrypt python-multipart openpyxl PyJWT
fi

# 2. 初始化数据库（如无数据则写入演示数据）
if [ ! -f "backend/scheduler.db" ]; then
  echo "[2/4] 初始化数据库与演示数据..."
  (cd backend && .venv/bin/python -m app.seed)
fi

# 3. 启动后端
echo "[3/4] 启动后端服务 (127.0.0.1:8000)..."
(cd backend && .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 \
  > /tmp/scheduler-backend.log 2>&1 &)
sleep 4
curl -sf http://127.0.0.1:8000/api/health > /dev/null && echo "  ✓ 后端已启动" || echo "  ✗ 后端启动失败，查看 /tmp/scheduler-backend.log"

# 4. 启动前端
echo "[4/4] 启动前端服务 (http://localhost:5175)..."
if [ ! -d "frontend/node_modules" ]; then
  echo "  首次运行，安装前端依赖（约1-2分钟）..."
  (cd frontend && npm install --cache /tmp/npm-cache)
fi
(cd frontend && npm run dev > /tmp/scheduler-frontend.log 2>&1 &)
sleep 3

echo ""
echo "========================================"
echo "  系统已启动！"
echo "  前端地址: http://localhost:5175"
echo "  后端文档: http://127.0.0.1:8000/docs"
echo "  演示账号: admin / admin123"
echo "========================================"
