import json
import boto3
import logging

logger = logging.getLogger()
logger.setLevel(logging.INFO)

polly = boto3.client('polly', region_name='us-east-1')
s3 = boto3.client('s3')

BUCKET_NAME = 'kids-video-pipeline'


def lambda_handler(event, context):
    script_data = event.get('script_data')
    folder = event.get('folder', 'videos/unknown')

    script_text = script_data['script']

    # Generate voiceover using Amazon Polly
    response = polly.synthesize_speech(
        Text=script_text,
        OutputFormat='mp3',
        VoiceId='Ruth',       # Friendly female voice
        Engine='neural'       # Use 'generative' for even better quality
    )

    audio_stream = response['AudioStream'].read()

    key = f"{folder}/voiceover.mp3"
    s3.put_object(
        Bucket=BUCKET_NAME,
        Key=key,
        Body=audio_stream,
        ContentType='audio/mpeg'
    )

    logger.info(f"Generated voiceover: {key} ({len(audio_stream)} bytes)")

    return {
        'statusCode': 200,
        'bucket': BUCKET_NAME,
        'folder': folder,
        'audio_key': key,
        'image_keys': event.get('image_keys', []),
        'script_data': script_data
    }
