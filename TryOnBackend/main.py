import os
from urllib.parse import quote, urlparse

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Depends, Security
from fastapi.security import APIKeyHeader
import uvicorn
from comfy_behind_api import get_output
import requests
from fastapi.middleware.cors import CORSMiddleware

load_dotenv()

app = FastAPI(docs_url=None, redoc_url=None)

# --- CORS: restrict to known origins; never allow "null" ---
allowed_origins = os.environ.get("ALLOWED_ORIGINS", "http://localhost:5500,http://127.0.0.1:5500").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

# --- API key authentication ---
API_KEY_HEADER = APIKeyHeader(name="X-API-Key", auto_error=False)


def verify_api_key(api_key: str = Security(API_KEY_HEADER)):
    expected_key = os.environ.get("API_KEY")
    if expected_key and api_key != expected_key:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")


# --- URL validation to prevent SSRF ---
ALLOWED_URL_SCHEMES = {"http", "https"}
BLOCKED_HOSTS = {"localhost", "127.0.0.1", "0.0.0.0", "169.254.169.254", "metadata.google.internal"}


def validate_image_url(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme not in ALLOWED_URL_SCHEMES:
        raise HTTPException(status_code=400, detail=f"URL scheme '{parsed.scheme}' not allowed")
    hostname = parsed.hostname or ""
    if hostname in BLOCKED_HOSTS or hostname.startswith("10.") or hostname.startswith("192.168.") or hostname.startswith("172."):
        raise HTTPException(status_code=400, detail="URLs pointing to internal/private networks are not allowed")
    return url


@app.get("/output")
def complete_run(subject_url: str, clothes_url: str, _: str = Depends(verify_api_key)):
    # Validate URLs to prevent SSRF
    validate_image_url(subject_url)
    validate_image_url(clothes_url)

    cloud_name = os.environ.get("CLOUDINARY_CLOUD_NAME")
    upload_preset = os.environ.get("CLOUDINARY_UPLOAD_PRESET")
    if not cloud_name or not upload_preset:
        raise HTTPException(status_code=500, detail="Cloudinary credentials not configured")

    upload_url = f"https://api.cloudinary.com/v1_1/{cloud_name}/image/upload"
    payload = {
        "upload_preset": upload_preset,
        "tags": "unsigned, from_script"
    }

    image_bytes = get_output(subject_url, clothes_url)
    image_urls = []

    for image in image_bytes:
        files = {
            "file": image
        }
        response = requests.post(upload_url, files=files, data=payload)
        result = response.json()
        image_urls.append(result['secure_url'])
    return {"imageUrl": image_urls}


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8100)