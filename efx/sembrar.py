"""30 errores sembrados a mano sobre las facturas ficticias de muestra. Cada uno dice qué regla oficial DEBE saltar.
Se usan para medir si el validador detecta lo que tiene que detectar (y nada en las válidas)."""
from __future__ import annotations

from lxml import etree

NS = {"rsm": "urn:un:unece:uncefact:data:standard:CrossIndustryInvoice:100",
      "ram": "urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100",
      "udt": "urn:un:unece:uncefact:data:standard:UnqualifiedDataType:100",
      "inv": "urn:oasis:names:specification:ubl:schema:xsd:Invoice-2",
      "cac": "urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2",
      "cbc": "urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2"}
HS = "/rsm:CrossIndustryInvoice/rsm:SupplyChainTradeTransaction/ram:ApplicableHeaderTradeSettlement"
HA = "/rsm:CrossIndustryInvoice/rsm:SupplyChainTradeTransaction/ram:ApplicableHeaderTradeAgreement"
MS = HS + "/ram:SpecifiedTradeSettlementHeaderMonetarySummation"
LM = "/inv:Invoice/cac:LegalMonetaryTotal"
SUP = "/inv:Invoice/cac:AccountingSupplierParty/cac:Party"
CUS = "/inv:Invoice/cac:AccountingCustomerParty/cac:Party"

# (id, muestra, sintaxis, descripción ES, descripción EN, operación, xpath, valor, reglas esperadas: basta con que salte una)
CASOS = [
    ("E01", "03", "cii", "Sin número de factura", "Invoice number removed", "del", "/rsm:CrossIndustryInvoice/rsm:ExchangedDocument/ram:ID", None, ["BR-02", "XSD"]),
    ("E02", "03", "ubl", "Sin fecha de emisión", "Issue date removed", "del", "/inv:Invoice/cbc:IssueDate", None, ["BR-03", "XSD"]),
    ("E03", "04", "cii", "Moneda «EURO» (no ISO 4217)", "Currency 'EURO' (not ISO 4217)", "text", HS + "/ram:InvoiceCurrencyCode", "EURO", ["BR-CL-04"]),
    ("E04", "03", "ubl", "Suma de líneas declarada mal (BT-106)", "Wrong sum of line amounts (BT-106)", "text", LM + "/cbc:LineExtensionAmount", "200.00", ["BR-CO-10"]),
    ("E05", "03", "cii", "IVA total que no cuadra con el desglose", "Total VAT does not match breakdown", "text", MS + "/ram:TaxTotalAmount", "31.00", ["BR-CO-14"]),
    ("E06", "05", "ubl", "Total con IVA ≠ neto + IVA", "Total with VAT ≠ net + VAT", "text", LM + "/cbc:TaxInclusiveAmount", "2900.00", ["BR-CO-15"]),
    ("E07", "05", "cii", "Importe a pagar no descuenta lo pagado", "Amount due ignores prepaid amount", "text", MS + "/ram:DuePayableAmount", "2517.80", ["BR-CO-16"]),
    ("E08", "01", "cii", "XRechnung sin referencia del comprador (Leitweg-ID)", "XRechnung without buyer reference (Leitweg-ID)", "del", HA + "/ram:BuyerReference", None, ["BR-DE-15"]),
    ("E09", "01", "ubl", "XRechnung sin teléfono de contacto del vendedor", "XRechnung without seller contact phone", "del", SUP + "/cac:Contact/cbc:Telephone", None, ["BR-DE-6"]),
    ("E10", "03", "cii", "IVA estándar sin NIF-IVA del vendedor", "Standard VAT without seller VAT ID", "del", HA + "/ram:SellerTradeParty/ram:SpecifiedTaxRegistration", None, ["BR-S-02", "BR-CO-26"]),
    ("E11", "06", "ubl", "NIF-IVA sin prefijo de país", "VAT ID without country prefix", "text", SUP + "/cac:PartyTaxScheme/cbc:CompanyID", "B22222222", ["BR-CO-09"]),
    ("E12", "04", "cii", "Inversión del sujeto pasivo sin motivo de exención", "Reverse charge without exemption reason", "del", HS + "/ram:ApplicableTradeTax/ram:ExemptionReason", None, ["BR-AE-10"]),
    ("E13", "02", "ubl", "Inversión del sujeto pasivo sin NIF-IVA del comprador", "Reverse charge without buyer VAT ID", "del", CUS + "/cac:PartyTaxScheme", None, ["BR-AE-02", "BR-AE-03", "BR-AE-04"]),
    ("E14", "03", "ubl", "Línea con IVA estándar al 0 %", "Standard-rated line at 0 %", "text", "/inv:Invoice/cac:InvoiceLine[1]/cac:Item/cac:ClassifiedTaxCategory/cbc:Percent", "0", ["BR-S-05"]),
    ("E15", "01", "cii", "Cuota de IVA de un tipo mal calculada", "VAT category amount miscalculated", "text", HS + "/ram:ApplicableTradeTax[1]/ram:CalculatedAmount", "9.99", ["BR-S-09", "BR-CO-17"]),
    ("E16", "06", "cii", "Código de país «XX»", "Country code 'XX'", "text", HA + "/ram:BuyerTradeParty/ram:PostalTradeAddress/ram:CountryID", "XX", ["BR-CL-14"]),
    ("E17", "04", "ubl", "Unidad de medida inventada «PIECES»", "Made-up unit of measure 'PIECES'", "attr", "/inv:Invoice/cac:InvoiceLine[2]/cbc:InvoicedQuantity", ("unitCode", "PIECES"), ["BR-CL-23"]),
    ("E18", "03", "cii", "Categoría de IVA «Q» inexistente", "Non-existent VAT category 'Q'", "text", "//ram:IncludedSupplyChainTradeLineItem[1]//ram:ApplicableTradeTax/ram:CategoryCode", "Q", ["BR-CL-17", "BR-CL-18", "XSD"]),
    ("E19", "06", "ubl", "Factura sin ninguna línea", "Invoice without any line", "delall", "/inv:Invoice/cac:InvoiceLine", None, ["BR-16", "XSD"]),
    ("E20", "02", "cii", "Línea sin nombre de artículo", "Line without item name", "del", "//ram:IncludedSupplyChainTradeLineItem[1]/ram:SpecifiedTradeProduct/ram:Name", None, ["BR-25", "XSD"]),
    ("E21", "03", "ubl", "Precio neto negativo en una línea", "Negative net price on a line", "text", "/inv:Invoice/cac:InvoiceLine[2]/cac:Price/cbc:PriceAmount", "-12.50", ["BR-27"]),
    ("E22", "05", "ubl", "Identificador de especificación de XRechnung 2.0", "XRechnung 2.0 specification identifier", "text", "/inv:Invoice/cbc:CustomizationID", "urn:cen.eu:en16931:2017#compliant#urn:xoev-de:kosit:standard:xrechnung_2.0", ["XR-SCENARIO"]),
    ("E23", "05", "cii", "XRechnung con transferencia pero sin IBAN", "XRechnung credit transfer without IBAN", "del", HS + "/ram:SpecifiedTradeSettlementPaymentMeans/ram:PayeePartyCreditorFinancialAccount", None, ["BR-DE-23-a"]),
    ("E24", "01", "ubl", "XRechnung sin ciudad del vendedor", "XRechnung without seller city", "del", SUP + "/cac:PostalAddress/cbc:CityName", None, ["BR-DE-3"]),
    ("E25", "02", "cii", "XRechnung sin código postal del comprador", "XRechnung without buyer post code", "del", HA + "/ram:BuyerTradeParty/ram:PostalTradeAddress/ram:PostcodeCode", None, ["BR-DE-9"]),
    ("E26", "06", "ubl", "Importe pendiente sin vencimiento ni condiciones de pago", "Amount due without due date or payment terms", "delmany", ["/inv:Invoice/cbc:DueDate", "/inv:Invoice/cac:PaymentTerms"], None, ["BR-CO-25"]),
    ("E27", "04", "cii", "Tipo de documento «999»", "Document type code '999'", "text", "/rsm:CrossIndustryInvoice/rsm:ExchangedDocument/ram:TypeCode", "999", ["BR-CL-01"]),
    ("E28", "02", "ubl", "XRechnung sin dirección electrónica del vendedor", "XRechnung without seller electronic address", "del", SUP + "/cbc:EndpointID", None, ["PEPPOL-EN16931-R020"]),
    ("E29", "03", "cii", "XML cortado a la mitad (archivo dañado)", "XML truncated halfway (corrupted file)", "cortar", None, None, ["XML"]),
    ("E30", "04", "ubl", "Sin nombre del vendedor", "Seller name removed", "del", SUP + "/cac:PartyLegalEntity/cbc:RegistrationName", None, ["BR-06", "XSD"]),
]


def aplicar(xml: bytes, caso) -> bytes:
    op, xp, val = caso[5], caso[6], caso[7]
    if op == "cortar":
        return xml[: len(xml) // 2]
    root = etree.fromstring(xml)
    if op == "delmany":
        nodos = [n for x in xp for n in root.xpath(x, namespaces=NS)]
    else:
        nodos = root.xpath(xp, namespaces=NS)
    if not nodos:
        raise ValueError(f"{caso[0]}: xpath sin resultado {xp}")
    if op in ("del", "delall", "delmany"):
        for n in (nodos if op != "del" else nodos[:1]):
            n.getparent().remove(n)
    elif op == "text":
        nodos[0].text = val
    elif op == "attr":
        nodos[0].set(*val)
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8")
