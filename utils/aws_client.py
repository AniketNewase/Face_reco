"""Create an AWS client only when it is needed, using the normal SDK chain."""
import os
import boto3


def rekognition_client():
    region = os.environ.get("AWS_REGION") or os.environ.get("AWS_DEFAULT_REGION")
    options = {"region_name": region} if region else {}
    return boto3.client("rekognition", **options)
