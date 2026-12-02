"""Pruebas de P9: contraste de los tokens, revisor JS = Python (node), modelo e importes, conversión sin pérdida, validación
oficial de una muestra válida y una inválida, API, rechazo de DOCTYPE (XXE), palabras prohibidas y correos privados."""
import glob
import json
import re
import shutil
import subprocess
import unittest
from decimal import Decimal
from pathlib import Path

import efx
from efx import rapidas
from efx.sembrar import CASOS, aplicar
from efx.validar import reglas, validar

ROOT = Path(__file__).resolve().parent.parent


def _lum(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def ratio(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


PARES = {"texto": ("#17202a", "#f7f5ef"), "apagado": ("#4a5360", "#fffdf8"), "apagado en papel": ("#4a5360", "#f7f5ef"), "apagado en tabla": ("#4a5360", "#ece8dc"),
         "enlace": ("#125c54", "#f7f5ef"), "enlace en tarjeta": ("#125c54", "#fffdf8"), "peligro": ("#a1301f", "#fffdf8"), "texto en fallo": ("#17202a", "#f6e1dc"),
         "peligro en fallo": ("#a1301f", "#f6e1dc"), "estado confirmado": ("#17202a", "#dcebe6"), "botón": ("#ffffff", "#125c54"),
         "héroe": ("#f3f7f5", "#0f4c45"), "héroe apagado": ("#c9dcd6", "#0f4c45"), "botón en héroe": ("#0f4c45", "#ffffff"), "hoja": ("#17202a", "#fffdf8"),
         "oscuro texto": ("#e9efec", "#0f1514"), "oscuro tarjeta": ("#e9efec", "#161e1d"), "oscuro apagado": ("#b9c6c2", "#161e1d"), "oscuro apagado tabla": ("#b9c6c2", "#1e2827"),
         "oscuro enlace": ("#7fd6c6", "#0f1514"), "oscuro enlace tarjeta": ("#7fd6c6", "#161e1d"), "oscuro peligro": ("#ffa08f", "#161e1d"), "oscuro peligro en fallo": ("#ffa08f", "#3b211d"),
         "oscuro texto en fallo": ("#e9efec", "#3b211d"), "oscuro estado confirmado": ("#e9efec", "#1d3a35"), "oscuro botón": ("#0f1514", "#7fd6c6"),
         "oscuro héroe": ("#f3f7f5", "#0a2724"), "oscuro héroe apagado": ("#c9dcd6", "#0a2724"), "oscuro hoja": ("#e9efec", "#161e1d"), "oscuro sello": ("#ffa08f", "#161e1d")}
PROHIBIDAS = re.compile(r"\b(certificad[oa]s?|garantizad[oa]s?|certified|guaranteed)\b", re.I)
PRIVADOS = ("luisfeliz073", "lopezyjeremy321@gmail")


def muestra(n):
    p = next((ROOT / "muestras" / "json").glob(f"{n}-*.json"))
    return efx.desde_dict(json.loads(p.read_text(encoding="utf-8")))


class Contraste(unittest.TestCase):
    def test_tokens(self):
        malos = {k: round(ratio(a, b), 2) for k, (a, b) in PARES.items() if ratio(a, b) < 4.5}
        self.assertFalse(malos, malos)

    def test_pares_en_el_css(self):
        css = (ROOT / "web" / "site.css").read_text(encoding="utf-8").lower()
        for k, (a, b) in PARES.items():
            self.assertIn(a, css, k)
            self.assertIn(b, css, k)


class Modelo(unittest.TestCase):
    def test_totales_con_dos_tipos(self):
        t = muestra("01").totales()
        self.assertEqual((t["base"], t["iva"], t["total"]), (Decimal("255.00"), Decimal("25.41"), Decimal("280.41")))

    def test_pagado(self):
        t = muestra("05").totales()
        self.assertEqual((t["total"], t["a_pagar"]), (Decimal("2517.79"), Decimal("2017.79")))

    def test_solo_facturas_380(self):
        d = json.loads(next((ROOT / "muestras" / "json").glob("03-*.json")).read_text(encoding="utf-8"))
        with self.assertRaises(efx.NoSoportado):
            efx.desde_dict(dict(d, tipo="381"))


class Oficial(unittest.TestCase):
    def test_muestra_valida_y_conversion_sin_perdida(self):
        f = muestra("02")
        for s, otra in (("cii", "ubl"), ("ubl", "cii")):
            x = efx.a_xml(f, s)
            self.assertTrue(validar(x)["valida"], s)
            out = efx.convertir(x, otra)
            self.assertTrue(validar(out)["valida"])
            self.assertEqual(efx.leer(out).a_dict(), f.a_dict())

    def test_error_sembrado(self):
        c = next(c for c in CASOS if c[0] == "E08")
        r = validar(aplicar(efx.a_xml(muestra(c[1]), c[2]), c), "es")
        self.assertFalse(r["valida"])
        self.assertIn("BR-DE-15", reglas(r))
        self.assertTrue(any("Leitweg" in e["explicacion"] for e in r["errores"]))

    def test_rechaza_lo_no_cubierto(self):
        x = (ROOT / "oficial" / "ejemplos" / "xrechnung-testsuite" / "01.01a-INVOICE_ubl.xml").read_bytes()
        with self.assertRaises(efx.NoSoportado):
            efx.convertir(x, "cii")

    def test_doctype_rechazado(self):
        r = validar(b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY e SYSTEM "file:///etc/passwd">]><x>&e;</x>')
        self.assertFalse(r["valida"])
        self.assertEqual(r["errores"][0]["regla"], "DOCTYPE")


class Revisor(unittest.TestCase):
    """La lógica del revisor del navegador (web/rapidas.js) da lo mismo que efx/rapidas.py."""

    def datos(self):
        out = []
        for p in sorted(glob.glob(str(ROOT / "muestras" / "xml" / "*.xml"))) + sorted(glob.glob(str(ROOT / "muestras" / "invalidas" / "*.xml"))):
            try:
                out.append(rapidas.extraer(Path(p).read_bytes()))
            except Exception:
                pass  # el XML cortado (E29) no se puede extraer: el navegador también lo rechaza antes
        d = json.loads(json.dumps(out[0]))
        d["totales"] = {k: None for k in d["totales"]}
        d["guia"] = "urn:x:xrechnung_2.0"
        out.append(d)
        return out

    def test_js_igual_que_python(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node no instalado")
        datos = self.datos()
        js = f"const E=require({json.dumps(str(ROOT / 'web' / 'rapidas.js'))});const d=require('fs').readFileSync(0,'utf8');console.log(JSON.stringify(JSON.parse(d).map(x=>E.revisar(x))))"
        salida = subprocess.run([node, "-e", js], input=json.dumps(datos), capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(salida), [rapidas.revisar(d) for d in datos])

    def test_cent_igual_que_js(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node no instalado")
        casos = ["12.5", "0.065", "1e2", "", "abc", "-3.335", "19", ".5", "2.675", "inf", "NaN", "1,5"]
        js = f"const E=require({json.dumps(str(ROOT / 'web' / 'rapidas.js'))});console.log(JSON.stringify({json.dumps(casos)}.map(x=>[E.cent(x),E.tasa(x)])))"
        salida = json.loads(subprocess.run([node, "-e", js], capture_output=True, text=True, check=True).stdout)
        self.assertEqual(salida, [[rapidas.cent(x), rapidas._tasa(x)] for x in casos])

    def test_muestras_validas_pasan_y_sembradas_aritmeticas_fallan(self):
        for p in glob.glob(str(ROOT / "muestras" / "xml" / "*.xml")):
            self.assertTrue(all(r["ok"] for r in rapidas.revisar(rapidas.extraer(Path(p).read_bytes()))), p)
        for e, regla in (("E04.ubl", "BR-CO-10"), ("E07.cii", "BR-CO-16"), ("E08.cii", "BR-DE-15"), ("E26.ubl", "BR-CO-25")):
            r = rapidas.revisar(rapidas.extraer((ROOT / "muestras" / "invalidas" / f"{e}.xml").read_bytes()))
            self.assertIn(regla, [x["regla"] for x in r if not x["ok"]], e)


class Api(unittest.TestCase):
    def test_rutas(self):
        from fastapi.testclient import TestClient
        from efx.api import app
        c = TestClient(app)
        self.assertEqual(c.get("/v1/health").status_code, 200)
        js = json.loads(next((ROOT / "muestras" / "json").glob("03-*.json")).read_text(encoding="utf-8"))
        r = c.post("/v1/invoices/xml?syntax=cii", json=js)
        self.assertEqual(r.status_code, 200)
        v = c.post("/v1/validate", content=r.content).json()
        self.assertTrue(v["valida"])
        self.assertEqual(c.post("/v1/convert?to=pdf", content=r.content).status_code, 422)  # parámetro no permitido
        self.assertEqual(c.post("/v1/validate", content=b"").status_code, 400)


class Textos(unittest.TestCase):
    def archivos(self):
        for base in ("web", "scripts", "efx", "muestras/json"):
            for p in (ROOT / base).rglob("*"):
                if p.suffix in (".md", ".py", ".js", ".html", ".css", ".json"):
                    yield p
        yield from (ROOT / x for x in ("README.md", "README.en.md", "AGENTS.md", "DECISIONES.md", "PENDIENTES.md") if (ROOT / x).exists())

    def test_sin_palabras_prohibidas(self):
        malos = []
        for p in self.archivos():
            t = p.read_text(encoding="utf-8")
            malos += [(p.name, m.group(0)) for m in PROHIBIDAS.finditer(t)]
        self.assertFalse(malos, malos)

    def test_sin_correos_privados(self):
        for p in self.archivos():
            t = p.read_text(encoding="utf-8").lower()
            for x in PRIVADOS:
                self.assertNotIn(x, t, p.name)


if __name__ == "__main__":
    unittest.main()
