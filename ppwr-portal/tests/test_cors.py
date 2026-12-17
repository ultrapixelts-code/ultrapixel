import unittest
from app import create_app


class CorsTest(unittest.TestCase):
    def setUp(self):
        self.client = create_app().test_client()

    def test_preflight_from_site(self):
        r = self.client.options("/genera", headers={"Origin": "https://ultrapixel.it", "Access-Control-Request-Method": "POST"})
        self.assertEqual(r.status_code, 204)
        self.assertEqual(r.headers["Access-Control-Allow-Origin"], "https://ultrapixel.it")

    def test_error_response_has_cors_for_french_site(self):
        r = self.client.post("/genera", headers={"Origin": "https://ultrapixel.fr", "Accept": "application/json"})
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.headers["Access-Control-Allow-Origin"], "https://ultrapixel.fr")
        self.assertFalse(r.get_json()["ok"])

    def test_other_origin_gets_no_cors(self):
        r = self.client.options("/genera", headers={"Origin": "https://example.com"})
        self.assertNotIn("Access-Control-Allow-Origin", r.headers)


if __name__ == "__main__":
    unittest.main()
