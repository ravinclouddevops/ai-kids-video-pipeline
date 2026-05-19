import json
import boto3
import os
import logging
from urllib import request, parse
from urllib.error import HTTPError

logger = logging.getLogger()
logger.setLevel(logging.INFO)

s3 = boto3.client('s3')

BUCKET_NAME = 'kids-video-pipeline'
CLIENT_ID = os.environ['YOUTUBE_CLIENT_ID']
CLIENT_SECRET = os.environ['YOUTUBE_CLIENT_SECRET']
REFRESH_TOKEN = os.environ['YOUTUBE_REFRESH_TOKEN']


def get_access_token():
    """Exchange refresh token for a fresh access token."""
    data = parse.urlencode({
        'client_id': CLIENT_ID,
        'client_secret': CLIENT_SECRET,
        'refresh_token': REFRESH_TOKEN,
        'grant_type': 'refresh_token'
    }).encode()

    req = request.Request('https://oauth2.googleapis.com/token', data=data)

    try:
        response = request.urlopen(req)
        result = json.loads(response.read())
        logger.info("Token refresh SUCCESS")
        return result['access_token']
    except HTTPError as e:
        error_body = e.read().decode()
        logger.error(f"Token refresh FAILED: {error_body}")
        raise Exception(f"Token refresh failed: {error_body}")


def lambda_handler(event, context):
    video_key = event.get('video_key')
    title = event.get('title', 'Kids Learning Video')
    description = event.get('description', 'Fun educational video for kids!')
    tags = event.get('tags', ['kids', 'learning', 'educational'])

    # Download video from S3
    local_video = '/tmp/upload_video.mp4'
    s3.download_file(BUCKET_NAME, video_key, local_video)
    logger.info(f"Downloaded {video_key} - size: {os.path.getsize(local_video)} bytes")

    # Get OAuth access token
    access_token = get_access_token()

    # Prepare video metadata
    metadata = json.dumps({
        "snippet": {
            "title": title[:100],
            "description": f"{description}\n\n#kids #learning #educational #shorts",
            "tags": tags[:5],
            "categoryId": "22"
        },
        "status": {
            "privacyStatus": "public",
            "selfDeclaredMadeForKids": True
        }
    }).encode()

    # Start resumable upload session
    init_url = (
        'https://www.googleapis.com/upload/youtube/v3/videos'
        '?uploadType=resumable&part=snippet,status'
    )

    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json; charset=UTF-8',
        'X-Upload-Content-Type': 'video/mp4',
        'X-Upload-Content-Length': str(os.path.getsize(local_video))
    }

    try:
        req = request.Request(init_url, data=metadata, headers=headers, method='POST')
        response = request.urlopen(req)
        upload_url = response.headers['Location']
        logger.info("Got upload URL successfully")
    except HTTPError as e:
        error_body = e.read().decode()
        logger.error(f"Upload init FAILED: {e.code} - {error_body}")
        raise Exception(f"Upload init failed: {error_body}")

    # Upload the video binary
    with open(local_video, 'rb') as f:
        video_data = f.read()

    upload_headers = {
        'Content-Type': 'video/mp4',
        'Content-Length': str(len(video_data))
    }

    try:
        upload_req = request.Request(
            upload_url, data=video_data, headers=upload_headers, method='PUT'
        )
        upload_response = request.urlopen(upload_req)
        result = json.loads(upload_response.read())
        video_id = result['id']
        logger.info(f"Upload SUCCESS! Video ID: {video_id}")
    except HTTPError as e:
        error_body = e.read().decode()
        logger.error(f"Upload FAILED: {e.code} - {error_body}")
        raise Exception(f"Upload failed: {error_body}")

    return {
        'statusCode': 200,
        'video_id': video_id,
        'video_url': f"https://youtube.com/shorts/{video_id}",
        'title': title
    }
