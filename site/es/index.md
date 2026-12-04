---
title: "API Factur-X y XRechnung para equipos SaaS | Jeiperd"
description: "API abierta en Python para generar, validar y convertir facturas Factur-X, ZUGFeRD y XRechnung con las reglas oficiales de CEN y KoSIT. Pruebe el revisor."
url: "https://pp09-api-factur-x.vercel.app/es/api-factur-x/"
lang: "es"
updated: "2026-12-04"
---

## Por qué ahora: plazos, y cuánto los hemos comprobado

Una fecha solo figura como «confirmada» si se abrió la fuente oficial el 2 dic 2026. No es asesoría legal ni fiscal.

| País | Qué aplica | Estado | Nota |
| Alemania | B2B: recibir factura electrónica es obligatorio desde el 1 ene 2025. Emitir: la transición acaba el 31 dic 2026; desde el 1 ene 2027 obligatorio si la facturación del año anterior supera 800.000 €; desde el 1 ene 2028 para todos. | confirmado | §27(38) UStG; los formatos aceptados (XRechnung, ZUGFeRD ≥ 2.0.1) quedan a confirmar en la carta del BMF (la web dio 503). [fuente oficial](https://www.gesetze-im-internet.de/ustg_1980/__27.html) |
| Francia | Todas las empresas deben recibir factura electrónica desde el 1 sep 2026; grandes y medianas emiten desde el 1 sep 2026; pymes y micro desde el 1 sep 2027, a través de una plataforma autorizada (plateforme agréée). | confirmado | Formatos citados: UBL, CII o mixto; Factur-X por su nombre, a confirmar. [fuente oficial](https://www.impots.gouv.fr/professionnel/je-decouvre-la-facturation-electronique) |
| España (Verifactu) | Verifactu aplazado: los sistemas deben adaptarse antes del 6 oct 2028 (Real Decreto-ley 43/2026, BOE 25 nov 2026), pendiente de convalidación en el Congreso. | confirmado | Fuera de alcance aquí: es un sistema español distinto, no Factur-X/XRechnung. [fuente oficial](https://sede.agenciatributaria.gob.es/Sede/iva/sistemas-informaticos-facturacion-verifactu/nota-informativa-ampliacion-plazo-adaptacion-facturacion.html) |
| Bélgica | Factura electrónica B2B obligatoria para empresas belgas con IVA desde el 1 ene 2026. | confirmado | Peppol como canal obligatorio: a confirmar. [fuente oficial](https://efacture.belgium.be/fr) |
| UE (ViDA) | Información digital basada en factura electrónica para operaciones B2B transfronterizas desde el 1 jul 2030. | confirmado | Confirmado en la web de la Comisión; el texto de EUR-Lex no se pudo abrir. [fuente oficial](https://taxation-customs.ec.europa.eu/taxation/vat/vat-digital-age-vida_en) |

## Revise una factura en su navegador

20 reglas EN 16931 / XRechnung (campos obligatorios y aritmética) se ejecutan en esta página. Su archivo no se sube a ningún sitio. La validación oficial completa (XSD + todas las reglas Schematron) se hace en la API.

Elija una muestra o su propio archivo y pulse Revisar.

## La API

FastAPI, sin estado: no guarda nada. El documento va tal cual en el cuerpo de la petición.

| Método | Ruta | Qué hace |
| `POST` | `/v1/validate` | XML (CII/UBL) o PDF Factur-X → veredicto, reglas que fallan con el texto oficial y una explicación llana (lang=en|es). |
| `POST` | `/v1/invoices/xml?syntax=cii|ubl` | JSON de la factura → XML XRechnung o EN 16931, validado antes de devolverlo. |
| `POST` | `/v1/invoices/facturx?lang=en|es|de|fr` | JSON de la factura → PDF/A-3 Factur-X con el XML CII incrustado. |
| `POST` | `/v1/convert?to=cii|ubl` | CII ↔ UBL. Devuelve 422 en lugar de descartar en silencio campos que el modelo común no cubre. |
| `POST` | `/v1/extract` | PDF Factur-X / ZUGFeRD → XML incrustado. |
| `GET` | `/v1/health` | Versiones de los artefactos oficiales en uso. |
 `curl -s -X POST "http://127.0.0.1:4611/v1/invoices/xml?syntax=ubl" \ -H "Content-Type: application/json" --data-binary @muestras/json/02-nubeflow-saas-de.json > invoice.xml curl -s -X POST "http://127.0.0.1:4611/v1/validate?lang=es" --data-binary @invoice.xml {"valida": true, "formato": "XRechnung UBL", "errores": , "avisos": , ...}`

[https://github.com/lopezyjeremy321-gif/pp09-api-factur-x](https://github.com/lopezyjeremy321-gif/pp09-api-factur-x)

## Resultados completos

Los genera scripts/evaluar.py y se publican tal cual en verificacion/evaluacion.json. [evaluacion.json](https://github.com/lopezyjeremy321-gif/pp09-api-factur-x/blob/main/verificacion/evaluacion.json)

### Los 30 errores sembrados

| # | Error sembrado | Regla esperada | Reglas que saltan | Detectado |
| E01 | Sin número de factura (CII) | `BR-02 / XSD` | `BR-02, XSD` | ✓ |
| E02 | Sin fecha de emisión (UBL) | `BR-03 / XSD` | `BR-03, XSD` | ✓ |
| E03 | Moneda «EURO» (no ISO 4217) (CII) | `BR-CL-04` | `BR-CL-04` | ✓ |
| E04 | Suma de líneas declarada mal (BT-106) (UBL) | `BR-CO-10` | `BR-CO-10, BR-CO-13` | ✓ |
| E05 | IVA total que no cuadra con el desglose (CII) | `BR-CO-14` | `BR-CO-14, BR-CO-15` | ✓ |
| E06 | Total con IVA ≠ neto + IVA (UBL) | `BR-CO-15` | `BR-CO-15, BR-CO-16` | ✓ |
| E07 | Importe a pagar no descuenta lo pagado (CII) | `BR-CO-16` | `BR-CO-16` | ✓ |
| E08 | XRechnung sin referencia del comprador (Leitweg-ID) (CII) | `BR-DE-15` | `BR-DE-15` | ✓ |
| E09 | XRechnung sin teléfono de contacto del vendedor (UBL) | `BR-DE-6` | `BR-DE-6` | ✓ |
| E10 | IVA estándar sin NIF-IVA del vendedor (CII) | `BR-S-02 / BR-CO-26` | `BR-S-02` | ✓ |
| E11 | NIF-IVA sin prefijo de país (UBL) | `BR-CO-09` | `BR-CO-09` | ✓ |
| E12 | Inversión del sujeto pasivo sin motivo de exención (CII) | `BR-AE-10` | `BR-AE-10` | ✓ |
| E13 | Inversión del sujeto pasivo sin NIF-IVA del comprador (UBL) | `BR-AE-02 / BR-AE-03 / BR-AE-04` | `BR-AE-02` | ✓ |
| E14 | Línea con IVA estándar al 0 % (UBL) | `BR-S-05` | `BR-S-05, BR-S-08` | ✓ |
| E15 | Cuota de IVA de un tipo mal calculada (CII) | `BR-S-09 / BR-CO-17` | `BR-CO-14, BR-CO-17, BR-S-09` | ✓ |
| E16 | Código de país «XX» (CII) | `BR-CL-14` | `BR-CL-14` | ✓ |
| E17 | Unidad de medida inventada «PIECES» (UBL) | `BR-CL-23` | `BR-CL-23` | ✓ |
| E18 | Categoría de IVA «Q» inexistente (CII) | `BR-CL-17 / BR-CL-18 / XSD` | `BR-CL-18, BR-S-08` | ✓ |
| E19 | Factura sin ninguna línea (UBL) | `BR-16 / XSD` | `BR-16, BR-AE-08, BR-CO-10, XSD` | ✓ |
| E20 | Línea sin nombre de artículo (CII) | `BR-25 / XSD` | `BR-25, PEPPOL-EN16931-R008` | ✓ |
| E21 | Precio neto negativo en una línea (UBL) | `BR-27` | `BR-27` | ✓ |
| E22 | Identificador de especificación de XRechnung 2.0 (UBL) | `XR-SCENARIO` | `XR-SCENARIO` | ✓ * |
| E23 | XRechnung con transferencia pero sin IBAN (CII) | `BR-DE-23-a` | `BR-DE-23-a, CII-SR-470` | ✓ |
| E24 | XRechnung sin ciudad del vendedor (UBL) | `BR-DE-3` | `BR-DE-3` | ✓ |
| E25 | XRechnung sin código postal del comprador (CII) | `BR-DE-9` | `BR-DE-9` | ✓ |
| E26 | Importe pendiente sin vencimiento ni condiciones de pago (UBL) | `BR-CO-25` | `BR-CO-25` | ✓ * |
| E27 | Tipo de documento «999» (CII) | `BR-CL-01` | `BR-CL-01` | ✓ |
| E28 | XRechnung sin dirección electrónica del vendedor (UBL) | `PEPPOL-EN16931-R020` | `PEPPOL-EN16931-R020` | ✓ |
| E29 | XML cortado a la mitad (archivo dañado) (CII) | `XML` | `XML` | ✓ |
| E30 | Sin nombre del vendedor (UBL) | `BR-06 / XSD` | `BR-06` | ✓ |

* Detectado por una comprobación propia, no por los artefactos oficiales: BR-CO-25 está en la norma pero no en el Schematron oficial 1.3.17, y un identificador de XRechnung 2.0 solo da un aviso oficial (BR-DE-21) aunque el validador de KoSIT no lo aceptaría.

### Conversiones sobre el corpus oficial

Los ejemplos oficiales están hechos para usar casi todos los campos de EN 16931. El modelo común cubre los que usa una factura SaaS típica, así que en ese corpus el convertidor convirtió 2 y rechazó 97 con la lista explícita de campos no cubiertos. Conversiones erróneas: 0. Rechazar es a propósito: un convertidor que descarta en silencio una referencia de pedido o un descuento produce una factura que valida pero está mal.

### PDF Factur-X

| Archivo | Perfil | PDF/A-3b (veraPDF) | XML incrustado idéntico | XML incrustado válido |
| [01-sonnenblume-stadt.pdf](https://pp09-api-factur-x.vercel.app/muestras/pdf/01-sonnenblume-stadt.pdf) | xrechnung | PASS | sí | sí |
| [02-nubeflow-saas-de.pdf](https://pp09-api-factur-x.vercel.app/muestras/pdf/02-nubeflow-saas-de.pdf) | xrechnung | PASS | sí | sí |
| [03-ardoise-boulangerie.pdf](https://pp09-api-factur-x.vercel.app/muestras/pdf/03-ardoise-boulangerie.pdf) | en16931 | PASS | sí | sí |
| [04-villanueva-sonnenblume.pdf](https://pp09-api-factur-x.vercel.app/muestras/pdf/04-villanueva-sonnenblume.pdf) | en16931 | PASS | sí | sí |
| [05-akademie-schulung.pdf](https://pp09-api-factur-x.vercel.app/muestras/pdf/05-akademie-schulung.pdf) | xrechnung | PASS | sí | sí |
| [06-cuadernia-atelier.pdf](https://pp09-api-factur-x.vercel.app/muestras/pdf/06-cuadernia-atelier.pdf) | en16931 | PASS | sí | sí |

## Descargue las muestras

Todas las empresas, números y datos bancarios son ficticios y llevan «(demo)».

- [01-sonnenblume-stadt.pdf](https://pp09-api-factur-x.vercel.app/muestras/pdf/01-sonnenblume-stadt.pdf) · [CII](https://pp09-api-factur-x.vercel.app/muestras/xml/01-sonnenblume-stadt.cii.xml) · [UBL](https://pp09-api-factur-x.vercel.app/muestras/xml/01-sonnenblume-stadt.ubl.xml) · [JSON](https://pp09-api-factur-x.vercel.app/muestras/json/01-sonnenblume-stadt.json)
- [02-nubeflow-saas-de.pdf](https://pp09-api-factur-x.vercel.app/muestras/pdf/02-nubeflow-saas-de.pdf) · [CII](https://pp09-api-factur-x.vercel.app/muestras/xml/02-nubeflow-saas-de.cii.xml) · [UBL](https://pp09-api-factur-x.vercel.app/muestras/xml/02-nubeflow-saas-de.ubl.xml) · [JSON](https://pp09-api-factur-x.vercel.app/muestras/json/02-nubeflow-saas-de.json)
- [03-ardoise-boulangerie.pdf](https://pp09-api-factur-x.vercel.app/muestras/pdf/03-ardoise-boulangerie.pdf) · [CII](https://pp09-api-factur-x.vercel.app/muestras/xml/03-ardoise-boulangerie.cii.xml) · [UBL](https://pp09-api-factur-x.vercel.app/muestras/xml/03-ardoise-boulangerie.ubl.xml) · [JSON](https://pp09-api-factur-x.vercel.app/muestras/json/03-ardoise-boulangerie.json)
- [04-villanueva-sonnenblume.pdf](https://pp09-api-factur-x.vercel.app/muestras/pdf/04-villanueva-sonnenblume.pdf) · [CII](https://pp09-api-factur-x.vercel.app/muestras/xml/04-villanueva-sonnenblume.cii.xml) · [UBL](https://pp09-api-factur-x.vercel.app/muestras/xml/04-villanueva-sonnenblume.ubl.xml) · [JSON](https://pp09-api-factur-x.vercel.app/muestras/json/04-villanueva-sonnenblume.json)
- [05-akademie-schulung.pdf](https://pp09-api-factur-x.vercel.app/muestras/pdf/05-akademie-schulung.pdf) · [CII](https://pp09-api-factur-x.vercel.app/muestras/xml/05-akademie-schulung.cii.xml) · [UBL](https://pp09-api-factur-x.vercel.app/muestras/xml/05-akademie-schulung.ubl.xml) · [JSON](https://pp09-api-factur-x.vercel.app/muestras/json/05-akademie-schulung.json)
- [06-cuadernia-atelier.pdf](https://pp09-api-factur-x.vercel.app/muestras/pdf/06-cuadernia-atelier.pdf) · [CII](https://pp09-api-factur-x.vercel.app/muestras/xml/06-cuadernia-atelier.cii.xml) · [UBL](https://pp09-api-factur-x.vercel.app/muestras/xml/06-cuadernia-atelier.ubl.xml) · [JSON](https://pp09-api-factur-x.vercel.app/muestras/json/06-cuadernia-atelier.json)

## Lo que no es

- No es un producto homologado, ni una plataforma autorizada (Francia), ni un punto de acceso Peppol: genera y comprueba documentos; el envío va por el proveedor que usted elija.
- No es asesoría fiscal: qué categoría de IVA corresponde a su venta lo decide usted con su asesor.
- Sin módulo Verifactu: España lo aplazó a oct 2028 y es otro sistema.
- Las notas de crédito, descuentos/cargos y otros grupos de EN 16931 aún no están en el modelo común: la API lo dice en lugar de adivinar.

## Licencias

| Código de este repositorio | MIT |
| Artefactos de validación y ejemplos EN 16931 (CEN/TC 434 vía ConnectingEurope) | EUPL-1.2 |
| Schematron, test suite y configuración del validador XRechnung (KoSIT) | Apache-2.0 |
| Esquemas UBL 2.1 (OASIS) y CII D16B (UN/CEFACT) | según los publican OASIS y UN/CEFACT |
| Librería factur-x (Akretion) | BSD |
| Saxon-HE vía saxonche | MPL-2.0 |
| pikepdf y su perfil sRGB | MPL-2.0 / zlib |
| ReportLab, lxml | BSD |
| Fuentes Commissioner y Spline Sans Mono | OFL-1.1 |

## ¿Lo necesita en su producto?

Lo integro en su flujo de facturación (Stripe, su ERP o su propio código), con pruebas sobre sus datos reales y el proveedor de envío que usted elija.

[Servicio de integración](https://n14-integracion-factura-electronica.vercel.app/es/factura-electronica/) [Agenda 15 minutos](https://cal.com/viralclip-studio/15min)

[jeremy@jeiperdservices.com](mailto:jeremy@jeiperdservices.com)

## Preguntas frecuentes

### ¿La API de Factur-X y XRechnung es de código abierto?

Sí, el código tiene licencia MIT y está en GitHub. Los artefactos oficiales de validación de EN 16931 y KoSIT que usa conservan sus propias licencias (EUPL-1.2 y Apache-2.0).

### ¿La API valida las facturas con las reglas oficiales de XRechnung y EN 16931?

Sí, cada documento se comprueba con XSD y los Schematron oficiales de EN 16931 y XRechnung, las mismas reglas que usan los validadores públicos. En la prueba aceptó las 99 facturas de ejemplo oficiales de CEN y KoSIT, a unos 0,011 s por factura.

### ¿Puedo enviar mis facturas electrónicas por Peppol o por una plataforma autorizada de Francia con esta API?

No. Genera y comprueba documentos, pero no es un punto de acceso Peppol ni una plataforma autorizada; el envío va por el proveedor que usted elija.

### ¿Qué pasa si convierto una factura CII a UBL y hay campos que no se admiten?

La API devuelve un 422 con la lista de campos no admitidos en lugar de descartarlos en silencio. Sobre el corpus oficial convirtió 2 facturas y rechazó 97, con 0 conversiones erróneas.

### ¿Admite notas de crédito, descuentos o Verifactu de España?

Todavía no. Las notas de crédito, los descuentos/cargos y otros grupos de EN 16931 aún no están en el modelo común, y no hay módulo Verifactu porque es otro sistema.

### ¿Puede integrarla en mi facturación con Stripe o con mi ERP?

Sí, como servicio de integración: en Stripe, su ERP o su propio código, con pruebas sobre sus datos reales y el proveedor de envío que usted elija.

### ¿Para quién está pensada esta API de Factur-X y XRechnung?

Para equipos de SaaS que facturan a clientes en Alemania y Francia y necesitan archivos XRechnung o Factur-X válidos sin estudiar a fondo la norma EN 16931. La hace Jeremy López, de Jeiperd Solutions.

### ¿Puedo revisar un XML XRechnung o Factur-X en línea sin subir el archivo a ningún servidor?

Sí, el revisor de la página ejecuta en su navegador 20 reglas de EN 16931 y XRechnung sobre campos obligatorios y aritmética, y el archivo no se sube. La validación oficial completa se hace en la API.

### ¿Qué diferencia hay entre el revisor del navegador y la validación completa de la API?

El navegador ejecuta 20 reglas rápidas sobre campos obligatorios e importes; la API aplica los esquemas XSD y todas las reglas Schematron de EN 16931 y XRechnung. Un archivo que pasa en el navegador aún puede fallar en la validación completa.

### ¿El revisor del navegador da el mismo resultado que el validador en Python?

En sus 20 reglas, sí: coincidió con Python en las 42 muestras dentro de un navegador real, y una prueba con node compara la lógica de JavaScript y la de Python regla por regla.

### ¿Puedo probar mi propio XML en el revisor en línea y no solo las muestras?

Sí, además de las muestras ficticias puede elegir su propio archivo XML CII o UBL, y se revisa en la propia página.

### ¿Las facturas de ejemplo de la página son de empresas reales?

No, todas las empresas, números fiscales y datos bancarios son ficticios y llevan (demo). Los IBAN tienen dígitos de control válidos pero de bancos inexistentes, y los correos usan el dominio reservado .example.

### ¿Qué facturas de ejemplo puedo descargar para probar mi propia integración?

Seis facturas ficticias, cada una en JSON, XML CII, XML UBL y PDF Factur-X, más 30 variantes con un error sembrado cada una, como una factura sin Leitweg-ID o un IVA total que no cuadra.

### ¿Desde cuándo están obligadas las empresas en Alemania a emitir facturas electrónicas B2B?

Según el §27(38) UStG, la transición termina el 31 dic 2026; desde el 1 ene 2027 emitir es obligatorio si la facturación del año anterior supera 800.000 €, y desde el 1 ene 2028 para todos. Recibir es obligatorio desde el 1 ene 2025. No es asesoría fiscal.

### ¿Cuándo tienen que empezar a emitir facturas electrónicas las empresas en Francia?

Las grandes y medianas emiten desde el 1 sep 2026 y las pymes y micro desde el 1 sep 2027, a través de una plataforma autorizada; todas deben poder recibir desde el 1 sep 2026, según impots.gouv.fr. No es asesoría fiscal.

### ¿Francia acepta Factur-X en la facturación electrónica B2B obligatoria?

La web fiscal francesa nombra UBL, CII o un formato mixto; que cite Factur-X por su nombre sigue marcado como a confirmar en la página. Pregunte a su plataforma autorizada qué formatos admite.

### ¿La factura electrónica B2B ya es obligatoria en Bélgica?

Sí, es obligatoria para las empresas belgas registradas a efectos del IVA desde el 1 ene 2026, confirmado en efacture.belgium.be. Que Peppol sea el canal obligatorio sigue marcado como a confirmar.

### ¿Qué es ViDA y desde cuándo aplica el reporte de facturas electrónicas transfronterizas en la UE?

ViDA (el IVA en la era digital) introduce el reporte digital basado en factura electrónica para operaciones B2B transfronterizas desde el 1 jul 2030, según la web de la Comisión Europea.

### ¿Cómo se comprobaron los plazos de factura electrónica que muestra la página?

Una fecha solo sale como confirmada si la fuente oficial se abrió el 2 dic 2026. Puntos como los formatos que acepta Alemania siguen como a confirmar porque la web del BMF dio error ese día.

### ¿España aplazó Verifactu?

Sí, el Real Decreto-ley 43/2026 da hasta el 6 oct 2028 para adaptar los sistemas de facturación, pendiente de convalidación en el Congreso. Verifactu es otro sistema y queda fuera de esta API.

### ¿Qué mide el informe de pruebas que aparece arriba en la página?

La ejecución del 2 dic 2026: 99 de 99 ejemplos oficiales aceptados, 30 de 30 errores sembrados detectados con la regla esperada, 12 de 12 conversiones CII y UBL sin pérdida de las facturas demo, 6 de 6 PDF que pasan veraPDF y 0,011 s de media por validación.

### ¿La API marcó alguna vez como no válida una factura correcta durante las pruebas?

No, hubo 0 falsos positivos: ninguna de las 111 facturas válidas, 99 ejemplos oficiales y 12 archivos demo, salió como no válida en la ejecución del 2 dic 2026.

### ¿Qué errores sembrados necesitaron comprobaciones además de los artefactos oficiales?

Dos: E26, importe pendiente sin vencimiento ni condiciones de pago, porque la regla BR-CO-25 no está en el Schematron oficial 1.3.17, y E22, un identificador XRechnung 2.0 que las reglas oficiales solo avisan. Los dos se detectan con comprobaciones propias marcadas como tales.

### ¿Los PDF Factur-X que genera pasan la validación PDF/A-3?

Sí, los 6 PDF de muestra pasaron veraPDF 1.30.4 con el perfil PDF/A-3B, y el XML incrustado era idéntico al original y válido en los seis.

### ¿Puedo reproducir yo mismo los resultados de las pruebas publicados?

Sí, ejecute scripts/evaluar.py del repo; necesita veraPDF, con su ruta en la variable VERAPDF. Los resultados se publican tal cual en verificacion/evaluacion.json en GitHub.

### ¿Hay una versión alojada de la API de factura electrónica a la que pueda llamar ya?

Todavía no: la API corre en su propia máquina con uvicorn y la web es estática, así que el revisor en línea usa las 20 reglas rápidas. La demo alojada figura como pendiente.

### ¿Qué necesito para correr la API en mi propio ordenador?

Python con los paquetes de requirements.txt; el README los instala con uv sobre Python 3.12, arranca la API con uvicorn en el puerto 4611 y trae ejemplos curl de cada paso.

### ¿Esta herramienta decide qué tipo o categoría de IVA aplica a mi venta?

No, esa decisión es suya y de su asesor fiscal. La API comprueba que la factura sea coherente, por ejemplo que una línea con inversión del sujeto pasivo lleve motivo de exención, no que el tratamiento fiscal sea el correcto.

### ¿Es una solución de factura electrónica aprobada oficialmente?

No, no es un producto homologado, ni una plataforma autorizada en Francia, ni un punto de acceso Peppol. Es una herramienta de código abierto que genera y comprueba documentos con las reglas oficiales.

### ¿Cómo es una integración típica de esta API en un SaaS?

Su sistema de cobro envía la factura en JSON, la API devuelve un XML XRechnung o un PDF Factur-X ya validado y usted lo pasa a su proveedor de envío. Si algo falla, el error llega en lenguaje llano antes de enviar nada.

### ¿La API explica los errores de validación en lenguaje llano para quien no es experto?

Sí, cada regla incumplida trae el texto oficial y una explicación en lenguaje llano en español o inglés; unas 60 reglas tienen su propia explicación escrita.

### ¿Puede generar la parte legible de una factura Factur-X en alemán o francés?

Sí, el endpoint de Factur-X acepta lang=en, es, de o fr para el PDF legible. Las explicaciones de errores, en cambio, están en español e inglés.

### ¿Se guardan los datos de mis facturas al usar la API o el revisor?

No, la API no tiene estado y no guarda nada, y el revisor del navegador no sube su archivo.

### ¿Qué datos de factura cubre el modelo común de la API?

Lo que usa una factura SaaS típica: partes con NIF-IVA e id legal, dirección electrónica y contacto, líneas con descripción, categorías de IVA con motivo, importe pagado, vencimiento y condiciones, IBAN y BIC, referencias de pedido y de pago, y periodo facturado.

### ¿Por qué se rechazaron 97 de las 99 facturas oficiales de ejemplo al convertirlas?

Los ejemplos oficiales usan casi todos los campos de EN 16931 y el modelo común cubre una factura SaaS típica. Cada rechazo dice qué falta, por ejemplo el nombre comercial (BT-28), los identificadores de artículo (BT-155) o los descuentos y cargos (BG-20/BG-21).

### ¿La API me sirve si mis facturas son suscripciones SaaS mensuales sencillas?

Si sus facturas solo usan campos del modelo común, la generación y la conversión funcionan como en las pruebas con los archivos demo. Si alguna usa un campo fuera de él, la API la rechaza y nombra ese campo, así que lo sabe antes de enviar.

### ¿Qué diferencia hay entre Factur-X y XRechnung?

Factur-X es una factura híbrida: un PDF/A-3 legible con un XML CII incrustado. XRechnung es la especificación alemana de EN 16931 y se envía como XML puro en UBL o CII. La API genera las dos.

### ¿ZUGFeRD y Factur-X son lo mismo?

Las versiones actuales de ZUGFeRD y Factur-X son en esencia el mismo formato híbrido de PDF con XML, mantenido en conjunto por organismos alemanes y franceses. La API puede extraer y validar el XML incrustado en cualquiera de los dos.

### ¿Qué es la norma EN 16931 en pocas palabras?

Es la norma europea que define los datos básicos de una factura electrónica y sus reglas de negocio, con códigos BR, y admite dos sintaxis XML, UBL y CII. Especificaciones nacionales como XRechnung añaden sus propias reglas encima.

### ¿En qué librerías de código abierto se apoya la API de factura electrónica?

Sobre todo factur-x de Akretion (BSD), Saxon-HE mediante saxonche (MPL-2.0), lxml (BSD), ReportLab (BSD), pikepdf (MPL-2.0) y FastAPI (MIT), todas con su licencia en el README.

### ¿Puedo usar este código de factura electrónica dentro de un producto comercial?

El código tiene licencia MIT, que permite el uso comercial si se conserva el aviso de licencia; los artefactos oficiales y las librerías incluidas mantienen sus propias licencias. Esto no es asesoría legal.

### ¿Cuánto tarda en validar por completo una factura?

Unos 0,011 s de media en la ejecución de prueba, incluyendo el esquema XSD y las reglas Schematron de EN 16931 y XRechnung.

### ¿Cómo le contrato para añadir Factur-X y XRechnung a mi sistema de facturación?

A través del servicio de integración enlazado en la página, reservando una llamada de 15 minutos o escribiendo a jeremy@jeiperdservices.com.

### ¿Dónde está el desarrollador y en qué zona horaria trabaja?

En la República Dominicana, en UTC-4. El proyecto es de Jeremy López, de Jeiperd Solutions.

### ¿Qué son los 30 errores sembrados con los que se prueba el validador?

Copias de las facturas demo con un fallo deliberado cada una, desde quitar el número de factura o escribir la moneda como EURO hasta una inversión del sujeto pasivo sin NIF-IVA del comprador; cada uno debe disparar la regla esperada.

### ¿La API detecta una factura XML dañada o cortada?

Sí, el error sembrado E29, un XML cortado a la mitad, se rechazó como XML mal formado antes de aplicar ninguna regla de negocio.

### ¿Por qué es peligroso un conversor que descarta campos en silencio?

Porque puede producir una factura que pasa la validación pero está mal, por ejemplo sin la referencia de pedido del cliente o sin un descuento. Por eso esta API rechaza en lugar de adivinar.

### ¿La API puede al menos validar una nota de crédito aunque no la genere?

Sí, las notas de crédito (tipo 381 o CreditNote de UBL) se validan con las reglas oficiales, pero todavía no se generan ni se convierten.

### ¿Me sirve esta API si solo facturo a clientes en España?

Por sí sola, probablemente no: está pensada para los formatos EN 16931 que se usan en Alemania y Francia, como XRechnung y Factur-X, y no tiene módulo Verifactu para España.

### ¿Qué hay dentro del repositorio de GitHub del proyecto?

La librería efx, la app FastAPI, los artefactos oficiales de validación sin modificar, las facturas demo con sus 30 errores sembrados, los scripts de evaluación y las pruebas unitarias.
