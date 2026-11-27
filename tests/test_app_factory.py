"""Kiem thu nen tang Flask cua Giai doan 1."""

import unittest

from app import create_app


class ApplicationFactoryTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "test-secret-key",
                "WTF_CSRF_ENABLED": False,
                "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            }
        )
        self.client = self.app.test_client()

    def test_home_page_returns_success(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Hệ thống quản lý học sinh".encode("utf-8"), response.data)

    def test_health_endpoint_returns_json(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["status"], "ok")

    def test_all_business_blueprints_are_registered(self):
        expected = {
            "main", "auth", "students", "classes", "academics",
            "allocation", "placements", "subjects", "assignments",
            "gradebooks", "reports", "exports", "users",
        }
        self.assertTrue(expected.issubset(set(self.app.blueprints.keys())))

    def test_unknown_path_returns_404(self):
        response = self.client.get("/this-path-does-not-exist")
        self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
