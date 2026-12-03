"""Genera site/: /factur-x-api/ (EN, también en /) y /es/api-factur-x/ (ES, también en /es/). La cabecera «hallmark» es la
prueba técnica presentada como una factura, con las cifras REALES de verificacion/evaluacion.json. Uso: python scripts/build_site.py
(antes: python scripts/evaluar.py)"""
from __future__ import annotations

import html
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from efx.mensajes import explicar  # noqa: E402
from efx.rapidas import DESCRIPCIONES, REGLAS  # noqa: E402

SITE = ROOT / "site"
URL = "https://pp09-api-factur-x.vercel.app"
REPO = "https://github.com/lopezyjeremy321-gif/pp09-api-factur-x"
N14 = "https://n14-integracion-factura-electronica.vercel.app"
MAIL = "jeremy@jeiperdservices.com"
CAL = "https://cal.com/viralclip-studio/15min"
E = html.escape
EV = json.loads((ROOT / "verificacion" / "evaluacion.json").read_text(encoding="utf-8"))

# Calendario: solo «confirmado» si se abrió la fuente oficial (comprobado el 2026-12-02; detalle en DECISIONES.md)
PLAZOS = [
    ("DE", {"en": "Germany", "es": "Alemania"}, {"en": "B2B: receiving e-invoices required since 1 Jan 2025. Issuing: transition ends 31 Dec 2026; from 1 Jan 2027 mandatory if prior-year turnover > EUR 800,000; from 1 Jan 2028 for everyone.",
                                                  "es": "B2B: recibir factura electrónica es obligatorio desde el 1 ene 2025. Emitir: la transición acaba el 31 dic 2026; desde el 1 ene 2027 obligatorio si la facturación del año anterior supera 800.000 €; desde el 1 ene 2028 para todos."},
     "conf", "https://www.gesetze-im-internet.de/ustg_1980/__27.html", {"en": "§27(38) UStG; accepted formats (XRechnung, ZUGFeRD ≥ 2.0.1) still to confirm in the BMF letter (site returned 503).", "es": "§27(38) UStG; los formatos aceptados (XRechnung, ZUGFeRD ≥ 2.0.1) quedan a confirmar en la carta del BMF (la web dio 503)."}),
    ("FR", {"en": "France", "es": "Francia"}, {"en": "All businesses must receive e-invoices from 1 Sep 2026; large and mid-size companies issue from 1 Sep 2026; SMEs and micro-businesses from 1 Sep 2027, through an approved platform (plateforme agréée).",
                                                "es": "Todas las empresas deben recibir factura electrónica desde el 1 sep 2026; grandes y medianas emiten desde el 1 sep 2026; pymes y micro desde el 1 sep 2027, a través de una plataforma autorizada (plateforme agréée)."},
     "conf", "https://www.impots.gouv.fr/professionnel/je-decouvre-la-facturation-electronique", {"en": "Formats named: UBL, CII or mixed; Factur-X by name still to confirm.", "es": "Formatos citados: UBL, CII o mixto; Factur-X por su nombre, a confirmar."}),
    ("ES", {"en": "Spain (Verifactu)", "es": "España (Verifactu)"}, {"en": "Verifactu postponed: systems must be adapted before 6 Oct 2028 (Royal Decree-law 43/2026, BOE 25 Nov 2026), pending validation by Congress.",
                                                                    "es": "Verifactu aplazado: los sistemas deben adaptarse antes del 6 oct 2028 (Real Decreto-ley 43/2026, BOE 25 nov 2026), pendiente de convalidación en el Congreso."},
     "conf", "https://sede.agenciatributaria.gob.es/Sede/iva/sistemas-informaticos-facturacion-verifactu/nota-informativa-ampliacion-plazo-adaptacion-facturacion.html", {"en": "Out of scope here: it is a separate Spanish system, not Factur-X/XRechnung.", "es": "Fuera de alcance aquí: es un sistema español distinto, no Factur-X/XRechnung."}),
    ("BE", {"en": "Belgium", "es": "Bélgica"}, {"en": "B2B e-invoicing mandatory for VAT-registered Belgian businesses since 1 Jan 2026.", "es": "Factura electrónica B2B obligatoria para empresas belgas con IVA desde el 1 ene 2026."},
     "conf", "https://efacture.belgium.be/fr", {"en": "Peppol as mandatory channel: to confirm.", "es": "Peppol como canal obligatorio: a confirmar."}),
    ("EU", {"en": "EU (ViDA)", "es": "UE (ViDA)"}, {"en": "Digital reporting based on e-invoicing for cross-border B2B transactions from 1 Jul 2030.", "es": "Información digital basada en factura electrónica para operaciones B2B transfronterizas desde el 1 jul 2030."},
     "conf", "https://taxation-customs.ec.europa.eu/taxation/vat/vat-digital-age-vida_en", {"en": "Confirmed on the Commission site; EUR-Lex text not opened.", "es": "Confirmado en la web de la Comisión; el texto de EUR-Lex no se pudo abrir."}),
]

T = {
    "en": {"path": "/factur-x-api/", "other": "/es/api-factur-x/", "ol": "Español", "lang_o": "es",
           "title": "Factur-X & XRechnung API for developers · validated with the official rules",
           "desc": "Open-source Python API to generate, validate and convert EN 16931 e-invoices (Factur-X / ZUGFeRD, XRechnung CII and UBL) with the official CEN and KoSIT validation artefacts. Real test results published.",
           "skip": "Skip to content", "tag": "P9 · e-invoicing API", "kicker": "For SaaS teams invoicing customers in Germany and France",
           "h1": "Send Factur-X and XRechnung invoices without learning 200 pages of XML rules.",
           "hero": "A small Python API: you POST your invoice as JSON, it returns a valid XRechnung XML or a Factur-X PDF/A-3. Every document is checked with the same official schemas and Schematron rules that public validators use, and errors come back in plain English or Spanish.",
           "cta": "Try the checker", "cta2": "See the API", "cta3": "Hire me to integrate it",
           "sheet_t": "Test report", "sheet_s": "run {fecha} · real numbers",
           "l1": "Official CEN + KoSIT example invoices accepted", "l1s": "EN 16931 1.3.17 examples and XRechnung 3.0.2 test suite",
           "l2": "Seeded errors caught with the right rule", "l2s": "{o} with the official artefacts alone; 2 need extra checks (see below)",
           "l3": "Conversions CII ↔ UBL, valid and lossless", "l3s": "round trip byte-identical on the 6 demo invoices",
           "l4": "Factur-X PDFs passing veraPDF PDF/A-3b", "l4s": "embedded XML identical and valid",
           "l5": "Average validation time", "l5s": "XSD + EN 16931 + XRechnung Schematron, per invoice",
           "tot": "Verdict", "tot_v": "all checks passed", "tot_x": "see failures below", "sello": "FICTITIOUS DATA",
           "why_h": "Why now: deadlines, and how sure we are", "why_p": "Dates are only marked “confirmed” when the official source was opened on 2 Dec 2026. This is not legal or tax advice.",
           "th": ["Country", "What applies", "Status", "Note"], "conf": "confirmed", "pend": "to confirm", "src": "official source",
           "try_h": "Check an invoice in your browser", "try_p": "20 EN 16931 / XRechnung rules (mandatory fields and arithmetic) run in this page. Your file is not uploaded. The full official validation (XSD + all Schematron rules) runs in the API.",
           "rv_m": "Sample invoice (fictitious)", "rv_f": "…or your own XML (CII or UBL)", "rv_b": "Check", "rv_vacio": "Pick a sample or your own file and press Check.", "rv_n": "Samples marked ✗ contain one seeded error.",
           "rv_g": {"validas": "Valid samples", "invalidas": "Samples with a seeded error"},
           "txt": {"falla1": "1 quick rule fails", "fallan": "{n} quick rules fail", "todo_ok": "All {n} quick rules pass", "no_leida": "Could not read the file:", "malformado": "the XML is not well-formed.",
                   "doctype": "DOCTYPE/ENTITY declarations are rejected for security.", "oficial": "Official validation (API, precomputed):", "oficial_ok": "valid, 0 errors.", "oficial_ko": "invalid — {r}."},
           "api_h": "The API", "api_p": "FastAPI, stateless: nothing is stored. Send the document as the raw request body.",
           "ep": [("POST", "/v1/validate", "XML (CII/UBL) or Factur-X PDF → verdict, failed rules with official text and plain-language explanation (lang=en|es)."),
                  ("POST", "/v1/invoices/xml?syntax=cii|ubl", "Invoice JSON → XRechnung or EN 16931 XML, validated before it is returned."),
                  ("POST", "/v1/invoices/facturx?lang=en|es|de|fr", "Invoice JSON → Factur-X PDF/A-3 with the CII XML embedded."),
                  ("POST", "/v1/convert?to=cii|ubl", "CII ↔ UBL. Returns 422 instead of silently dropping fields the common model does not cover."),
                  ("POST", "/v1/extract", "Factur-X / ZUGFeRD PDF → embedded XML."), ("GET", "/v1/health", "Versions of the official artefacts in use.")],
           "ep_th": ["Method", "Route", "What it does"],
           "res_h": "Full results", "res_p": "Generated by scripts/evaluar.py and published as is in verificacion/evaluacion.json.",
           "sem_h": "The 30 seeded errors", "sem_th": ["#", "Seeded error", "Expected rule", "Rules raised", "Caught"],
           "conv_h": "Conversions on the official corpus", "conv_p": "The official examples are built to exercise almost every field of EN 16931. The common model covers the fields a typical SaaS invoice uses, so on that corpus the converter converted {c} and refused {r} with an explicit list of unsupported fields. Wrong conversions: {m}. Refusing is deliberate: a converter that silently drops a purchase-order reference or an allowance produces an invoice that validates but is wrong.",
           "fx_h": "Factur-X PDFs", "fx_th": ["File", "Profile", "PDF/A-3b (veraPDF)", "Embedded XML identical", "Embedded XML valid"],
           "dl_h": "Download the samples", "dl_p": "All companies, numbers and bank details are fictitious and marked “(demo)”.",
           "no_h": "What this is not", "no": ["Not an officially approved product, an approved platform (France) or a Peppol access point: it produces and checks documents; transmission goes through a provider you choose.",
                                                "Not tax advice: which VAT category applies to your sale is for you and your tax adviser.",
                                                "No Verifactu module: Spain postponed it to Oct 2028 and it is a different system.",
                                                "Credit notes, allowances/charges and several other EN 16931 groups are not in the common model yet: the API says so instead of guessing."],
           "lic_h": "Licences", "lic": [("Code in this repository", "MIT"), ("EN 16931 validation artefacts and examples (CEN/TC 434 via ConnectingEurope)", "EUPL-1.2"),
                                       ("XRechnung Schematron, test suite and validator configuration (KoSIT)", "Apache-2.0"), ("UBL 2.1 schemas (OASIS) and CII D16B schemas (UN/CEFACT)", "as published by OASIS and UN/CEFACT"),
                                       ("factur-x library (Akretion)", "BSD"), ("Saxon-HE via saxonche", "MPL-2.0"), ("pikepdf and its sRGB profile", "MPL-2.0 / zlib"), ("ReportLab, lxml", "BSD"),
                                       ("Commissioner, Spline Sans Mono fonts", "OFL-1.1")],
           "hire_h": "Need it in your product?", "hire_p": "I integrate this into your billing flow (Stripe, your ERP or your own code), with tests on your real invoice data and a transmission provider of your choice.",
           "hire_l": "Integration service", "foot": "Jeremy López · Jeiperd Solutions · Dominican Republic (UTC-4)"},
    "es": {"path": "/es/api-factur-x/", "other": "/factur-x-api/", "ol": "English", "lang_o": "en",
           "title": "API Factur-X y XRechnung para desarrolladores · validada con las reglas oficiales",
           "desc": "API abierta en Python para generar, validar y convertir facturas electrónicas EN 16931 (Factur-X / ZUGFeRD, XRechnung CII y UBL) con los artefactos oficiales de validación de CEN y KoSIT. Resultados reales publicados.",
           "skip": "Saltar al contenido", "tag": "P9 · API de factura electrónica", "kicker": "Para equipos SaaS que facturan a clientes en Alemania y Francia",
           "h1": "Emita facturas Factur-X y XRechnung sin aprenderse 200 páginas de reglas XML.",
           "hero": "Una API pequeña en Python: envía la factura en JSON y devuelve un XML XRechnung válido o un PDF/A-3 Factur-X. Cada documento se comprueba con los mismos esquemas y reglas Schematron oficiales que usan los validadores públicos, y los errores vuelven explicados en español o inglés.",
           "cta": "Pruebe el revisor", "cta2": "Ver la API", "cta3": "Contrátame para integrarla",
           "sheet_t": "Informe de pruebas", "sheet_s": "ejecutado el {fecha} · cifras reales",
           "l1": "Facturas de ejemplo oficiales de CEN y KoSIT aceptadas", "l1s": "ejemplos EN 16931 1.3.17 y test suite XRechnung 3.0.2",
           "l2": "Errores sembrados detectados con la regla correcta", "l2s": "{o} solo con los artefactos oficiales; 2 necesitan comprobaciones extra (ver abajo)",
           "l3": "Conversiones CII ↔ UBL válidas y sin pérdida", "l3s": "ida y vuelta idéntica byte a byte en las 6 facturas demo",
           "l4": "PDF Factur-X que pasan veraPDF PDF/A-3b", "l4s": "XML incrustado idéntico y válido",
           "l5": "Tiempo medio de validación", "l5s": "XSD + Schematron EN 16931 + XRechnung, por factura",
           "tot": "Veredicto", "tot_v": "todas las pruebas pasan", "tot_x": "vea los fallos abajo", "sello": "DATOS FICTICIOS",
           "why_h": "Por qué ahora: plazos, y cuánto los hemos comprobado", "why_p": "Una fecha solo figura como «confirmada» si se abrió la fuente oficial el 2 dic 2026. No es asesoría legal ni fiscal.",
           "th": ["País", "Qué aplica", "Estado", "Nota"], "conf": "confirmado", "pend": "a confirmar", "src": "fuente oficial",
           "try_h": "Revise una factura en su navegador", "try_p": "20 reglas EN 16931 / XRechnung (campos obligatorios y aritmética) se ejecutan en esta página. Su archivo no se sube a ningún sitio. La validación oficial completa (XSD + todas las reglas Schematron) se hace en la API.",
           "rv_m": "Factura de muestra (ficticia)", "rv_f": "…o su propio XML (CII o UBL)", "rv_b": "Revisar", "rv_vacio": "Elija una muestra o su propio archivo y pulse Revisar.", "rv_n": "Las muestras marcadas con ✗ llevan un error sembrado.",
           "rv_g": {"validas": "Muestras válidas", "invalidas": "Muestras con un error sembrado"},
           "txt": {"falla1": "Falla 1 regla rápida", "fallan": "Fallan {n} reglas rápidas", "todo_ok": "Las {n} reglas rápidas se cumplen", "no_leida": "No se pudo leer el archivo:", "malformado": "el XML no está bien formado.",
                   "doctype": "Las declaraciones DOCTYPE/ENTITY se rechazan por seguridad.", "oficial": "Validación oficial (API, precalculada):", "oficial_ok": "válida, 0 errores.", "oficial_ko": "no válida — {r}."},
           "api_h": "La API", "api_p": "FastAPI, sin estado: no guarda nada. El documento va tal cual en el cuerpo de la petición.",
           "ep": [("POST", "/v1/validate", "XML (CII/UBL) o PDF Factur-X → veredicto, reglas que fallan con el texto oficial y una explicación llana (lang=en|es)."),
                  ("POST", "/v1/invoices/xml?syntax=cii|ubl", "JSON de la factura → XML XRechnung o EN 16931, validado antes de devolverlo."),
                  ("POST", "/v1/invoices/facturx?lang=en|es|de|fr", "JSON de la factura → PDF/A-3 Factur-X con el XML CII incrustado."),
                  ("POST", "/v1/convert?to=cii|ubl", "CII ↔ UBL. Devuelve 422 en lugar de descartar en silencio campos que el modelo común no cubre."),
                  ("POST", "/v1/extract", "PDF Factur-X / ZUGFeRD → XML incrustado."), ("GET", "/v1/health", "Versiones de los artefactos oficiales en uso.")],
           "ep_th": ["Método", "Ruta", "Qué hace"],
           "res_h": "Resultados completos", "res_p": "Los genera scripts/evaluar.py y se publican tal cual en verificacion/evaluacion.json.",
           "sem_h": "Los 30 errores sembrados", "sem_th": ["#", "Error sembrado", "Regla esperada", "Reglas que saltan", "Detectado"],
           "conv_h": "Conversiones sobre el corpus oficial", "conv_p": "Los ejemplos oficiales están hechos para usar casi todos los campos de EN 16931. El modelo común cubre los que usa una factura SaaS típica, así que en ese corpus el convertidor convirtió {c} y rechazó {r} con la lista explícita de campos no cubiertos. Conversiones erróneas: {m}. Rechazar es a propósito: un convertidor que descarta en silencio una referencia de pedido o un descuento produce una factura que valida pero está mal.",
           "fx_h": "PDF Factur-X", "fx_th": ["Archivo", "Perfil", "PDF/A-3b (veraPDF)", "XML incrustado idéntico", "XML incrustado válido"],
           "dl_h": "Descargue las muestras", "dl_p": "Todas las empresas, números y datos bancarios son ficticios y llevan «(demo)».",
           "no_h": "Lo que no es", "no": ["No es un producto homologado, ni una plataforma autorizada (Francia), ni un punto de acceso Peppol: genera y comprueba documentos; el envío va por el proveedor que usted elija.",
                                           "No es asesoría fiscal: qué categoría de IVA corresponde a su venta lo decide usted con su asesor.",
                                           "Sin módulo Verifactu: España lo aplazó a oct 2028 y es otro sistema.",
                                           "Las notas de crédito, descuentos/cargos y otros grupos de EN 16931 aún no están en el modelo común: la API lo dice en lugar de adivinar."],
           "lic_h": "Licencias", "lic": [("Código de este repositorio", "MIT"), ("Artefactos de validación y ejemplos EN 16931 (CEN/TC 434 vía ConnectingEurope)", "EUPL-1.2"),
                                        ("Schematron, test suite y configuración del validador XRechnung (KoSIT)", "Apache-2.0"), ("Esquemas UBL 2.1 (OASIS) y CII D16B (UN/CEFACT)", "según los publican OASIS y UN/CEFACT"),
                                        ("Librería factur-x (Akretion)", "BSD"), ("Saxon-HE vía saxonche", "MPL-2.0"), ("pikepdf y su perfil sRGB", "MPL-2.0 / zlib"), ("ReportLab, lxml", "BSD"),
                                        ("Fuentes Commissioner y Spline Sans Mono", "OFL-1.1")],
           "hire_h": "¿Lo necesita en su producto?", "hire_p": "Lo integro en su flujo de facturación (Stripe, su ERP o su propio código), con pruebas sobre sus datos reales y el proveedor de envío que usted elija.",
           "hire_l": "Servicio de integración", "foot": "Jeremy López · Jeiperd Solutions · República Dominicana (UTC-4)"},
}


def head(lang, t):
    return f"""<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(t["title"])}</title><meta name="description" content="{E(t["desc"])}"><link rel="canonical" href="{URL}{t["path"]}">
<link rel="alternate" hreflang="en" href="{URL}/factur-x-api/"><link rel="alternate" hreflang="es" href="{URL}/es/api-factur-x/">
<meta property="og:title" content="{E(t["title"])}"><meta property="og:description" content="{E(t["desc"])}"><meta property="og:image" content="{URL}/og.png">
<meta name="theme-color" content="#0f4c45"><link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="stylesheet" href="/site.css">"""


def hoja(lang, t) -> str:
    c, s, v, f = EV["corpus_oficial"], EV["errores_sembrados"], EV["conversiones"]["muestras"], EV["factur_x"]
    filas = [(t["l1"], t["l1s"], f'{c["validas"]}/{c["total"]}'), (t["l2"], t["l2s"].format(o=s["regla_correcta_solo_oficial"]), f'{s["regla_correcta"]}/{s["total"]}'),
             (t["l3"], t["l3s"], f'{v["correctas"]}/{v["total"]}'), (t["l4"], t["l4s"], f'{f["pdfa3b_pass"]}/{f["total"]}'),
             (t["l5"], t["l5s"], f'{c["segundos_por_factura_media"]:.3f} s'.replace(".", ",") if lang == "es" else f'{c["segundos_por_factura_media"]:.3f} s')]
    todo = c["validas"] == c["total"] and s["regla_correcta"] == s["total"] and v["correctas"] == v["total"] and f["pdfa3b_pass"] == f["total"] and EV["api"]["todo_ok"]
    tr = "".join(f'<tr><td>{E(a)}<span class="sub">{E(b)}</span></td><td class="n">{E(n)}</td></tr>' for a, b, n in filas)
    return f"""<div class="sheet" role="group" aria-label="{E(t["sheet_t"])}"><div class="sheet-h"><strong>{t["sheet_t"]}</strong><span>{E(t["sheet_s"].format(fecha=EV["fecha"]))}</span></div>
<table><tbody>{tr}<tr class="total"><td>{t["tot"]}</td><td class="n">{t["tot_v"] if todo else t["tot_x"]}</td></tr></tbody></table><span class="sello" aria-hidden="true">{t["sello"]}</span></div>"""


def muestras(lang):
    """Lista para el revisor: las 12 válidas y las 30 con error, con el resultado oficial precalculado."""
    out = [{"archivo": f"xml/{d['archivo']}", "grupo": "validas", "etiqueta": d["archivo"], "oficial": {"valida": d["valida"], "reglas": d["errores"]}}
           for d in EV["muestras_validas"]["detalle"]]
    out += [{"archivo": f"invalidas/{d['id']}.{d['sintaxis']}.xml", "grupo": "invalidas", "etiqueta": f"✗ {d['id']} · {d['error_' + lang]}",
             "oficial": {"valida": not d["rechazada"], "reglas": d["reglas"]}} for d in EV["errores_sembrados"]["detalle"]]
    return out


def page(lang: str) -> str:
    t, es = T[lang], lang == "es"
    ms = muestras(lang)
    opciones = "".join(f'<optgroup label="{E(t["rv_g"][g])}">' + "".join(f'<option value="{E(m["archivo"])}">{E(m["etiqueta"])}</option>' for m in ms if m["grupo"] == g) + "</optgroup>"
                       for g in ("validas", "invalidas"))
    datos = {"muestras": ms, "textos": t["txt"], "explicaciones": {r: explicar(r, lang) for r in REGLAS},
             "descripciones": {r: DESCRIPCIONES[r][0 if lang == "es" else 1] for r in REGLAS}}
    plazos = "".join(f'<tr><th scope="row">{E(p[1][lang])}</th><td>{E(p[2][lang])}</td><td><span class="estado {p[3]}">{t[p[3]]}</span></td>'
                     f'<td>{E(p[5][lang])} <a href="{E(p[4])}">{t["src"]}</a></td></tr>' for p in PLAZOS)
    eps = "".join(f"<tr><td><code>{m}</code></td><td><code>{E(r)}</code></td><td>{E(d)}</td></tr>" for m, r, d in t["ep"])
    sem = "".join(f'<tr><td>{d["id"]}</td><td>{E(d["error_" + lang])} <span class="mono">({d["sintaxis"].upper()})</span></td><td><code>{E(" / ".join(d["esperado"]))}</code></td>'
                  f'<td><code>{E(", ".join(d["reglas"][:4]))}</code></td><td class="{"ok-t" if d["regla_esperada_detectada"] else "ko-t"}">{"✓" if d["regla_esperada_detectada"] else "✗"}'
                  f'{"" if d["detectada_solo_con_artefactos_oficiales"] else " *"}</td></tr>' for d in EV["errores_sembrados"]["detalle"])
    nota_sem = ("* Detectado por una comprobación propia, no por los artefactos oficiales: BR-CO-25 está en la norma pero no en el Schematron oficial 1.3.17, y un identificador de XRechnung 2.0 solo da un aviso oficial (BR-DE-21) aunque el validador de KoSIT no lo aceptaría."
                if es else "* Caught by an extra check, not by the official artefacts: BR-CO-25 is in the standard but not in the official Schematron 1.3.17, and an XRechnung 2.0 identifier only raises an official warning (BR-DE-21) although the KoSIT validator would not accept it.")
    cc = EV["conversiones"]["corpus_oficial"]
    si, no_ = ("sí", "no") if es else ("yes", "no")
    fx = "".join(f'<tr><td><a href="/muestras/pdf/{E(p["archivo"])}">{E(p["archivo"])}</a></td><td>{p["perfil"]}</td><td class="{"ok-t" if p["verapdf_pdfa_3b"] else "ko-t"}">{"PASS" if p["verapdf_pdfa_3b"] else "FAIL"}</td>'
                 f'<td>{si if p["xml_extraido_identico"] else no_}</td><td>{si if p["xml_extraido_valido"] else no_}</td></tr>' for p in EV["factur_x"]["detalle"])
    dl = "".join(f'<li><a href="/muestras/pdf/{E(p["archivo"])}">{E(p["archivo"])}</a> · <a href="/muestras/xml/{E(p["archivo"][:-4])}.cii.xml">CII</a> · <a href="/muestras/xml/{E(p["archivo"][:-4])}.ubl.xml">UBL</a> · <a href="/muestras/json/{E(p["archivo"][:-4])}.json">JSON</a></li>'
                 for p in EV["factur_x"]["detalle"])
    lic = "".join(f"<tr><td>{E(a)}</td><td>{E(b)}</td></tr>" for a, b in t["lic"])
    curl = """curl -s -X POST "http://127.0.0.1:4611/v1/invoices/xml?syntax=ubl" \\
  -H "Content-Type: application/json" --data-binary @muestras/json/02-nubeflow-saas-de.json > invoice.xml

curl -s -X POST "http://127.0.0.1:4611/v1/validate?lang=""" + lang + """" --data-binary @invoice.xml
{"valida": true, "formato": "XRechnung UBL", "errores": [], "avisos": [], ...}"""
    ld = {"@context": "https://schema.org", "@type": "SoftwareSourceCode", "name": t["title"], "description": t["desc"], "codeRepository": REPO, "programmingLanguage": "Python",
          "license": "https://opensource.org/licenses/MIT", "author": {"@type": "Person", "name": "Jeremy López"}}
    return head(lang, t) + f"""<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script></head>
<body><a class="skip" href="#main">{t["skip"]}</a>
<header class="hallmark"><div class="bar"><span>{t["tag"]}</span><a href="{t["other"]}" hreflang="{t["lang_o"]}" lang="{t["lang_o"]}">{t["ol"]}</a></div>
<div class="hero"><div><p class="kicker">{E(t["kicker"])}</p><h1>{E(t["h1"])}</h1><p>{E(t["hero"])}</p>
<p class="acciones"><a class="cta" href="#revisar">{t["cta"]}</a><a class="cta sec" href="#api">{t["cta2"]}</a></p></div>{hoja(lang, t)}</div></header>
<main id="main" class="wrap">
<section aria-labelledby="h-why"><h2 id="h-why">{t["why_h"]}</h2><p class="lead">{E(t["why_p"])}</p>
<div class="scroll"><table class="tabla"><thead><tr>{"".join(f'<th scope="col">{x}</th>' for x in t["th"])}</tr></thead><tbody>{plazos}</tbody></table></div></section>
<section id="revisar" aria-labelledby="h-try"><h2 id="h-try">{t["try_h"]}</h2><p class="lead">{E(t["try_p"])}</p>
<div class="revisor"><form id="revisor" class="form-rv"><label for="rv-muestra">{t["rv_m"]}</label><select id="rv-muestra">{opciones}</select>
<label for="rv-archivo">{t["rv_f"]}</label><input id="rv-archivo" type="file" accept=".xml,application/xml,text/xml"><p class="nota">{E(t["rv_n"])}</p>
<button class="cta" type="submit">{t["rv_b"]}</button></form><div id="rv-salida" class="rv-salida" aria-live="polite"><p class="rv-meta">{t["rv_vacio"]}</p></div></div>
<script type="application/json" id="datos-revisor">{json.dumps(datos, ensure_ascii=False).replace("</", "<\\/")}</script></section>
<section id="api" aria-labelledby="h-api"><h2 id="h-api">{t["api_h"]}</h2><p class="lead">{E(t["api_p"])}</p>
<div class="scroll"><table class="tabla"><thead><tr>{"".join(f'<th scope="col">{x}</th>' for x in t["ep_th"])}</tr></thead><tbody>{eps}</tbody></table></div>
<pre><code>{E(curl)}</code></pre><p><a href="{REPO}">{REPO}</a></p></section>
<section aria-labelledby="h-res"><h2 id="h-res">{t["res_h"]}</h2><p class="lead">{E(t["res_p"])} <a href="{REPO}/blob/main/verificacion/evaluacion.json">evaluacion.json</a></p>
<h3>{t["sem_h"]}</h3><div class="scroll"><table class="tabla"><thead><tr>{"".join(f'<th scope="col">{x}</th>' for x in t["sem_th"])}</tr></thead><tbody>{sem}</tbody></table></div>
<p class="aviso">{E(nota_sem)}</p>
<h3>{t["conv_h"]}</h3><p>{E(t["conv_p"].format(c=cc["convertidas_validas_sin_perdida"], r=cc["rechazadas_explicitamente"], m=cc["convertidas_mal"]))}</p>
<h3>{t["fx_h"]}</h3><div class="scroll"><table class="tabla"><thead><tr>{"".join(f'<th scope="col">{x}</th>' for x in t["fx_th"])}</tr></thead><tbody>{fx}</tbody></table></div></section>
<section aria-labelledby="h-dl"><h2 id="h-dl">{t["dl_h"]}</h2><p class="lead">{E(t["dl_p"])}</p><ul>{dl}</ul></section>
<section aria-labelledby="h-no"><h2 id="h-no">{t["no_h"]}</h2><ul class="no">{"".join(f"<li>{E(x)}</li>" for x in t["no"])}</ul></section>
<section aria-labelledby="h-lic"><h2 id="h-lic">{t["lic_h"]}</h2><div class="scroll"><table class="tabla"><tbody>{lic}</tbody></table></div></section>
<section id="contacto" aria-labelledby="h-hire"><h2 id="h-hire">{t["hire_h"]}</h2><p class="lead">{E(t["hire_p"])}</p>
<p class="acciones"><a class="cta" href="{N14}{"/es/factura-electronica/" if es else "/e-invoicing/"}">{t["hire_l"]}</a> <a class="cta sec" href="{CAL}">{"Agenda 15 minutos" if es else "Book 15 minutes"}</a></p>
<p><a href="mailto:{MAIL}">{MAIL}</a></p></section>
</main><footer class="wrap"><p>{t["foot"]} · <a href="{REPO}">GitHub</a></p></footer><script src="/rapidas.js"></script></body></html>"""


def main():
    if SITE.exists():
        shutil.rmtree(SITE)
    for d in ("es/api-factur-x", "factur-x-api"):
        (SITE / d).mkdir(parents=True, exist_ok=True)
    shutil.copytree(ROOT / "web" / "fonts", SITE / "fonts")
    for f in ("site.css", "rapidas.js", "favicon.svg", "vercel.json"):
        shutil.copy(ROOT / "web" / f, SITE / f)
    if (ROOT / "web" / "og.png").exists():
        shutil.copy(ROOT / "web" / "og.png", SITE / "og.png")
    for d in ("xml", "pdf", "invalidas", "json"):
        shutil.copytree(ROOT / "muestras" / d, SITE / "muestras" / d)
    for lang, rutas in (("en", ("", "factur-x-api")), ("es", ("es", "es/api-factur-x"))):
        for r in rutas:
            (SITE / r / "index.html").write_text(page(lang), encoding="utf-8")
    (SITE / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {URL}/sitemap.xml\n", encoding="utf-8")
    (SITE / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                                      + "".join(f"<url><loc>{URL}{p}</loc></url>" for p in ("/factur-x-api/", "/es/api-factur-x/")) + "</urlset>\n", encoding="utf-8")
    print("site/ listo:", sum(1 for _ in SITE.rglob("*") if _.is_file()), "archivos")


if __name__ == "__main__":
    main()
    import seo  # SEO: og/twitter/JSON-LD que falten (scripts/seo.py)
    print("SEO completado en", seo.completar(ROOT), "páginas")
