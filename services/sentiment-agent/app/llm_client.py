"""
Thin wrapper around Bedrock's Nova 2 Lite via the Converse API.
Model ID includes the 'us.' cross-region inference profile prefix,
required for Nova 2 models in US regions (learned the hard way in a
previous project after Nova 1 was retired).
"""
import logging

import boto3

logger = logging.getLogger(__name__)

NOVA_MODEL_ID = "us.amazon.nova-2-lite-v1:0"


class NovaClient:
    def __init__(self, region_name: str = "us-east-1") -> None:
        self.client = boto3.client("bedrock-runtime", region_name=region_name)

    def generate(self, system_prompt: str, user_message: str, max_tokens: int = 800) -> str:
        response = self.client.converse(
            modelId=NOVA_MODEL_ID,
            system=[{"text": system_prompt}],
            messages=[{"role": "user", "content": [{"text": user_message}]}],
            inferenceConfig={"maxTokens": max_tokens, "temperature": 0.2},
        )
        return response["output"]["message"]["content"][0]["text"]