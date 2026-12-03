# PENDIENTES · P9 (lo que necesita a Jeremy o queda para después)

- [x] **Activar CI:** mover `docs/ci/pruebas.yml` a `.github/workflows/` (el token de gh no tiene el permiso `workflow`). — **Hecho 2026-12-03**: workflow en `.github/workflows/`, primera ejecución en verde.
- [ ] **Desplegar la API** en algún sitio, si se quiere una demo en vivo. Ahora solo corre en local; el sitio de Vercel es estático y la demo del navegador usa las 20 reglas rápidas. Opciones: Render, Fly.io o un VPS. Crear la cuenta lo hace Jeremy.
- [ ] Confirmar en el BMF qué formatos acepta Alemania (XRechnung, ZUGFeRD ≥ 2.0.1). La web dio 503 el 2026-12-02.
- [ ] Confirmar que Francia nombra Factur-X expresamente (impots.gouv.fr, especificaciones externas) y si Peppol es el canal obligatorio en Bélgica.
- [ ] Seguir la convalidación del RDL 43/2026 en el Congreso (Verifactu, 6 oct 2028).
- [ ] Ampliar el modelo común: notas de crédito (381), descuentos y cargos (BG-20/21), nombre comercial (BT-28), identificadores de artículo (BT-155), varias notas.
- [ ] Probar con el validador KoSIT oficial (Java, `validator-1.5.x-standalone.jar`) como segunda opinión independiente sobre las 111 facturas.
- [ ] Probar los PDF Factur-X con el validador del FNFE-MPE (requiere cuenta; lo decide Jeremy).
- [ ] Video de 60–90 s del revisor y la API (no hecho en esta sesión).
- [ ] Integración con un proveedor de envío (Storecove u otro) en sandbox: requiere crear una cuenta, lo decide Jeremy.
