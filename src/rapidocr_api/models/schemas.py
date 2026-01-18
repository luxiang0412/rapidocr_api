"""Pydantic models for request/response schemas."""

from pydantic import BaseModel, Field, HttpUrl


class OCRLineResponse(BaseModel):
    """Single line of OCR result."""

    text: str = Field(..., description="Recognized text content")
    confidence: float = Field(..., ge=0, le=1, description="Recognition confidence score")
    box: list[list[float]] = Field(..., description="Bounding box coordinates [[x1,y1], [x2,y2], [x3,y3], [x4,y4]]")


class OCRDataResponse(BaseModel):
    """OCR result data."""

    text: str = Field(..., description="Full recognized text")
    lines: list[OCRLineResponse] = Field(default_factory=list, description="Individual line results")
    processing_time_ms: float = Field(..., description="Processing time in milliseconds")


class OCRResponse(BaseModel):
    """Standard OCR API response."""

    success: bool = Field(..., description="Whether the request was successful")
    data: OCRDataResponse | None = Field(None, description="OCR result data")
    error: str | None = Field(None, description="Error message if failed")


class Base64Request(BaseModel):
    """Request body for base64 image OCR."""

    image: str = Field(..., description="Base64 encoded image data")


class URLRequest(BaseModel):
    """Request body for URL image OCR."""

    url: HttpUrl = Field(..., description="URL of the image to process")


class HealthResponse(BaseModel):
    """Health check response."""

    status: str = Field(..., description="Service status")
    version: str = Field(..., description="API version")


class StatusResponse(BaseModel):
    """Service status response."""

    ocr_engine: dict = Field(..., description="OCR engine information")
    concurrency: dict = Field(..., description="Concurrency status")


class ErrorResponse(BaseModel):
    """Error response model."""

    success: bool = Field(default=False, description="Always false for errors")
    error: str = Field(..., description="Error message")
