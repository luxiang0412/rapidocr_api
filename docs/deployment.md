# 部署文档

## 本地运行

### 环境要求

- Python 3.12+
- uv (推荐) 或 pip

### 安装依赖

```bash
# 使用 uv
uv sync

# 或使用 pip
pip install -e .
```

### 启动服务

```bash
# 使用 uv
uv run python -m rapidocr_api.main

# 或直接运行
python -m rapidocr_api.main

# 使用 uvicorn (开发模式)
uvicorn rapidocr_api.main:app --reload
```

服务默认监听 `http://0.0.0.0:8000`。

## Docker 部署

### 构建镜像

```bash
docker build -t rapidocr-api .
```

### 运行容器

```bash
docker run -d \
  --name rapidocr-api \
  -p 8000:8000 \
  -e OCR_MAX_CONCURRENCY=2 \
  rapidocr-api
```

### 使用 Docker Compose

```bash
# 启动服务
docker-compose up -d

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down
```

## 环境变量配置

所有配置项都可以通过环境变量设置，前缀为 `OCR_`。

| 环境变量 | 默认值 | 描述 |
|----------|--------|------|
| `OCR_HOST` | `0.0.0.0` | 服务监听地址 |
| `OCR_PORT` | `8000` | 服务端口 |
| `OCR_DEBUG` | `false` | 调试模式 |
| `OCR_MAX_CONCURRENCY` | `2` | 最大并发处理数 |
| `OCR_REQUEST_TIMEOUT` | `30.0` | 请求超时时间（秒） |
| `OCR_MAX_IMAGE_SIZE` | `10485760` | 最大图片大小（字节，默认10MB） |
| `OCR_URL_FETCH_TIMEOUT` | `10.0` | URL 图片获取超时（秒） |

### 配置示例

**环境变量：**

```bash
export OCR_HOST=0.0.0.0
export OCR_PORT=8000
export OCR_MAX_CONCURRENCY=4
export OCR_DEBUG=true
```

**`.env` 文件：**

```env
OCR_HOST=0.0.0.0
OCR_PORT=8000
OCR_MAX_CONCURRENCY=4
OCR_DEBUG=true
```

## 生产部署建议

### 使用 Gunicorn

```bash
pip install gunicorn

gunicorn rapidocr_api.main:app \
  -w 1 \
  -k uvicorn.workers.UvicornWorker \
  -b 0.0.0.0:8000 \
  --timeout 120
```

注意：由于 OCR 处理是 CPU 密集型任务，建议 worker 数量设为 1，通过应用内的并发控制管理负载。

### 反向代理配置 (Nginx)

```nginx
upstream ocr_backend {
    server 127.0.0.1:8000;
}

server {
    listen 80;
    server_name ocr.example.com;

    client_max_body_size 20M;

    location / {
        proxy_pass http://ocr_backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 60s;
    }
}
```

### 健康检查

配置负载均衡器或容器编排工具时，使用 `/health` 端点进行健康检查：

```bash
curl http://localhost:8000/health
```

预期响应：

```json
{"status": "healthy", "version": "0.1.0"}
```

### 日志

日志输出到标准输出 (stdout)，格式为：

```
2024-01-01 12:00:00,000 - rapidocr_api.main - INFO - Starting OCR API server...
```

在 Docker 环境中，可以使用 `docker logs` 查看：

```bash
docker logs -f rapidocr-api
```

### 监控指标

通过 `/api/v1/ocr/status` 端点获取服务状态：

```bash
curl http://localhost:8000/api/v1/ocr/status
```

返回当前并发使用情况，可用于监控和告警。

## 资源要求

### 最低配置

- CPU: 2 核
- 内存: 2GB
- 磁盘: 1GB（用于模型和依赖）

### 推荐配置

- CPU: 4 核
- 内存: 4GB
- 磁盘: 2GB

### 性能说明

- 首次请求时会初始化 OCR 模型，可能需要几秒钟
- 后续请求处理速度取决于图片大小和文字数量
- 并发数设置为 2 时，可同时处理 2 个 OCR 请求
