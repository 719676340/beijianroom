# 智能备件领用系统

南宁厂卷包车间智能备件领用管理系统，基于计算机视觉实现"AI 识别大类 + 人工确认型号"的协同领用模式。

员工将备件放至摄像头下，系统实时识别物品类别，员工点击确认规格后自动扣减库存并生成带照片留痕的领用记录，将传统纸质记录流程数字化。

## 功能特性

- **AI 视觉识别**：基于 YOLO 模型实时识别备件类别，支持自定义训练模型上传
- **快速领用**：放备件到摄像头下 → AI 识别 → 点击确认，全流程 10 秒内完成
- **人脸识别登录**：支持工号密码和人脸识别两种登录方式
- **库存管理**：自动扣减库存、低库存预警、库存盘点调整
- **领用记录**：带照片留痕的完整领用历史，支持按日期、班次查询
- **班次日历**：三班倒排班管理，自动关联当前班次
- **触控界面**：大按钮设计，适合工业触控屏操作

## 技术栈

| 层级 | 技术 |
|------|------|
| 后端 | Python 3.11+ / Flask 3.1 / OpenCV 4.13 |
| AI 推理 | Ultralytics (YOLO11) / face-recognition |
| 前端 | Vue 3 / Tailwind CSS 4 / Vite 8 |
| 数据库 | SQLite |
| 视频流 | MJPEG 协议 |

## 项目结构

```
├── backend/                  # 后端服务
│   ├── app.py               # Flask 应用入口
│   ├── config.py            # 配置加载
│   ├── config.json          # 配置文件（摄像头、检测、人脸识别）
│   ├── seed.py              # 初始数据填充
│   ├── requirements.txt     # Python 依赖
│   ├── models/              # 数据模型（员工、备件、库存、领用单）
│   ├── routes/              # API 路由
│   ├── services/            # 业务逻辑（摄像头、检测、人脸识别）
│   ├── tests/               # 单元测试
│   └── instance/            # 运行时数据
│       ├── app.db           # SQLite 数据库（自动生成）
│       ├── models/          # YOLO 模型文件存放目录
│       ├── faces/           # 人脸照片存放目录
│       └── photos/          # 领用照片存放目录
├── frontend/                 # 前端应用
│   ├── src/
│   │   ├── api/             # API 请求封装
│   │   ├── components/      # Vue 组件
│   │   ├── views/           # 页面视图
│   │   ├── stores/          # Pinia 状态管理
│   │   └── router/          # 路由配置
│   ├── package.json
│   └── vite.config.js
└── README.md
```

## 快速启动

### 环境要求

- Python 3.11+
- Node.js 22 LTS
- 摄像头（可选，无摄像头时可用 mock 模式）

### 1. 后端启动

```bash
cd backend

# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# macOS / Linux:
source venv/bin/activate
# Windows:
# venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 初始化数据库并插入演示数据
python seed.py

# 启动服务
python app.py
```

后端服务启动在 `http://localhost:5000`。

### 2. 前端启动

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

前端开发服务器启动在 `http://localhost:5173`，自动代理 API 请求到后端。

### 3. 生产环境构建

```bash
cd frontend
npm run build
```

构建产物在 `frontend/dist/`，可通过 Flask 托管静态文件。

## 配置说明

主配置文件为 `backend/config.json`：

```json
{
  "camera": {
    "device_index": 0,        // 摄像头设备索引
    "width": 1920,            // 分辨率宽度
    "height": 1080,           // 分辨率高度
    "fps": 15,                // 帧率
    "jpeg_quality": 80        // JPEG 压缩质量
  },
  "detection": {
    "mode": "yolo",           // 检测模式：yolo（真实检测）/ mock（模拟测试）
    "model_path": "instance/models/best.pt",  // 模型文件路径
    "conf_threshold": 0.5,    // 置信度阈值
    "min_interval": 1.0,      // 最小检测间隔（秒）
    "max_interval": 3.0       // 最大检测间隔（秒）
  },
  "face_recognition": {
    "tolerance": 0.6          // 人脸识别容差（越小越严格）
  }
}
```

### YOLO 模型配置

1. 训练或获取一个 YOLO11 格式的 `.pt` 模型文件
2. 将模型文件放入 `backend/instance/models/` 目录
3. 在系统管理页面通过"模型上传"功能上传，或直接修改 `config.json` 中的 `model_path`

无模型时可设置 `"mode": "mock"` 使用模拟检测进行开发测试。

## 使用指南

### 员工登录

1. 打开浏览器访问系统首页
2. 输入工号和密码登录（默认账号见下表）
3. 或使用人脸识别功能，面向摄像头自动识别

### 领用备件

1. 登录后进入主页面，摄像头画面实时显示
2. 将备件放置在摄像头下方
3. 系统自动识别备件类别，右侧显示检测结果
4. 点击检测结果中的备件，选择具体型号和数量
5. 确认领用，系统自动扣减库存并生成领用记录（含照片）

### 管理员功能

以下功能仅管理员账号可用：

- **库存管理**：查看和编辑备件库存信息
- **库存调整**：盘点后的库存增减调整
- **低库存预警**：低于安全库存的备件提醒
- **YOLO 配置**：管理检测类别与备件分类的映射关系
- **模型上传**：上传和切换 YOLO 检测模型
- **班次日历**：管理三班倒排班表

### 默认账号

| 工号 | 姓名 | 角色 | 说明 |
|------|------|------|------|
| 10001 | 张三 | 管理员 | 拥有管理功能权限 |
| 10002 | 李四 | 操作员 | 仅可领用备件 |
| 10003 | 王五 | 操作员 | 仅可领用备件 |

> 所有默认账号的密码与工号相同（如工号 10001，密码 10001）。

## 运行测试

```bash
cd backend
pip install -r requirements-dev.txt
pytest
```

## 部署

本项目为单机部署，适用于车间工控触控屏：

1. 前端构建：`cd frontend && npm run build`
2. 将 `frontend/dist/` 目录配置为后端静态文件目录
3. 使用 Gunicorn（Linux）或 Waitress（Windows）部署后端服务
4. SQLite 数据库文件 `backend/instance/app.db` 自动创建，无需额外配置

## License

MIT
