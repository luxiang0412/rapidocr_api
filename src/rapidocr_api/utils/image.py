"""Image processing utilities."""

import base64
import io
import logging

import httpx
import numpy as np
from PIL import Image

from rapidocr_api.config import settings

logger = logging.getLogger(__name__)

# Image signature magic bytes
IMAGE_SIGNATURES = {
    b"\x89PNG\r\n\x1a\n": "image/png",
    b"\xff\xd8\xff": "image/jpeg",
    b"BM": "image/bmp",
    b"RIFF": "image/webp",  # WebP starts with RIFF
    b"II*\x00": "image/tiff",  # Little-endian TIFF
    b"MM\x00*": "image/tiff",  # Big-endian TIFF
}


class ImageError(Exception):
    """Custom exception for image processing errors."""

    pass


def detect_image_type(data: bytes) -> str | None:
    """Detect image type from magic bytes."""
    for signature, mime_type in IMAGE_SIGNATURES.items():
        if data.startswith(signature):
            return mime_type
    # Special check for WebP (RIFF....WEBP)
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def validate_image_data(data: bytes) -> None:
    """
    Validate image data.

    Args:
        data: Raw image bytes

    Raises:
        ImageError: If validation fails
    """
    if len(data) > settings.max_image_size:
        raise ImageError(
            f"Image size ({len(data)} bytes) exceeds maximum allowed size "
            f"({settings.max_image_size} bytes)"
        )

    mime_type = detect_image_type(data)
    if mime_type is None:
        raise ImageError("Unable to detect image format from file content")

    if mime_type not in settings.allowed_content_types:
        raise ImageError(
            f"Image type '{mime_type}' is not supported. "
            f"Supported types: {', '.join(settings.allowed_content_types)}"
        )


def decode_base64_image(base64_string: str) -> bytes:
    """
    Decode base64 encoded image data.

    Args:
        base64_string: Base64 encoded image string (with or without data URI prefix)

    Returns:
        Raw image bytes

    Raises:
        ImageError: If decoding fails
    """
    # Remove data URI prefix if present
    if "," in base64_string:
        base64_string = base64_string.split(",", 1)[1]

    # Remove whitespace
    base64_string = base64_string.strip()

    try:
        return base64.b64decode(base64_string)
    except Exception as e:
        raise ImageError(f"Invalid base64 encoding: {e}")


async def fetch_image_from_url(url: str) -> bytes:
    """
    Fetch image from URL.

    Args:
        url: Image URL

    Returns:
        Raw image bytes

    Raises:
        ImageError: If fetching fails
    """
    try:
        async with httpx.AsyncClient(timeout=settings.url_fetch_timeout) as client:
            response = await client.get(str(url), follow_redirects=True)
            response.raise_for_status()

            content_length = response.headers.get("content-length")
            if content_length and int(content_length) > settings.max_image_size:
                raise ImageError(
                    f"Image size ({content_length} bytes) exceeds maximum allowed size"
                )

            return response.content

    except httpx.TimeoutException:
        raise ImageError(f"Timeout fetching image from URL: {url}")
    except httpx.HTTPStatusError as e:
        raise ImageError(f"HTTP error {e.response.status_code} fetching image: {url}")
    except httpx.RequestError as e:
        raise ImageError(f"Error fetching image from URL: {e}")


def bytes_to_numpy(data: bytes) -> np.ndarray:
    """
    Convert image bytes to numpy array.

    Args:
        data: Raw image bytes

    Returns:
        Numpy array in RGB format

    Raises:
        ImageError: If conversion fails
    """
    try:
        image = Image.open(io.BytesIO(data))
        # Convert to RGB if necessary (handles RGBA, L, etc.)
        if image.mode != "RGB":
            image = image.convert("RGB")
        return np.array(image)
    except Exception as e:
        raise ImageError(f"Failed to process image: {e}")
