import base64
import json
import logging
import mimetypes
import os

from dotenv import load_dotenv
from groq import Groq
from pydantic import BaseModel
import requests

logger = logging.getLogger(__name__)


def get_uri(image_url: str):
    try:
        response = requests.get(image_url, timeout=30)
        response.raise_for_status()
    except requests.RequestException as exc:
        raise RuntimeError(f"Failed to fetch image from {image_url}: {exc}") from exc

    image_bytes = response.content
    image_encoded = base64.b64encode(image_bytes).decode('utf-8')

    mime_type, _ = mimetypes.guess_type(image_url)
    if not mime_type:
        mime_type = "image/jpeg"
        logger.warning("Could not determine MIME type for %s, defaulting to %s", image_url, mime_type)

    data_uri = f"data:{mime_type};base64,{image_encoded}"
    return data_uri

def get_segments(subject_url: str, clothes_url: str):
    load_dotenv()

    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("GROQ_API_KEY environment variable is not set")

    client = Groq(api_key=api_key)

    subject_uri = get_uri(subject_url)
    clothes_uri = get_uri(clothes_url)

    prompt_path = os.path.join(os.path.dirname(__file__), "prompt.txt")
    try:
        with open(prompt_path, 'r') as f:
            system_prompt = f.read()
    except FileNotFoundError as exc:
        raise RuntimeError(f"Prompt file not found at {prompt_path}") from exc

    class SegmentChoices(BaseModel):
        subject_clothes_type: str
        clothes_type: str
        left_arm: bool
        right_arm: bool
        left_leg: bool
        right_leg: bool
        upper_clothes: bool
        skirt: bool
        pants: bool
        dress: bool

    try:
        completion = client.chat.completions.create(
            model="meta-llama/llama-4-scout-17b-16e-instruct",
            messages=[
                {
                    "role": "system",
                    "content": system_prompt,
                },
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": "This is my subject image"
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": subject_uri
                            }
                        }
                    ]
                },
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": "In my previous message was the subject image. This is my clothes/person wearing clothes image. What all will I need to segment in my subject image that was given to you previously?"
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": clothes_uri
                            }
                        }
                    ]
                }
            ],
            temperature=1,
            stop=None,
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "segmentation_choices",
                    "schema": SegmentChoices.model_json_schema()
                }
            }
        )
    except Exception as exc:
        raise RuntimeError(f"Groq API call failed: {exc}") from exc

    raw_content = completion.choices[0].message.content
    if not raw_content:
        raise RuntimeError("Groq API returned an empty response")

    try:
        segments = json.loads(raw_content)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Failed to parse Groq response as JSON: {raw_content[:200]}") from exc

    return segments


if __name__ == "__main__":
    subject_url = 'https://gcdnb.pbrd.co/images/AdGXJITwmNUX.jpg'
    clothes_url = 'https://gcdnb.pbrd.co/images/zRpNZBcFwkZz.webp'
    print(get_segments(subject_url, clothes_url))
