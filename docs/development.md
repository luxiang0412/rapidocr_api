# 开发文档

## 开发环境设置

### 前置要求

- Python 3.12+
- uv (推荐的包管理器)

### 安装开发依赖

```bash
# 克隆仓库
git clone <repository-url>
cd rapidocr-api

# 安装依赖（包含开发依赖）
uv sync --all-extras

# 或使用 pip
pip install -e ".[dev]"
```

### 启动开发服务器

```bash
# 使用 uvicorn 开发模式（自动重载）
uv run uvicorn rapidocr_api.main:app --reload

# 或设置 DEBUG 环境变量
OCR_DEBUG=true uv run python -m rapidocr_api.main
```

## 项目结构

```
rapidocr-api/
├── pyproject.toml          # 项目配置和依赖
├── README.md               # 项目说明
├── Dockerfile              # Docker 镜像构建
├── docker-compose.yml      # Docker 编排配置
├── src/
│   └── rapidocr_api/
│       ├── __init__.py     # 包初始化，版本定义
│       ├── main.py         # FastAPI 应用入口
│       ├── config.py       # 配置管理
│       ├── api/
│       │   ├── __init__.py
│       │   └── ocr.py      # OCR API 路由
│       ├── core/
│       │   ├── __init__.py
│       │   ├── ocr_engine.py   # RapidOCR 引擎封装
│       │   └── concurrency.py  # 并发控制
│       ├── models/
│       │   ├── __init__.py
│       │   └── schemas.py  # Pydantic 数据模型
│       └── utils/
│           ├── __init__.py
│           └── image.py    # 图片处理工具
├── docs/
│   ├── usage.md            # API 使用文档
│   ├── deployment.md       # 部署文档
│   └── development.md      # 开发文档
└── tests/
    ├── __init__.py
    └── test_api.py         # API 测试
```

## 核心模块说明

### config.py - 配置管理

使用 `pydantic-settings` 管理配置，支持环境变量和 `.env` 文件：

```python
from rapidocr_api.config import settings

# 访问配置
print(settings.max_concurrency)  # 2
print(settings.port)             # 8000
```

### core/ocr_engine.py - OCR 引擎

单例模式封装 RapidOCR：

```python
from rapidocr_api.core.ocr_engine import ocr_engine

# 初始化（应用启动时调用）
ocr_engine.initialize()

# 处理图片
result = ocr_engine.process(image_array)
print(result.text)
print(result.lines)
print(result.processing_time_ms)
```

### core/concurrency.py - 并发控制

使用 `asyncio.Semaphore` 和 `ThreadPoolExecutor` 控制并发：

```python
from rapidocr_api.core.concurrency import concurrency_manager

# 初始化
concurrency_manager.initialize()

# 使用上下文管理器获取处理槽位
async with concurrency_manager.acquire():
    # 在线程池中执行 CPU 密集型操作
    result = await concurrency_manager.run_in_executor(
        ocr_engine.process, image_array
    )
```

### utils/image.py - 图片处理

图片验证、解码和转换：

```python
from rapidocr_api.utils.image import (
    validate_image_data,
    decode_base64_image,
    fetch_image_from_url,
    bytes_to_numpy,
)

# 验证图片数据
validate_image_data(image_bytes)

# Base64 解码
image_bytes = decode_base64_image(base64_string)

# 从 URL 获取图片
image_bytes = await fetch_image_from_url(url)

# 转换为 numpy 数组
image_array = bytes_to_numpy(image_bytes)
```

## 运行测试

```bash
# 运行所有测试
uv run pytest

# 运行并显示详细输出
uv run pytest -v

# 运行特定测试文件
uv run pytest tests/test_api.py

# 生成覆盖率报告
uv run pytest --cov=rapidocr_api --cov-report=html
```

## 代码风格

项目使用以下工具保持代码质量：

```bash
# 格式化代码
uv run ruff format .

# 检查代码风格
uv run ruff check .

# 类型检查
uv run mypy src/
```

## 添加新功能

### 添加新的 API 端点

1. 在 `models/schemas.py` 中定义请求/响应模型
2. 在 `api/ocr.py` 中添加路由处理函数
3. 编写测试

示例：

```python
# models/schemas.py
class BatchRequest(BaseModel):
    images: list[str]

# api/ocr.py
@router.post("/batch")
async def ocr_batch(request: BatchRequest) -> OCRResponse:
    # 实现批量处理逻辑
    pass
```

### 添加新的图片来源

1. 在 `utils/image.py` 中添加获取/处理函数
2. 在 `api/ocr.py` 中添加对应的路由
3. 更新文档

## 调试

### 启用调试日志

```bash
OCR_DEBUG=true uv run python -m rapidocr_api.main
```

### 使用交互式文档测试

启动服务后访问 http://localhost:8000/docs，可以直接在浏览器中测试 API。

### 常见问题排查

**Q: 模型加载慢？**

A: 首次启动时需要下载/加载 ONNX 模型，后续启动会使用缓存。

**Q: 内存占用高？**

A: RapidOCR 模型会占用一定内存，建议至少分配 2GB。

**Q: 并发请求被拒绝？**

A: 检查 `OCR_MAX_CONCURRENCY` 设置，当前活跃任务可通过 `/api/v1/ocr/status` 查看。

## 发布流程

1. 更新 `src/rapidocr_api/__init__.py` 中的版本号
2. 更新 CHANGELOG（如有）
3. 创建 Git tag
4. 构建 Docker 镜像并推送

```bash
# 构建镜像
docker build -t rapidocr-api:v0.1.0 .

# 推送到仓库
docker push your-registry/rapidocr-api:v0.1.0
```
