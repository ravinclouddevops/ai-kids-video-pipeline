# AI Kids Video Pipeline 🎬🐘

A fully automated, serverless AI pipeline on AWS that generates educational kids videos (YouTube Shorts) from a single text prompt — end-to-end, zero human intervention.

## Architecture

```
Input: {"topic": "a baby elephant learning to count"}
         │
         ▼
┌─────────────────────────────────────────────────────┐
│  AWS Step Functions (Orchestrator)                    │
│                                                      │
│  ┌──────────────┐    ┌──────────────────┐           │
│  │ 1. Script    │───>│ 2. Image         │           │
│  │ Generator    │    │ Generator        │           │
│  │ (Bedrock)    │    │ (Pollinations)   │           │
│  └──────────────┘    └───────┬──────────┘           │
│                              │                      │
│  ┌──────────────┐    ┌───────▼──────────┐           │
│  │ 3. Voiceover │───>│ 4. Video         │           │
│  │ (Polly)      │    │ Stitcher (FFmpeg)│           │
│  └──────────────┘    └───────┬──────────┘           │
│                              │                      │
│                      ┌───────▼──────────┐           │
│                      │ 5. YouTube       │           │
│                      │ Uploader         │           │
│                      └──────────────────┘           │
└─────────────────────────────────────────────────────┘
         │
         ▼
  YouTube Short published automatically
```

## AWS Services Used

| Service | Role | Cost |
|---------|------|------|
| **Amazon Bedrock** (Nova Lite) | AI script generation | ~$0.001/script |
| **Pollinations API** | Image generation (free) | $0 |
| **Amazon Polly** | Text-to-speech voiceover | Free tier (5M chars/month) |
| **AWS Lambda** | Compute for each step | Free tier (1M requests/month) |
| **Lambda Layer** | FFmpeg binary for video encoding | - |
| **AWS Step Functions** | Pipeline orchestration | Free tier (4,000/month) |
| **Amazon S3** | Asset storage (images, audio, video) | Pennies |
| **Amazon EventBridge** | Daily scheduling | Free |
| **YouTube Data API** | Auto-upload to YouTube | Free |

**Total cost per video: ~$0.25**

## Project Structure

```
ai-kids-video-pipeline/
├── README.md
├── lambdas/
│   ├── script_generator/       # Bedrock Nova Lite - generates script + scene descriptions
│   ├── image_generator/        # Pollinations API - generates scene images
│   ├── voiceover/              # Amazon Polly - text-to-speech
│   ├── video_stitcher/         # FFmpeg - combines images + audio into MP4
│   ├── youtube_uploader/       # YouTube Data API - auto-upload
│   └── topic_picker/           # Random topic selection + Step Function trigger
├── step-functions/
│   └── pipeline.json           # State machine definition
├── iam/
│   └── policies.json           # IAM policies for all Lambdas
├── eventbridge/
│   └── daily-schedule.json     # EventBridge rule config
└── setup/
    └── youtube_auth.py         # One-time OAuth setup script
```

## Quick Start

### Prerequisites
- AWS Account with Bedrock model access (Nova Lite)
- S3 bucket: `kids-video-pipeline`
- YouTube channel + Google Cloud project with YouTube Data API v3 enabled
- FFmpeg Lambda Layer (see setup instructions)

### 1. Deploy Lambdas
Deploy each Lambda in `lambdas/` directory with Python 3.12 runtime.

### 2. Create FFmpeg Layer
```bash
mkdir -p /tmp/ffmpeg-layer/bin
cd /tmp/ffmpeg-layer
curl -L https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-amd64-static.tar.xz -o ffmpeg.tar.xz
tar xf ffmpeg.tar.xz
cp ffmpeg-*-static/ffmpeg bin/
cp ffmpeg-*-static/ffprobe bin/
cd /tmp
zip -r ffmpeg-layer.zip ffmpeg-layer/bin/
aws s3 cp ffmpeg-layer.zip s3://kids-video-pipeline/layers/ffmpeg-layer.zip
aws lambda publish-layer-version \
  --layer-name ffmpeg \
  --content S3Bucket=kids-video-pipeline,S3Key=layers/ffmpeg-layer.zip \
  --compatible-runtimes python3.12 \
  --region us-east-2
```

### 3. YouTube OAuth Setup
```bash
pip install google-auth-oauthlib google-api-python-client
python setup/youtube_auth.py
```
Add the refresh token, client ID, and client secret as Lambda environment variables.

### 4. Create Step Function
Use `step-functions/pipeline.json` to create the state machine.

### 5. Schedule Daily Production
```bash
aws events put-rule \
  --name daily-kids-video \
  --schedule-expression "cron(0 14 * * ? *)" \
  --region us-east-2

aws events put-targets \
  --rule daily-kids-video \
  --targets "Id"="1","Arn"="arn:aws:lambda:REGION:ACCOUNT_ID:function:kids_video_topic_picker" \
  --region us-east-2

aws lambda add-permission \
  --function-name kids_video_topic_picker \
  --statement-id eventbridge-daily \
  --action lambda:InvokeFunction \
  --principal events.amazonaws.com \
  --source-arn arn:aws:events:REGION:ACCOUNT_ID:rule/daily-kids-video \
  --region us-east-2
```

## Usage

### Manual trigger:
```json
{
    "topic": "a friendly dinosaur learning colors",
    "style": "cute colorful cartoon for toddlers ages 2-5"
}
```

### Automated daily:
EventBridge triggers the topic picker Lambda daily, which starts the full pipeline.

## Lambda Configuration

| Lambda | Timeout | Memory | Layer |
|--------|---------|--------|-------|
| script_generator | 30s | 256 MB | - |
| image_generator | 600s | 256 MB | - |
| voiceover | 30s | 128 MB | - |
| video_stitcher | 300s | 1024 MB | FFmpeg |
| youtube_uploader | 120s | 512 MB | - |
| topic_picker | 10s | 128 MB | - |

## Environment Variables

| Lambda | Variable | Description |
|--------|----------|-------------|
| youtube_uploader | `YOUTUBE_CLIENT_ID` | Google OAuth Client ID |
| youtube_uploader | `YOUTUBE_CLIENT_SECRET` | Google OAuth Client Secret |
| youtube_uploader | `YOUTUBE_REFRESH_TOKEN` | OAuth Refresh Token |

## Cost Breakdown (Per Video)

| Step | Cost |
|------|------|
| Bedrock (Nova Lite) | $0.001 |
| Pollinations (images) | $0.00 |
| Polly (voiceover) | $0.004 |
| Lambda compute | $0.01 |
| S3 storage | $0.001 |
| Step Functions | $0.00 |
| **Total** | **~$0.02** |

At 1 video/day = **~$0.60/month** 🎉

## Future Improvements
- [ ] Switch to Amazon Polly `generative` engine for more natural voice
- [ ] Use Together AI / FLUX for higher quality images
- [ ] Per-scene voiceover for better audio-visual sync
- [ ] Add background music track
- [ ] Implement character consistency across scenes
- [ ] Add intro/outro animations

## Author
**Ravin Kumar** — Senior AWS Cloud Engineer

## License
MIT
