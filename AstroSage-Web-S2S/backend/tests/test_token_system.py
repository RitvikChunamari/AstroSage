import unittest
import sqlite3
import os
import tempfile
from pathlib import Path
from fastapi.testclient import TestClient

class TokenSystemTests(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmpdir.name) / 'trivia.sqlite3'
        os.environ['ASTROSAGE_DATA_DIR'] = self.tmpdir.name

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_database_table_has_strictly_no_email_column(self):
        from trivia.tokens import TokenManager
        manager = TokenManager(directory=self.tmpdir.name)
        
        # Save a digital token
        token = manager.issue_token(
            user_name="Ritvik",
            association_id="pulsar",
            association_title="The Order of the Pulsar"
        )
        self.assertIsNotNone(token.get("token_id"))
        self.assertTrue(token["token_id"].startswith("FSK-"))
        self.assertEqual(token["user_name"], "Ritvik")
        self.assertEqual(token["association_id"], "pulsar")

        # Inspect table columns
        db = sqlite3.connect(self.db_path)
        cols = [r[1].lower() for r in db.execute("PRAGMA table_info(digital_tokens)").fetchall()]
        db.close()

        self.assertIn("token_id", cols)
        self.assertIn("user_name", cols)
        self.assertIn("association_id", cols)
        self.assertIn("association_title", cols)
        self.assertIn("created_at", cols)
        
        # STRICT PRIVACY INVARIANT: email MUST NOT exist in schema
        self.assertNotIn("email", cols)
        self.assertNotIn("email_address", cols)
        self.assertNotIn("mail", cols)

    def test_email_dispatch_does_not_persist_email(self):
        from trivia.tokens import TokenManager
        manager = TokenManager(directory=self.tmpdir.name)
        
        # Dispatch with an email address
        result = manager.dispatch_token_email(
            user_name="Dr. Vera Rubin",
            association_id="horizon",
            association_title="The Event Horizon Vanguard",
            recipient_email="astronomer@example.edu"
        )
        self.assertTrue(result.get("dispatched"))
        token_id = result.get("token_id")
        self.assertIsNotNone(token_id)

        # Verify DB content
        db = sqlite3.connect(self.db_path)
        cursor = db.execute("SELECT * FROM digital_tokens WHERE token_id = ?", (token_id,))
        row = cursor.fetchone()
        db.close()

        self.assertIsNotNone(row)
        # Check every field in row to ensure recipient_email is nowhere in database
        for val in row:
            self.assertNotEqual(str(val), "astronomer@example.edu")
            self.assertNotIn("@", str(val))

    def test_token_retrieval(self):
        from trivia.tokens import TokenManager
        manager = TokenManager(directory=self.tmpdir.name)
        issued = manager.issue_token("Galileo", "heliosphere", "The Heliosphere Dominion")
        retrieved = manager.get_token(issued["token_id"])
        
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved["user_name"], "Galileo")
        self.assertEqual(retrieved["association_id"], "heliosphere")
        self.assertNotIn("email", retrieved)

    def test_api_routes(self):
        from server import app
        client = TestClient(app)
        
        # Test issuing and dispatching via API
        resp = client.post("/api/token/dispatch", json={
            "user_name": "Kepler",
            "association_id": "nebula",
            "association_title": "The Nebula Concord",
            "email": "kepler@observatory.org"
        })
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "dispatched")
        token_id = data["token_id"]
        
        # Test verification endpoint
        verify_resp = client.get(f"/api/token/{token_id}")
        self.assertEqual(verify_resp.status_code, 200)
        verify_data = verify_resp.json()
        self.assertEqual(verify_data["user_name"], "Kepler")
        self.assertEqual(verify_data["association_id"], "nebula")
        self.assertNotIn("email", verify_data)

    def test_proclaim_route(self):
        from server import app
        client = TestClient(app)
        resp = client.post("/api/token/proclaim", json={
            "user_name": "Hubble",
            "association_id": "pulsar"
        })
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.headers["content-type"], "audio/wav")
        self.assertTrue(len(resp.content) > 100)

    def test_generate_token_pdf(self):
        from trivia.tokens import TokenManager
        manager = TokenManager(directory=self.tmpdir.name)
        token = manager.issue_token("Carl Sagan", "pulsar", "The Order of the Pulsar")
        pdf_bytes = manager.generate_token_pdf(token["token_id"])
        self.assertIsInstance(pdf_bytes, bytes)
        self.assertTrue(pdf_bytes.startswith(b"%PDF-"))
        self.assertGreater(len(pdf_bytes), 1000)

    def test_generate_token_qr(self):
        from trivia.tokens import TokenManager
        manager = TokenManager(directory=self.tmpdir.name)
        token = manager.issue_token("Vera Rubin", "horizon", "The Event Horizon Vanguard")
        qr_bytes = manager.generate_token_qr(token["token_id"])
        self.assertIsInstance(qr_bytes, bytes)
        # PNG signature
        self.assertTrue(qr_bytes.startswith(b"\x89PNG\r\n\x1a\n"))
        self.assertGreater(len(qr_bytes), 500)

    def test_issue_pdf_and_qr_api_routes(self):
        from server import app
        client = TestClient(app)
        
        # Issue token without email
        resp = client.post("/api/token/issue", json={
            "user_name": "Dr. Katherine Johnson",
            "association_id": "heliosphere",
            "association_title": "The Heliosphere Dominion"
        })
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        token_id = data["token_id"]
        self.assertTrue(token_id.startswith("FSK-"))
        self.assertIn("download_url", data)
        self.assertIn("qr_url", data)

        # Download PDF
        pdf_resp = client.get(f"/api/token/{token_id}/pdf")
        self.assertEqual(pdf_resp.status_code, 200)
        self.assertEqual(pdf_resp.headers["content-type"], "application/pdf")
        self.assertTrue(pdf_resp.content.startswith(b"%PDF-"))
        self.assertIn("attachment", pdf_resp.headers.get("content-disposition", ""))

        # Fetch QR code
        qr_resp = client.get(f"/api/token/{token_id}/qr")
        self.assertEqual(qr_resp.status_code, 200)
        self.assertEqual(qr_resp.headers["content-type"], "image/png")
        self.assertTrue(qr_resp.content.startswith(b"\x89PNG\r\n\x1a\n"))

if __name__ == '__main__':
    unittest.main()
