"""Render existing collection matches for a local, consented demonstration."""
import io
from PIL import ImageDraw, ImageFont
from botocore.exceptions import ClientError
from utils.aws_client import rekognition_client


def image_bytes(image):
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=88)
    return buffer.getvalue()


def face_recognition_saving_image(image, collection_name):
    client = rekognition_client()
    detected = client.detect_faces(
        Image={"Bytes": image_bytes(image)}, Attributes=["DEFAULT"]
    ).get("FaceDetails", [])
    output = image.copy()
    draw = ImageDraw.Draw(output)
    font = ImageFont.load_default()
    result = []
    width, height = image.size
    for details in detected:
        box = details["BoundingBox"]
        left = max(0, int(width * box["Left"]))
        top = max(0, int(height * box["Top"]))
        right = min(width, int(width * (box["Left"] + box["Width"])))
        bottom = min(height, int(height * (box["Top"] + box["Height"])))
        if right <= left or bottom <= top:
            continue
        try:
            matches = client.search_faces_by_image(
                CollectionId=collection_name,
                Image={"Bytes": image_bytes(image.crop((left, top, right, bottom)))},
                FaceMatchThreshold=90,
                MaxFaces=1,
            ).get("FaceMatches", [])
        except ClientError as exc:
            if exc.response["Error"]["Code"] != "InvalidParameterException":
                raise
            matches = []
        label = f"Possible match: {matches[0]['Face']['ExternalImageId']}" if matches else "No match"
        draw.rectangle((left, top, right, bottom), outline="#22c55e", width=3)
        draw.text((left, max(0, top - 15)), label, fill="white", font=font,
                  stroke_width=2, stroke_fill="black")
        result.append(label)
    return output, result or ["No faces detected."]
