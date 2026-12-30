from botocore.exceptions import ClientError
from utils.aws_client import rekognition_client


def create(collection_name):
    client = rekognition_client()
    try:
        client.create_collection(CollectionId=collection_name)
    except ClientError as exc:
        if exc.response["Error"]["Code"] == "ResourceAlreadyExistsException":
            return f"Collection {collection_name} already exists."
        raise
    return f"Collection {collection_name} created."


def delete(collection_name):
    client = rekognition_client()
    try:
        client.delete_collection(CollectionId=collection_name)
    except ClientError as exc:
        if exc.response["Error"]["Code"] == "ResourceNotFoundException":
            return f"Collection {collection_name} was not found."
        raise
    return f"Collection {collection_name} deleted."


def list_collections():
    client = rekognition_client()
    collections = []
    for page in client.get_paginator("list_collections").paginate():
        collections.extend(page.get("CollectionIds", []))
    return len(collections), sorted(collections)
