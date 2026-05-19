import boto3
import json
import random
import logging

logger = logging.getLogger()
logger.setLevel(logging.INFO)

sfn = boto3.client('stepfunctions', region_name='us-east-2')

# Replace with your State Machine ARN
STATE_MACHINE_ARN = 'arn:aws:states:us-east-2:ACCOUNT_ID:stateMachine:kids-video-pipeline'

TOPICS = [
    "a baby panda learning animal sounds",
    "a little penguin learning shapes circle square triangle",
    "a bunny rabbit learning to say please and thank you",
    "a puppy discovering fruits apple banana orange",
    "a friendly robot who learns to share toys",
    "a kitten learning the days of the week",
    "a baby elephant learning to count to 10",
    "a little bird learning weather sunny rainy cloudy",
    "a turtle learning fast and slow",
    "a baby bear learning big and small",
    "a friendly frog learning colors of the rainbow",
    "a baby duck learning to swim and splash",
    "a little monkey learning to say sorry",
    "a baby owl learning nighttime and daytime",
    "a happy fish learning left and right",
    "a little ladybug counting spots one to five",
    "a baby giraffe learning tall and short",
    "a playful puppy learning sit stay and come",
    "a baby fox learning the four seasons",
    "a little caterpillar becoming a butterfly",
    "a baby whale learning ocean sounds",
    "a friendly bee learning flowers and pollination",
    "a little squirrel collecting acorns and counting",
    "a baby lion learning to roar loud and quiet",
    "a happy hippo learning to brush teeth",
    "a little rabbit learning up and down",
    "a baby koala learning to say goodnight",
    "a friendly dolphin learning to jump and splash",
    "a little ant learning teamwork and helping friends",
    "a baby deer learning the five senses"
]


def lambda_handler(event, context):
    topic = random.choice(TOPICS)

    response = sfn.start_execution(
        stateMachineArn=STATE_MACHINE_ARN,
        input=json.dumps({
            "topic": topic,
            "style": "cute colorful cartoon for toddlers ages 2-5"
        })
    )

    logger.info(f"Started pipeline for: {topic}")

    return {
        'statusCode': 200,
        'topic': topic,
        'execution_arn': response['executionArn']
    }
