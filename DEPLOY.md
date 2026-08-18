# 高校院系智能排课系统 · 部署与使用手册

> 本文档说明如何在您的电脑/学校服务器上部署并运行排课系统。

---

## 1. 环境要求

| 组件 | 要求 |
| --- | --- |
| Python | 3.10+（本机已验证 3.14） |
| Node.js | 18+（本机已验证 26） |
| 浏览器 | Chrome / Edge / Firefox 最新版 |

> 本系统开发模式使用 **SQLite**（零配置，开箱即用），数据文件为 `backend/scheduler.db`。
> 生产环境如需 PostgreSQL，修改 `backend/app/core/config.py` 中的 `DATABASE_URL` 即可（代码兼容两种数据库）。

## 2. 快速启动（一键脚本）

```bash
cd 项目根目录
./start.sh
```

脚本会自动完成：创建 Python 虚拟环境 → 安装依赖 → 初始化数据库（含演示数据）→ 启动后端(8000端口) → 启动前端(5175端口)。

启动完成后浏览器访问：**http://localhost:5175**

**演示账号：** `admin` / `admin123`

## 3. 手动启动（分步）

```bash
# 后端
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt        # 或安装最新版依赖（见 requirements.txt 注释）
.venv/bin/python -m app.seed                     # 首次运行：建表 + 演示数据
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# 前端（另开终端）
cd frontend
npm install
npm run dev                                      # 访问 http://localhost:5175
```

后端 API 文档（自动生成）：http://127.0.0.1:8000/docs

## 4. 使用流程（教务人员操作步骤）

### 第一步：配置基础数据
1. 「学期管理」：确认学期周数、节次时段（每天几节课、各节时间）；
2. 「教师管理」「班级管理」「教室管理」：录入或 Excel 导入；
3. 「课程管理」：录入课程，设置 总学时/周学时/连排节数/周模式/班级/教师/教室类型。

### 第二步：配置排课规则
4. 「全局禁排」：网格点选，设定某时段全校禁排（如周三下午教研）；
5. 「周禁排」：设定特殊周停课（如考试周、运动会周）；
6. 「教师偏好」：为每位教师涂色设置 硬禁排(红)/软不喜(黄)/倾向时段(绿)/每日上限。

### 第三步：自动排课
7. 「自动排课」：点击"开始自动排课"，30秒内生成方案；
8. 查看 评分、硬冲突数、未排入课程；如有问题查看「无解诊断报告」调整规则后重排。

### 第四步：微调与发布
9. 「方案管理」：对比/发布方案为正式课表；
10. 「课表查询」：按 班级/教师/教室/课程 查看，可导出 Excel。

### 第五步：检查与统计
11. 「统计报表」：查看每门课课时缺口、教室利用率、教师工作量。

## 5. 常见问题

| 问题 | 解决 |
| --- | --- |
| 端口 5175 被占用 | 修改 `frontend/vite.config.js` 中 port 并同步修改 `backend/app/core/config.py` 的 CORS_ORIGINS |
| 排课报"无可用时间槽" | 说明约束过紧：查看诊断报告，放宽 全局禁排/周禁排/教师偏好 后重排 |
| 忘记数据库重建 | 删除 `backend/scheduler.db` 后重新执行 `python -m app.seed`（会丢失已配置数据） |
| 生产环境换 PostgreSQL | 改 `DATABASE_URL` 为 `postgresql+psycopg2://user:pass@host/db`，需安装 psycopg2 |

## 6. 目录结构

```
项目根目录/
├── start.sh                  # 一键启动
├── backend/                  # 后端（FastAPI）
│   ├── app/
│   │   ├── main.py           # 应用入口
│   │   ├── seed.py           # 建表+演示数据
│   │   ├── core/             # 配置与数据库
│   │   ├── models/           # 数据模型（SQLAlchemy）
│   │   ├── schemas/          # Pydantic 校验模型
│   │   ├── api/              # REST API 路由
│   │   └── services/         # 核心服务
│   │       ├── rules_engine.py    # 规则引擎（禁排/偏好）
│   │       ├── conflict_engine.py # 冲突检测 C1~C10
│   │       └── scheduler.py       # 自动排课算法
│   └── requirements.txt
├── frontend/                 # 前端（Vue3 + Element Plus）
│   └── src/
│       ├── views/            # 页面组件
│       ├── api/              # API 封装
│       └── router/           # 路由
├── docs/                     # 设计方案文档（01~08）
└── README.md
```

## 7. 生产部署建议

- **数据备份**：定期复制 `backend/scheduler.db`（或 PostgreSQL 每日 pg_dump）；
- **多用户**：当前演示为单管理员账号，生产可扩展用户管理模块（sys_user 表已建好）；
- **安全**：修改 `backend/app/core/config.py` 中 `SECRET_KEY`；
- **部署形态**：可用 Nginx 托管 `frontend/dist`（`npm run build` 产物）+ 反向代理 `/api`。
