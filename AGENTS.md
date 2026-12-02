# AGENTS.md · P9 API Factur-X / XRechnung

| Qué | Dónde / comando |
|---|---|
| Entorno | `.venv` propio (`uv venv .venv --python 3.12; uv pip install -r requirements.txt`) |
| API local | `.venv\Scripts\python -m uvicorn efx.api:app --port 4611` (rango de puertos del proyecto: 4610–4619) |
| Prueba técnica completa | `python scripts/evaluar.py` → `verificacion/evaluacion.json` + `muestras/` (veraPDF en `VERAPDF`, por defecto `D:\ClaudeBrain\apps\verapdf\verapdf.bat`) |
| Sitio | `python scripts/build_site.py` → `site/` (Vercel `pp09-api-factur-x`, Root Directory `site`) |
| Verificación | `PLAYWRIGHT_BROWSERS_PATH=D:/ClaudeBrain/cache/ms-playwright python scripts/verify_site.py` → `verificacion/resultados.json` (puerto 4612) |
| Pruebas | `python -m unittest discover -s tests -t .` |
| Artefactos oficiales | `oficial/` (no editar; origen en `oficial/LEEME.md`) |

## Reglas
- Saxon (saxonche) solo se usa desde el hilo propio de `efx/validar.py`; no crear otros `PySaxonProcessor`.
- El convertidor nunca descarta campos: si no los modela, lanza `NoSoportado`.
- Datos de demo siempre ficticios con «(demo)» y dominios `.example`.
- No presentar el proyecto como homologado ni prometer cumplimiento legal; no es asesoría fiscal (lista de palabras prohibidas en `tests/test_efx.py`).
- Prohibido sin Jeremy: registrarse en plataformas (PDP/plateformes agréées, Peppol AP, sandboxes), enviar facturas a ninguna autoridad.
