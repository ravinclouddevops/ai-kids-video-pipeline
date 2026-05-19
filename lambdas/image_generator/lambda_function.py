import json
import boto3
import logging
import urllib.request
import urllib.parse
import time

logger = logging.getLogger()
logger.setLevel(logging.INFO)

s3 = boto3.client('s3')

BUCKET_NAME = 'kids-video-pipeline'


def generate_image(prompt, width=720, height=1280, max_retries=3):
    """Generate an image using Pollinations.ai free API."""
    encoded_prompt = urllib.parse.quote(prompt)
    url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width={width}&height={height}&nologo=true"

    for attempt in range(max_retries):
        try:
            req = urllib.request.Request(url)
            req.add_header('User-Agent', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)')
            response = urllib.request.urlopen(req, timeout=120)
            data = response.read()
            if len(data) > 1000:
                return data
        except Exception as e:
            logger.warning(f"Attempt {attempt + 1} failed: {e}")
            if attempt < max_retries - 1:
                time.sleep(5)

    raise Exception(f"Failed to generate image after {max_retries} attempts")


def lambda_handler(event, context):
    script_data = event.get('script_data')
    topic = event.get('topic', 'unknown')
    folder = event.get('folder', f"videos/{topic.replace(' ', '_')[:30]}")

    image_keys = []

    for scene in script_data['scenes']:
        scene_num = scene['scene_number']
        description = scene['description']

        # Enhance prompt for kids-friendly style
        image_prompt = (
            f"Cute colorful cartoon illustration for children, bright colors, "
            f"friendly characters, simple shapes, kids style: {description}"
        )

        image_data = generate_image(image_prompt)

        key = f"{folder}/scene_{scene_num:02d}.png"
        s3.put_object(
            Bucket=BUCKET_NAME,
            Key=key,
            Body=image_data,
            ContentType='image/png'
        )

        image_keys.append(key)
        logger.info(f"Generated scene {scene_num}: {key}")

        # Small delay between requests to avoid rate limiting
        time.sleep(2)

    return {
        'statusCode': 200,
        'bucket': BUCKET_NAME,
        'folder': folder,
        'image_keys': image_keys,
        'script_data': script_data,
        'topic': topic
    }
