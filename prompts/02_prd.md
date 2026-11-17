# 02_PRD_PRODUCTO.md: Product Requirements Document - Sistema de Registro Genético Blockchain

## 1. Alcance y Objetivos del PRD
Este documento define los Requerimientos Funcionales (RF) y Casos de Uso bajo la metodología BDD (Behavior-Driven Development) para la plataforma de registro genético inmutable en blockchain orientada a ganado y equinos.

---

## 2. Requerimientos Funcionales (RF) y Criterios de Aceptación (Gherkin)

### RF-01: Registro de Ficha Genética y Validación Automática
* **Descripción:** El rol **Criador** puede registrar un nuevo ejemplar completando un formulario obligatorio con los datos de identificación, genealogía y multimedia. El sistema valida los datos en tiempo real: si son correctos, se registra automáticamente en la blockchain; si son erróneos o incompletos, se rechaza la solicitud permitiendo su corrección.
* **Campos Obligatorios:**
  - Nombre del ejemplar (`nombre`)
  - Especie (`especie`: Bovino / Equino)
  - Raza (`raza`)
  - Sexo (`sexo`)
  - Fecha de nacimiento (`fecha de nacimiento`)
  - Árbol genealógico (`el arbol genealogico`)
  - Imagen del ejemplar (`imagen del ejemplar`)

#### Criterios de Aceptación (BDD)
```gherkin
Feature: Registro y validación automática de fichas genéticas en blockchain

  Scenario: El criador registra exitosamente un animal con datos válidos
    Given que el criador ha iniciado sesión en la plataforma
    When completa todos los campos obligatorios (nombre, especie, raza, sexo, fecha de nacimiento, árbol genealógico e imagen) con información real y válida
    And hace clic en el botón "Enviar y Registrar"
    Then el sistema valida que la información es correcta
    And la ficha del animal se sube automáticamente a la blockchain generando un hash criptográfico inmutable
    And se muestra un mensaje de éxito con el identificador del registro en la cadena

  Scenario: El sistema rechaza un registro con datos erróneos o incompletos
    Given que el criador se encuentra en el formulario de registro de un animal
    When omite un campo obligatorio o ingresa datos erróneos en la estructura del árbol genealógico
    And hace clic en el botón "Enviar y Registrar"
    Then el sistema detecta inconsistencias en la validación lógica
    And rechaza automáticamente el envío de la información
    And muestra una alerta indicando que los datos son erróneos y deben ser verificados
    And permite al criador corregir los campos y volver a subir la información actualizada