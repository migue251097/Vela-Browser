# Vela Browser — 0.1.0-dev

Navegador Android ARM64 basado en Bare Browser 2.0.10 y Chromium 158.0.8127.42. No es Google Chrome oficial. Todavía es un proyecto de desarrollo; no hay APK validado.

## Objetivo
Motor Chromium nativo, uBlock Origin integrado y desactivable, extensiones y paquete independiente `org.velabrowser.android`. No se incorpora el fork MicroG ni suplantación de firma. La sincronización nativa con Google Chrome Sync no está implementada y no se debe prometer como compatible.

## Compilación remota
La compilación se ejecuta en GitHub Actions. Como una compilación completa puede exceder las 6 horas de un runner gratuito, se usa una técnica de *build-tree banking*: se conserva el árbol Ninja (`obj`, `gen`, `.ninja_log`, `.ninja_deps`) en volúmenes SHA-256 dentro de un borrador de GitHub Release. Cada ejecución restaura ese árbol y continúa desde el último punto; al alcanzar el límite, se detiene Ninja de forma controlada, guarda el estado y despacha la siguiente ejecución.

El mecanismo de persistencia y el wrapper de escritura atómica están adaptados de AEGIS-BROWSER bajo BSD-3-Clause; ver `licenses/AEGIS-BUILD-INFRA.txt`.

## Fuentes fijadas
- Bare Browser: `v2.0.10`, commit `a0765154d82db7a521e22774a4ad6c4143543582`.
- Chromium: `52bdd21723d5db0c9ab11716d38feac74828cf84` (158.0.8127.42).
- uBlock Origin: `1.75.0`, incluido como extensión firmada upstream.

## Seguridad y estado
No se debe instalar como navegador principal hasta validar el APK, verificar firma y hash, revisar permisos y tráfico, probar el bloqueo y comprobar que no haya regresiones de cookies o contraseñas. La primera compilación de desarrollo usará una clave de firma temporal: las futuras actualizaciones podrían requerir desinstalar la versión anterior. No se ha implementado Google Sync nativo.

## Licencias
Chromium, Bare Browser y uBlock Origin conservan sus licencias originales. La receta de compilación y las modificaciones propias de Vela se publican en este repositorio.
