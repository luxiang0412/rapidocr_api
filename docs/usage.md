# API 使用文档

## 概述

RapidOCR API 提供基于 RapidOCR 的文字识别服务，支持多种图片输入方式。

## API 端点

### 健康检查

检查服务是否正常运行。

```bash
GET /health
```

**响应示例：**

```json
{
  "status": "healthy",
  "version": "0.1.0"
}
```

### 服务状态

获取当前服务状态，包括并发信息。

```bash
GET /api/v1/ocr/status
```

**响应示例：**

```json
{
  "ocr_engine": {
    "engine": "RapidOCR",
    "initialized": true
  },
  "concurrency": {
    "max_concurrency": 2,
    "active_tasks": 1,
    "available_slots": 1
  }
}
```

### 文件上传 OCR

上传图片文件进行文字识别。

```bash
POST /api/v1/ocr/file
Content-Type: multipart/form-data
```

**请求参数：**

| 参数 | 类型 | 必填 | 描述 |
|------|------|------|------|
| file | file | 是 | 图片文件 |

**curl 示例：**

```bash
curl -X POST "http://localhost:8000/api/v1/ocr/file" \
  -F "file=@test.png"
```

**Python 示例：**

```python
import httpx

with open("test.png", "rb") as f:
    response = httpx.post(
        "http://localhost:8000/api/v1/ocr/file",
        files={"file": ("test.png", f, "image/png")}
    )
    print(response.json())
```

### Base64 图片 OCR

使用 Base64 编码的图片进行文字识别。

```bash
POST /api/v1/ocr/base64
Content-Type: application/json
```

**请求体：**

```json
{
  "image": "base64编码的图片数据"
}
```

**curl 示例：**

```bash
# 先将图片编码为 base64
BASE64_IMAGE=$(base64 -w 0 test.png)

curl -X POST "http://localhost:8000/api/v1/ocr/base64" \
  -H "Content-Type: application/json" \
  -d "{\"image\": \"$BASE64_IMAGE\"}"
```

**Python 示例：**

```python
import base64
import httpx

with open("test.png", "rb") as f:
    image_base64 = base64.b64encode(f.read()).decode()

response = httpx.post(
    "http://localhost:8000/api/v1/ocr/base64",
    json={"image": image_base64}
)
print(response.json())
```

**支持 Data URI 格式：**

```python
# 带有 data URI 前缀也可以
image_data = f"data:image/png;base64,{image_base64}"
response = httpx.post(
    "http://localhost:8000/api/v1/ocr/base64",
    json={"image": image_data}
)
```

### URL 图片 OCR

通过 URL 获取图片进行文字识别。

```bash
POST /api/v1/ocr/url
Content-Type: application/json
```

**请求体：**

```json
{
  "url": "https://example.com/image.png"
}
```

**curl 示例：**

```bash
curl -X POST "http://localhost:8000/api/v1/ocr/url" \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com/image.png"}'
```

**Python 示例：**

```python
import httpx

response = httpx.post(
    "http://localhost:8000/api/v1/ocr/url",
    json={"url": "https://example.com/image.png"}
)
print(response.json())
```

## 响应格式

### 成功响应

```json
{
  "success": true,
  "data": {
    "text": "识别的完整文本\n多行文本会用换行分隔",
    "lines": [
      {
        "text": "第一行文本",
        "confidence": 0.95,
        "box": [[x1, y1], [x2, y2], [x3, y3], [x4, y4]]
      },
      {
        "text": "第二行文本",
        "confidence": 0.92,
        "box": [[x1, y1], [x2, y2], [x3, y3], [x4, y4]]
      }
    ],
    "processing_time_ms": 150.5
  }
}
```

### 字段说明

| 字段 | 类型 | 描述 |
|------|------|------|
| success | boolean | 请求是否成功 |
| data.text | string | 识别的完整文本，多行用 `\n` 分隔 |
| data.lines | array | 每行识别结果的详细信息 |
| data.lines[].text | string | 该行识别的文本 |
| data.lines[].confidence | float | 置信度分数 (0-1) |
| data.lines[].box | array | 文本边界框的四个角点坐标 |
| data.processing_time_ms | float | 处理耗时（毫秒） |

### 错误响应

```json
{
  "success": false,
  "error": "错误信息描述"
}
```

## 错误码

| HTTP 状态码 | 描述 |
|-------------|------|
| 200 | 成功 |
| 400 | 请求错误（无效的图片、不支持的格式等） |
| 422 | 请求体验证失败 |
| 500 | 服务器内部错误 |
| 503 | 服务繁忙（超过最大并发数） |

## 支持的图片格式

- PNG (image/png)
- JPEG (image/jpeg)
- BMP (image/bmp)
- WebP (image/webp)
- TIFF (image/tiff)

## 限制

| 限制项 | 默认值 | 环境变量 |
|--------|--------|----------|
| 最大图片大小 | 10MB | `OCR_MAX_IMAGE_SIZE` |
| 最大并发数 | 2 | `OCR_MAX_CONCURRENCY` |
| 请求超时 | 30秒 | `OCR_REQUEST_TIMEOUT` |
| URL 获取超时 | 10秒 | `OCR_URL_FETCH_TIMEOUT` |

## 交互式文档

服务启动后，可以访问以下地址查看交互式 API 文档：

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
