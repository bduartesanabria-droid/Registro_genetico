import io
import json
import sqlite3
import tempfile
import unittest
import uuid
from pathlib import Path

from PIL import Image
from werkzeug.security import generate_password_hash

from app import create_app


class RegistryAppTest(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        root = Path(self.temp_dir.name)
        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "test-secret",
            "DATABASE": str(root / "test.sqlite3"),
            "UPLOAD_FOLDER": str(root / "uploads"),
        })
        self.client = self.app.test_client()
        self._create_admin()

    def tearDown(self):
        self.temp_dir.cleanup()

    def _create_admin(self):
        db = sqlite3.connect(self.app.config["DATABASE"])
        try:
            db.execute(
                """INSERT INTO users
                   (id, email, password_hash, role, breeder_name, created_at)
                   VALUES (?, ?, ?, 'admin', 'Admin', '2026-01-01T00:00:00+00:00')""",
                (str(uuid.uuid4()), "admin@test.local", generate_password_hash("admin-password-123")),
            )
            db.commit()
        finally:
            db.close()

    def _csrf(self):
        return self.client.get("/api/auth/me").get_json()["user"]["csrfToken"]

    def _login(self, email, password):
        return self.client.post("/api/auth/login", json={"email": email, "password": password})

    def _animal_payload(self, **overrides):
        image = io.BytesIO()
        Image.new("RGB", (8, 8), color=(52, 92, 70)).save(image, format="PNG")
        image.seek(0)
        payload = {
            "name": "Lucero",
            "species": "Equino",
            "breed": "Criollo",
            "sex": "Macho",
            "birthDate": "2022-04-15",
            "genealogy": json.dumps({"father": "Relámpago", "mother": "Luna"}),
            "image": (image, "lucero.png", "image/png"),
        }
        payload.update(overrides)
        return payload

    def test_breeder_record_stays_private_until_admin_approval(self):
        signup = self.client.post("/api/auth/signup", json={
            "email": "criador@test.local",
            "password": "safe-password-123",
            "breederName": "Criadero del Valle",
        })
        self.assertEqual(signup.status_code, 201)
        breeder_csrf = signup.get_json()["user"]["csrfToken"]

        submitted = self.client.post(
            "/api/animals",
            data=self._animal_payload(),
            headers={"X-CSRF-Token": breeder_csrf},
            content_type="multipart/form-data",
        )
        self.assertEqual(submitted.status_code, 201)
        animal = submitted.get_json()["animal"]
        self.assertEqual(animal["status"], "pending")
        self.assertEqual(self.client.get(f"/api/public/animals/{animal['id']}").status_code, 404)

        self.client.post("/api/auth/logout", headers={"X-CSRF-Token": self._csrf()})
        self.assertEqual(self._login("admin@test.local", "admin-password-123").status_code, 200)
        admin_csrf = self._csrf()
        pending = self.client.get("/api/admin/pending").get_json()["animals"]
        self.assertEqual(len(pending), 1)
        approved = self.client.post(
            f"/api/admin/animals/{animal['id']}/decision",
            json={"decision": "approve"},
            headers={"X-CSRF-Token": admin_csrf},
        )
        self.assertEqual(approved.status_code, 200)
        record_hash = approved.get_json()["animal"]["recordHash"]
        self.assertEqual(len(record_hash), 64)

        certificate = self.client.get(f"/api/public/animals/{record_hash}")
        self.assertEqual(certificate.status_code, 200)
        self.assertEqual(certificate.get_json()["verification"], "válido")
        self.assertEqual(certificate.get_json()["animal"]["name"], "Lucero")
        qr = self.client.get(f"/api/public/animals/{animal['id']}/qr.png")
        self.assertEqual(qr.status_code, 200)
        self.assertEqual(qr.mimetype, "image/png")

    def test_rejects_invalid_animal_and_csrf(self):
        signup = self.client.post("/api/auth/signup", json={
            "email": "otro@test.local",
            "password": "safe-password-123",
            "breederName": "Otro criadero",
        })
        bad_csrf = self.client.post(
            "/api/animals", data=self._animal_payload(), content_type="multipart/form-data",
        )
        self.assertEqual(bad_csrf.status_code, 403)
        invalid = self.client.post(
            "/api/animals",
            data=self._animal_payload(species="Dragón"),
            headers={"X-CSRF-Token": signup.get_json()["user"]["csrfToken"]},
            content_type="multipart/form-data",
        )
        self.assertEqual(invalid.status_code, 400)
        self.assertIn("especie", invalid.get_json()["error"])

    def test_admin_routes_are_not_available_to_breeders(self):
        self.client.post("/api/auth/signup", json={
            "email": "criador2@test.local",
            "password": "safe-password-123",
            "breederName": "Criadero",
        })
        response = self.client.get("/api/admin/pending")
        self.assertEqual(response.status_code, 403)


if __name__ == "__main__":
    unittest.main()
