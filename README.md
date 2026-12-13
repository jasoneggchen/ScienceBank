# ScienceBank 理科题库

一个完全运行在本地电脑上的理科题库与组卷排版工作台，支持**数学、物理、化学**三个科目。面向中学教师备课与教研，所有题目与数据都保存在你自己的机器上，不依赖云端服务。

> 这是源码版本。仓库中**不含任何真实题库数据、API 密钥或个人资料**；首次启动会自动创建空数据库，之后可自行导入题目。

---

## 用途与功能

- **题库管理**：录入、检索、筛选与管理题目，支持数学 / 物理 / 化学科目、教材章节、知识点、题型、难度等多维分类。
- **文档导入**：从 Word（.docx）、PDF 等文档解析并拆分为题目，支持 OMML / MathType 公式转换与 OCR 识图。
- **智能组卷**：按教材范围、知识点、题型、难度从题库选题，A4 仿真画布排版，可调整解答题留白。
- **试卷导出**：一键导出高清 PDF 试卷（学生版 / 含答案解析的教师版）、可编辑公式的 Word 文档与 LaTeX 源码包。
- **AI 辅助（可选）**：AI 解题、生成解析、智能分类与插图，需在设置中填写对应服务的 API Key。
- **离线使用**：公式渲染（KaTeX）、字体与图标均已本地化；题库、组卷、PDF 导出等核心功能无需联网。

---

## 运行环境要求

- **Python 3.10 或更高版本**（在 python.org 下载安装，安装时勾选 "Add Python to PATH"）。
- 首次启动需要联网，用于自动创建虚拟环境并安装 Python 依赖；之后核心功能可离线使用。
- 如需导出中文 PDF，本机需安装 TeX Live 或 MiKTeX，并确保 `xelatex` / `pdflatex` 已加入系统 PATH。仅录入与浏览题目不需要 LaTeX。

---

## 启动方法

### Windows（推荐）

双击项目根目录下的 **`启动题库系统.bat`**。它会自动完成以下步骤：

1. 检测可用的 Python（3.10+）；
2. 在项目目录创建独立的 `venv` 虚拟环境；
3. 按 `requirements.txt` 安装依赖（首次较慢，需联网）；
4. 启动本地服务并打开浏览器。

以后再次双击只会启动已就绪的服务；若服务已在运行，会直接打开网页。

### macOS / Linux

在终端进入项目目录后运行：

```bash
./启动题库系统.command
```

或手动启动：

```bash
python -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn main:app
```

### 命令行通用方式

```bash
python -m pip install -r requirements.txt
python -m uvicorn main:app
```

启动后，在浏览器打开：**http://127.0.0.1:8000**

关闭服务：点击网页右上角的**电源按钮**安全关闭，不要用强制结束进程的方式，以免残留运行时锁文件。

---

## 配置说明（可选）

仓库根目录的 `.env.example` 是配置模板，**不含真实密钥**。如需使用 AI 与 OCR 功能：

1. 复制 `.env.example` 为 `.env`；
2. 在 `.env` 中填写你自己的 API Key（如 `DEEPSEEK_API_KEY`、`ALI_BAILIAN_API_KEY`、`SILICONFLOW_API_KEY` 等）；
3. 重启服务。

也可以不编辑文件，直接在网页右上角的**设置（齿轮）按钮**中填写并保存密钥。

不配置密钥不影响题库管理、组卷、导入和 PDF 导出等本地功能。

服务默认端口为 `8000`、仅本机可访问。如需修改，在 `.env` 中设置 `MATHBANK_PORT` 并重启。

---

## 隐私与安全

本仓库已通过 `.gitignore` 明确排除以下内容，**不会被提交或分享**：

- `.env` 及所有 API 密钥、访问令牌；
- SQLite 数据库文件（`*.db` 及其日志 / 预写日志）；
- `static/uploads/` 中的用户上传图片；
- `data_backup/` 中的备份与导出数据；
- 虚拟环境、Python 缓存、测试产物与本地锁文件。

复制到本文件夹的仅为程序源码、静态资源、依赖清单与脱敏配置模板。**请勿将真实密钥、题库数据库或个人资料提交到公开仓库。**

---

## 目录结构

```
ScienceBank/
├── main.py                  # FastAPI 应用入口
├── mathbank/                # 后端领域模块（数据库、AI、导入、导出、教材等）
│   └── resources/           # 教材章节与知识点 JSON（数学 / 物理 / 化学）
├── scripts/                 # 启动器、备份、迁移与发布工具
├── static/                  # 前端页面、脚本、样式与本地化第三方库
├── templates/               # LaTeX / exam-zh 试卷模板
├── tests/                   # 回归测试
├── docs/                    # 使用文档
├── requirements.txt         # 运行依赖清单
├── .env.example             # 脱敏配置模板
├── 启动题库系统.bat          # Windows 一键启动
└── 启动题库系统.command      # macOS 一键启动
```

---

## 许可

详见 [LICENSE](LICENSE)。
