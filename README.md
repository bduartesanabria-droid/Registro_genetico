# Herencia — registro genético

MVP web para registrar y verificar certificados de ganado bovino y equinos.

## Flujo implementado

1. El criador crea una cuenta e inicia sesión.
2. Envía la ficha del ejemplar con genealogía y fotografía.
3. El registro queda **pendiente**; solo un administrador puede aprobarlo o rechazarlo.
4. Al aprobar, se calcula un hash SHA-256 de los datos y la imagen, y el backend lo ancla en el contrato inteligente. Solo cuando la transacción se confirma se publica el certificado y su QR.

La aplicación consulta el contrato al verificar un certificado y comprueba que el hash del registro coincide con el valor en cadena. Los datos personales, genealogía y fotografías se mantienen fuera de la blockchain; solo se publica un identificador seudónimo y el hash.

## Contrato inteligente

El contrato está en `contracts/solidity/GeneticRegistry.sol`. Es compatible con EVM y permite:

- Registrar de forma inmutable un hash por ejemplar.
- Verificar públicamente el hash, la fecha de anclaje y la cuenta registradora.
- Restringir el registro a wallets autorizadas por el administrador del contrato.

### Desplegar en una testnet

Se incluyen redes de ejemplo Sepolia y Polygon Amoy. Empieza en una testnet y usa una wallet de prueba con fondos de testnet.

```powershell
cd contracts
npm install
Copy-Item .env.example .env
```

Edita `contracts/.env` y configura el RPC (`SEPOLIA_RPC_URL`), una clave de despliegue de testnet (`DEPLOYER_PRIVATE_KEY`) y la dirección de la wallet que usará el backend (`REGISTRAR_ADDRESS`). Protege el `.env`; nunca subas claves privadas al repositorio. Después:

```powershell
npm run compile
npm run deploy:sepolia
```

El despliegue imprime la dirección del contrato y autoriza `REGISTRAR_ADDRESS`. Conserva también el `chainId` y la dirección impresos.

### Configurar el backend

Desde la raíz del proyecto, configura estas variables con el mismo RPC y red del despliegue. La clave privada debe corresponder a `REGISTRAR_ADDRESS`:

Puedes copiar `.env.example` a `.env` y completar sus valores; el backend carga ese archivo automáticamente. Alternativamente, establece las mismas variables en el entorno:

```powershell
$env:BLOCKCHAIN_ENABLED = "true"
$env:BLOCKCHAIN_RPC_URL = "https://tu-rpc-de-sepolia"
$env:BLOCKCHAIN_PRIVATE_KEY = "clave-privada-de-la-wallet-registradora"
$env:BLOCKCHAIN_CONTRACT_ADDRESS = "direccion-impresa-por-el-despliegue"
$env:SECRET_KEY = "secreto-aleatorio-largo"
$env:ADMIN_EMAIL = "admin@ejemplo.test"
$env:ADMIN_PASSWORD = "una-clave-local-de-al-menos-10-caracteres"
python app.py
```

La wallet registradora necesita ETH de testnet para pagar gas. El backend no aprobará registros si faltan la conexión RPC, la dirección del contrato, los fondos o la autorización del contrato. Las transacciones confirmadas guardan hash, bloque, red y dirección del contrato en la base de datos.

## Arranque local

Una ejecución **sin blockchain** solo está disponible explícitamente para pruebas/desarrollo; no genera certificados on-chain:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:BLOCKCHAIN_ENABLED = "false"
$env:SECRET_KEY = "cambia-esto-por-un-secreto-local"
$env:ADMIN_EMAIL = "admin@ejemplo.test"
$env:ADMIN_PASSWORD = "una-clave-local-de-al-menos-10-caracteres"
python app.py
```

Abre <http://127.0.0.1:5000>. El administrador se crea al iniciar la aplicación si se proporcionan `ADMIN_EMAIL` y `ADMIN_PASSWORD`. El modo local se identifica como demostración y no debe confundirse con una verificación blockchain.

Los datos y fotografías se guardan en `instance/`, excluido de Git. Se pueden cambiar `DATABASE_PATH` y `UPLOAD_FOLDER`. En despliegues, configura un `SECRET_KEY` aleatorio, HTTPS, `COOKIE_SECURE=true` y `PUBLIC_BASE_URL` con el dominio HTTPS público. No reutilices claves de testnet en producción.

## Pruebas

```powershell
python -m unittest discover -s tests -v
cd contracts
npm test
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
