import io
import unittest
from unittest.mock import patch

from PIL import Image
from app import app
from utils.demo_service import DemoCollections


class OfflineTests(unittest.TestCase):
    def setUp(self):
        old_mode = app.config["FACE_LAB_MODE"]
        old_store = app.extensions["demo_collections"]
        app.config["FACE_LAB_MODE"] = "offline"
        app.extensions["demo_collections"] = DemoCollections()
        self.addCleanup(app.config.__setitem__, "FACE_LAB_MODE", old_mode)
        self.addCleanup(app.extensions.__setitem__, "demo_collections", old_store)
        self.client = app.test_client()
        self.client.get("/")
        with self.client.session_transaction() as session:
            self.token = session["csrf_token"]
        self.aws = patch("utils.aws_client.boto3.client", side_effect=AssertionError("Offline contacted AWS"))
        self.aws.start()
        self.addCleanup(self.aws.stop)

    def post_image(self, path, collection="demo-collection"):
        image = io.BytesIO()
        Image.new("RGB", (64, 64), "green").save(image, format="PNG")
        image.seek(0)
        return self.client.post(path, data={
            "csrf_token": self.token, "collection": collection, "person-name": "sample",
            "consent": "yes", "file": (image, "synthetic.png")
        })

    def test_offline_home(self):
        response = self.client.get("/")
        self.assertIn(b"No AWS calls or biometric analysis", response.data)

    def test_collection_create_and_delete(self):
        response = self.client.post("/create_page", data={
            "csrf_token": self.token, "collection-name": "demo-new"
        })
        self.assertIn(b"demo-new created (offline)", response.data)
        self.assertIn("demo-new", app.extensions["demo_collections"].list()[1])
        response = self.client.post("/delete_page", data={
            "csrf_token": self.token, "name": "demo-new", "confirm": "yes"
        })
        self.assertIn(b"demo-new deleted (offline)", response.data)
        self.assertNotIn("demo-new", app.extensions["demo_collections"].list()[1])

    def test_rehearsal_does_not_enroll_or_match(self):
        with patch("app.add_face_to_collection") as enroll, patch("app.face_recognition_saving_image") as compare:
            registration = self.post_image("/register_faces")
            comparison = self.post_image("/recognize_faces")
            self.assertEqual(registration.status_code, 200)
            self.assertEqual(comparison.status_code, 200)
            self.assertIn(b"No face detection or enrollment performed", registration.data)
            self.assertIn(b"No matching or identity prediction performed", comparison.data)
            self.assertIn(b"data:image/jpeg;base64,", comparison.data)
            enroll.assert_not_called()
            compare.assert_not_called()

    def test_unknown_collection(self):
        response = self.post_image("/recognize_faces", collection="missing")
        self.assertEqual(response.status_code, 400)
        self.assertIn(b"no longer exists", response.data)


if __name__ == "__main__":
    unittest.main()
