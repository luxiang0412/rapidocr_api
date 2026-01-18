"""OCR API routes."""

import logging

from fastapi import APIRouter, File, HTTPException, UploadFile, status

from rapidocr_api.config import settings
from rapidocr_api.core.concurrency import concurrency_manager
from rapidocr_api.core.ocr_engine import OCRResult, ocr_engine
from rapidocr_api.models.schemas import (
    Base64Request,
    ErrorResponse,
    OCRDataResponse,
    OCRLineResponse,
    OCRResponse,
    StatusResponse,
    URLRequest,
)
from rapidocr_api.utils.image import (
    ImageError,
    bytes_to_numpy,
    decode_base64_image,
    fetch_image_from_url,
    validate_image_data,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/ocr", tags=["OCR"])


def _build_ocr_response(result: OCRResult) -> OCRResponse:
    """Build OCR response from engine result."""
    lines = [
        OCRLineResponse(
            text=line.text,
            confidence=line.confidence,
            box=line.box,
        )
        for line in result.lines
    ]

    return OCRResponse(
        success=True,
        data=OCRDataResponse(
            text=result.text,
            lines=lines,
            processing_time_ms=result.processing_time_ms,
        ),
    )


async def _process_image_bytes(image_data: bytes) -> OCRResponse:
    """Process image bytes through OCR pipeline with concurrency control."""
    try:
        validate_image_data(image_data)
        image_array = bytes_to_numpy(image_data)

        async with concurrency_manager.acquire():
            result = await concurrency_manager.run_in_executor(
                ocr_engine.process, image_array
            )

        return _build_ocr_response(result)

    except TimeoutError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(e),
        )
    except ImageError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        logger.exception("Unexpected error during OCR processing")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal error: {e}",
        )


@router.get(
    "/status",
    response_model=StatusResponse,
    summary="Get service status",
    description="Returns current OCR service status including concurrency information.",
)
async def get_status() -> StatusResponse:
    """Get OCR service status."""
    return StatusResponse(
        ocr_engine=ocr_engine.get_info(),
        concurrency=concurrency_manager.get_status(),
    )


@router.post(
    "/file",
    response_model=OCRResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid image"},
        503: {"model": ErrorResponse, "description": "Service at capacity"},
    },
    summary="OCR from uploaded file",
    description="Perform OCR on an uploaded image file.",
)
async def ocr_file(
    file: UploadFile = File(..., description="Image file to process"),
) -> OCRResponse:
    """Process uploaded image file."""
    content_type = file.content_type or ""
    if content_type and content_type not in settings.allowed_content_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported content type: {content_type}. "
            f"Supported: {', '.join(settings.allowed_content_types)}",
        )

    image_data = await file.read()
    return await _process_image_bytes(image_data)


@router.post(
    "/base64",
    response_model=OCRResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid image or base64"},
        503: {"model": ErrorResponse, "description": "Service at capacity"},
    },
    summary="OCR from base64 image",
    description="Perform OCR on a base64 encoded image.",
)
async def ocr_base64(request: Base64Request) -> OCRResponse:
    """Process base64 encoded image."""
    try:
        image_data = decode_base64_image(request.image)
    except ImageError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )

    return await _process_image_bytes(image_data)


@router.post(
    "/url",
    response_model=OCRResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid image or URL"},
        503: {"model": ErrorResponse, "description": "Service at capacity"},
    },
    summary="OCR from image URL",
    description="Perform OCR on an image from URL.",
)
async def ocr_url(request: URLRequest) -> OCRResponse:
    """Process image from URL."""
    try:
        image_data = await fetch_image_from_url(str(request.url))
    except ImageError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )

    return await _process_image_bytes(image_data)
