# Artefactos oficiales (sin modificar)

Descargados el 2026-12-02 de las publicaciones oficiales en GitHub (`gh release download`). No se ha cambiado ningún archivo.

| Carpeta | Origen | Versión | Licencia |
|---|---|---|---|
| `en16931/` (XSLT compilados del Schematron EN 16931 para CII y UBL) | https://github.com/ConnectingEurope/eInvoicing-EN16931 (CEN/TC 434) | validation-1.3.17 (2026-10-12) | EUPL-1.2 (`en16931/LICENSE.txt`) |
| `ejemplos/en16931-cii/`, `ejemplos/en16931-ubl/` | mismo repositorio, carpeta `examples` de cada zip | validation-1.3.17 | EUPL-1.2. Se quitó un único ejemplo italiano de 3,2 MB (`FT G2G_TD01 …`) por tamaño |
| `xrechnung/` (XSLT del Schematron XRechnung para CII y UBL) | https://github.com/itplr-kosit/xrechnung-schematron (KoSIT) | v2.6.0 = XRechnung 3.0.2 (2026-09-02) | Apache-2.0 (`xrechnung/LICENSE`) |
| `ejemplos/xrechnung-testsuite/` (solo `instances/standard`) | https://github.com/itplr-kosit/xrechnung-testsuite | v2026-08-31 | Apache-2.0 |
| `xsd/cii/` (UN/CEFACT CII D16B) y `xsd/ubl/` (OASIS UBL 2.1: `common/` + Invoice y CreditNote) | copiados de https://github.com/itplr-kosit/validator-configuration-xrechnung `resources/` | v2026-08-31 | Esquemas publicados por UN/CEFACT y OASIS (redistribución permitida por sus avisos); la configuración KoSIT es Apache-2.0 |

El esquema Factur-X 1.09 EN16931 lo trae la librería `factur-x` (Akretion, BSD) instalada desde PyPI.
