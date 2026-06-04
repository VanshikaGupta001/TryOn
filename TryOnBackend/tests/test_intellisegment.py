"""Unit tests for intellisegment module."""

import base64
import json
from unittest.mock import patch, MagicMock

import pytest

from intellisegment import get_uri, get_segments


class TestGetUri:
    """Tests for the get_uri helper function."""

    @patch("intellisegment.requests.get")
    def test_returns_data_uri_for_jpeg(self, mock_get):
        mock_response = MagicMock()
        mock_response.content = b"\xff\xd8\xff\xe0fake-jpeg-bytes"
        mock_response.raise_for_status = MagicMock()
        mock_get.return_value = mock_response

        result = get_uri("https://example.com/photo.jpg")

        assert result.startswith("data:image/jpeg;base64,")
        encoded_part = result.split(",", 1)[1]
        decoded = base64.b64decode(encoded_part)
        assert decoded == b"\xff\xd8\xff\xe0fake-jpeg-bytes"

    @patch("intellisegment.requests.get")
    def test_returns_data_uri_for_png(self, mock_get):
        mock_response = MagicMock()
        mock_response.content = b"\x89PNG\r\n\x1a\nfake-png"
        mock_response.raise_for_status = MagicMock()
        mock_get.return_value = mock_response

        result = get_uri("https://example.com/image.png")

        assert result.startswith("data:image/png;base64,")

    @patch("intellisegment.requests.get")
    def test_raises_on_http_error(self, mock_get):
        mock_response = MagicMock()
        mock_response.raise_for_status.side_effect = Exception("404 Not Found")
        mock_get.return_value = mock_response

        with pytest.raises(Exception, match="404 Not Found"):
            get_uri("https://example.com/missing.jpg")

    @patch("intellisegment.requests.get")
    def test_calls_raise_for_status(self, mock_get):
        mock_response = MagicMock()
        mock_response.content = b"image-data"
        mock_get.return_value = mock_response

        get_uri("https://example.com/test.jpg")

        mock_response.raise_for_status.assert_called_once()

    @patch("intellisegment.requests.get")
    def test_gif_mime_type(self, mock_get):
        mock_response = MagicMock()
        mock_response.content = b"gif-data"
        mock_response.raise_for_status = MagicMock()
        mock_get.return_value = mock_response

        result = get_uri("https://example.com/animation.gif")

        assert "image/gif" in result


class TestGetSegments:
    """Tests for the get_segments function."""

    @patch("intellisegment.get_uri")
    @patch("intellisegment.Groq")
    @patch("builtins.open", create=True)
    @patch.dict("os.environ", {"GROQ_API_KEY": "test-key"})
    def test_returns_segment_dict(self, mock_open, mock_groq_cls, mock_get_uri):
        mock_get_uri.return_value = "data:image/jpeg;base64,abc123"

        mock_file = MagicMock()
        mock_file.__enter__ = MagicMock(return_value=mock_file)
        mock_file.__exit__ = MagicMock(return_value=False)
        mock_file.read.return_value = "You are a segmentation assistant."
        mock_open.return_value = mock_file

        expected_segments = {
            "subject_clothes_type": "upper_body",
            "clothes_type": "shirt",
            "left_arm": True,
            "right_arm": True,
            "left_leg": False,
            "right_leg": False,
            "upper_clothes": True,
            "skirt": False,
            "pants": False,
            "dress": False,
        }

        mock_client = MagicMock()
        mock_groq_cls.return_value = mock_client
        mock_completion = MagicMock()
        mock_completion.choices = [
            MagicMock(message=MagicMock(content=json.dumps(expected_segments)))
        ]
        mock_client.chat.completions.create.return_value = mock_completion

        result = get_segments(
            "https://example.com/subject.jpg",
            "https://example.com/clothes.jpg",
        )

        assert result == expected_segments
        assert result["left_arm"] is True
        assert result["pants"] is False

    @patch("intellisegment.get_uri")
    @patch("intellisegment.Groq")
    @patch("builtins.open", create=True)
    @patch.dict("os.environ", {"GROQ_API_KEY": "test-key"})
    def test_uses_correct_model(self, mock_open, mock_groq_cls, mock_get_uri):
        mock_get_uri.return_value = "data:image/jpeg;base64,abc123"

        mock_file = MagicMock()
        mock_file.__enter__ = MagicMock(return_value=mock_file)
        mock_file.__exit__ = MagicMock(return_value=False)
        mock_file.read.return_value = "prompt"
        mock_open.return_value = mock_file

        mock_client = MagicMock()
        mock_groq_cls.return_value = mock_client
        mock_completion = MagicMock()
        mock_completion.choices = [
            MagicMock(message=MagicMock(content=json.dumps({
                "subject_clothes_type": "upper_body",
                "clothes_type": "shirt",
                "left_arm": False,
                "right_arm": False,
                "left_leg": False,
                "right_leg": False,
                "upper_clothes": True,
                "skirt": False,
                "pants": False,
                "dress": False,
            })))
        ]
        mock_client.chat.completions.create.return_value = mock_completion

        get_segments("https://example.com/s.jpg", "https://example.com/c.jpg")

        call_kwargs = mock_client.chat.completions.create.call_args[1]
        assert call_kwargs["model"] == "meta-llama/llama-4-scout-17b-16e-instruct"

    @patch("intellisegment.get_uri")
    @patch("intellisegment.Groq")
    @patch("builtins.open", create=True)
    @patch.dict("os.environ", {"GROQ_API_KEY": "test-key"})
    def test_passes_json_schema_response_format(self, mock_open, mock_groq_cls, mock_get_uri):
        mock_get_uri.return_value = "data:image/jpeg;base64,abc123"

        mock_file = MagicMock()
        mock_file.__enter__ = MagicMock(return_value=mock_file)
        mock_file.__exit__ = MagicMock(return_value=False)
        mock_file.read.return_value = "prompt"
        mock_open.return_value = mock_file

        mock_client = MagicMock()
        mock_groq_cls.return_value = mock_client
        mock_completion = MagicMock()
        mock_completion.choices = [
            MagicMock(message=MagicMock(content=json.dumps({
                "subject_clothes_type": "full_body",
                "clothes_type": "dress",
                "left_arm": True,
                "right_arm": True,
                "left_leg": True,
                "right_leg": True,
                "upper_clothes": False,
                "skirt": False,
                "pants": False,
                "dress": True,
            })))
        ]
        mock_client.chat.completions.create.return_value = mock_completion

        get_segments("https://example.com/s.jpg", "https://example.com/c.jpg")

        call_kwargs = mock_client.chat.completions.create.call_args[1]
        assert call_kwargs["response_format"]["type"] == "json_schema"
        assert call_kwargs["response_format"]["json_schema"]["name"] == "segmentation_choices"
