import json
import boto3
import subprocess
import os
import logging

logger = logging.getLogger()
logger.setLevel(logging.INFO)

s3 = boto3.client('s3')

BUCKET_NAME = 'kids-video-pipeline'


def lambda_handler(event, context):
    folder = event.get('folder')
    image_keys = event.get('image_keys')
    audio_key = event.get('audio_key')
    script_data = event.get('script_data')

    tmp_dir = '/tmp/video_build'
    os.makedirs(tmp_dir, exist_ok=True)

    # Download images from S3
    for i, key in enumerate(image_keys):
        local_path = f"{tmp_dir}/scene_{i+1:02d}.png"
        s3.download_file(BUCKET_NAME, key, local_path)
        logger.info(f"Downloaded {key}")

    # Download audio from S3
    audio_path = f"{tmp_dir}/voiceover.mp3"
    s3.download_file(BUCKET_NAME, audio_key, audio_path)
    logger.info("Downloaded voiceover")

    # Get audio duration using ffprobe
    probe_cmd = (
        f"/opt/bin/ffprobe -i {audio_path} "
        f"-show_entries format=duration -v quiet -of csv=p=0"
    )
    audio_duration = float(
        subprocess.check_output(probe_cmd, shell=True).decode().strip()
    )
    logger.info(f"Audio duration: {audio_duration}s")

    # Calculate duration per image
    num_images = len(image_keys)
    duration_per_image = audio_duration / num_images

    # Create file list for FFmpeg concat
    filelist_path = f"{tmp_dir}/filelist.txt"
    with open(filelist_path, 'w') as fl:
        for i in range(num_images):
            fl.write(f"file 'scene_{i+1:02d}.png'\n")
            fl.write(f"duration {duration_per_image}\n")
        # Repeat last image (FFmpeg concat requirement)
        fl.write(f"file 'scene_{num_images:02d}.png'\n")

    # FFmpeg: stitch images + audio into vertical video (1080x1920)
    output_path = f"{tmp_dir}/output.mp4"

    ffmpeg_cmd = (
        f"/opt/bin/ffmpeg -y "
        f"-f concat -safe 0 -i {filelist_path} "
        f"-i {audio_path} "
        f"-vf \"scale=1080:1920:force_original_aspect_ratio=decrease,"
        f"pad=1080:1920:(ow-iw)/2:(oh-ih)/2\" "
        f"-c:v libx264 -pix_fmt yuv420p -r 24 "
        f"-c:a aac -shortest "
        f"{output_path}"
    )

    logger.info(f"Running FFmpeg command")
    result = subprocess.run(ffmpeg_cmd, shell=True, capture_output=True, text=True)

    if result.returncode != 0:
        logger.error(f"FFmpeg error: {result.stderr}")
        return {'statusCode': 500, 'error': result.stderr[:500]}

    # Upload final video to S3
    video_key = f"{folder}/final_video.mp4"
    s3.upload_file(output_path, BUCKET_NAME, video_key)

    video_size = os.path.getsize(output_path)
    logger.info(f"Uploaded final video: {video_key} ({video_size} bytes)")

    return {
        'statusCode': 200,
        'bucket': BUCKET_NAME,
        'video_key': video_key,
        'title': script_data.get('title', ''),
        'description': script_data.get('description', ''),
        'tags': script_data.get('tags', [])
    }
