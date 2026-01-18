"""API tests for RapidOCR API."""

import base64
from io import BytesIO
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from rapidocr_api.main import app


@pytest.fixture
def client():
    """Create test client."""
    with TestClient(app) as c:
        yield c


@pytest.fixture
def sample_image_bytes():
    """Create a sample image for testing."""
    img = Image.new("RGB", (100, 30), color="white")
    buffer = BytesIO()
    img.save(buffer, format="PNG")
    return buffer.getvalue()


@pytest.fixture
def sample_image_base64(sample_image_bytes):
    """Create base64 encoded sample image."""
    return base64.b64encode(sample_image_bytes).decode()


class TestHealthEndpoint:
    """Tests for health check endpoint."""

    def test_health_check(self, client):
        """Test health endpoint returns healthy status."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data


class TestStatusEndpoint:
    """Tests for status endpoint."""

    def test_status(self, client):
        """Test status endpoint returns service information."""
        response = client.get("/api/v1/ocr/status")
        assert response.status_code == 200
        data = response.json()
        assert "ocr_engine" in data
        assert "concurrency" in data
        assert data["ocr_engine"]["engine"] == "RapidOCR"
        assert "max_concurrency" in data["concurrency"]


class TestFileUploadEndpoint:
    """Tests for file upload OCR endpoint."""

    def test_upload_invalid_content_type(self, client):
        """Test upload with invalid content type."""
        response = client.post(
            "/api/v1/ocr/file",
            files={"file": ("test.txt", b"not an image", "text/plain")},
        )
        assert response.status_code == 400

    @patch("rapidocr_api.api.ocr.ocr_engine")
    def test_upload_valid_image(self, mock_engine, client, sample_image_bytes):
        """Test upload with valid image."""
        mock_result = MagicMock()
        mock_result.text = "Test text"
        mock_result.lines = []
        mock_result.processing_time_ms = 100.0
        mock_engine.process.return_value = mock_result

        response = client.post(
            "/api/v1/ocr/file",
            files={"file": ("test.png", sample_image_bytes, "image/png")},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "data" in data


class TestBase64Endpoint:
    """Tests for base64 OCR endpoint."""

    def test_invalid_base64(self, client):
        """Test with invalid base64 data."""
        response = client.post(
            "/api/v1/ocr/base64",
            json={"image": "not-valid-base64!!!"},
        )
        assert response.status_code == 400

    @patch("rapidocr_api.api.ocr.ocr_engine")
    def test_valid_base64(self, mock_engine, client, sample_image_base64):
        """Test with valid base64 image."""
        mock_result = MagicMock()
        mock_result.text = "Test text"
        mock_result.lines = []
        mock_result.processing_time_ms = 100.0
        mock_engine.process.return_value = mock_result

        response = client.post(
            "/api/v1/ocr/base64",
            json={"image": sample_image_base64},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

    @patch("rapidocr_api.api.ocr.ocr_engine")
    def test_base64_with_data_uri(self, mock_engine, client, sample_image_base64):
        """Test with base64 data URI format."""
        mock_result = MagicMock()
        mock_result.text = "Test text"
        mock_result.lines = []
        mock_result.processing_time_ms = 100.0
        mock_engine.process.return_value = mock_result

        data_uri = f"data:image/png;base64,{sample_image_base64}"
        response = client.post(
            "/api/v1/ocr/base64",
            json={"image": data_uri},
        )
        assert response.status_code == 200


class TestURLEndpoint:
    """Tests for URL OCR endpoint."""

    def test_invalid_url(self, client):
        """Test with invalid URL."""
        response = client.post(
            "/api/v1/ocr/url",
            json={"url": "not-a-valid-url"},
        )
        assert response.status_code == 422  # Validation error

    @patch("rapidocr_api.api.ocr.fetch_image_from_url")
    @patch("rapidocr_api.api.ocr.ocr_engine")
    def test_valid_url(self, mock_engine, mock_fetch, client, sample_image_bytes):
        """Test with valid URL."""
        # Mock fetch_image_from_url as async
        mock_fetch.return_value = sample_image_bytes

        # Mock OCR engine
        mock_result = MagicMock()
        mock_result.text = "Test text"
        mock_result.lines = []
        mock_result.processing_time_ms = 100.0
        mock_engine.process.return_value = mock_result

        response = client.post(
            "/api/v1/ocr/url",
            json={"url": "https://example.com/image.png"},
        )
        assert response.status_code == 200


class TestErrorHandling:
    """Tests for error handling."""

    def test_missing_file(self, client):
        """Test upload without file."""
        response = client.post("/api/v1/ocr/file")
        assert response.status_code == 422

    def test_missing_base64(self, client):
        """Test base64 endpoint without image field."""
        response = client.post("/api/v1/ocr/base64", json={})
        assert response.status_code == 422

    def test_missing_url(self, client):
        """Test URL endpoint without url field."""
        response = client.post("/api/v1/ocr/url", json={})
        assert response.status_code == 422
