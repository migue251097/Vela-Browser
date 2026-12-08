# Vela Browser — 0.1.0-dev

Navegador Android ARM64 basado en Bare Browser 2.0.10 y Chromium 158.0.8127.42. No es Google Chrome oficial. Proyecto de desarrollo: todavía no hay APK validado.

## Objetivo
Motor Chromium nativo, uBlock Origin integrado y desactivable, extensiones, paquete org.velabrowser.android, instalación directa y rendimiento fluido. No se incorpora el fork MicroG ni suplantación de firma. Google Sync nativo NO está implementado; una sincronización independiente requeriría OAuth público y validación de seguridad.

## Construcción
`bash scripts/build.sh` en Linux x86_64 con recursos suficientes. La acción de GitHub valida el código en cada push; la construcción experimental se habilita manualmente mediante workflow_dispatch. El método de compilación por etapas aún no está implementado en Vela. Los resultados de desarrollo NO se deben instalar con cuentas sensibles ni distribuir con la clave de depuración.

Base: https://github.com/BareBrowser/bare-browser/tree/v2.0.10
Guía: https://github.com/BareBrowser/bare-browser/blob/v2.0.10/docs/build-from-source.md
uBlock Origin: https://github.com/gorhill/uBlock/releases/tag/1.75.0

Conservar licencias y avisos de upstream (Chromium, Bare BSD-3-Clause y uBlock Origin GPL-3.0). Se descargan las fuentes de terceros durante la construcción; este repositorio contiene la receta y modificaciones iniciales, no el árbol completo de Chromium.

## Pendientes antes de una versión usable
Revisar los parches heredados, eliminar transferencia de cookies a gestores externos, recuperar protección antiphishing, validar dependencias y extensiones, medir rendimiento y tamaño, probar arranque y bloqueo en Android, verificar la firma con clave propia y evaluar sincronización segura. No hay garantía de bloqueo de YouTube ni de una compilación reproducible independiente.

## Pruebas locales
`python3 -m unittest discover -s tests -v`
`bash -n scripts/build.sh`

Estas pruebas no prueban un APK ni certifican la seguridad del navegador.
