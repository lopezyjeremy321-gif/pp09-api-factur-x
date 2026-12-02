"""Verificación del sitio de P9: axe (WCAG 2.2 AA + buenas prácticas) en EN y ES, claro y oscuro; móvil 390 px sin scroll
horizontal; el revisor usado de verdad (muestra válida, muestra con error, archivo propio subido) y, para las 42 muestras, la
extracción + reglas del navegador comparadas con Python; descargas servidas. Junta todo con verificacion/evaluacion.json en
verificacion/resultados.json (bloque «criterios»). Uso: python scripts/verify_site.py (antes: evaluar.py y build_site.py)"""
import functools
import glob
import json
import re
import subprocess
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from axe_playwright_python.sync_playwright import Axe
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from efx import rapidas  # noqa: E402

TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"]
PAGINAS = ("/factur-x-api/", "/es/api-factur-x/", "/", "/es/")
PUERTO = 4612


class Q(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def guess_type(self, path):
        return "text/javascript" if str(path).endswith(".js") else super().guess_type(path)


def main():
    s = ThreadingHTTPServer(("127.0.0.1", PUERTO), functools.partial(Q, directory=str(ROOT / "site")))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{PUERTO}"
    out = {"axe": {}}
    axe = Axe()
    shots = ROOT / "docs" / "capturas"
    shots.mkdir(parents=True, exist_ok=True)
    errores = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for scheme in ("light", "dark"):
            ctx = b.new_context(color_scheme=scheme, viewport={"width": 1280, "height": 900})
            pg = ctx.new_page()
            for path in PAGINAS[:2]:
                pg.goto(base + path)
                pg.select_option("#rv-muestra", "invalidas/E05.cii.xml")
                pg.click("#revisor button[type=submit]")
                pg.wait_for_selector("#rv-salida[data-resultado]")
                v = axe.run(pg, options={"runOnly": {"type": "tag", "values": TAGS}}).response["violations"]
                out["axe"][f"{path} {scheme}"] = [{"id": x["id"], "n": len(x["nodes"]), "target": x["nodes"][0]["target"]} for x in v]
            pg.goto(base + PAGINAS[0])
            pg.screenshot(path=str(shots / f"pagina-{'oscuro' if scheme == 'dark' else 'claro'}.png"), full_page=(scheme == "light"))
            if scheme == "light":
                pg.screenshot(path=str(ROOT / "web" / "og.png"), clip={"x": 0, "y": 0, "width": 1200, "height": 630})
            ctx.close()

        ctx = b.new_context(viewport={"width": 1280, "height": 900})
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errores.append(str(e)))
        pg.on("console", lambda m: errores.append(m.text) if m.type == "error" else None)
        pg.goto(base + PAGINAS[1])
        uso = {}
        pg.select_option("#rv-muestra", "xml/01-sonnenblume-stadt.ubl.xml")
        pg.click("#revisor button[type=submit]")
        pg.wait_for_selector("#rv-salida[data-resultado]")
        uso["valida"] = {"resultado": pg.get_attribute("#rv-salida", "data-resultado"), "texto": pg.inner_text(".rv-estado"), "oficial": pg.inner_text(".rv-oficial")}
        pg.evaluate("document.getElementById('rv-salida').removeAttribute('data-resultado')")
        pg.select_option("#rv-muestra", "invalidas/E07.cii.xml")
        pg.click("#revisor button[type=submit]")
        pg.wait_for_selector("#rv-salida[data-resultado]")
        uso["con_error"] = {"resultado": pg.get_attribute("#rv-salida", "data-resultado"), "fallos": pg.get_attribute("#rv-salida", "data-fallos"), "oficial": pg.inner_text(".rv-oficial")}
        pg.locator("#revisar").scroll_into_view_if_needed()
        pg.screenshot(path=str(shots / "revisor.png"))
        pg.evaluate("document.getElementById('rv-salida').removeAttribute('data-resultado')")
        pg.set_input_files("#rv-archivo", str(ROOT / "muestras" / "invalidas" / "E26.ubl.xml"))
        pg.click("#revisor button[type=submit]")
        pg.wait_for_selector("#rv-salida[data-resultado]")
        uso["archivo_propio"] = {"resultado": pg.get_attribute("#rv-salida", "data-resultado"), "fallos": pg.get_attribute("#rv-salida", "data-fallos")}
        pg.evaluate("document.getElementById('rv-salida').removeAttribute('data-resultado')")
        pg.set_input_files("#rv-archivo", str(ROOT / "muestras" / "invalidas" / "E29.cii.xml"))
        pg.click("#revisor button[type=submit]")
        pg.wait_for_selector("#rv-salida[data-resultado]")
        uso["xml_danado"] = pg.get_attribute("#rv-salida", "data-resultado")

        # Las 42 muestras: el navegador (DOM + EFX) frente a Python (lxml + efx.rapidas)
        rutas = [str(Path(x).relative_to(ROOT / "muestras")).replace("\\", "/") for x in sorted(glob.glob(str(ROOT / "muestras" / "xml" / "*.xml")) + glob.glob(str(ROOT / "muestras" / "invalidas" / "*.xml")))]
        nav = pg.evaluate("""async (rutas) => { const o = {}; for (const r of rutas) { const t = await (await fetch('/muestras/' + r)).text();
            const d = new DOMParser().parseFromString(t, 'application/xml'); if (d.getElementsByTagName('parsererror').length) { o[r] = 'ERROR'; continue; }
            try { o[r] = EFX.revisar(EFX.extraer(d)); } catch (e) { o[r] = 'ERROR'; } } return o; }""", rutas)
        dif = []
        for r in rutas:
            try:
                py = rapidas.revisar(rapidas.extraer((ROOT / "muestras" / r).read_bytes()))
            except Exception:
                py = "ERROR"
            if py != nav[r]:
                dif.append(r)
        out["navegador_vs_python"] = {"muestras": len(rutas), "diferencias": dif}
        archivos = {}
        for f in ("/muestras/pdf/03-ardoise-boulangerie.pdf", "/muestras/xml/02-nubeflow-saas-de.ubl.xml", "/muestras/json/04-villanueva-sonnenblume.json", "/sitemap.xml", "/og.png"):
            r = pg.request.get(base + f)
            archivos[f] = r.status == 200 and len(r.body()) > 200
        ctx.close()
        m = b.new_context(viewport={"width": 390, "height": 844}, color_scheme="dark")
        pg = m.new_page()
        for path in PAGINAS:
            pg.goto(base + path)
            out[f"movil_sin_scroll_horizontal {path}"] = pg.evaluate("document.documentElement.scrollWidth <= innerWidth")
        pg.goto(base + PAGINAS[1])
        pg.screenshot(path=str(shots / "movil-oscuro.png"))
        b.close()
    s.shutdown()
    out.update({"uso_revisor": uso, "archivos": archivos, "errores_js": errores})
    out["axe_total"] = sum(sum(x["n"] for x in v) for v in out["axe"].values())
    (ROOT / "verificacion" / "sitio.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    pruebas = subprocess.run([sys.executable, "-X", "utf8", "-m", "unittest", "discover", "-s", "tests", "-t", ".", "-v"], cwd=ROOT, capture_output=True, text=True)
    n = re.search(r"Ran (\d+) tests", pruebas.stderr)
    ev = json.loads((ROOT / "verificacion" / "evaluacion.json").read_text(encoding="utf-8"))
    c, sem, conv, fx = ev["corpus_oficial"], ev["errores_sembrados"], ev["conversiones"], ev["factur_x"]
    res = {"fecha": ev["fecha"], "artefactos_oficiales": ev["artefactos"],
           "facturas_de_prueba": {"validas_ficticias": f'{ev["muestras_validas"]["validas"]}/{ev["muestras_validas"]["total"]} detectadas como válidas',
                                  "corpus_oficial": f'{c["validas"]}/{c["total"]} detectadas como válidas', "errores_sembrados": f'{sem["regla_correcta"]}/{sem["total"]} rechazadas con la regla esperada ({sem["regla_correcta_solo_oficial"]} solo con artefactos oficiales)',
                                  "falsos_positivos": (c["total"] - c["validas"]) + (ev["muestras_validas"]["total"] - ev["muestras_validas"]["validas"]),
                                  "segundos_por_factura": c["segundos_por_factura_media"]},
           "conversiones": {"muestras": f'{conv["muestras"]["correctas"]}/{conv["muestras"]["total"]} válidas, sin pérdida e ida y vuelta idéntica', "corpus_oficial": conv["corpus_oficial"]},
           "factur_x": {"pdfa_3b_verapdf": f'{fx["pdfa3b_pass"]}/{fx["total"]}', "xml_incrustado_identico": f'{fx["xml_identico"]}/{fx["total"]}', "xml_incrustado_valido": f'{fx["xml_valido"]}/{fx["total"]}'},
           "api_http": ev["api"], "revisor_navegador": {"uso": uso, "navegador_vs_python": out["navegador_vs_python"]},
           "sitio": {"axe_violaciones_total": out["axe_total"], "paginas_x_modos": len(out["axe"]), "errores_js": len(errores), "archivos": archivos,
                     "movil_sin_scroll_horizontal": all(v for k, v in out.items() if k.startswith("movil_"))},
           "pruebas": {"ejecutadas": int(n.group(1)) if n else 0, "ok": pruebas.returncode == 0, "saltadas": pruebas.stderr.count("skipped")},
           "detalle": "verificacion/evaluacion.json"}
    res["criterios"] = {
        "corpus_oficial_todo_valido": c["validas"] == c["total"],
        "muestras_ficticias_validas": ev["muestras_validas"]["validas"] == ev["muestras_validas"]["total"],
        "30_errores_sembrados_detectados_con_su_regla": sem["regla_correcta"] == sem["total"] == 30,
        "conversiones_muestras_correctas": conv["muestras"]["correctas"] == conv["muestras"]["total"],
        "corpus_oficial_ninguna_conversion_erronea": conv["corpus_oficial"]["convertidas_mal"] == 0,
        "factur_x_pdfa3b_verapdf": fx["pdfa3b_pass"] == fx["total"], "factur_x_xml_identico_y_valido": fx["xml_identico"] == fx["xml_valido"] == fx["total"],
        "api_http_real_ok": ev["api"]["todo_ok"],
        "revisor_usado_valida": uso["valida"]["resultado"] == "ok" and ("válida" in uso["valida"]["oficial"]),
        "revisor_usado_error": uso["con_error"]["resultado"] == "fallos" and "BR-CO-16" in (uso["con_error"]["fallos"] or ""),
        "revisor_archivo_propio": uso["archivo_propio"]["resultado"] == "fallos" and "BR-CO-25" in (uso["archivo_propio"]["fallos"] or ""),
        "revisor_xml_danado_controlado": uso["xml_danado"] == "error",
        "navegador_igual_que_python_42_muestras": not out["navegador_vs_python"]["diferencias"] and out["navegador_vs_python"]["muestras"] == 42,
        "descargas_servidas": all(archivos.values()), "axe_0": out["axe_total"] == 0, "movil_ok": res["sitio"]["movil_sin_scroll_horizontal"],
        "sin_errores_js": not errores, "pruebas_ok": res["pruebas"]["ok"],
    }
    res["notas"] = {"corpus_oficial_conversion": "La mayoría de los ejemplos oficiales usan campos que el modelo común no cubre: se rechazan con lista explícita (decisión documentada), no se convierten mal.",
                    "reglas_complementarias": "2 de los 30 errores (E22, E26) los detecta una comprobación propia: BR-CO-25 no está en el Schematron oficial 1.3.17 y BR-DE-21 oficial es solo un aviso."}
    (ROOT / "verificacion" / "resultados.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(res["criterios"], ensure_ascii=False, indent=1))
    print(json.dumps(out["axe"], ensure_ascii=False))
    print(json.dumps(uso, ensure_ascii=False))


if __name__ == "__main__":
    main()
