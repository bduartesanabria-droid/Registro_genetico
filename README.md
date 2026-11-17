# Herencia — registro genético

MVP web para registrar y verificar certificados de ganado bovino y equinos.

## Flujo implementado

1. El criador crea una cuenta e inicia sesión.
2. Envía la ficha del ejemplar con genealogía y fotografía.
3. El registro queda **pendiente**; solo un administrador puede aprobarlo o rechazarlo.
4. Al aprobar, se calcula un hash SHA-256 de los datos y de la imagen. Se habilitan una consulta pública y un código QR.

> **Alcance de la demostración:** el sello SHA-256 se guarda en SQLite y no se publica en una red blockchain. No se debe presentar como una transacción on-chain. El MVP usa SQLite y sesiones firmadas; PostgreSQL, almacenamiento de objetos y un contrato EVM pueden añadirse detrás de las mismas operaciones cuando se definan red, custodia de claves y costes.

## Requisitos

- Python 3.10 o posterior.
- Las dependencias de `requirements.txt`.

## Arranque local

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:SECRET_KEY = "cambia-esto-por-un-secreto-local"
$env:ADMIN_EMAIL = "admin@ejemplo.test"
$env:ADMIN_PASSWORD = "una-clave-local-de-al-menos-10-caracteres"
python app.py
```

Abre <http://127.0.0.1:5000>. El administrador se crea al iniciar la aplicación si se proporcionan `ADMIN_EMAIL` y `ADMIN_PASSWORD`. En despliegues, configura un `SECRET_KEY` aleatorio y largo, usa HTTPS y no reutilices las credenciales de ejemplo.

Los datos y fotografías se guardan en `instance/`, que está excluido de Git. Se pueden cambiar `DATABASE_PATH` y `UPLOAD_FOLDER` mediante variables de entorno. En producción, configura `PUBLIC_BASE_URL` con la URL HTTPS pública para que los códigos QR apunten al dominio correcto y activa `COOKIE_SECURE=true`.

## Pruebas

```powershell
python -m unittest discover -s tests -v
```

## API principal

| Método | Ruta | Acceso |
| --- | --- | --- |
| `POST` | `/api/auth/signup` | Público |
| `POST` | `/api/auth/login` | Público |
| `POST` | `/api/auth/logout` | Sesión |
| `GET` | `/api/animals` | Criador |
| `POST` | `/api/animals` | Criador |
| `GET` | `/api/admin/pending` | Administrador |
| `POST` | `/api/admin/animals/<id>/decision` | Administrador |
| `GET` | `/api/public/animals/<id-o-hash>` | Público, solo aprobados |
| `GET` | `/api/public/animals/<id-o-hash>/qr.png` | Público, solo aprobados |

Las solicitudes que modifican datos requieren la sesión y el token CSRF devuelto por `/api/auth/me`, inicio de sesión o registro (`X-CSRF-Token`).
