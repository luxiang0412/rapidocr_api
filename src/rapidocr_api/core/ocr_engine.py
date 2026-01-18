"""OCR engine singleton wrapper around RapidOCR."""

import logging
import time
from dataclasses import dataclass
from typing import Any

import numpy as np
from rapidocr import RapidOCR

logger = logging.getLogger(__name__)


@dataclass
class OCRLine:
    """Represents a single line of recognized text."""

    text: str
    confidence: float
    box: list[list[float]]


@dataclass
class OCRResult:
    """Result of OCR processing."""

    text: str
    lines: list[OCRLine]
    processing_time_ms: float


class OCREngine:
    """Singleton wrapper for RapidOCR engine."""

    _instance: "OCREngine | None" = None
    _engine: RapidOCR | None = None

    def __new__(cls) -> "OCREngine":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def initialize(self) -> None:
        """Initialize the RapidOCR engine."""
        if self._engine is None:
            logger.info("Initializing RapidOCR engine...")
            self._engine = RapidOCR()
            logger.info("RapidOCR engine initialized successfully")

    def is_initialized(self) -> bool:
        """Check if the engine is initialized."""
        return self._engine is not None

    def process(self, image: np.ndarray | bytes | str) -> OCRResult:
        """
        Process an image and return OCR results.

        Args:
            image: numpy array, bytes, or file path string

        Returns:
            OCRResult with recognized text and line details
        """
        if self._engine is None:
            raise RuntimeError("OCR engine not initialized. Call initialize() first.")

        start_time = time.perf_counter()

        result = self._engine(image)

        processing_time_ms = (time.perf_counter() - start_time) * 1000

        lines = []
        full_text_parts = []

        if result and result.boxes is not None:
            for i, box in enumerate(result.boxes):
                text = result.txts[i] if result.txts else ""
                confidence = result.scores[i] if result.scores else 0.0

                box_list = box.tolist() if isinstance(box, np.ndarray) else box

                lines.append(
                    OCRLine(
                        text=text,
                        confidence=float(confidence),
                        box=box_list,
                    )
                )
                full_text_parts.append(text)

        full_text = "\n".join(full_text_parts)

        return OCRResult(
            text=full_text,
            lines=lines,
            processing_time_ms=round(processing_time_ms, 2),
        )

    def get_info(self) -> dict[str, Any]:
        """Get engine information."""
        return {
            "engine": "RapidOCR",
            "initialized": self.is_initialized(),
        }


# Global OCR engine instance
ocr_engine = OCREngine()
