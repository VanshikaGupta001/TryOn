"""Unit tests for main.py (FastAPI app)."""

import json
from unittest.mock import patch, MagicMock

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client():
    """Create a TestClient for the FastAPI app."""
    # We need to mock the comfy_behind_api import at module load time
    with patch.dict("os.environ", {"runpod_server": "https://fake.runpod.net", "GROQ_API_KEY": "k"}):
        with patch("comfy_behind_api.get_segments"):
            from main import app
            return TestClient(app)


class TestCORSMiddleware:
    """Tests for CORS configuration."""

    def test_cors_allows_localhost(self, client):
        response = client.options(
            "/output",
            headers={
                "Origin": "http://localhost:8080",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert response.status_code == 200

    def test_cors_allows_127_0_0_1(self, client):
        response = client.options(
            "/output",
            headers={
                "Origin": "http://127.0.0.1:5500",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert response.status_code == 200


class TestOutputEndpoint:
    """Tests for the /output endpoint."""

    @patch("main.get_output")
    @patch("main.requests.post")
    def test_returns_image_urls(self, mock_post, mock_get_output, client):
        mock_get_output.return_value = [b"image-bytes-1", b"image-bytes-2"]

        mock_response = MagicMock()
        mock_response.json.side_effect = [
            {"secure_url": "https://cloudinary.com/img1.jpg"},
            {"secure_url": "https://cloudinary.com/img2.jpg"},
        ]
        mock_post.return_value = mock_response

        response = client.get(
            "/output",
            params={
                "subject_url": "https://example.com/person.jpg",
                "clothes_url": "https://example.com/shirt.jpg",
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert "imageUrl" in data
        assert len(data["imageUrl"]) == 2
        assert data["imageUrl"][0] == "https://cloudinary.com/img1.jpg"

    @patch("main.get_output")
    @patch("main.requests.post")
    def test_calls_get_output_with_correct_params(self, mock_post, mock_get_output, client):
        mock_get_output.return_value = [b"img"]
        mock_response = MagicMock()
        mock_response.json.return_value = {"secure_url": "https://cloud.com/x.jpg"}
        mock_post.return_value = mock_response

        client.get(
            "/output",
            params={
                "subject_url": "https://example.com/me.jpg",
                "clothes_url": "https://example.com/dress.jpg",
            },
        )

        mock_get_output.assert_called_once_with(
            "https://example.com/me.jpg",
            "https://example.com/dress.jpg",
        )

    @patch("main.get_output")
    @patch("main.requests.post")
    def test_uploads_to_cloudinary(self, mock_post, mock_get_output, client):
        mock_get_output.return_value = [b"single-image"]
        mock_response = MagicMock()
        mock_response.json.return_value = {"secure_url": "https://cloud.com/result.jpg"}
        mock_post.return_value = mock_response

        client.get(
            "/output",
            params={
                "subject_url": "https://ex.com/a.jpg",
                "clothes_url": "https://ex.com/b.jpg",
            },
        )

        # Verify cloudinary upload was called
        call_args = mock_post.call_args
        assert "cloudinary.com" in call_args[0][0]
        assert call_args[1]["data"]["upload_preset"] == "try-on-not-secure"

    @patch("main.get_output")
    @patch("main.requests.post")
    def test_handles_empty_output(self, mock_post, mock_get_output, client):
        mock_get_output.return_value = []

        response = client.get(
            "/output",
            params={
                "subject_url": "https://example.com/person.jpg",
                "clothes_url": "https://example.com/shirt.jpg",
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["imageUrl"] == []

    def test_missing_params_returns_422(self, client):
        response = client.get("/output")
        assert response.status_code == 422
