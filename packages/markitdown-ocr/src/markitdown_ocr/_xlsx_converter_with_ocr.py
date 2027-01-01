"""XLSX image OCR using the core spreadsheet conversion pipeline."""

from typing import Any, BinaryIO, Optional

from markitdown import DocumentConverterResult, StreamInfo
from markitdown.converters import XlsxConverter

from ._limits import OCRLimits
from ._ocr_service import (
    LLMVisionOCRService,
    _ocr_image_to_html,
    _resolve_ocr_limits,
)


class XlsxConverterWithOCR(XlsxConverter):
    """Recognize embedded images while inheriting native XLSX conversion."""

    def __init__(
        self,
        ocr_service: Optional[LLMVisionOCRService] = None,
        *,
        ocr_limits: OCRLimits | None = None,
    ):
        super().__init__()
        if not hasattr(XlsxConverter, "_image_to_html"):
            raise RuntimeError(
                "XLSX OCR requires markitdown>=0.1.10,<2.0 for the "
                "XlsxConverter._image_to_html hook. "
                "Upgrade with: pip install --upgrade 'markitdown>=0.1.10,<2.0'."
            )
        self.ocr_service = ocr_service
        if ocr_limits is not None and not isinstance(ocr_limits, OCRLimits):
            raise TypeError("ocr_limits must be an OCRLimits instance")
        self._explicit_limits = ocr_limits

    @property
    def limits(self) -> OCRLimits:
        """Limits for the instance service, before any per-call override."""
        return _resolve_ocr_limits(self.ocr_service, self._explicit_limits)

    def convert(
        self,
        file_stream: BinaryIO,
        stream_info: StreamInfo,
        **kwargs: Any,
    ) -> DocumentConverterResult:
        kwargs["_xlsx_ocr_cache"] = {}
        return super().convert(file_stream, stream_info, **kwargs)

    def _image_to_html(
        self,
        image_stream: BinaryIO,
        stream_info: StreamInfo,
        **kwargs: Any,
    ) -> Optional[str]:
        ocr_service = kwargs.get("ocr_service") or self.ocr_service
        if ocr_service is None:
            return None

        return _ocr_image_to_html(
            ocr_service,
            image_stream,
            stream_info,
            document_format="XLSX",
            cache=kwargs.get("_xlsx_ocr_cache", {}),
            ocr_limits=self._explicit_limits,
        )
