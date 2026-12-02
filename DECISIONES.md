# DECISIONES · P9 (pp09-api-factur-x)

| Fecha | Decisión | Por qué |
|---|---|---|
| 2026-12-02 | **Se aplica el ajuste de la lista auditada:** P9 pasa a ser «API Factur-X / XRechnung para desarrolladores». El prompt base era PP10, «validador/convertidor de e-facturas UE, con Verifactu». El repo se llama `pp09-api-factur-x`, no `pp10-efactura-eu`. | `LISTA-40-AUDITADA.md` manda: Verifactu se aplaza a oct 2028 y el comprador son SaaS que facturan en Alemania y Francia. |
| 2026-12-02 | **Sin módulo Verifactu** (ni registro encadenado, ni QR, ni envío a la AEAT). | Aplazado al 6 oct 2028 (confirmado en la AEAT, ver abajo). Además es otro sistema (registro de facturación), no un formato EN 16931. Queda como posible fase de 2028. |
| 2026-12-02 | **Sin sandbox Peppol, ni siquiera simulado.** La API produce y valida documentos; el envío lo hace el proveedor que elija el cliente. | Usar un sandbox exige registrarse, y las reglas del encargo lo prohíben. Ser punto de acceso Peppol o plataforma autorizada en Francia exige acreditación. |
| 2026-12-02 | Librería propia `efx` en lugar de `drafthorse` u otra que genere el XML. De PyPI se usan `factur-x` (Akretion, **BSD**, para incrustar el XML y el XMP del PDF/A-3), `saxonche` (Saxon-HE, **MPL-2.0**, para el Schematron XSLT 2/3), `lxml` (**BSD**, XSD), `reportlab` (**BSD**, PDF), `pikepdf` (**MPL-2.0**, OutputIntent sRGB; el perfil sRGB.icc es **zlib**), `fastapi`/`uvicorn`/`httpx` (**MIT/BSD**), `fonttools`+`brotli` (**MIT**, woff2→ttf) y `pypdfium2` (**Apache-2.0/BSD**, solo para mirar los PDF durante el desarrollo; no va en requirements). | Así el mapeo campo a campo (BT-xx) queda a la vista y cubierto por pruebas, y las licencias son compatibles con MIT. |
| 2026-12-02 | Artefactos **oficiales sin modificar**: Schematron EN 16931 validation-1.3.17 (ConnectingEurope, **EUPL-1.2**); Schematron XRechnung 2.6.0 = XRechnung 3.0.2, test suite v2026-08-31 y configuración del validador v2026-08-31 (KoSIT, **Apache-2.0**); XSD UBL 2.1 (OASIS) y CII D16B (UN/CEFACT), copiados de la configuración KoSIT. | El encargo pide esquemas oficiales descargados de sus fuentes. Detalle en `oficial/LEEME.md`. |
| 2026-12-02 | Se quitó del corpus el ejemplo italiano `FT G2G_TD01 …` (3,2 MB). | Por tamaño del repo. Los 99 restantes se publican. |
| 2026-12-02 | El **modelo común** cubre lo que usa una factura SaaS típica: partes con NIF-IVA, id legal (SIREN…), correo-dirección electrónica y contacto; líneas con descripción; categorías de IVA S/Z/E/AE/K/G/O con motivo; pagado; vencimiento y condiciones; IBAN/BIC; referencias de pedido y de pago; periodo de facturación. **Todo lo demás se rechaza con la lista de campos** (`NoSoportado` → HTTP 422). | Descartar en silencio un descuento o una referencia da una factura que valida pero está mal. Resultado: 97 de 99 ejemplos oficiales se rechazan al convertir, y 0 se convierten mal. |
| 2026-12-02 | Notas de crédito (381 / UBL CreditNote): se **validan**, pero no se generan ni se convierten. | Fuera del alcance inicial. Está en PENDIENTES. |
| 2026-12-02 | **Comprobación propia BR-CO-25.** Si queda importe a pagar y no hay vencimiento ni condiciones de pago: error en facturas y aviso en notas de crédito. Marcada `efx:complementaria`. | La regla está en la EN 16931, pero no en el Schematron oficial 1.3.17 (comprobado con grep). Es aviso en notas de crédito porque el ejemplo oficial `ubl-tc434-creditnote1` no trae vencimiento ni condiciones. |
| 2026-12-02 | **Comprobación propia XR-SCENARIO.** Si el identificador dice «xrechnung» pero no es uno de los 3 que acepta `scenarios.xml` del validador KoSIT, es error. | La regla oficial BR-DE-21 solo es un aviso (`flag="warning"`), pero el validador KoSIT no encuentra escenario y rechaza la factura. Antes del arreglo, mi detector ni siquiera aplicaba las reglas XRechnung a un identificador 2.0. |
| 2026-12-02 | Expectativas de los errores sembrados: E28 espera `PEPPOL-EN16931-R020`. E22 pasa de esperar `BR-DE-21` a esperar `XR-SCENARIO`. | Mi expectativa inicial para E22 era errónea (BR-DE-21 es un aviso). Los demás 28 coincidieron a la primera. |
| 2026-12-02 | Se rechaza todo XML con `<!DOCTYPE` o `<!ENTITY`. lxml va sin entidades ni red. | Evita XXE y «billion laughs». Ninguna factura EN 16931 usa DTD. |
| 2026-12-02 | Saxon solo se usa desde un hilo propio, que lo crea y lo libera al salir. | Usado desde otro hilo, Saxon (GraalVM nativo) cerraba Python con `StackOverflowError` al terminar. Visto en las pruebas. |
| 2026-12-02 | El revisor del navegador ejecuta 20 reglas (obligatorios + aritmética), con la misma lógica en Python y JS. Los tests las comparan con node, y verify_site compara las 42 muestras en el navegador real. La validación oficial completa solo está en la API. | El sitio es estático (Vercel, CSP estricta). Pyodide sería demasiado pesado. |
| 2026-12-02 | Fuentes: Commissioner 400/700 y Spline Sans Mono 400/600 (Fontsource 5.3.0 vía jsDelivr, **OFL-1.1**). Las TTF del PDF se convierten de los mismos woff2 con fontTools. | Combinación no usada en otros proyectos. Las fuentes van incrustadas en el PDF/A. |
| 2026-12-02 | Identidad «libro de facturas». La cabecera hallmark es el informe de pruebas presentado como una factura, con las cifras reales de `evaluacion.json` y el sello «DATOS FICTICIOS». | Pide datos reales del proyecto. |

## Fechas regulatorias: qué se confirmó y dónde (2026-12-02)
Se consultaron solo fuentes oficiales; un subagente abrió cada URL.

**Alemania**
- **Confirmado: transición hasta el 31-12-2026, 800.000 € en 2027 y todos en 2028.** Fuente: §27 Abs. 38 UStG, https://www.gesetze-im-internet.de/ustg_1980/__27.html.
- **Confirmado de forma indirecta: recepción desde 2025.** Fuente: §14 Abs. 1 UStG; el receptor no puede negarse a recibir la factura electrónica.
- **A confirmar: formatos aceptados** (XRechnung; ZUGFeRD ≥ 2.0.1 sin MINIMUM ni BASIC-WL). La FAQ del BMF y los BMF-Schreiben (15-10-2024 y 15-10-2025) dieron HTTP 503.

**Francia**
- **Confirmado: el calendario** (recepción el 1-9-2026; GE/ETI emiten el 1-9-2026; PME/micro el 1-9-2027). Fuente: https://www.impots.gouv.fr/professionnel/je-decouvre-la-facturation-electronique.
- **Confirmado: la plataforma autorizada.** Fuente: https://www.impots.gouv.fr/facturation-electronique-et-plateformes-agreees.
- **Confirmado: formatos «UBL, CII o mixto».**
- **A confirmar: Factur-X por su nombre** y que antes se llamaran «PDP».

**España (Verifactu)**
- **Confirmado: el RDL 43/2026 de 24 de noviembre** (BOE 25-11-2026, BOE-A-2026-24701).
- **Confirmado: la fecha del 6-10-2028.** Fuente: nota de la AEAT, https://sede.agenciatributaria.gob.es/Sede/iva/sistemas-informaticos-facturacion-verifactu/nota-informativa-ampliacion-plazo-adaptacion-facturacion.html.
- **Confirmado: la convalidación está pendiente.** Fuente: La Moncloa, rueda de prensa del 24-11-2026.

**Bélgica**
- **Confirmado: B2B obligatorio desde el 1-1-2026.** Fuente: https://efacture.belgium.be/fr.
- **A confirmar: Peppol como canal obligatorio.**

**UE (ViDA)**
- **Confirmado: 1-7-2030 para B2B transfronterizo.** Fuente: https://taxation-customs.ec.europa.eu/taxation/vat/vat-digital-age-vida_en.
- **No abierto: EUR-Lex**, porque devolvió páginas vacías.

**Sin verificar y no usado en la página:** las fechas de Polonia (KSeF) del prompt original.
