# 🎓 高校院系智能排课管理系统 (University Smart Course Scheduler)

<p align="center">
  <img src="frontend/public/logo.svg" width="100" height="100" alt="Course Scheduler Logo" />
</p>

<p align="center">
  <strong>基于 CSP 约束满足与模拟退火算法的高校智能排课管理系统</strong><br>
  涵盖全自动智能排课、HTML5 拖拽微调、多维度教师偏好矩阵、全校禁排、RBAC 多角色权限隔离与移动端响应式适配。
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11%2B-blue?logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/FastAPI-0.115%2B-009688?logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/Vue.js-3.5%2B-4FC08D?logo=vuedotjs&logoColor=white" alt="Vue 3" />
  <img src="https://img.shields.io/badge/Vite-6.0%2B-646CFF?logo=vite&logoColor=white" alt="Vite" />
  <img src="https://img.shields.io/badge/Element_Plus-2.9%2B-409EFF?logo=elementplus&logoColor=white" alt="Element Plus" />
  <img src="https://img.shields.io/badge/Database-SQLite%20%2F%20PostgreSQL-003B57?logo=sqlite&logoColor=white" alt="Database" />
  <img src="https://img.shields.io/badge/License-MIT-green" alt="License" />
</p>

---

## 📖 项目简介 (Overview)

**高校院系智能排课管理系统** 专为大学、学院及高职院校的教务排课场景量身打造。系统彻底解决了传统人工排课中**教师时间冲突、班级重课、教室容量超载、隔日分布不均及教师特殊教学偏好难以兼顾**等核心痛点。

系统采用轻量高效的 **FastAPI + Vue 3 + Element Plus** 技术栈，常驻内存仅 **~60MB**，即使在 1 核 2GB 内存的低配服务器上也能极其稳定流畅地运行。

---

## ✨ 核心特性 (Key Features)

### 1. 🧠 启发式双阶段排课算法引擎
- **硬约束严格满足 (CSP 约束满足回溯)**：
  - 教师无重叠授课（同一时段教师只能上 1 门课）；
  - 班级无重叠听课（同一时段班级只能上 1 门课）；
  - 教室时段与容量互斥（容量必须大于等于班级人数，场地类型匹配）；
  - 全校全局硬禁排时段（校会、升旗、期末考务周等）；
  - 教师硬性指定禁排时段（L1 级硬约束，算法绝对避开）。
- **软约束能量最小化 (启发式局部扰动 + 模拟退火)**：
  - **课程隔日分散度**：同门课程多周学时自动打散至不同星期（如周一/周四，避免同天连上）；
  - **教师教学意向优先**：L3 倾向时段优先排课（给予正向奖励分），L2 不喜时段尽量避让；
  - **单日负荷均衡**：教师/班级每日课时上限保护（超过 6 节施加惩罚权重）；
  - **教室容量贴合**：小班优先分配小教室，大班分配大教室，提升教学资源利用率。

### 2. 🛡️ RBAC 多角色权限管理系统
| 角色名称 | 角色标识 | 功能权限范围 | 默认体验账号 | 默认密码 |
|---|---|---|---|---|
| **教务管理员** | `admin` | 全量权限：基础数据维护、排课规则配置、自动排课运行、课表微调发布、用户与权限分配 | `admin` | `admin123` |
| **任课教师** | `teacher` | 教师专有权限：维护个人排课意向与偏好（自动绑定本人档案）、查阅个人与班级课表、导出个人日历 | `zhang`<br>`li` | `123456`<br>`123456` |
| **学生 / 访客** | `student` | 只读权限：查阅全校已发布课表、导出班级课表 Excel、导出手机日历 (.ics) | `student1` | `123456` |

### 3. 📅 交互式可视化课表与微调
- **HTML5 拖拽调课 (Drag-and-Drop)**：拖拽课程卡片时，系统实时计算并以**绿色高亮**合法槽位、**红色高亮**冲突槽位；
- **智能对调确认**：拖拽至已有课程格子时，自动弹出对调确认弹窗并核验双向冲突；
- **移动端单日卡片日程**：在手机端访问时自动切换为 `周一 ~ 周五` 单日滑动标签与纵向日程卡片；
- **多格式导出与订阅**：
  - 📱 **Apple / Google / Outlook 日历订阅 (`.ics`)**：一键将全学期课表直接导入手机日历与提醒事项；
  - 📊 **Excel 标准课表导出**：符合高校教务处归档格式；
  - 🖨️ **无痕纯净打印**：内置专属 Print 样式表，自动隐藏操作控件。

### 4. 🎨 教师偏好意向配置双模工作台
- **常用业务规则一键开关**：
  - ☕ 避开早八（第 1~2 节全周免排）
  - 🌙 避开晚课（夜间 19:00 后免排）
  - 🏛️ 周三下午教研活动（5~8 节免排）
  - 📅 指定免排日（如勾选周五全天无课）
  - ⚖️ 每日最大授课负荷限制
- **精细画笔矩阵滑动涂抹 (Drag-to-Paint)**：支持按住鼠标连续快速涂抹标记者、右键单击一键清除；
- **排课健康度实时仪表盘**：动态统计可用槽位率并提供约束防锁死智能预警。

### 5. 🌓 深色 / 浅色模式与全响应式布局
- 支持一键切换 Academic Deep Slate 深色模式与浅色模式；
- 移动端汉堡折叠抽屉导航，全组件适配手机、平板与桌面宽屏。

---

## 🏗️ 系统架构设计 (Architecture)

```text
┌────────────────────────────────────────────────────────────────────────┐
│                              前端展现层                                │
│   Vue 3 + Vite + Element Plus + Pinia + Vue Router + Responsive CSS   │
│   [工作台] [自动排课] [课表微调] [教师偏好] [全校禁排] [数据管理] [RBAC] │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ RESTful API + JWT Auth
┌───────────────────────────────────▼────────────────────────────────────┐
│                              后端服务层                                │
│                  FastAPI + Uvicorn + Pydantic + PyJWT                  │
├────────────────────────────────────────────────────────────────────────┤
│ ┌────────────────────────┐  ┌────────────────────────────────────────┐ │
│ │    RBAC 权限守卫       │  │             排课算法引擎               │ │
│ │ (admin/teacher/student)│  │ 1. 约束图分析 (Constraint Graph)       │ │
│ └────────────────────────┘  │ 2. MRV 最小剩余值启发式搜索 (CSP)      │ │
│ ┌────────────────────────┐  │ 3. 模拟退火局部优化 (Simulated Anneal) │ │
│ │   Excel / ICS 转换引擎 │  │ 4. 冲突检测与打分评估 (Conflict Engine)│ │
│ └────────────────────────┘  └────────────────────────────────────────┘ │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ SQLAlchemy 2.0 ORM
┌───────────────────────────────────▼────────────────────────────────────┐
│                              数据持久层                                │
│        SQLite (轻量嵌入式，0 额外内存开销) / PostgreSQL / MySQL         │
└────────────────────────────────────────────────────────────────────────┘
```

---

## 🚀 快速启动指南 (Quick Start)

### 方式一：一键脚本启动 (推荐 macOS / Linux)

```bash
# 1. 克隆代码仓库
git clone https://github.com/gmnoah/course-scheduler.git
cd course-scheduler

# 2. 赋予脚本执行权限并启动 (自动初始化 Python 虚拟环境与前端依赖)
chmod +x start.sh
./start.sh
```

启动完成后：
- **前端系统界面**：[http://localhost:5175](http://localhost:5175)
- **后端 Swagger API 文档**：[http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **初始管理员账号**：`admin` / `admin123`

---

### 方式二：手动分步启动

#### 1. 后端服务启动
```bash
cd backend

# 创建并激活 Python 虚拟环境
python3 -m venv venv
source venv/bin/activate   # Windows 用户请使用: venv\Scripts\activate

# 安装依赖包
pip install -r requirements.txt

# 启动 FastAPI 服务
python3 -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

#### 2. 前端服务启动
```bash
cd frontend

# 安装前端依赖
npm install

# 启动 Vite 开发服务器
npm run dev
```

---

## 🌐 生产环境部署方案 (Production Deployment)

### 1. 前端构建
```bash
cd frontend
npm run build
# 生成的纯静态产物位于 frontend/dist/
```

### 2. Nginx 配置示例 (`/etc/nginx/sites-available/course-scheduler.conf`)
```nginx
server {
    listen 80;
    server_name scheduler.yourdomain.com;

    root /opt/course-scheduler/frontend/dist;
    index index.html;

    gzip on;
    gzip_types text/plain text/css application/json application/javascript text/xml image/svg+xml;

    location / {
        try_files $uri $uri/ /index.html;
    }

    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

### 3. Systemd 后端守护进程 (`/etc/systemd/system/course-scheduler.service`)
```ini
[Unit]
Description=University Course Scheduler Backend Service
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/opt/course-scheduler/backend
ExecStart=/opt/course-scheduler/venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1
Restart=always
RestartSec=3
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=multi-user.target
```

```bash
systemctl daemon-reload
systemctl enable --now course-scheduler
```

---

## 📂 项目目录结构 (Directory Structure)

```text
course-scheduler/
├── backend/                  # 后端项目 (FastAPI)
│   ├── app/
│   │   ├── api/              # API 路由控制器 (auth, master_data, rules, scheduler, io)
│   │   ├── core/             # 核心配置、数据库引擎与安全加密
│   │   ├── models/           # SQLAlchemy 数据模型定义
│   │   ├── schemas/          # Pydantic 请求与响应验证
│   │   ├── services/         # 核心业务服务与排课算法 (rules_engine, scheduler, conflict_engine)
│   │   └── main.py           # FastAPI 入口
│   └── requirements.txt      # 后端依赖清单
├── frontend/                 # 前端项目 (Vue 3 + Vite)
│   ├── src/
│   │   ├── api/              # Axios API 封装
│   │   ├── components/       # 公共组件 (AppLogo 等)
│   │   ├── router/           # Vue Router 路由定义与 RBAC 守卫
│   │   ├── stores/           # Pinia 状态中心
│   │   ├── views/            # 业务页面 (Dashboard, Timetable, Preferences, Scheduler, Users...)
│   │   ├── App.vue           # 根组件
│   │   ├── main.js           # 前端入口
│   │   └── style.css         # 全局样式与暗黑主题变量
│   └── package.json          # 前端依赖配置
├── docs/                     # 架构与算法开发文档
├── start.sh                  # 一键启动开发环境脚本
├── LICENSE                   # MIT 开源许可证
└── README.md                 # 项目使用说明书
```

---

## 🔒 安全与权限建议 (Security Guidelines)

1. **生产环境秘钥修改**：在生产环境中部署时，请在 `backend/.env` 或系统环境变量中将 `SECRET_KEY` 替换为强随机字符串（可通过 `openssl rand -hex 32` 生成）；
2. **密码加密标准**：系统用户密码采用业界标准的 `bcrypt` 单向哈希加盐加密存储；
3. **JWT 令牌生命周期**：默认访问令牌有效期为 12 小时，可按需在 `config.py` 中调整；
4. **安全隔离**：排课涉及的学校内部人员敏感信息严禁提交至公共公开仓库。

---

## 📄 开源许可证 (License)

本项目基于 [MIT License](LICENSE) 协议开源，欢迎在遵循协议的前提下免费用于学术研究、商业项目或高校二次开发。
