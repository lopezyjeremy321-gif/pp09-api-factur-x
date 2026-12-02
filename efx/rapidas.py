"""Revisión rápida en el navegador: 20 reglas EN 16931 / XRechnung de campos obligatorios y aritmética.
La misma lógica está en web/rapidas.js (un test compara ambas con node). NO sustituye a la validación oficial (XSD + Schematron)
de la API: solo da una primera respuesta sin subir la factura a ningún servidor."""
from __future__ import annotations

import math
import re

from lxml import etree

from .validar import PARSER, seguro

C = {"rsm": "urn:un:unece:uncefact:data:standard:CrossIndustryInvoice:100",
     "ram": "urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100",
     "udt": "urn:un:unece:uncefact:data:standard:UnqualifiedDataType:100"}
U = {"inv": "urn:oasis:names:specification:ubl:schema:xsd:Invoice-2",
     "cac": "urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2",
     "cbc": "urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2"}
REGLAS = ["BR-01", "BR-02", "BR-03", "BR-05", "BR-06", "BR-07", "BR-09", "BR-11", "BR-16", "BR-25", "BR-27", "BR-CO-09", "BR-CO-10",
          "BR-CO-14", "BR-CO-15", "BR-CO-16", "BR-CO-17", "BR-CO-25", "BR-DE-15", "XR-SCENARIO"]
DESCRIPCIONES = {  # qué comprueba cada regla, en neutro (ES, EN)
    "BR-01": ("Identificador de especificación (BT-24) presente", "Specification identifier (BT-24) present"),
    "BR-02": ("Número de factura (BT-1) presente", "Invoice number (BT-1) present"),
    "BR-03": ("Fecha de emisión (BT-2) presente", "Issue date (BT-2) present"),
    "BR-05": ("Moneda (BT-5) presente", "Currency (BT-5) present"),
    "BR-06": ("Nombre del vendedor (BT-27) presente", "Seller name (BT-27) present"),
    "BR-07": ("Nombre del comprador (BT-44) presente", "Buyer name (BT-44) present"),
    "BR-09": ("País del vendedor (BT-40) presente", "Seller country (BT-40) present"),
    "BR-11": ("País del comprador (BT-55) presente", "Buyer country (BT-55) present"),
    "BR-16": ("Al menos una línea", "At least one invoice line"),
    "BR-25": ("Cada línea tiene nombre de artículo", "Every line has an item name"),
    "BR-27": ("Ningún precio neto negativo", "No negative net price"),
    "BR-CO-09": ("NIF-IVA con prefijo de país", "VAT identifiers start with a country prefix"),
    "BR-CO-10": ("Suma de líneas = BT-106", "Sum of line amounts = BT-106"),
    "BR-CO-14": ("IVA total = suma de cuotas por tipo", "Total VAT = sum of VAT breakdown"),
    "BR-CO-15": ("Total con IVA = sin IVA + IVA", "Total with VAT = without VAT + VAT"),
    "BR-CO-16": ("A pagar = total − pagado", "Amount due = total − paid"),
    "BR-CO-17": ("Cuota de cada tipo = base × tasa", "Each VAT amount = base × rate"),
    "BR-CO-25": ("Vencimiento o condiciones si queda importe", "Due date or terms if an amount is due"),
    "BR-DE-15": ("XRechnung: referencia del comprador (BT-10)", "XRechnung: buyer reference (BT-10)"),
    "XR-SCENARIO": ("XRechnung: identificador de la versión 3.0", "XRechnung: version 3.0 identifier"),
}
XR = "urn:cen.eu:en16931:2017#compliant#urn:xeinkauf.de:kosit:xrechnung_3.0"
XR_IDS = [XR, XR + "#conformant#urn:xeinkauf.de:kosit:extension:xrechnung_3.0", XR + "#compliant#urn:xeinkauf.de:kosit:xrechnung:cvd_0.9"]


NUM = re.compile(r"^[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?$")


def cent(s) -> int | None:
    """'12.5' -> 1250. Vacío o no numérico -> None. Misma conversión que en JS."""
    s = (s or "").strip()
    if not NUM.match(s):
        return None
    return round_half_up(float(s) * 100)


def round_half_up(x: float) -> int:
    return math.floor(x + 0.5 + 1e-9)


def revisar(d: dict) -> list[dict]:
    """d: datos extraídos (ver extraer). Devuelve [{"regla", "ok"}] en el orden de REGLAS."""
    t = d["totales"]
    lineas, desg = d["lineas"], d["desglose"]
    suma_lineas = sum(l["importe"] or 0 for l in lineas)
    suma_cuotas = sum(x["cuota"] or 0 for x in desg)
    xr = "xrechnung" in d["guia"].lower()
    def ok_iva(v):
        return not v or (len(v) > 2 and v[:2].isalpha() and v[:2].upper() == v[:2])
    r = {
        "BR-01": bool(d["guia"]), "BR-02": bool(d["numero"]), "BR-03": bool(d["fecha"]), "BR-05": bool(d["moneda"]),
        "BR-06": bool(d["vendedor"]["nombre"]), "BR-07": bool(d["comprador"]["nombre"]), "BR-09": bool(d["vendedor"]["pais"]),
        "BR-11": bool(d["comprador"]["pais"]), "BR-16": len(lineas) > 0, "BR-25": all(l["nombre"] for l in lineas),
        "BR-27": all((l["precio"] or 0) >= 0 for l in lineas),
        "BR-CO-09": ok_iva(d["vendedor"]["id_iva"]) and ok_iva(d["comprador"]["id_iva"]),
        "BR-CO-10": t["lineas"] is not None and t["lineas"] == suma_lineas,
        "BR-CO-14": t["iva"] is None or t["iva"] == suma_cuotas,
        "BR-CO-15": None not in (t["total"], t["base"]) and t["total"] == t["base"] + (t["iva"] or 0),
        "BR-CO-16": None not in (t["a_pagar"], t["total"]) and t["a_pagar"] == t["total"] - (t["pagado"] or 0),
        "BR-CO-17": all(x["cuota"] is not None and x["base"] is not None and x["cuota"] == round_half_up(x["base"] * x["tasa"] / 100) for x in desg),
        "BR-CO-25": not (t["a_pagar"] or 0) > 0 or bool(d["vencimiento"] or d["condiciones"]),
        "BR-DE-15": not xr or bool(d["referencia_comprador"]),
        "XR-SCENARIO": not xr or d["guia"] in XR_IDS,
    }
    return [{"regla": k, "ok": bool(r[k])} for k in REGLAS]


def _tasa(s) -> float:
    s = (s or "").strip()
    return float(s) if NUM.match(s) else 0.0


def extraer(xml: bytes) -> dict:
    root = etree.fromstring(seguro(xml), PARSER)
    if root.tag == f"{{{C['rsm']}}}CrossIndustryInvoice":
        x = lambda e, p: e.xpath(f"string({p})", namespaces=C).strip()
        s = "//ram:ApplicableHeaderTradeSettlement"
        ms = s + "/ram:SpecifiedTradeSettlementHeaderMonetarySummation"
        parte = lambda tag: {"nombre": x(root, f"//ram:{tag}/ram:Name"), "pais": x(root, f"//ram:{tag}/ram:PostalTradeAddress/ram:CountryID"),
                             "id_iva": x(root, f"//ram:{tag}/ram:SpecifiedTaxRegistration/ram:ID[@schemeID='VA']")}
        lineas = [{"nombre": x(it, "ram:SpecifiedTradeProduct/ram:Name"),
                   "importe": cent(x(it, "ram:SpecifiedLineTradeSettlement/ram:SpecifiedTradeSettlementLineMonetarySummation/ram:LineTotalAmount")),
                   "precio": cent(x(it, "ram:SpecifiedLineTradeAgreement/ram:NetPriceProductTradePrice/ram:ChargeAmount"))}
                  for it in root.xpath("//ram:IncludedSupplyChainTradeLineItem", namespaces=C)]
        desg = [{"categoria": x(t, "ram:CategoryCode"), "tasa": _tasa(x(t, "ram:RateApplicablePercent")), "base": cent(x(t, "ram:BasisAmount")),
                 "cuota": cent(x(t, "ram:CalculatedAmount"))} for t in root.xpath(s + "/ram:ApplicableTradeTax", namespaces=C)]
        return {"sintaxis": "cii", "guia": x(root, "//ram:GuidelineSpecifiedDocumentContextParameter/ram:ID"), "numero": x(root, "/rsm:CrossIndustryInvoice/rsm:ExchangedDocument/ram:ID"),
                "fecha": x(root, "/rsm:CrossIndustryInvoice/rsm:ExchangedDocument/ram:IssueDateTime/udt:DateTimeString"), "moneda": x(root, s + "/ram:InvoiceCurrencyCode"),
                "vendedor": parte("SellerTradeParty"), "comprador": parte("BuyerTradeParty"), "lineas": lineas, "desglose": desg,
                "totales": {"lineas": cent(x(root, ms + "/ram:LineTotalAmount")), "base": cent(x(root, ms + "/ram:TaxBasisTotalAmount")),
                            "iva": cent(x(root, ms + "/ram:TaxTotalAmount")), "total": cent(x(root, ms + "/ram:GrandTotalAmount")),
                            "pagado": cent(x(root, ms + "/ram:TotalPrepaidAmount")), "a_pagar": cent(x(root, ms + "/ram:DuePayableAmount"))},
                "referencia_comprador": x(root, "//ram:ApplicableHeaderTradeAgreement/ram:BuyerReference"),
                "vencimiento": x(root, s + "/ram:SpecifiedTradePaymentTerms/ram:DueDateDateTime/udt:DateTimeString"),
                "condiciones": x(root, s + "/ram:SpecifiedTradePaymentTerms/ram:Description")}
    if root.tag == f"{{{U['inv']}}}Invoice":
        x = lambda e, p: e.xpath(f"string({p})", namespaces=U).strip()
        lm = "/inv:Invoice/cac:LegalMonetaryTotal"
        parte = lambda tag: {"nombre": x(root, f"/inv:Invoice/cac:{tag}/cac:Party/cac:PartyLegalEntity/cbc:RegistrationName"),
                             "pais": x(root, f"/inv:Invoice/cac:{tag}/cac:Party/cac:PostalAddress/cac:Country/cbc:IdentificationCode"),
                             "id_iva": x(root, f"/inv:Invoice/cac:{tag}/cac:Party/cac:PartyTaxScheme[cac:TaxScheme/cbc:ID='VAT']/cbc:CompanyID")}
        lineas = [{"nombre": x(il, "cac:Item/cbc:Name"), "importe": cent(x(il, "cbc:LineExtensionAmount")), "precio": cent(x(il, "cac:Price/cbc:PriceAmount"))}
                  for il in root.xpath("/inv:Invoice/cac:InvoiceLine", namespaces=U)]
        desg = [{"categoria": x(t, "cac:TaxCategory/cbc:ID"), "tasa": _tasa(x(t, "cac:TaxCategory/cbc:Percent")), "base": cent(x(t, "cbc:TaxableAmount")),
                 "cuota": cent(x(t, "cbc:TaxAmount"))} for t in root.xpath("/inv:Invoice/cac:TaxTotal/cac:TaxSubtotal", namespaces=U)]
        iva = root.xpath("/inv:Invoice/cac:TaxTotal/cbc:TaxAmount[@currencyID=/inv:Invoice/cbc:DocumentCurrencyCode]", namespaces=U)
        return {"sintaxis": "ubl", "guia": x(root, "/inv:Invoice/cbc:CustomizationID"), "numero": x(root, "/inv:Invoice/cbc:ID"),
                "fecha": x(root, "/inv:Invoice/cbc:IssueDate"), "moneda": x(root, "/inv:Invoice/cbc:DocumentCurrencyCode"),
                "vendedor": parte("AccountingSupplierParty"), "comprador": parte("AccountingCustomerParty"), "lineas": lineas, "desglose": desg,
                "totales": {"lineas": cent(x(root, lm + "/cbc:LineExtensionAmount")), "base": cent(x(root, lm + "/cbc:TaxExclusiveAmount")),
                            "iva": cent(iva[0].text) if iva else None, "total": cent(x(root, lm + "/cbc:TaxInclusiveAmount")),
                            "pagado": cent(x(root, lm + "/cbc:PrepaidAmount")), "a_pagar": cent(x(root, lm + "/cbc:PayableAmount"))},
                "referencia_comprador": x(root, "/inv:Invoice/cbc:BuyerReference"), "vencimiento": x(root, "/inv:Invoice/cbc:DueDate"),
                "condiciones": x(root, "/inv:Invoice/cac:PaymentTerms/cbc:Note")}
    raise ValueError("not a CII or UBL invoice")
