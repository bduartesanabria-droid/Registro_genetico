import hashlib
import json
import os
import secrets
import sqlite3
import uuid
from datetime import date, datetime, timezone
from functools import wraps
from pathlib import Path

import qrcode
from flask import Flask, g, jsonify, render_template, request, send_from_directory, session
from PIL import Image, UnidentifiedImageError
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename


BASE_DIR = Path(__file__).resolve().parent
ALLOWED_IMAGE_TYPES = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
        DATABASE=os.environ.get("DATABASE_PATH", str(Path(app.instance_path) / "registro.sqlite3")),
        UPLOAD_FOLDER=os.environ.get("UPLOAD_FOLDER", str(Path(app.instance_path) / "uploads")),
        MAX_CONTENT_LENGTH=5 * 1024 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "").lower() in ("1", "true", "yes"),
        PUBLIC_BASE_URL=os.environ.get("PUBLIC_BASE_URL", "").rstrip("/"),
    )
    if test_config:
        app.config.update(test_config)
    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)

    def get_db():
        if "db" not in g:
            g.db = sqlite3.connect(app.config["DATABASE"])
            g.db.row_factory = sqlite3.Row
            g.db.execute("PRAGMA foreign_keys = ON")
        return g.db

    @app.teardown_appcontext
    def close_db(_error=None):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    def init_db():
        db = get_db()
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('breeder', 'admin')),
                breeder_name TEXT,
                document TEXT,
                location TEXT,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS animals (
                id TEXT PRIMARY KEY,
                breeder_id TEXT NOT NULL REFERENCES users(id),
                name TEXT NOT NULL,
                species TEXT NOT NULL CHECK (species IN ('Bovino', 'Equino')),
                breed TEXT NOT NULL,
                sex TEXT NOT NULL CHECK (sex IN ('Macho', 'Hembra')),
                birth_date TEXT NOT NULL,
                genealogy TEXT NOT NULL,
                image_filename TEXT NOT NULL,
                status TEXT NOT NULL CHECK (status IN ('pending', 'approved', 'rejected')),
                review_note TEXT,
                record_hash TEXT UNIQUE,
                created_at TEXT NOT NULL,
                reviewed_at TEXT
            );
            CREATE INDEX IF NOT EXISTS animals_breeder_id ON animals(breeder_id);
            CREATE INDEX IF NOT EXISTS animals_status ON animals(status);
            """
        )
        admin_email = os.environ.get("ADMIN_EMAIL", "").strip().lower()
        admin_password = os.environ.get("ADMIN_PASSWORD", "")
        if admin_email and admin_password and not db.execute(
            "SELECT 1 FROM users WHERE email = ?", (admin_email,)
        ).fetchone():
            db.execute(
                """INSERT INTO users
                   (id, email, password_hash, role, breeder_name, created_at)
                   VALUES (?, ?, ?, 'admin', 'Administración', ?)""",
                (str(uuid.uuid4()), admin_email, generate_password_hash(admin_password), utc_now()),
            )
        db.commit()

    with app.app_context():
        init_db()

    def api_error(message, status=400):
        return jsonify({"error": message}), status

    def csrf_required(fn):
        @wraps(fn)
        def wrapped(*args, **kwargs):
            expected = session.get("csrf_token")
            received = request.headers.get("X-CSRF-Token")
            if not expected or not received or not secrets.compare_digest(expected, received):
                return api_error("La sesión expiró o la solicitud no es válida. Recarga la página.", 403)
            return fn(*args, **kwargs)

        return wrapped

    def login_required(role=None):
        def decorator(fn):
            @wraps(fn)
            def wrapped(*args, **kwargs):
                user_id = session.get("user_id")
                if not user_id:
                    return api_error("Inicia sesión para continuar.", 401)
                user = get_db().execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
                if user is None:
                    session.clear()
                    return api_error("La sesión ya no es válida.", 401)
                if role and user["role"] != role:
                    return api_error("No tienes permiso para realizar esta acción.", 403)
                g.user = user
                return fn(*args, **kwargs)

            return wrapped

        return decorator

    def user_payload(user):
        return {
            "id": user["id"],
            "email": user["email"],
            "role": user["role"],
            "breederName": user["breeder_name"],
            "csrfToken": session.get("csrf_token"),
        }

    def animal_payload(row, include_owner=False):
        result = {
            "id": row["id"],
            "name": row["name"],
            "species": row["species"],
            "breed": row["breed"],
            "sex": row["sex"],
            "birthDate": row["birth_date"],
            "genealogy": json.loads(row["genealogy"]),
            "imageUrl": f"/uploads/{row['image_filename']}",
            "status": row["status"],
            "reviewNote": row["review_note"],
            "recordHash": row["record_hash"],
            "createdAt": row["created_at"],
            "reviewedAt": row["reviewed_at"],
        }
        if include_owner:
            result["breederName"] = row["breeder_name"]
        return result

    def validate_animal(form):
        name = str(form.get("name", "")).strip()
        species = form.get("species")
        breed = str(form.get("breed", "")).strip()
        sex = form.get("sex")
        birth_date = form.get("birthDate")
        if not name or len(name) > 120:
            return "El nombre es obligatorio y no debe superar 120 caracteres."
        if species not in ("Bovino", "Equino"):
            return "Selecciona una especie válida."
        if not breed or len(breed) > 120:
            return "La raza es obligatoria y no debe superar 120 caracteres."
        if sex not in ("Macho", "Hembra"):
            return "Selecciona un sexo válido."
        try:
            parsed_date = date.fromisoformat(birth_date or "")
            if parsed_date > date.today():
                return "La fecha de nacimiento no puede estar en el futuro."
        except ValueError:
            return "Indica una fecha de nacimiento válida."
        try:
            genealogy = json.loads(form.get("genealogy", ""))
            if not isinstance(genealogy, dict):
                raise ValueError()
            genealogy = {
                "father": str(genealogy.get("father", "")).strip()[:120],
                "mother": str(genealogy.get("mother", "")).strip()[:120],
            }
            if not genealogy["father"] or not genealogy["mother"]:
                return "Indica ambos progenitores; puedes escribir “Desconocido” si no hay información."
        except (ValueError, TypeError):
            return "El árbol genealógico debe incluir padre y madre."
        image = request.files.get("image")
        if not image or not image.filename:
            return "Adjunta una imagen del ejemplar."
        if image.mimetype not in ALLOWED_IMAGE_TYPES:
            return "La imagen debe ser JPG, PNG o WEBP."
        try:
            image.stream.seek(0)
            with Image.open(image.stream) as verified_image:
                if verified_image.width * verified_image.height > 20_000_000:
                    return "La imagen supera el límite de resolución permitido."
                expected_format = {
                    "image/jpeg": "JPEG",
                    "image/png": "PNG",
                    "image/webp": "WEBP",
                }[image.mimetype]
                if verified_image.format != expected_format:
                    return "El contenido de la imagen no coincide con su formato."
                verified_image.verify()
            image.stream.seek(0)
        except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
            return "El archivo adjunto no es una imagen válida."
        return None

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/manifest.webmanifest")
    def manifest():
        return send_from_directory(BASE_DIR / "static", "manifest.webmanifest")

    @app.get("/sw.js")
    def service_worker():
        return send_from_directory(BASE_DIR / "static", "sw.js", mimetype="application/javascript")

    @app.get("/uploads/<path:filename>")
    def uploaded_file(filename):
        return send_from_directory(app.config["UPLOAD_FOLDER"], filename)

    @app.get("/api/auth/me")
    def auth_me():
        if not session.get("user_id"):
            return jsonify({"user": None})
        user = get_db().execute("SELECT * FROM users WHERE id = ?", (session["user_id"],)).fetchone()
        if user is None:
            session.clear()
            return jsonify({"user": None})
        return jsonify({"user": user_payload(user)})

    @app.post("/api/auth/signup")
    def signup():
        data = request.get_json(silent=True) or {}
        email = str(data.get("email", "")).strip().lower()
        password = str(data.get("password", ""))
        breeder_name = str(data.get("breederName", "")).strip()
        if len(email) > 254 or "@" not in email:
            return api_error("Escribe un correo electrónico válido.")
        if len(password) < 10 or len(password) > 256:
            return api_error("La contraseña debe tener entre 10 y 256 caracteres.")
        if not breeder_name or len(breeder_name) > 120:
            return api_error("El nombre del criadero es obligatorio.")
        db = get_db()
        user_id = str(uuid.uuid4())
        try:
            db.execute(
                """INSERT INTO users
                   (id, email, password_hash, role, breeder_name, document, location, created_at)
                   VALUES (?, ?, ?, 'breeder', ?, ?, ?, ?)""",
                (
                    user_id,
                    email,
                    generate_password_hash(password),
                    breeder_name,
                    str(data.get("document", "")).strip()[:120],
                    str(data.get("location", "")).strip()[:120],
                    utc_now(),
                ),
            )
            db.commit()
        except sqlite3.IntegrityError:
            return api_error("Ya existe una cuenta con ese correo.", 409)
        session.clear()
        session["user_id"] = user_id
        session["csrf_token"] = secrets.token_urlsafe(32)
        user = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return jsonify({"user": user_payload(user)}), 201

    @app.post("/api/auth/login")
    def login():
        data = request.get_json(silent=True) or {}
        email = str(data.get("email", "")).strip().lower()
        password = str(data.get("password", ""))
        user = get_db().execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if not user or not check_password_hash(user["password_hash"], password):
            return api_error("Correo o contraseña incorrectos.", 401)
        session.clear()
        session["user_id"] = user["id"]
        session["csrf_token"] = secrets.token_urlsafe(32)
        return jsonify({"user": user_payload(user)})

    @app.post("/api/auth/logout")
    @login_required()
    @csrf_required
    def logout():
        session.clear()
        return jsonify({"ok": True})

    @app.get("/api/animals")
    @login_required("breeder")
    def my_animals():
        rows = get_db().execute(
            "SELECT * FROM animals WHERE breeder_id = ? ORDER BY created_at DESC", (g.user["id"],)
        ).fetchall()
        return jsonify({"animals": [animal_payload(row) for row in rows]})

    @app.post("/api/animals")
    @login_required("breeder")
    @csrf_required
    def create_animal():
        error = validate_animal(request.form)
        if error:
            return api_error(error)
        image = request.files["image"]
        animal_id = str(uuid.uuid4())
        extension = ALLOWED_IMAGE_TYPES[image.mimetype]
        filename = secure_filename(f"{animal_id}{extension}")
        image.save(Path(app.config["UPLOAD_FOLDER"]) / filename)
        try:
            genealogy = json.loads(request.form["genealogy"])
            genealogy = {
                "father": str(genealogy.get("father", "")).strip()[:120],
                "mother": str(genealogy.get("mother", "")).strip()[:120],
            }
            created_at = utc_now()
            db = get_db()
            db.execute(
                """INSERT INTO animals
                   (id, breeder_id, name, species, breed, sex, birth_date, genealogy,
                    image_filename, status, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)""",
                (
                    animal_id,
                    g.user["id"],
                    request.form["name"].strip(),
                    request.form["species"],
                    request.form["breed"].strip(),
                    request.form["sex"],
                    request.form["birthDate"],
                    json.dumps(genealogy, ensure_ascii=False, sort_keys=True),
                    filename,
                    created_at,
                ),
            )
            db.commit()
        except Exception:
            (Path(app.config["UPLOAD_FOLDER"]) / filename).unlink(missing_ok=True)
            raise
        row = get_db().execute("SELECT * FROM animals WHERE id = ?", (animal_id,)).fetchone()
        return jsonify({"animal": animal_payload(row)}), 201

    @app.get("/api/admin/pending")
    @login_required("admin")
    def pending_animals():
        rows = get_db().execute(
            """SELECT animals.*, users.breeder_name FROM animals
               JOIN users ON users.id = animals.breeder_id
               WHERE animals.status = 'pending' ORDER BY animals.created_at"""
        ).fetchall()
        return jsonify({"animals": [animal_payload(row, include_owner=True) for row in rows]})

    @app.post("/api/admin/animals/<animal_id>/decision")
    @login_required("admin")
    @csrf_required
    def review_animal(animal_id):
        data = request.get_json(silent=True) or {}
        decision = data.get("decision")
        note = str(data.get("note", "")).strip()[:500]
        if decision not in ("approve", "reject"):
            return api_error("La decisión debe ser aprobar o rechazar.")
        db = get_db()
        row = db.execute("SELECT * FROM animals WHERE id = ?", (animal_id,)).fetchone()
        if row is None:
            return api_error("No se encontró el registro.", 404)
        if row["status"] != "pending":
            return api_error("Este registro ya fue revisado.", 409)
        status = "approved" if decision == "approve" else "rejected"
        record_hash = None
        if status == "approved":
            image_bytes = (Path(app.config["UPLOAD_FOLDER"]) / row["image_filename"]).read_bytes()
            record = {
                "id": row["id"],
                "name": row["name"],
                "species": row["species"],
                "breed": row["breed"],
                "sex": row["sex"],
                "birthDate": row["birth_date"],
                "genealogy": json.loads(row["genealogy"]),
                "imageSha256": hashlib.sha256(image_bytes).hexdigest(),
                "createdAt": row["created_at"],
            }
            canonical = json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
            record_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        db.execute(
            """UPDATE animals SET status = ?, review_note = ?, record_hash = ?, reviewed_at = ?
               WHERE id = ?""",
            (status, note or None, record_hash, utc_now(), animal_id),
        )
        db.commit()
        updated = db.execute(
            """SELECT animals.*, users.breeder_name FROM animals
               JOIN users ON users.id = animals.breeder_id WHERE animals.id = ?""",
            (animal_id,),
        ).fetchone()
        return jsonify({"animal": animal_payload(updated, include_owner=True)})

    @app.get("/api/public/animals/<identifier>")
    def public_animal(identifier):
        row = get_db().execute(
            """SELECT animals.*, users.breeder_name FROM animals
               JOIN users ON users.id = animals.breeder_id
               WHERE animals.id = ? OR animals.record_hash = ?""",
            (identifier, identifier.lower()),
        ).fetchone()
        if row is None or row["status"] != "approved":
            return api_error("No se encontró un certificado público aprobado.", 404)
        result = animal_payload(row, include_owner=True)
        result.pop("reviewNote", None)
        result.pop("createdAt", None)
        return jsonify({"animal": result, "verification": "válido"})

    @app.get("/api/public/animals/<identifier>/qr.png")
    def public_qr(identifier):
        row = get_db().execute(
            "SELECT id, status FROM animals WHERE id = ? OR record_hash = ?",
            (identifier, identifier.lower()),
        ).fetchone()
        if row is None or row["status"] != "approved":
            return api_error("No se encontró un certificado público aprobado.", 404)
        from io import BytesIO

        base_url = app.config["PUBLIC_BASE_URL"] or request.url_root.rstrip("/")
        url = base_url + f"/?verify={row['id']}"
        image = qrcode.make(url)
        output = BytesIO()
        image.save(output, format="PNG")
        output.seek(0)
        from flask import send_file

        return send_file(output, mimetype="image/png", download_name="certificado-qr.png")

    @app.errorhandler(413)
    def file_too_large(_error):
        return api_error("La imagen supera el límite de 5 MB.", 413)

    @app.errorhandler(500)
    def internal_error(_error):
        return api_error("Ocurrió un error interno. Inténtalo de nuevo.", 500)

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", "5000")))
