"""Unit tests for comfy_behind_api module."""

import json
from unittest.mock import patch, MagicMock, mock_open
from io import BytesIO

import pytest


# We need to mock environment variables and module-level code before import
@pytest.fixture(autouse=True)
def mock_env_and_imports(monkeypatch):
    monkeypatch.setenv("runpod_server", "https://fake-server.runpod.net")
    monkeypatch.setenv("GROQ_API_KEY", "test-key")


class TestQueuePrompt:
    """Tests for the queue_prompt function."""

    @patch("comfy_behind_api.urllib.request.urlopen")
    def test_returns_prompt_id(self, mock_urlopen):
        mock_response = MagicMock()
        mock_response.__enter__ = MagicMock(return_value=mock_response)
        mock_response.__exit__ = MagicMock(return_value=False)
        mock_response.read.return_value = json.dumps({"prompt_id": "abc-123"}).encode()
        mock_urlopen.return_value = mock_response

        from comfy_behind_api import queue_prompt

        result = queue_prompt({"node": "data"})
        assert result == "abc-123"

    @patch("comfy_behind_api.urllib.request.urlopen")
    def test_sends_correct_payload(self, mock_urlopen):
        mock_response = MagicMock()
        mock_response.__enter__ = MagicMock(return_value=mock_response)
        mock_response.__exit__ = MagicMock(return_value=False)
        mock_response.read.return_value = json.dumps({"prompt_id": "xyz"}).encode()
        mock_urlopen.return_value = mock_response

        from comfy_behind_api import queue_prompt, client_id

        prompt_data = {"test_node": {"inputs": {"value": 42}}}
        queue_prompt(prompt_data)

        call_args = mock_urlopen.call_args[0][0]
        sent_data = json.loads(call_args.data.decode())
        assert sent_data["prompt"] == prompt_data
        assert sent_data["client_id"] == client_id


class TestGetImage:
    """Tests for the get_image function."""

    @patch("comfy_behind_api.urllib.request.urlopen")
    def test_returns_image_bytes(self, mock_urlopen):
        fake_image_data = b"\x89PNG\r\n\x1a\nfake-image-content"
        mock_response = MagicMock()
        mock_response.__enter__ = MagicMock(return_value=mock_response)
        mock_response.__exit__ = MagicMock(return_value=False)
        mock_response.read.return_value = fake_image_data
        mock_urlopen.return_value = mock_response

        from comfy_behind_api import get_image

        result = get_image("output.png", "subfolder1", "output")
        assert result == fake_image_data

    @patch("comfy_behind_api.urllib.request.urlopen")
    def test_constructs_correct_url(self, mock_urlopen):
        mock_response = MagicMock()
        mock_response.__enter__ = MagicMock(return_value=mock_response)
        mock_response.__exit__ = MagicMock(return_value=False)
        mock_response.read.return_value = b"data"
        mock_urlopen.return_value = mock_response

        from comfy_behind_api import get_image, base_url

        get_image("test.png", "sub", "output")

        call_args = mock_urlopen.call_args[0][0]
        url = call_args.full_url if hasattr(call_args, "full_url") else call_args.get_full_url()
        assert base_url in url
        assert "filename=test.png" in url
        assert "subfolder=sub" in url


class TestGetHistory:
    """Tests for the get_history function."""

    @patch("comfy_behind_api.urllib.request.urlopen")
    def test_returns_parsed_history(self, mock_urlopen):
        history_data = {
            "prompt-id-1": {
                "outputs": {"132": {"images": []}},
                "status": {"status_str": "success"},
            }
        }
        mock_response = MagicMock()
        mock_response.__enter__ = MagicMock(return_value=mock_response)
        mock_response.__exit__ = MagicMock(return_value=False)
        mock_response.read.return_value = json.dumps(history_data).encode()
        mock_urlopen.return_value = mock_response

        from comfy_behind_api import get_history

        result = get_history("prompt-id-1")
        assert result == history_data

    @patch("comfy_behind_api.urllib.request.urlopen")
    def test_uses_correct_endpoint(self, mock_urlopen):
        mock_response = MagicMock()
        mock_response.__enter__ = MagicMock(return_value=mock_response)
        mock_response.__exit__ = MagicMock(return_value=False)
        mock_response.read.return_value = json.dumps({}).encode()
        mock_urlopen.return_value = mock_response

        from comfy_behind_api import get_history, base_url

        get_history("test-prompt-id")

        call_args = mock_urlopen.call_args[0][0]
        url = call_args.full_url if hasattr(call_args, "full_url") else call_args.get_full_url()
        assert "/history/test-prompt-id" in url


class TestUploadImage:
    """Tests for the upload_image function."""

    @patch("comfy_behind_api.urllib.request.urlopen")
    def test_returns_response_string(self, mock_urlopen):
        mock_response = MagicMock()
        mock_response.__enter__ = MagicMock(return_value=mock_response)
        mock_response.__exit__ = MagicMock(return_value=False)
        mock_response.read.return_value = b'{"name": "test.png", "subfolder": "", "type": "input"}'
        mock_urlopen.return_value = mock_response

        from comfy_behind_api import upload_image

        result = upload_image("test.png", b"fake-image-bytes", "image/png")
        assert "test.png" in result

    @patch("comfy_behind_api.urllib.request.urlopen")
    def test_includes_correct_content_type(self, mock_urlopen):
        mock_response = MagicMock()
        mock_response.__enter__ = MagicMock(return_value=mock_response)
        mock_response.__exit__ = MagicMock(return_value=False)
        mock_response.read.return_value = b'{"name": "img.jpg"}'
        mock_urlopen.return_value = mock_response

        from comfy_behind_api import upload_image

        upload_image("img.jpg", b"jpeg-data", "image/jpeg")

        call_args = mock_urlopen.call_args[0][0]
        content_type = call_args.get_header("Content-type")
        assert "multipart/form-data" in content_type

    @patch("comfy_behind_api.urllib.request.urlopen")
    def test_sends_to_upload_endpoint(self, mock_urlopen):
        mock_response = MagicMock()
        mock_response.__enter__ = MagicMock(return_value=mock_response)
        mock_response.__exit__ = MagicMock(return_value=False)
        mock_response.read.return_value = b'{"status": "ok"}'
        mock_urlopen.return_value = mock_response

        from comfy_behind_api import upload_image, base_url

        upload_image("pic.png", b"png-data", "image/png")

        call_args = mock_urlopen.call_args[0][0]
        url = call_args.full_url if hasattr(call_args, "full_url") else call_args.get_full_url()
        assert "/upload/image" in url


class TestRun:
    """Tests for the run orchestration function."""

    def test_collects_images_after_completion(self):
        from comfy_behind_api import run

        mock_ws = MagicMock()
        # Simulate websocket messages: first an executing message, then completion
        mock_ws.recv.side_effect = [
            json.dumps({
                "type": "executing",
                "data": {"node": "76", "prompt_id": "p1"},
            }),
            json.dumps({
                "type": "executing",
                "data": {"node": None, "prompt_id": "p1"},
            }),
        ]

        fake_image = b"fake-png-bytes"
        history_data = {
            "p1": {
                "outputs": {
                    "132": {
                        "images": [
                            {"filename": "out.png", "subfolder": "", "type": "output"}
                        ]
                    }
                },
                "status": {"status_str": "success"},
            }
        }

        with patch("comfy_behind_api.queue_prompt", return_value="p1"):
            with patch("comfy_behind_api.get_history", return_value=history_data):
                with patch("comfy_behind_api.get_image", return_value=fake_image):
                    prompt = {"test": "prompt"}
                    result = run(mock_ws, prompt, "132")

        assert result == [fake_image]

    def test_skips_binary_messages(self):
        from comfy_behind_api import run

        mock_ws = MagicMock()
        mock_ws.recv.side_effect = [
            b"\x00\x01binary-data",  # binary message (skipped)
            json.dumps({
                "type": "executing",
                "data": {"node": None, "prompt_id": "p2"},
            }),
        ]

        history_data = {
            "p2": {
                "outputs": {"node1": {"images": []}},
                "status": {"status_str": "success"},
            }
        }

        with patch("comfy_behind_api.queue_prompt", return_value="p2"):
            with patch("comfy_behind_api.get_history", return_value=history_data):
                result = run(mock_ws, {}, "node1")

        assert result == []
