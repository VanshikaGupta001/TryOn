import json
import random
import uuid
import websocket
from PIL import Image
import io
from dotenv import load_dotenv
import os

from intellisegment import get_segments
from node_id_map import NodeIDs
from utils import ComfyUIClient, download_image_bytes, guess_mime_type

load_dotenv()

nodes = NodeIDs()

base_url = os.environ.get('runpod_server')
client_id = str(uuid.uuid4())
client = ComfyUIClient(base_url, client_id)


def get_output(subject_image_url, clothes_image_url):
    subject_name = subject_image_url.split('/')[-1]
    clothes_name = clothes_image_url.split('/')[-1]

    subject_image_bytes = download_image_bytes(subject_image_url)
    clothes_image_bytes = download_image_bytes(clothes_image_url)

    with open('./Best_TryOn_V7.json', 'r') as f:
        workflow = json.load(f)
    workflow[nodes.subject_image_loader]['inputs']['image'] = subject_name
    workflow[nodes.clothes_image_loader]['inputs']['image'] = clothes_name

    mime_type_subject = guess_mime_type(subject_image_url)
    mime_type_clothes = guess_mime_type(clothes_image_url)

    print(client.upload_image(subject_name, subject_image_bytes, mime_type_subject))
    print(client.upload_image(clothes_name, clothes_image_bytes, mime_type_clothes))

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
    print(workflow[nodes.subject_clothes_segmenter]['inputs'])
    workflow[nodes.k_sampler_advanced]['inputs']['noise_seed'] = random.randint(1, 768376246485590)

    ws = websocket.WebSocket()
    ws.connect(f"wss://{client.server_address}/ws?clientId={client_id}")
    image_bytes = client.run_workflow(ws, workflow, nodes.save_final_image)

    for image in image_bytes:
        image = Image.open(io.BytesIO(image))
        image.show()

    ws.close()
    return image_bytes


if __name__ == "__main__":
    clothes_image = 'https://gcdnb.pbrd.co/images/oZWmMxjXbncq.jpg'
    subject_image = 'https://gcdnb.pbrd.co/images/0ULVb11AUzcp.jpg'
    get_output(subject_image, clothes_image)
