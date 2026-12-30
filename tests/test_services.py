import unittest
from unittest.mock import Mock, patch
from utils.Create_Collection import list_collections
from utils.Register_Faces import add_face_to_collection


class ServiceTests(unittest.TestCase):
    def test_list_uses_all_pages(self):
        with patch("utils.Create_Collection.rekognition_client") as client:
            client.return_value.get_paginator.return_value.paginate.return_value = [
                {"CollectionIds": ["b"]}, {"CollectionIds": ["a"]}
            ]
            self.assertEqual(list_collections(), (2, ["a", "b"]))

    def test_registration_rejects_group_image(self):
        with patch("utils.Register_Faces.rekognition_client") as client:
            client.return_value.detect_faces.return_value = {"FaceDetails": [{}, {}]}
            result = add_face_to_collection(b"synthetic", "demo", "test")
            self.assertIn("exactly one face", result[0])
            client.return_value.index_faces.assert_not_called()


if __name__ == "__main__":
    unittest.main()
