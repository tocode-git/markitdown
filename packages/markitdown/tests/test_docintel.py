"""Document Intelligence routing and client options."""

import io

import pytest

from markitdown import StreamInfo
from markitdown.converters._doc_intel_converter import (
    DocumentIntelligenceConverter,
    DocumentIntelligenceFileType,
)

# Document Intelligence


def _make_converter(file_types):
    conv = DocumentIntelligenceConverter.__new__(DocumentIntelligenceConverter)
    conv._file_types = file_types
    return conv


def test_docintel_accepts_html_extension():
    conv = _make_converter([DocumentIntelligenceFileType.HTML])
    stream_info = StreamInfo(mimetype=None, extension=".html")
    assert conv.accepts(io.BytesIO(b""), stream_info)


def test_docintel_accepts_html_mimetype():
    conv = _make_converter([DocumentIntelligenceFileType.HTML])
    stream_info = StreamInfo(mimetype="text/html", extension=None)
    assert conv.accepts(io.BytesIO(b""), stream_info)
    stream_info = StreamInfo(mimetype="application/xhtml+xml", extension=None)
    assert conv.accepts(io.BytesIO(b""), stream_info)


_OOXML = "application/vnd.openxmlformats-officedocument"


@pytest.mark.parametrize(
    "value, extensions, mimetypes, supports_ocr",
    [
        (
            "docx",
            [".docx"],
            [f"{_OOXML}.wordprocessingml.document"],
            False,
        ),
        (
            "pptx",
            [".pptx"],
            [
                f"{_OOXML}.presentationml",
                f"{_OOXML}.presentationml.presentation",
            ],
            False,
        ),
        ("xlsx", [".xlsx"], [f"{_OOXML}.spreadsheetml.sheet"], False),
        ("html", [".html"], ["text/html", "application/xhtml+xml"], False),
        ("pdf", [".pdf"], ["application/pdf", "application/x-pdf"], True),
        ("jpeg", [".jpg", ".jpeg"], ["image/jpeg"], True),
        ("png", [".png"], ["image/png"], True),
        ("bmp", [".bmp"], ["image/bmp"], True),
        ("tiff", [".tiff"], ["image/tiff"], True),
    ],
)
def test_docintel_file_type_routing(value, extensions, mimetypes, supports_ocr):
    file_type = DocumentIntelligenceFileType(value)
    others = [t for t in DocumentIntelligenceFileType if t is not file_type]
    # File types are str enums, so callers may also pass their plain values.
    enum_converter = _make_converter([file_type])
    string_converter = _make_converter([value])
    other_converter = _make_converter(others)

    infos = [StreamInfo(extension=ext) for ext in extensions]
    infos += [StreamInfo(mimetype=mimetype) for mimetype in mimetypes]
    for info in infos:
        assert enum_converter.accepts(io.BytesIO(b""), info)
        assert string_converter.accepts(io.BytesIO(b""), info)
        assert not other_converter.accepts(io.BytesIO(b""), info)

        # Add-on features are only requested for types that go through OCR.
        enum_converter._features = ["formulas"]
        enum_converter._query_fields = None
        expected = ["formulas"] if supports_ocr else []
        assert enum_converter._analysis_features(info) == expected


def test_docintel_ignores_unknown_file_types():
    conv = _make_converter(["unknown", DocumentIntelligenceFileType.PDF])
    assert conv.accepts(io.BytesIO(b""), StreamInfo(extension=".pdf"))
    assert not conv.accepts(io.BytesIO(b""), StreamInfo(extension=".unknown"))


def test_docintel_api_version_default_none():
    from unittest.mock import patch

    with patch(
        "markitdown.converters._doc_intel_converter.DocumentIntelligenceClient"
    ) as mock_client:
        conv = DocumentIntelligenceConverter(
            endpoint="https://example.cognitiveservices.azure.com/",
        )
        assert conv.api_version is None
        mock_client.assert_called_once()
        _, kwargs = mock_client.call_args
        assert "api_version" not in kwargs


def test_docintel_api_version_custom():
    from unittest.mock import patch

    with patch(
        "markitdown.converters._doc_intel_converter.DocumentIntelligenceClient"
    ) as mock_client:
        conv = DocumentIntelligenceConverter(
            endpoint="https://example.cognitiveservices.azure.com/",
            api_version="2024-07-31-preview",
        )
        assert conv.api_version == "2024-07-31-preview"
        mock_client.assert_called_once()
        _, kwargs = mock_client.call_args
        assert kwargs.get("api_version") == "2024-07-31-preview"
