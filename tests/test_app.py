import io
import unittest
from unittest.mock import patch
from PIL import Image
from app import app


class DemoTests(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        old_mode = app.config["FACE_LAB_MODE"]
        app.config["FACE_LAB_MODE"] = "aws"
        self.addCleanup(app.config.__setitem__, "FACE_LAB_MODE", old_mode)
        self.client = app.test_client()
        self.cloud = patch("app.list_collections", return_value=(1, ["test"]))
        self.cloud.start()
        self.addCleanup(self.cloud.stop)
        self.client.get("/")
        with self.client.session_transaction() as session:
            self.token = session["csrf_token"]

    def post_image(self, path, content, consent="yes"):
        return self.client.post(path, data={
            "csrf_token": self.token, "collection": "test", "person-name": "demo-01",
            "consent": consent, "file": (io.BytesIO(content), "test.png"),
        }, content_type="multipart/form-data")

    @staticmethod
    def synthetic_image():
        stream = io.BytesIO()
        Image.new("RGB", (32, 32), "blue").save(stream, format="PNG")
        return stream.getvalue()

    def test_home(self):
        self.assertEqual(self.client.get("/").status_code, 200)

    def test_csrf_required(self):
        self.assertEqual(self.client.post("/create_page", data={"collection-name":"test"}).status_code, 400)

    def test_non_ascii_csrf_rejected(self):
        response = self.client.post("/create_page", data={"csrf_token": "é", "collection-name": "test"})
        self.assertEqual(response.status_code, 400)

    def test_untrusted_host_rejected(self):
        self.assertEqual(self.client.get("/", base_url="http://other.example").status_code, 400)

    def test_recognition_uses_inline_preview(self):
        with patch("app.face_recognition_saving_image", return_value=(Image.new("RGB", (32, 32)), ["Mock result"])) as recognize:
            response = self.post_image("/recognize_faces", self.synthetic_image())
            self.assertEqual(response.status_code, 200)
            self.assertIn(b"Mock result", response.data)
            self.assertIn(b"data:image/jpeg;base64,", response.data)
            recognize.assert_called_once()

    def test_delete_not_get(self):
        self.assertEqual(self.client.get("/delete_page?name=test").status_code, 405)

    def test_invalid_image_rejected(self):
        with patch("app.add_face_to_collection") as register:
            self.assertEqual(self.post_image("/register_faces", b"not an image").status_code, 400)
            register.assert_not_called()

    def test_consent_required(self):
        with patch("app.add_face_to_collection") as register:
            self.assertEqual(self.post_image("/register_faces", self.synthetic_image(), "").status_code, 400)
            register.assert_not_called()

    def test_registration_uses_inline_preview(self):
        with patch("app.add_face_to_collection", return_value=["Mock enrolled"]) as register:
            response = self.post_image("/register_faces", self.synthetic_image())
            self.assertEqual(response.status_code, 200)
            self.assertIn(b"data:image/jpeg;base64,", response.data)
            self.assertEqual(response.headers["Cache-Control"], "no-store")
            register.assert_called_once()

    def test_collection_creation(self):
        with patch("app.create", return_value="Collection created.") as create:
            response = self.client.post("/create_page", data={"csrf_token":self.token,"collection-name":"test"})
            self.assertEqual(response.status_code, 200)
            create.assert_called_once_with("test")

    def test_delete_requires_confirmation(self):
        with patch("app.delete") as delete:
            response = self.client.post("/delete_page", data={"csrf_token":self.token,"name":"test"})
            self.assertEqual(response.status_code, 400)
            delete.assert_not_called()


if __name__ == "__main__":
    unittest.main()
