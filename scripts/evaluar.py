"""Prueba técnica completa de efx. Genera las muestras y mide, con los artefactos oficiales:
  1. las 6 facturas ficticias en CII y UBL (12 XML) -> deben ser válidas;
  2. 30 errores sembrados -> cada uno debe dar «no válida» y la regla esperada;
  3. el corpus oficial (ejemplos EN 16931 de CEN + test suite XRechnung de KoSIT) -> todos deben ser válidos;
  4. conversiones CII <-> UBL: salida válida y sin pérdida de datos (ida y vuelta idéntica); en el corpus oficial, cuántas
     se convierten y cuántas se rechazan explícitamente por usar campos que el modelo no cubre;
  5. Factur-X: 6 PDF -> veraPDF PDF/A-3b, XML extraído idéntico y válido;
  6. la API real (uvicorn en el puerto 4611) con peticiones HTTP.
Salida: verificacion/evaluacion.json y muestras/. Uso: python scripts/evaluar.py"""
from __future__ import annotations

import glob
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import efx  # noqa: E402
from efx import pdf as pdfmod  # noqa: E402
from efx.sembrar import CASOS, aplicar  # noqa: E402
from efx.validar import VERSIONES, reglas, validar  # noqa: E402

VERAPDF = os.environ.get("VERAPDF", r"D:\ClaudeBrain\apps\verapdf\verapdf.bat")
PUERTO = 4611
M = ROOT / "muestras"
IDIOMA = {"DE": "de", "FR": "fr", "ES": "es"}


def muestras_json():
    out = {}
    for p in sorted((M / "json").glob("*.json")):
        out[p.stem] = efx.desde_dict(json.loads(p.read_text(encoding="utf-8")))
    return out


def main():
    t0 = time.time()
    res = {"fecha": time.strftime("%Y-%m-%d"), "artefactos": VERSIONES}
    for d in ("xml", "pdf", "invalidas"):
        (M / d).mkdir(parents=True, exist_ok=True)
    fs = muestras_json()

    # 1) facturas ficticias
    validas = []
    for nombre, f in fs.items():
        for s in ("cii", "ubl"):
            xml = efx.a_xml(f, s)
            (M / "xml" / f"{nombre}.{s}.xml").write_bytes(xml)
            r = validar(xml)
            validas.append({"archivo": f"{nombre}.{s}.xml", "perfil": f.perfil, "formato": r["formato"], "valida": r["valida"],
                            "errores": sorted(reglas(r)), "avisos": len(r["avisos"])})
    res["muestras_validas"] = {"total": len(validas), "validas": sum(v["valida"] for v in validas), "detalle": validas}

    # 2) errores sembrados
    base = {k[:2]: v for k, v in fs.items()}
    sembrados = []
    for c in CASOS:
        xml = aplicar(efx.a_xml(base[c[1]], c[2]), c)
        (M / "invalidas" / f"{c[0]}.{c[2]}.xml").write_bytes(xml)
        r = validar(xml)
        rs = reglas(r)
        oficial = {x["regla"] for x in r["errores"] if not x["fuente"].startswith("efx")}
        sembrados.append({"id": c[0], "muestra": c[1], "sintaxis": c[2], "error_es": c[3], "error_en": c[4], "esperado": c[8],
                          "rechazada": not r["valida"], "regla_esperada_detectada": bool(rs & set(c[8])),
                          "detectada_solo_con_artefactos_oficiales": bool(oficial & set(c[8])), "reglas": sorted(rs)})
    res["errores_sembrados"] = {"total": len(sembrados), "rechazadas": sum(s["rechazada"] for s in sembrados),
                                "regla_correcta": sum(s["regla_esperada_detectada"] for s in sembrados),
                                "regla_correcta_solo_oficial": sum(s["detectada_solo_con_artefactos_oficiales"] for s in sembrados), "detalle": sembrados}

    # 3) corpus oficial
    corpus = []
    tiempos = []
    for p in sorted(glob.glob(str(ROOT / "oficial" / "ejemplos" / "*" / "*"))):
        x = Path(p).read_bytes()
        t = time.perf_counter()
        r = validar(x)
        tiempos.append(time.perf_counter() - t)
        conv = {}
        try:
            f = efx.leer(x)
            for s in ("cii", "ubl"):
                out = efx.a_xml(f, s)
                conv[s] = validar(out)["valida"] and efx.leer(out).a_dict() == f.a_dict()
            conv["estado"] = "convertida" if all(conv.values()) else "MAL"
        except efx.NoSoportado as e:
            conv = {"estado": "rechazada_explicitamente", "motivo": str(e).split(": ", 1)[-1]}
        except ValueError as e:
            conv = {"estado": "rechazada_explicitamente", "motivo": str(e)}
        corpus.append({"archivo": "/".join(Path(p).parts[-2:]), "formato": r["formato"], "valida": r["valida"], "errores": sorted(reglas(r)), "conversion": conv})
    res["corpus_oficial"] = {"total": len(corpus), "validas": sum(c["valida"] for c in corpus),
                             "fuentes": {"en16931-cii": "ConnectingEurope/eInvoicing-EN16931 validation-1.3.17 (EUPL-1.2)",
                                         "en16931-ubl": "ConnectingEurope/eInvoicing-EN16931 validation-1.3.17 (EUPL-1.2)",
                                         "xrechnung-testsuite": "itplr-kosit/xrechnung-testsuite v2026-08-31, instances/standard (Apache-2.0)"},
                             "segundos_por_factura_media": round(sum(tiempos) / len(tiempos), 4), "detalle": corpus}

    # 4) conversiones
    conversiones = []
    for nombre, f in fs.items():
        for de, a in (("cii", "ubl"), ("ubl", "cii")):
            origen = efx.a_xml(f, de)
            out = efx.convertir(origen, a)
            vuelta = efx.convertir(out, de)
            conversiones.append({"muestra": nombre, "de": de, "a": a, "salida_valida": validar(out)["valida"],
                                 "sin_perdida": efx.leer(out).a_dict() == f.a_dict(), "ida_y_vuelta_identica": vuelta == origen})
    est = [c["conversion"]["estado"] for c in corpus]
    res["conversiones"] = {"muestras": {"total": len(conversiones), "correctas": sum(c["salida_valida"] and c["sin_perdida"] and c["ida_y_vuelta_identica"] for c in conversiones),
                                        "detalle": conversiones},
                           "corpus_oficial": {"convertidas_validas_sin_perdida": est.count("convertida"), "rechazadas_explicitamente": est.count("rechazada_explicitamente"),
                                              "convertidas_mal": est.count("MAL")}}

    # 5) Factur-X
    pdfs = []
    for nombre, f in fs.items():
        b = pdfmod.factur_x(f, IDIOMA.get(f.vendedor.pais, "en"))
        ruta = M / "pdf" / f"{nombre}.pdf"
        ruta.write_bytes(b)
        extraido = pdfmod.extraer_xml(b)
        pdfs.append({"archivo": ruta.name, "perfil": f.perfil, "bytes": len(b), "xml_extraido_identico": extraido == efx.a_xml(f, "cii"),
                     "xml_extraido_valido": validar(extraido)["valida"], "validacion_api_pdf": validar(pdfmod.extraer_xml(b))["formato"]})
    salida = subprocess.run(["cmd", "/c", VERAPDF, "--flavour", "3b", "--format", "text", *[str(M / "pdf" / p["archivo"]) for p in pdfs]],
                            capture_output=True, text=True, timeout=600)
    for p in pdfs:
        linea = next((l for l in salida.stdout.splitlines() if l.strip().endswith(p["archivo"] + " 3b") or p["archivo"] in l), "")
        p["verapdf_pdfa_3b"] = linea.startswith("PASS")
    res["factur_x"] = {"total": len(pdfs), "pdfa3b_pass": sum(p["verapdf_pdfa_3b"] for p in pdfs),
                       "xml_identico": sum(p["xml_extraido_identico"] for p in pdfs), "xml_valido": sum(p["xml_extraido_valido"] for p in pdfs),
                       "verapdf": "veraPDF 1.30.4, perfil PDF/A-3B", "detalle": pdfs}

    # 6) API real por HTTP
    res["api"] = probar_api(fs)
    res["segundos_total"] = round(time.time() - t0, 1)
    (ROOT / "verificacion").mkdir(exist_ok=True)
    (ROOT / "verificacion" / "evaluacion.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != "detalle"} if isinstance(v, dict) else v for k, v in res.items()}, ensure_ascii=False, indent=1))


def probar_api(fs) -> dict:
    import httpx
    import uvicorn
    from efx.api import app
    srv = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=PUERTO, log_level="warning"))
    hilo = threading.Thread(target=srv.run, daemon=True)
    hilo.start()
    while not srv.started:
        time.sleep(0.1)
    base = f"http://127.0.0.1:{PUERTO}"
    out = {}
    try:
        with httpx.Client(base_url=base, timeout=60) as c:
            out["health"] = c.get("/v1/health").status_code == 200
            ok_xml = (M / "xml" / "01-sonnenblume-stadt.ubl.xml").read_bytes()
            r = c.post("/v1/validate?lang=es", content=ok_xml, headers={"Content-Type": "application/xml"}).json()
            out["validate_valida"] = r["valida"] is True and r["formato"] == "XRechnung UBL"
            r = c.post("/v1/validate?lang=es", content=(M / "invalidas" / "E08.cii.xml").read_bytes()).json()
            out["validate_invalida_con_explicacion_es"] = (not r["valida"]) and any(e["regla"] == "BR-DE-15" and "Leitweg" in e["explicacion"] for e in r["errores"])
            r = c.post("/v1/validate", content=(M / "pdf" / "03-ardoise-boulangerie.pdf").read_bytes()).json()
            out["validate_pdf_facturx"] = r["valida"] is True and r["contenedor"] == "pdf"
            r = c.post("/v1/convert?to=cii", content=ok_xml)
            out["convert_ubl_a_cii"] = r.status_code == 200 and r.headers.get("x-efx-valid") == "true"
            r = c.post("/v1/convert?to=ubl", content=(ROOT / "oficial" / "ejemplos" / "xrechnung-testsuite" / "01.01a-INVOICE_uncefact.xml").read_bytes())
            out["convert_rechaza_lo_no_cubierto_422"] = r.status_code == 422 and r.json()["error"] == "unsupported"
            js = json.loads((M / "json" / "02-nubeflow-saas-de.json").read_text(encoding="utf-8"))
            r = c.post("/v1/invoices/xml?syntax=ubl", json=js)
            out["invoices_xml_xrechnung"] = r.status_code == 200 and b"xrechnung_3.0" in r.content
            r = c.post("/v1/invoices/facturx?lang=es", json=json.loads((M / "json" / "04-villanueva-sonnenblume.json").read_text(encoding="utf-8")))
            out["invoices_facturx_pdf"] = r.status_code == 200 and r.content[:5] == b"%PDF-"
            r2 = c.post("/v1/extract", content=r.content)
            out["extract"] = r2.status_code == 200 and b"TMV-2026-0042" in r2.content
            malo = dict(js, lineas=[])
            out["invoices_rechaza_json_invalido_422"] = c.post("/v1/invoices/xml", json=malo).status_code == 422
            xxe = b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY e SYSTEM "file:///C:/Windows/win.ini">]><x>&e;</x>'
            r = c.post("/v1/validate", content=xxe).json()
            out["rechaza_doctype_xxe"] = (not r["valida"]) and r["errores"][0]["regla"] == "DOCTYPE"
    finally:
        srv.should_exit = True
        hilo.join(timeout=10)
    out["todo_ok"] = all(out.values())
    return out


if __name__ == "__main__":
    main()
