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

### ¿Qué endpoints tiene la API de Factur-X y XRechnung?

POST /v1/validate, /v1/invoices/xml, /v1/invoices/facturx, /v1/convert y /v1/extract, más GET /v1/health con las versiones de los artefactos oficiales en uso.

### ¿Cómo genero un archivo XRechnung UBL a partir del JSON de la factura?

Envíe el JSON con POST a /v1/invoices/xml?syntax=ubl, o syntax=cii para CII. El XML se comprueba con las reglas oficiales antes de enviar la respuesta.

### ¿Cómo valido con la API un XML XRechnung o EN 16931 que ya tengo?

Envíe el XML tal cual en el cuerpo de la petición a /v1/validate?lang=es o lang=en. Recibe el veredicto, el formato detectado, las reglas incumplidas con texto oficial y explicación, y los avisos.

### ¿Puedo validar directamente un PDF Factur-X en lugar del XML?

Sí, /v1/validate también acepta un PDF Factur-X y comprueba el XML que lleva incrustado.

### ¿Cómo saco el XML de un PDF ZUGFeRD o Factur-X?

Envíe el PDF con POST a /v1/extract y la API devuelve el XML incrustado.

### ¿Cómo creo un PDF/A-3 Factur-X a partir del JSON de la factura?

Envíe el JSON con POST a /v1/invoices/facturx con lang en es, en, de o fr. Devuelve un PDF/A-3 con el XML CII y los metadatos XMP incrustados.

### ¿Cómo veo qué versiones de las reglas oficiales de validación usa la API?

Llame a GET /v1/health; muestra las versiones de los artefactos oficiales cargados.

### ¿Cómo es la respuesta JSON del endpoint de validación?

Incluye campos como valida (true o false), formato, por ejemplo XRechnung UBL, y las listas errores y avisos con cada regla, su texto oficial y la explicación.

### ¿Qué versiones de las reglas EN 16931 y XRechnung trae incluidas?

El Schematron EN 16931 1.3.17 de CEN, el Schematron y la test suite de KoSIT para XRechnung 3.0.2, y los esquemas UBL 2.1 y CII D16B, todos sin modificar.

### ¿Envío el documento como formulario multipart o como cuerpo crudo?

Como cuerpo crudo de la petición. En los endpoints de generación el cuerpo es el JSON de la factura con Content-Type application/json.

### ¿La API tiene documentación OpenAPI o Swagger?

Sí, al ejecutarla en local la documentación interactiva OpenAPI está en /docs.

### ¿Cómo se protege la API de ataques XXE en el XML que recibe?

Rechaza cualquier XML con declaraciones DOCTYPE o ENTITY, y lxml funciona sin resolver entidades ni acceder a la red, lo que también frena el ataque billion laughs. Ninguna factura EN 16931 necesita DTD.

### UBL o CII: ¿qué sintaxis elijo para XRechnung?

Las dos son sintaxis válidas de EN 16931 y XRechnung, así que elija la que prefieran sus clientes o su proveedor de envío; Factur-X siempre incrusta CII. La API genera ambas y convierte entre ellas.

### ¿Qué es el Leitweg-ID y cuándo lo necesita una XRechnung?

Es el identificador de enrutamiento de los compradores del sector público alemán. XRechnung exige la referencia del comprador (BT-10) por BR-DE-15, y para administraciones suele llevar el Leitweg-ID; el error sembrado E08 prueba su ausencia.

### ¿Por qué mi XRechnung falla la regla BR-DE-6?

Porque falta el teléfono de contacto del vendedor, que XRechnung exige. El error sembrado E09 reproduce ese caso.

### ¿Qué comprueba la regla BR-CO-10 de EN 16931?

Que la suma de importes netos de línea (BT-106) sea igual a la suma de los netos de cada línea. El error sembrado E04 rompe esa suma y se detecta.

### ¿Por qué mi factura con inversión del sujeto pasivo falla BR-AE-10?

Porque una línea con inversión del sujeto pasivo, categoría de IVA AE, necesita un motivo de exención en texto o código. También exige el NIF-IVA del comprador, que comprueban BR-AE-02 y reglas afines.

### ¿Qué errores de NIF-IVA detecta el validador?

Por ejemplo, IVA general sin NIF-IVA del vendedor (BR-S-02) y un NIF-IVA sin el prefijo del país (BR-CO-09), ambos cubiertos por los errores sembrados E10 y E11.

### ¿Qué es la regla BR-CO-25 y por qué no está en el Schematron oficial?

Si queda importe por pagar, la factura debe dar vencimiento o condiciones de pago. Está en la norma pero no en el Schematron 1.3.17, así que efx añade una comprobación propia marcada efx:complementaria; en notas de crédito solo avisa.

### ¿Por qué se rechaza una factura con identificador de XRechnung 2.0?

La regla oficial BR-DE-21 solo da un aviso, pero el validador de KoSIT no encuentra un escenario y la rechazaría. efx lo reproduce con su comprobación XR-SCENARIO.

### ¿Cómo calcula la librería los totales de la factura y el desglose de IVA?

El modelo calcula los importes según BR-CO-10, 13, 14, 15 y 16 y arma el desglose de IVA, así que los totales del XML generado cuadran.

### ¿Qué códigos de unidad de medida se aceptan en las líneas de la factura?

Los de las listas oficiales de recomendaciones UN/ECE, como C62 para una unidad; un código inventado como PIECES falla BR-CL-23, como muestra el error sembrado E17.

### ¿Por qué escribir la moneda como EURO invalida la factura?

La moneda tiene que ser un código ISO 4217 como EUR; cualquier otra cosa falla BR-CL-04, que es el error sembrado E03.

### ¿Puedo generar facturas de entrega intracomunitaria o de exportación con la API?

El modelo incluye la categoría de IVA K para entregas intracomunitarias y G para exportaciones fuera de la UE, con su motivo de exención. Si una categoría aplica a su venta lo decide su asesor fiscal.

### ¿Puedo incluir el IBAN para el pago en una XRechnung?

Sí, el IBAN y el BIC están en el modelo. Una XRechnung con pago por transferencia sin IBAN falla BR-DE-23-a, el error sembrado E23.

### ¿Qué perfiles Factur-X usan los PDF de muestra?

Tres usan el perfil XRECHNUNG y tres el EN16931, y los seis pasaron PDF/A-3B en veraPDF.

### ¿La ida y vuelta CII a UBL a CII da un archivo idéntico byte a byte?

En las 6 facturas demo, sí: las 12 conversiones fueron válidas, sin pérdida, y la ida y vuelta devolvió archivos idénticos byte a byte.

### ¿Puedo usar efx como librería de Python sin levantar el servidor HTTP?

Sí, efx es ante todo una librería: los módulos de modelo, CII, UBL, validación y PDF se importan directamente, y la app FastAPI es una capa fina encima.

### ¿La validación Schematron necesita tener Java instalado?

No hace falta instalar Java aparte: usa Saxon-HE mediante el paquete de Python saxonche, que viene como compilación nativa.

### ¿Se puede llamar a la API desde varios hilos con Saxon?

Saxon corre en un hilo propio que lo crea, lo usa y lo libera, después de que las pruebas mostraran que usarlo desde otro hilo cerraba Python al salir.

### ¿Cómo consigue la API que el PDF cumpla PDF/A-3?

Incrusta las fuentes (Commissioner y Spline Sans Mono, OFL), pikepdf añade un perfil de salida sRGB y la librería factur-x incrusta el XML y los metadatos XMP.

### ¿Por qué Factur-X exige PDF/A-3 y no un PDF normal?

PDF/A-3 es la variante de PDF para archivo que permite adjuntar archivos, y así viaja el XML legible por máquina dentro de la factura legible por personas.

### ¿Cómo ejecuto las pruebas unitarias del proyecto?

Ejecute python -m unittest discover -s tests -t . desde la raíz del repo; un workflow de GitHub Actions también las corre.

### ¿Puedo alojar la API en mi propia infraestructura?

Sí, es una app FastAPI sin estado que arranca con uvicorn, así que puede correr donde corra Python, por ejemplo en su servidor o en un contenedor.

### ¿Se ha contrastado la API con el validador oficial de KoSIT?

Todavía no: usa el mismo Schematron y la misma configuración de escenarios de KoSIT, y pasar el validador independiente de KoSIT sobre las 111 facturas está en la lista de pendientes.

### ¿Por qué mi XRechnung falla PEPPOL-EN16931-R020?

Porque falta la dirección electrónica del vendedor (BT-34); la validación XRechnung dispara esa regla, como muestra el error sembrado E28.

### ¿Puedo reutilizar las reglas rápidas del navegador en mi propio front end?

Sí, las 20 reglas están en rapidas.js en el repo con licencia MIT, con la misma lógica en Python; recuerde que cubren obligatorios y aritmética, no la validación oficial completa.

### ¿En qué idiomas salen los mensajes de error de la validación?

En español e inglés, eligiendo lang=es o lang=en en /v1/validate.

### ¿Por qué una librería propia en lugar de usar drafthorse para generar el XML?

Para que el mapeo campo a campo con los términos de negocio de EN 16931 (BT-xx) quede a la vista y cubierto por pruebas, con licencias compatibles con MIT.

### ¿Cómo debe reflejarse un anticipo en el importe a pagar?

El importe a pagar debe ser el total con IVA menos lo ya pagado (BR-CO-16); el error sembrado E07 ignora el anticipo y se detecta.

### ¿Qué errores a nivel de línea detecta el validador?

Entre otros, una línea sin nombre de artículo (BR-25), un precio neto negativo (BR-27), una línea con IVA general al 0 % (BR-S-05) y una factura sin ninguna línea (BR-16).

### ¿Por qué falla la validación con un código de tipo de factura 999?

El tipo de documento debe salir de la lista oficial de códigos, como 380 para factura; un código desconocido como 999 falla BR-CL-01.

### ¿Por qué mi factura electrónica falla BR-CL-14 en el código de país?

Los códigos de país deben ser ISO 3166-1 de dos letras, como DE o FR; un comodín como XX falla BR-CL-14, el error sembrado E16.

### ¿Dónde veo el origen de cada artefacto oficial incluido en el repositorio?

En oficial/LEEME.md, que indica la fuente y la licencia de cada artefacto sin modificar: EN 16931 de CEN, XRechnung de KoSIT, UBL de OASIS y CII de UN/CEFACT.

### ¿Tengo que enviar el JSON de la factura en mi propio formato?

No, el JSON sigue el modelo de la API; los seis archivos de muestras/json enseñan la forma exacta para copiarla.

### ¿Puede conectar la API al proveedor de envío que ya uso?

Sí, el servicio de integración la conecta con el proveedor de envío que usted elija y la prueba con sus datos reales de facturas.

### ¿Qué hace la API si a un XML le faltan datos de dirección obligatorios en XRechnung?

Marca la regla correspondiente y la explica, por ejemplo BR-DE-3 si falta la ciudad del vendedor o BR-DE-9 si falta el código postal del comprador, errores sembrados E24 y E25.

### ¿Por qué falla la validación si el IVA total no coincide con el desglose?

Porque el IVA total debe ser la suma de los importes del desglose (BR-CO-14) y el total con IVA debe ser neto más IVA (BR-CO-15); los errores sembrados E05 y E06 prueban ambos.

### ¿La API corrige automáticamente los errores de la factura?

No, informa de cada regla incumplida con su explicación y deja la corrección a usted o a su sistema de cobro, así nada de la factura cambia sin que lo sepa.

### ¿Qué diferencia hay entre un error y un aviso en el resultado de la validación?

Los errores son reglas que hacen no válida la factura; los avisos señalan algo que conviene revisar pero no la invalidan por sí solos, como BR-DE-21 o la comprobación BR-CO-25 en notas de crédito.
