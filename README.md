# P9 · API Factur-X / XRechnung para desarrolladores

**Para quién:** el equipo técnico de un SaaS (español, latinoamericano o de cualquier sitio) que factura a clientes en **Alemania** y **Francia** y tiene que emitir facturas XRechnung o Factur-X válidas sin aprenderse la norma EN 16931.

`efx` es una librería y una API en Python. Envía la factura en JSON y devuelve un **XML XRechnung (UBL o CII)** o un **PDF/A-3 Factur-X**. Cada documento se comprueba con los **artefactos oficiales**:
- los esquemas XSD de UN/CEFACT, OASIS y Factur-X;
- el Schematron EN 16931 de CEN 1.3.17;
- el Schematron XRechnung 3.0.2 de KoSIT.

Los errores vuelven con el texto oficial y una explicación llana en español o inglés.

Página: https://pp09-api-factur-x.vercel.app/es/ · English: https://pp09-api-factur-x.vercel.app/

> **Datos 100 % ficticios.** Todas las empresas llevan «(demo)». Los NIF y los IBAN son inventados (los IBAN tienen dígitos de control válidos, pero bancos inexistentes). Los correos usan el dominio reservado `.example`. Esto no es un producto homologado ni asesoría fiscal.

![Página](docs/capturas/pagina-claro.png)
![Revisor en el navegador](docs/capturas/revisor.png)

## Resultados medidos (`verificacion/evaluacion.json` y `verificacion/resultados.json`, 2026-12-02)

| Prueba | Resultado |
|---|---|
| Ejemplos oficiales detectados como válidos: CEN EN 16931 (CII + UBL) y test suite XRechnung 3.0.2 (UBL + CII) | **99 de 99** |
| Facturas ficticias propias (6 casos × CII y UBL) detectadas como válidas | **12 de 12** |
| Errores sembrados rechazados y con la regla esperada | **30 de 30**: 28 solo con los artefactos oficiales, 2 con una comprobación propia (ver abajo) |
| Falsos positivos (factura válida marcada como no válida) | **0** de 111 |
| Conversiones CII ↔ UBL de las facturas demo: salida válida, sin pérdida e ida y vuelta idéntica byte a byte | **12 de 12** |
| Conversiones del corpus oficial | 2 convertidas y válidas; **97 rechazadas explícitamente** por usar campos que el modelo no cubre; **0 convertidas mal** |
| PDF Factur-X que pasan veraPDF 1.30.4, perfil PDF/A-3B | **6 de 6**; el XML incrustado es idéntico y válido en los 6 |
| API real por HTTP (uvicorn): 11 comprobaciones, entre ellas el rechazo de DOCTYPE/XXE | **11 de 11** |
| Tiempo medio de validación completa (XSD + 2 Schematron) | 0,011 s por factura |

Sitio: axe con 0 violaciones (EN y ES, claro y oscuro), móvil a 390 px sin scroll horizontal y 0 errores de JS. Además, el revisor del navegador da el mismo resultado que Python en las 42 muestras, y las pruebas unitarias pasan.

### Lo que no salió perfecto, contado tal cual
- **E26 (falta el vencimiento y las condiciones de pago con importe pendiente).** La regla BR-CO-25 está en la norma, pero **no** en el Schematron oficial 1.3.17, así que los artefactos oficiales no lo detectan.
  - Añadí una comprobación propia, marcada `efx:complementaria`.
  - En notas de crédito solo da un aviso, porque el ejemplo oficial `ubl-tc434-creditnote1` tampoco trae vencimiento.
- **E22 (identificador de XRechnung 2.0).** La regla oficial BR-DE-21 solo da un **aviso**. El validador de KoSIT la rechazaría por no encajar en ningún escenario de su configuración.
  - Lo reproduzco con la comprobación `XR-SCENARIO`.
  - Antes de esto, mi detector ni siquiera aplicaba las reglas XRechnung a ese identificador. Lo corregí.
- **El modelo común cubre lo que usa una factura SaaS típica**, no toda la EN 16931. Por eso 97 de los 99 ejemplos oficiales, hechos para usar casi todos los campos, se **rechazan** al convertirlos.
  - El rechazo dice qué campos faltan, por ejemplo: «trading name (BT-28)», «item identifiers (BT-155)», «allowances/charges (BG-20/BG-21)».
  - Es a propósito: descartar en silencio una referencia de pedido o un descuento da una factura que valida pero está mal.
- **Fallo encontrado durante la prueba:** Saxon (nativo, GraalVM) se caía al cerrar Python si se había usado desde otro hilo. Ahora un hilo propio crea el procesador, lo usa y lo libera.

## Qué hay
- `efx/modelo.py`: el modelo común (subconjunto de EN 16931) y el cálculo de importes según BR-CO-10/13/14/15/16 y el desglose de IVA.
- `efx/cii.py` y `efx/ubl.py`: generan y leen CII (Factur-X / XRechnung CII) y UBL (XRechnung UBL / Peppol). Si encuentran algo que no cubren, lo rechazan.
- `efx/validar.py`: XSD + Schematron EN 16931 + Schematron XRechnung con Saxon-HE (`saxonche`), más dos comprobaciones propias marcadas como tales.
  - Rechaza cualquier `DOCTYPE`/`ENTITY` para evitar XXE.
- `efx/mensajes.py`: explicaciones en lenguaje llano (ES/EN) de unas 60 reglas.
- `efx/pdf.py`: PDF legible (ReportLab, fuentes OFL incrustadas) + perfil sRGB (pikepdf) + XML incrustado y metadatos XMP con la librería `factur-x` = PDF/A-3 Factur-X.
- `efx/api.py`: API FastAPI sin estado.
- `efx/rapidas.py` + `web/rapidas.js`: 20 reglas rápidas que corren en el navegador; un test con node comprueba que dan lo mismo en los dos lenguajes.
- `efx/sembrar.py`: los 30 errores sembrados.
- `muestras/`: 6 facturas ficticias en JSON, sus XML (CII y UBL), sus PDF Factur-X y las 30 inválidas.
- `oficial/`: artefactos oficiales sin modificar, con origen y licencia en [oficial/LEEME.md](oficial/LEEME.md).

## Uso
```
uv venv .venv --python 3.12 && uv pip install -r requirements.txt
.venv\Scripts\python -m uvicorn efx.api:app --port 4611
curl -s -X POST "http://127.0.0.1:4611/v1/invoices/xml?syntax=ubl" -H "Content-Type: application/json" --data-binary @muestras/json/02-nubeflow-saas-de.json > factura.xml
curl -s -X POST "http://127.0.0.1:4611/v1/validate?lang=es" --data-binary @factura.xml
curl -s -X POST "http://127.0.0.1:4611/v1/invoices/facturx?lang=fr" -H "Content-Type: application/json" --data-binary @muestras/json/03-ardoise-boulangerie.json > factura.pdf
```
Documentación interactiva de la API: http://127.0.0.1:4611/docs (OpenAPI).

Reproducir los resultados:
- `python scripts/evaluar.py`. Necesita veraPDF; su ruta va en la variable `VERAPDF`.
- `python scripts/build_site.py`.
- `python scripts/verify_site.py`.
- Pruebas: `python -m unittest discover -s tests -t .`

## Plazos (solo «confirmado» si se abrió la fuente oficial el 2026-12-02)
| País | Qué aplica | Estado |
|---|---|---|
| Alemania | Recibir desde el 1 ene 2025. Emitir: transición hasta el 31 dic 2026; desde el 1 ene 2027 si la facturación supera 800.000 €; desde el 1 ene 2028 todos | Confirmado en el §27(38) UStG. Formatos aceptados según el BMF: **a confirmar** (su web dio 503) |
| Francia | Todas reciben desde el 1 sep 2026; grandes y medianas emiten desde el 1 sep 2026; pymes y micro desde el 1 sep 2027, vía plataforma autorizada | Confirmado en impots.gouv.fr. Factur-X citado por su nombre: **a confirmar** |
| España | Verifactu aplazado: adaptar antes del 6 oct 2028 (RDL 43/2026), pendiente de convalidación | Confirmado (AEAT y BOE). Fuera de alcance aquí |
| Bélgica | Factura electrónica B2B obligatoria desde el 1 ene 2026 | Confirmado (efacture.belgium.be). Peppol como canal obligatorio: **a confirmar** |
| UE (ViDA) | Información digital B2B transfronteriza desde el 1 jul 2030 | Confirmado en la web de la Comisión |

Las URLs y las citas están en [DECISIONES.md](DECISIONES.md).

## Licencias
- Código: MIT.
- Artefactos oficiales:
  - Schematron y ejemplos EN 16931: EUPL-1.2.
  - Schematron, test suite y configuración XRechnung: Apache-2.0.
  - Esquemas UBL y CII: según OASIS y UN/CEFACT.
- Librerías: factur-x (BSD), saxonche (MPL-2.0), pikepdf (MPL-2.0; su perfil sRGB, zlib), ReportLab (BSD), lxml (BSD), FastAPI (MIT).
- Fuentes: Commissioner y Spline Sans Mono (OFL-1.1).

Servicio de integración: https://n14-integracion-factura-electronica.vercel.app/es/factura-electronica/
