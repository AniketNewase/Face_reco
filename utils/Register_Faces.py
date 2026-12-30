from utils.aws_client import rekognition_client


def add_face_to_collection(source_img_bytes, image_name, collection_name):
    """Index a single consented enrollment image in an existing collection."""
    client = rekognition_client()
    faces = client.detect_faces(Image={"Bytes": source_img_bytes}, Attributes=["DEFAULT"])
    if len(faces.get("FaceDetails", [])) != 1:
        return ["Registration requires exactly one face; nothing was indexed."]
    response = client.index_faces(
        CollectionId=collection_name,
        Image={"Bytes": source_img_bytes},
        ExternalImageId=image_name,
        MaxFaces=1,
        QualityFilter="AUTO",
        DetectionAttributes=["DEFAULT"],
    )
    if not response.get("FaceRecords"):
        return ["No face was indexed. Try a clearer, consented enrollment image."]
    return [f"Face enrolled for {image_name}."]
