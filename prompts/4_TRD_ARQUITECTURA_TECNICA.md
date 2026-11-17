# 04_TRD_ARQUITECTURA_TECNICA.md: Technical Requirements Document & System Architecture

## 1. Resumen de Arquitectura y Stack Tecnológico
El sistema está diseñado bajo una arquitectura híbrida de alta disponibilidad: una capa Web Frontend desacoplada, un Backend API RESTful de alta velocidad para la gestión de metadatos y validaciones lógicas, y una capa de contratos inteligentes conectada a una red Blockchain (EVM compatible / capa de registro inmutable) para el sellado criptográfico de las fichas genéticas.

- **Frontend:** Progressive Web App (PWA) construida con React /¡Excelente! Retomamos el hilo conductor de nuestra metodología y avanzamos al **Paso 4: TRD & Arquitectura Técnica** (`04_TRD_ARQUITECTURA_TECNICA.md`), que constituye el cuarto y último entregable de nuestra tetralogía documental para el sistema de registro genético en blockchain enfocado en **ganado y equinos**.

A continuación, tienes el documento técnico completo listo para revisar, copiar o integrar en tu repositorio:

```markdown
# 04_TRD_ARQUITECTURA_TECNICA.md: Technical Requirements Document & System Architecture

## 1. Resumen de Arquitectura y Stack Tecnológico
El sistema está diseñado bajo una arquitectura modular y desacoplada, separando la capa de persistencia relacional, la lógica de negocio y la inmutabilidad criptográfica en blockchain.
- **Frontend / Cliente:** Interfaz web responsiva desarrollada con arquitectura de componentes ligeros (Alpine.js / Tailwind CSS), optimizada para lectura pública instantánea mediante códigos QR y paneles privados para criadores.
- **Backend / API:** API RESTful (Python / Flask) encargada de la validación lógica de los campos obligatorios, la gestión de usuarios y la orquestación de transacciones con la red blockchain.
- **Capa de Datos Relacional:** PostgreSQL para metadatos de usuarios, perfiles de criadores, búfer de validación y caché de consultas rápidas.
- **Capa de Inmutabilidad (Blockchain):** Smart Contracts orientados al almacenamiento de hashes criptográficos (`SHA-256`) de las fichas de ganado y equinos, garantizando que el árbol genealógico e identidad no puedan alterarse.

---

## 2. Modelo Entidad-Relación (Mermaid ERD)

```mermaid
erDiagram
    USUARIO ||--o{ CRIADOR : "posee rol"
    CRIADOR ||--o{ EJEMPLAR : "registra y administra"
    EJEMPLAR ||--o{ TRANSACCION_BLOCKCHAIN : "genera hash inmutable"

    USUARIO {
        uuid id PK
        string email
        string password_hash
        string rol "admin | criador"
        timestamp created_at
    }

    CRIADOR {
        uuid id PK
        uuid usuario_id FK
        string nombre_criadero
        string documento_identidad
        string ubicacion
        timestamp created_at
    }

    EJEMPLAR {
        uuid id PK
        uuid criador_id FK
        string nombre
        string especie "Bovino | Equino"
        string raza
        string sexo "Macho | Hembra"
        date fecha_nacimiento
        jsonb arbol_genealogico
        string url_imagen
        string estado_registro "Validado_Blockchain | Rechazado"
        timestamp created_at
    }

    TRANSACCION_BLOCKCHAIN {
        uuid id PK
        uuid ejemplar_id FK
        string tx_hash PK
        string block_number
        string smart_contract_address
        timestamp timestamp_sello
    }