import io
import json
import logging
import mimetypes
import os
import random
import urllib.parse
import urllib.request
import uuid

from dotenv import load_dotenv
from PIL import Image
import websocket

from intellisegment import get_segments
from node_id_map import NodeIDs

logger = logging.getLogger(__name__)

load_dotenv()

nodes = NodeIDs()

base_url = os.environ.get('runpod_server')
if not base_url:
    raise RuntimeError(
        "runpod_server environment variable is not set. "
        "Please configure it in your .env file."
    )

server_address = base_url.split('/')[-1]
client_id = str(uuid.uuid4())

headers = {
    'Content-Type': 'application/json',
    'User-Agent': 'Mozilla/5.0'
}

headers_request = {
    'User-Agent': 'Mozilla/5.0'
}

WEBSOCKET_TIMEOUT_SECONDS = 600


def queue_prompt(prompt: dict):
    workflow = {"prompt": prompt, "client_id": client_id}
    data = json.dumps(workflow).encode('utf-8')
    request = urllib.request.Request(f"{base_url}/prompt", data=data, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            result = json.loads(response.read())
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Failed to queue prompt on ComfyUI server: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Invalid JSON response from ComfyUI /prompt endpoint") from exc

    prompt_id = result.get("prompt_id")
    if not prompt_id:
        raise RuntimeError(f"ComfyUI /prompt response missing prompt_id: {result}")
    return prompt_id


def get_image(filename: str, subfolder: str, type: str):
    image_path = {"filename": filename, "subfolder": subfolder, "folder_type": type}
    query = urllib.parse.urlencode(image_path)
    url = f"{base_url}/view?{query}"
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.read()
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Failed to fetch image '{filename}' from ComfyUI: {exc}") from exc


def get_history(prompt_id):
    url = f"{base_url}/history/{prompt_id}"
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            history = json.loads(response.read())
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Failed to fetch history for prompt {prompt_id}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Invalid JSON in history response for prompt {prompt_id}") from exc
    return history


def upload_image(filename, image_bytes, mimetype):
    boundary = '----WebKitFormBoundary7MA4YWxkTrZu0gW'

    body = []
    body.append(f'--{boundary}'.encode())
    body.append(f'Content-Disposition: form-data; name="image"; filename="{filename}"'.encode())
    body.append(f'Content-Type: {mimetype}'.encode())
    body.append(b'')
    body.append(image_bytes)
    body.append(f'--{boundary}'.encode())
    body.append(b'Content-Disposition: form-data; name="overwrite"')
    body.append(b'')
    body.append(b'true')
    body.append(f'--{boundary}--'.encode())

    body_bytes = b'\r\n'.join(body)

    upload_headers = {
        'Content-Type': f'multipart/form-data; boundary={boundary}',
        'User-Agent': 'Mozilla/5.0'
    }

    request = urllib.request.Request(f"{base_url}/upload/image", data=body_bytes, headers=upload_headers)

    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return response.read().decode('utf-8')
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Failed to upload image '{filename}' to ComfyUI: {exc}") from exc


def run(ws, prompt, node_id):
    prompt_id = queue_prompt(prompt)
    ws.settimeout(WEBSOCKET_TIMEOUT_SECONDS)

    while True:
        try:
            out = ws.recv()
        except websocket.WebSocketTimeoutException:
            raise RuntimeError(
                f"Timed out after {WEBSOCKET_TIMEOUT_SECONDS}s waiting for ComfyUI to finish processing"
            )
        except websocket.WebSocketException as exc:
            raise RuntimeError(f"WebSocket error while waiting for ComfyUI result: {exc}") from exc

        if isinstance(out, str):
            try:
                message = json.loads(out)
            except json.JSONDecodeError:
                logger.warning("Received non-JSON websocket message, skipping")
                continue

            if message.get('type') == 'executing':
                data = message.get('data', {})
                if data.get('node') is None and data.get('prompt_id') == prompt_id:
                    break
        else:
            continue

    history = get_history(prompt_id)
    prompt_history = history.get(prompt_id)
    if not prompt_history:
        raise RuntimeError(f"No history found for prompt {prompt_id}")

    outputs = prompt_history.get('outputs', {})
    node_output = outputs.get(node_id)
    if not node_output:
        raise RuntimeError(f"No output found for node {node_id} in prompt {prompt_id}")

    image_list = node_output.get('images', [])
    if not image_list:
        raise RuntimeError(f"No images in output for node {node_id}")

    image_outputs = []
    for image in image_list:
        image_outputs.append(get_image(**image))

    return image_outputs


def get_output(subject_image_url, clothes_image_url):
    subject_name = subject_image_url.split('/')[-1]
    clothes_name = clothes_image_url.split('/')[-1]

    try:
        with urllib.request.urlopen(subject_image_url, timeout=30) as response:
            subject_image_bytes = response.read()
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Failed to download subject image from {subject_image_url}: {exc}") from exc

    try:
        with urllib.request.urlopen(clothes_image_url, timeout=30) as response:
            clothes_image_bytes = response.read()
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Failed to download clothes image from {clothes_image_url}: {exc}") from exc

    workflow_path = os.path.join(os.path.dirname(__file__), 'Best_TryOn_V7.json')
    try:
        with open(workflow_path, 'r') as f:
            workflow = json.load(f)
    except FileNotFoundError as exc:
        raise RuntimeError(f"Workflow file not found at {workflow_path}") from exc
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Invalid JSON in workflow file {workflow_path}") from exc

    workflow[nodes.subject_image_loader]['inputs']['image'] = subject_name
    workflow[nodes.clothes_image_loader]['inputs']['image'] = clothes_name

    mime_type_subject, _ = mimetypes.guess_type(subject_image_url)
    mime_type_clothes, _ = mimetypes.guess_type(clothes_image_url)
    if not mime_type_subject:
        mime_type_subject = "image/jpeg"
        logger.warning("Could not determine MIME type for subject image, defaulting to %s", mime_type_subject)
    if not mime_type_clothes:
        mime_type_clothes = "image/jpeg"
        logger.warning("Could not determine MIME type for clothes image, defaulting to %s", mime_type_clothes)

    logger.info("Uploading subject image: %s", subject_name)
    upload_image(subject_name, subject_image_bytes, mime_type_subject)
    logger.info("Uploading clothes image: %s", clothes_name)
    upload_image(clothes_name, clothes_image_bytes, mime_type_clothes)

    segment_choices = get_segments(subject_image_url, clothes_image_url)

    widget_values = {
        "face": False,
        "hair": False,
        "hat": False,
        "sunglass": False,
        "left_arm": segment_choices['left_arm'],
        "right_arm": segment_choices['right_arm'],
        "left_leg": segment_choices['left_leg'],
        "right_leg": segment_choices['right_leg'],
        "upper_clothes": segment_choices['upper_clothes'],
        "skirt": segment_choices['skirt'],
        "pants": segment_choices['pants'],
        "dress": segment_choices['dress'],
        "belt": segment_choices['dress'] == True,
        "shoe": False,
        "bag": False,
        "scarf": False
    }

    workflow[nodes.subject_clothes_segmenter]['inputs'].update(widget_values)
    logger.info("Segmentation inputs: %s", workflow[nodes.subject_clothes_segmenter]['inputs'])
    workflow[nodes.k_sampler_advanced]['inputs']['noise_seed'] = random.randint(1, 768376246485590)

    ws = websocket.WebSocket()
    try:
        ws.connect(f"wss://{server_address}/ws?clientId={client_id}")
    except Exception as exc:
        raise RuntimeError(f"Failed to connect to ComfyUI WebSocket at {server_address}: {exc}") from exc

    try:
        image_bytes = run(ws, workflow, nodes.save_final_image)
        for image in image_bytes:
            image = Image.open(io.BytesIO(image))
            image.show()
        return image_bytes
    finally:
        ws.close()


if __name__ == "__main__":
    clothes_image = 'https://gcdnb.pbrd.co/images/oZWmMxjXbncq.jpg'
    subject_image = 'https://gcdnb.pbrd.co/images/0ULVb11AUzcp.jpg'
    get_output(subject_image, clothes_image)
