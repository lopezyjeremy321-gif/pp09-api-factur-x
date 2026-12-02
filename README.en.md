# P9 · Factur-X / XRechnung API for developers

**Who it is for:** the engineering team of a SaaS company that invoices customers in **Germany** and **France** and must issue valid XRechnung or Factur-X invoices without learning the EN 16931 standard.

`efx` is a Python library and API.
- You POST the invoice as JSON.
- It returns an **XRechnung XML (UBL or CII)** or a **Factur-X PDF/A-3**.
- Every document is checked with the **official artefacts**: XSD schemas (UN/CEFACT, OASIS, Factur-X), the CEN EN 16931 Schematron 1.3.17 and the KoSIT XRechnung 3.0.2 Schematron.
- Errors come back with the official text and a plain-language explanation in English or Spanish.

Page: https://pp09-api-factur-x.vercel.app/ · Español: https://pp09-api-factur-x.vercel.app/es/

> **100 % fictitious data.** Every company is marked “(demo)”, VAT numbers and IBANs are made up, and e-mails use the reserved `.example` domain. Not an officially approved product, not tax advice.

## Measured results (2026-12-02)
| Test | Result |
|---|---|
| Official examples accepted (CEN EN 16931 CII + UBL, KoSIT XRechnung 3.0.2 test suite) | **99 / 99** |
| Own fictitious invoices (6 cases × CII and UBL) accepted | **12 / 12** |
| Seeded errors rejected with the expected rule | **30 / 30** (28 with the official artefacts alone, 2 with an extra check) |
| False positives | **0** of 111 |
| CII ↔ UBL conversions of the demo invoices: valid, lossless, byte-identical round trip | **12 / 12** |
| Conversions of the official corpus | 2 converted; **97 refused explicitly** (fields outside the common model); **0 wrong** |
| Factur-X PDFs passing veraPDF 1.30.4 PDF/A-3B; embedded XML identical and valid | **6 / 6** |
| Real HTTP API checks (including DOCTYPE/XXE rejection) | **11 / 11** |
| Mean full validation time | 0.011 s per invoice |

**Honest notes:**
- **BR-CO-25** is in the standard but not in the official Schematron 1.3.17, so I added an extra check, marked `efx:complementaria`. On credit notes it only raises a warning.
- **An XRechnung 2.0 identifier** only raises an official warning (BR-DE-21), but the KoSIT validator would reject it. I mirror that with `XR-SCENARIO`.
- **The converter refuses** invoices that use fields it does not model. It never drops them silently.

Run it: `uvicorn efx.api:app --port 4611`, then see `/docs`. Reproduce with `scripts/evaluar.py` (needs veraPDF), `scripts/build_site.py` and `scripts/verify_site.py`. Licences: see [oficial/LEEME.md](oficial/LEEME.md) and the README in Spanish. Code: MIT.

Integration service: https://n14-integracion-factura-electronica.vercel.app/e-invoicing/
