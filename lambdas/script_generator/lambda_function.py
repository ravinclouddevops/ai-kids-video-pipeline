import json
import boto3
import logging

logger = logging.getLogger()
logger.setLevel(logging.INFO)

bedrock = boto3.client('bedrock-runtime', region_name='us-east-2')


def lambda_handler(event, context):
    topic = event.get('topic', 'a friendly cat learning numbers')
    style = event.get('style', 'colorful cartoon for kids ages 3-6')

    prompt = f"""Create a 30-second YouTube Short script for kids ages 3-6.

Topic: {topic}
Style: {style}

Rules:
- Voiceover must be under 60 words (30 seconds of speech)
- Use simple words a 4-year-old understands
- Make it fun and engaging
- Include 5-6 scene descriptions for image generation

Respond ONLY with valid JSON:
{{
  "title": "short catchy YouTube title",
  "description": "YouTube description (2 sentences)",
  "script": "the voiceover narration text",
  "scenes": [
    {{"scene_number": 1, "description": "detailed visual description for AI image generation", "duration_seconds": 5}},
    {{"scene_number": 2, "description": "...", "duration_seconds": 5}}
  ],
  "tags": ["tag1", "tag2", "tag3", "tag4", "tag5"]
}}"""

    body = json.dumps({
        "messages": [
            {"role": "user", "content": [{"text": prompt}]}
        ],
        "inferenceConfig": {
            "maxTokens": 1024,
            "temperature": 0.8
        }
    })

    response = bedrock.invoke_model(
        modelId='us.amazon.nova-lite-v1:0',
        contentType='application/json',
        accept='application/json',
        body=body
    )

    response_body = json.loads(response['body'].read())
    output_text = response_body['output']['message']['content'][0]['text']

    # Strip markdown code fences if present
    if output_text.startswith('```'):
        output_text = output_text.split('\n', 1)[1].rsplit('```', 1)[0]

    script_data = json.loads(output_text)

    logger.info('Generated script: %s', json.dumps(script_data, indent=2))

    # Build folder name from topic
    folder = topic.replace(' ', '_')[:30]

    return {
        'statusCode': 200,
        'topic': topic,
        'folder': f"videos/{folder}",
        'script_data': script_data
    }
