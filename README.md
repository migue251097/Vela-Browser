# Vela Browser — 0.1.1-dev

Vela es un navegador Android ARM64 experimental basado en Bare Browser 2.0.10 y Chromium 158.0.8127.42. No es Google Chrome oficial y no conserva la firma de Google.

## Funciones previstas

- Chromium nativo, sin WebView.
- uBlock Origin completo 1.75.0 integrado desde el paquete upstream firmado. Se puede activar, desactivar o quitar desde la administración de extensiones.
- Extensiones de Chromium Desktop Android.
- Integración experimental de cuentas y tokens MicroG para intentar habilitar Chrome Sync.
- Paquete independiente: `org.velabrowser.android`.

## Estado de la integración MicroG

La revisión 0.1.1 restaura las filas de cuenta, el botón de perfil, las rutas originales de ajustes de sincronización y los ajustes planos de Chromium. Estas correcciones todavía requieren compilar y probar el inicio de sesión real en Android. No modifican los controles de autorización de Chromium.

Se está portando a Chromium 158 la implementación de cuenta/token y reconciliación de identidad publicada en [halsbox/bare-browser-microg](https://github.com/halsbox/bare-browser-microg) (parches 0130/0131), con ajustes propios para los cambios de API de Chromium 158 y para los servicios GCM que Bare 2.0.10 elimina.

El objetivo inicial es probar ReVanced MicroG (`app.revanced.android.gms`) y MicroG-RE (`org.microg.gms`). La compatibilidad con el Samsung Galaxy A33 sin root todavía no está comprobada. **No se debe considerar que Google Sync funciona hasta completar una compilación y verificar inicio de sesión, sincronización y persistencia tras reiniciar el teléfono.**

El APK seguirá siendo una aplicación de terceros. No tendrá la firma oficial de Chrome, y Google puede bloquear o revocar el acceso a los servicios usados por esta integración. Las credenciales OAuth incluidas son públicas y están embebidas en el APK; no son credenciales privadas del usuario.

## Compilación

La compilación se ejecuta en GitHub Actions. Como Chromium puede superar el límite de tiempo de un runner, se conserva el árbol Ninja entre ejecuciones para reanudar el trabajo. La integración MicroG se aplica después de la serie de parches fijada de Bare y antes de generar Ninja.

Antes de generar un APK instalable se exige:
1. Validación del port contra los archivos fuente exactos de Chromium 158.
2. Compilación ARM64 completa.
3. Verificación de firma, paquete y hash del APK.
4. Pruebas en Android: arranque, navegación, uBlock, login, Sync y persistencia de sesión.

## Fuentes fijadas

- Bare Browser: `v2.0.10`, commit `a0765154d82db7a521e22774a4ad6c4143543582`.
- Chromium: `52bdd21723d5db0c9ab11716d38feac74828cf84` (158.0.8127.42).
- uBlock Origin: `1.75.0`.
- MicroG account/token port: [halsbox/bare-browser-microg](https://github.com/halsbox/bare-browser-microg), adaptado para esta base.

## Seguridad y licencias

No instalar como navegador principal hasta completar las pruebas. La firma de desarrollo no es la firma de Google ni una firma de actualización oficial de Chrome. Chromium, Bare Browser, uBlock Origin y el código MicroG conservan sus licencias y atribuciones originales.
