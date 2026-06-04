"""Shared utilities for the TryOn backend.

Consolidates duplicated HTTP request patterns, image downloading,
MIME type handling, and Cloudinary configuration.
"""

import json
import mimetypes
import urllib.parse
import urllib.request


DEFAULT_HEADERS = {
    "Content-Type": "application/json",
    "User-Agent": "Mozilla/5.0",
}

_HEADERS_GET = {
    "User-Agent": "Mozilla/5.0",
}


class ComfyUIClient:
    """Thin wrapper around the ComfyUI HTTP + WebSocket API.

    Eliminates the repeated urllib boilerplate that was previously
    copy-pasted across ``queue_prompt``, ``get_image``, ``get_history``,
    and ``upload_image``.
    """

    def __init__(self, base_url: str, client_id: str):
        self.base_url = base_url
        self.server_address = base_url.split("/")[-1]
        self.client_id = client_id

    # -- low-level helpers ---------------------------------------------------

    def _get_json(self, url: str) -> dict:
        request = urllib.request.Request(url, headers=_HEADERS_GET)
        with urllib.request.urlopen(request) as response:
            return json.loads(response.read())

    def _get_bytes(self, url: str) -> bytes:
        request = urllib.request.Request(url, headers=_HEADERS_GET)
        with urllib.request.urlopen(request) as response:
            return response.read()

    def _post_json(self, url: str, payload: dict) -> dict:
        data = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(url, data=data, headers=DEFAULT_HEADERS)
        with urllib.request.urlopen(request) as response:
            return json.loads(response.read())

    # -- public API ----------------------------------------------------------

    def queue_prompt(self, prompt: dict) -> str:
        payload = {"prompt": prompt, "client_id": self.client_id}
        result = self._post_json(f"{self.base_url}/prompt", payload)
        return result["prompt_id"]

    def get_image(self, filename: str, subfolder: str, folder_type: str) -> bytes:
        params = urllib.parse.urlencode(
            {"filename": filename, "subfolder": subfolder, "folder_type": folder_type}
        )
        return self._get_bytes(f"{self.base_url}/view?{params}")

    def get_history(self, prompt_id: str) -> dict:
        return self._get_json(f"{self.base_url}/history/{prompt_id}")

    def upload_image(
        self, filename: str, image_bytes: bytes, mimetype: str
    ) -> str:
        boundary = "----WebKitFormBoundary7MA4YWxkTrZu0gW"

        body = b"\r\n".join(
            [
                f"--{boundary}".encode(),
                f'Content-Disposition: form-data; name="image"; filename="{filename}"'.encode(),
                f"Content-Type: {mimetype}".encode(),
                b"",
                image_bytes,
                f"--{boundary}".encode(),
                b'Content-Disposition: form-data; name="overwrite"',
                b"",
                b"true",
                f"--{boundary}--".encode(),
            ]
        )

        upload_headers = {
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "User-Agent": "Mozilla/5.0",
        }

        request = urllib.request.Request(
            f"{self.base_url}/upload/image", data=body, headers=upload_headers
        )
        with urllib.request.urlopen(request) as response:
            return response.read().decode("utf-8")

    def run_workflow(self, ws, prompt: dict, output_node_id: str) -> list[bytes]:
        """Queue *prompt*, wait for completion via *ws*, return output images."""
        prompt_id = self.queue_prompt(prompt)

        while True:
            out = ws.recv()
            if isinstance(out, str):
                message = json.loads(out)
                if message["type"] == "executing":
                    data = message["data"]
                    if data["node"] is None and data["prompt_id"] == prompt_id:
                        break
            else:
                continue

        history = self.get_history(prompt_id)
        image_list = history[prompt_id]["outputs"][output_node_id]["images"]
        return [self.get_image(**img) for img in image_list]


# -- standalone helpers ------------------------------------------------------


def download_image_bytes(url: str) -> bytes:
    """Download raw bytes from *url*."""
    with urllib.request.urlopen(url) as response:
        return response.read()


def guess_mime_type(url: str) -> str | None:
    """Return the MIME type for *url* (e.g. ``'image/jpeg'``)."""
    mime, _ = mimetypes.guess_type(url)
    return mime


# -- Cloudinary configuration ------------------------------------------------

CLOUDINARY_CLOUD_NAME = "dukgi26uv"
CLOUDINARY_UPLOAD_PRESET = "try-on-not-secure"
CLOUDINARY_UPLOAD_URL = (
    f"https://api.cloudinary.com/v1_1/{CLOUDINARY_CLOUD_NAME}/image/upload"
)
