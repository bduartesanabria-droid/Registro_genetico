# 01_PLAN_PROYECTO.md: Sistema de Registro Genético en Blockchain para Ganado y Equinos

## 1. Resumen Ejecutivo
El proyecto consiste en una plataforma SaaS basada en tecnología blockchain orientada a garantizar la inmutabilidad, veracidad y trazabilidad de la información genética y genealógica de **ganado y equinos**. Su objetivo principal es erradicar el fraude documental y la falsificación de pedigríes mediante el almacenamiento de hashes criptográficos y registros verificables.

## 2. Definición del Problema y Oportunidad
- **Problema crítico:** En la cría de ganado y equinos de alto valor comercial, la falsificación de árboles genealógicos y certificados genéticos afecta gravemente la confianza del mercado, provocando pérdidas económicas y fraudes en transacciones.
- **Solución:** Un sistema descentralizado donde los datos clave de los ejemplares queden registrados de manera permanente e inalterable, permitiendo a cualquier actor interesado verificar la autenticidad del historial genético en segundos.

## 3. Arquitectura de Roles de Usuario
1. **Administrador:** 
   - Rol con privilegios de gobernanza sobre la plataforma.
   - Revisa, valida, aprueba o rechaza los registros genealógicos enviados por los criadores antes de su sellado definitivo.
   - Gestiona la configuración del sistema y los contratos inteligentes.
2. **Criador:**
   - Propietario o representante de criaderos de ganado o equinos.
   - Crea y edita los perfiles de los animales, adjuntando datos genéticos, características y árbol genealógico para su posterior validación.
   - Puede transferir la propiedad de un ejemplar a otro criador validado.
3. **Espectador (Comprador / Público / Autoridad Sanitaria):**
   - Rol de consulta abierta o de acceso público.
   - Permite verificar la autenticidad y trazabilidad de un animal mediante código QR o un hash público, sin requerir privilegios de escritura ni acceso a datos privados.

## 4. Alcance del Producto Mínimo Viable (MVP)
El MVP se centrará estrictamente en las siguientes **3 funcionalidades indispensables**:
1. **RF-01: Registro y Gestión de Ficha Genética:** Permite al criador registrar un nuevo animal (ganado o equino) ingresando datos básicos, metadatos genéticos y la relación de padres (genealogía).
2. **RF-02: Verificación Pública por Código QR / Hash:** Generación de un certificado digital con código QR único que redirige a una vista pública para validar en tiempo real la autenticidad y estado del registro en la blockchain.
3. **RF-03: Módulo de Aprobación y Validación (Admin):** Panel para que el Administrador evalúe las solicitudes de nuevos registros de animales enviadas por los criadores y autorice su emisión oficial.

## 5. Exclusiones (Out-of-Scope para el MVP)
Para garantizar un tiempo de salida al mercado rápido y enfocado, las siguientes características quedan excluidas de esta primera versión:
- Integración automatizada vía API con laboratorios de análisis genético de ADN (la carga de certificados será manual/documental en el MVP).
- Pasarela de pagos integrada o transacciones con criptomonedas para la compraventa de animales.
- Aplicación móvil nativa (la interfaz web será responsiva tipo PWA).
- Módulo de subastas o marketplace de comercio electrónico de ganado.