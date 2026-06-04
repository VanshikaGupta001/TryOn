import logging

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import requests
import uvicorn

from comfy_behind_api import get_output

logger = logging.getLogger(__name__)

app = FastAPI()

origins = [
    "http://localhost",
    "http://localhost:8080",
    "http://127.0.0.1",
    "http://127.0.0.1:8080",
    "http://127.0.0.1:5500",
    "null"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/output")
def complete_run(subject_url: str, clothes_url: str):
    if not subject_url or not subject_url.startswith("http"):
        raise HTTPException(status_code=400, detail="Invalid subject_url: must be a valid HTTP URL")
    if not clothes_url or not clothes_url.startswith("http"):
        raise HTTPException(status_code=400, detail="Invalid clothes_url: must be a valid HTTP URL")

    cloud_name = 'dukgi26uv'
    upload_preset = 'try-on-not-secure'
    upload_url = f"https://api.cloudinary.com/v1_1/{cloud_name}/image/upload"
    payload = {
        "upload_preset": upload_preset,
        "tags": "unsigned, from_script"
    }

    try:
        image_bytes = get_output(subject_url, clothes_url)
    except Exception as exc:
        logger.exception("Try-on pipeline failed")
        raise HTTPException(status_code=502, detail=f"Try-on pipeline failed: {exc}") from exc

    if not image_bytes:
        raise HTTPException(status_code=500, detail="Try-on pipeline returned no images")

    image_urls = []

    for idx, image in enumerate(image_bytes):
        files = {
            "file": image
        }
        try:
            response = requests.post(upload_url, files=files, data=payload, timeout=30)
            response.raise_for_status()
        except requests.RequestException as exc:
            logger.exception("Cloudinary upload failed for image %d", idx)
            raise HTTPException(
                status_code=502,
                detail=f"Cloudinary upload failed for image {idx}: {exc}",
            ) from exc

        result = response.json()
        secure_url = result.get("secure_url")
        if not secure_url:
            logger.error("Cloudinary response missing secure_url: %s", result)
            raise HTTPException(
                status_code=502,
                detail=f"Cloudinary response missing secure_url for image {idx}",
            )
        image_urls.append(secure_url)

    return {"imageUrl": image_urls}

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8100)
