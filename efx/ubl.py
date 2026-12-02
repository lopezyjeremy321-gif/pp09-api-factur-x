"""OASIS UBL 2.1 Invoice (la sintaxis de Peppol BIS 3 y de XRechnung UBL): modelo común <-> XML."""
from __future__ import annotations

from lxml import etree

from .cii import _comprobar_totales
from .modelo import PEPPOL_PROCESO, XRECHNUNG, Factura, Linea, NoSoportado, Parte, dec, num

INV = "urn:oasis:names:specification:ubl:schema:xsd:Invoice-2"
CAC = "urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"
CBC = "urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2"
NS = {"inv": INV, "cac": CAC, "cbc": CBC}


def _e(parent, tag, text=None, **attrs):
    pre, name = tag.split(":")
    el = etree.SubElement(parent, f"{{{NS[pre]}}}{name}", **attrs)
    if text is not None:
        el.text = str(text)
    return el


def _vat(parent, cat, tasa, motivo, tag):
    tc = _e(parent, tag)
    _e(tc, "cbc:ID", cat)
    if cat != "O":
        _e(tc, "cbc:Percent", num(tasa))
    if motivo:
        _e(tc, "cbc:TaxExemptionReason", motivo)
    _e(_e(tc, "cac:TaxScheme"), "cbc:ID", "VAT")


def _parte(parent, tag, p: Parte):
    party = _e(_e(parent, tag), "cac:Party")
    if p.email:
        _e(party, "cbc:EndpointID", p.email, schemeID="EM")
    a = _e(party, "cac:PostalAddress")
    if p.calle:
        _e(a, "cbc:StreetName", p.calle)
    if p.ciudad:
        _e(a, "cbc:CityName", p.ciudad)
    if p.cp:
        _e(a, "cbc:PostalZone", p.cp)
    _e(_e(a, "cac:Country"), "cbc:IdentificationCode", p.pais)
    if p.id_iva:
        ts = _e(party, "cac:PartyTaxScheme")
        _e(ts, "cbc:CompanyID", p.id_iva)
        _e(_e(ts, "cac:TaxScheme"), "cbc:ID", "VAT")
    le = _e(party, "cac:PartyLegalEntity")
    _e(le, "cbc:RegistrationName", p.nombre)
    if p.id_legal:
        _e(le, "cbc:CompanyID", p.id_legal, **({"schemeID": p.id_legal_esquema} if p.id_legal_esquema else {}))
    if p.contacto or p.telefono or p.contacto_email:
        c = _e(party, "cac:Contact")
        if p.contacto:
            _e(c, "cbc:Name", p.contacto)
        if p.telefono:
            _e(c, "cbc:Telephone", p.telefono)
        if p.contacto_email:
            _e(c, "cbc:ElectronicMail", p.contacto_email)


def a_xml(f: Factura) -> bytes:
    t = f.totales()
    m = {"currencyID": f.moneda}
    root = etree.Element(f"{{{INV}}}Invoice", nsmap={None: INV, "cac": CAC, "cbc": CBC})
    _e(root, "cbc:CustomizationID", f.guia)
    _e(root, "cbc:ProfileID", PEPPOL_PROCESO)
    _e(root, "cbc:ID", f.numero)
    _e(root, "cbc:IssueDate", f.fecha)
    if f.vencimiento:
        _e(root, "cbc:DueDate", f.vencimiento)
    _e(root, "cbc:InvoiceTypeCode", f.tipo)
    if f.nota:
        _e(root, "cbc:Note", f.nota)
    _e(root, "cbc:DocumentCurrencyCode", f.moneda)
    if f.referencia_comprador:
        _e(root, "cbc:BuyerReference", f.referencia_comprador)
    if f.periodo_inicio or f.periodo_fin:
        per = _e(root, "cac:InvoicePeriod")
        if f.periodo_inicio:
            _e(per, "cbc:StartDate", f.periodo_inicio)
        if f.periodo_fin:
            _e(per, "cbc:EndDate", f.periodo_fin)
    if f.referencia_pedido:
        _e(_e(root, "cac:OrderReference"), "cbc:ID", f.referencia_pedido)
    _parte(root, "cac:AccountingSupplierParty", f.vendedor)
    _parte(root, "cac:AccountingCustomerParty", f.comprador)
    if f.entrega:
        _e(_e(root, "cac:Delivery"), "cbc:ActualDeliveryDate", f.entrega)
    if f.medio_pago:
        pm = _e(root, "cac:PaymentMeans")
        _e(pm, "cbc:PaymentMeansCode", f.medio_pago)
        if f.referencia_pago:
            _e(pm, "cbc:PaymentID", f.referencia_pago)
        if f.iban:
            acc = _e(pm, "cac:PayeeFinancialAccount")
            _e(acc, "cbc:ID", f.iban)
            if f.bic:
                _e(_e(acc, "cac:FinancialInstitutionBranch"), "cbc:ID", f.bic)
    if f.condiciones_pago:
        _e(_e(root, "cac:PaymentTerms"), "cbc:Note", f.condiciones_pago)
    tt = _e(root, "cac:TaxTotal")
    _e(tt, "cbc:TaxAmount", f"{t['iva']:.2f}", **m)
    for d in f.desglose():
        st = _e(tt, "cac:TaxSubtotal")
        _e(st, "cbc:TaxableAmount", f"{d['base']:.2f}", **m)
        _e(st, "cbc:TaxAmount", f"{d['cuota']:.2f}", **m)
        _vat(st, d["categoria"], d["tasa"], d["motivo"], "cac:TaxCategory")
    lm = _e(root, "cac:LegalMonetaryTotal")
    _e(lm, "cbc:LineExtensionAmount", f"{t['lineas']:.2f}", **m)
    _e(lm, "cbc:TaxExclusiveAmount", f"{t['base']:.2f}", **m)
    _e(lm, "cbc:TaxInclusiveAmount", f"{t['total']:.2f}", **m)
    if t["pagado"]:
        _e(lm, "cbc:PrepaidAmount", f"{t['pagado']:.2f}", **m)
    _e(lm, "cbc:PayableAmount", f"{t['a_pagar']:.2f}", **m)
    for ln in f.lineas:
        il = _e(root, "cac:InvoiceLine")
        _e(il, "cbc:ID", ln.id)
        _e(il, "cbc:InvoicedQuantity", num(ln.cantidad), unitCode=ln.unidad)
        _e(il, "cbc:LineExtensionAmount", f"{ln.importe:.2f}", **m)
        item = _e(il, "cac:Item")
        if ln.descripcion:
            _e(item, "cbc:Description", ln.descripcion)
        _e(item, "cbc:Name", ln.nombre)
        _vat(item, ln.iva_categoria, ln.iva_tasa, "", "cac:ClassifiedTaxCategory")
        _e(_e(il, "cac:Price"), "cbc:PriceAmount", num(ln.precio), **m)
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", pretty_print=True)


# ------------------------------------------------------------------ lectura
NO_SOPORTADO = {
    "cac:AllowanceCharge": "allowances/charges (BG-20/BG-21/BG-27/BG-28)",
    "cac:AdditionalDocumentReference": "supporting documents (BG-24)",
    "cac:ContractDocumentReference": "contract reference (BT-12)",
    "cac:BillingReference": "preceding invoice reference (BG-3)",
    "cac:PayeeParty": "payee (BG-10)",
    "cac:TaxRepresentativeParty": "tax representative (BG-11)",
    "cac:DeliveryLocation": "deliver-to location (BG-15)",
    "cac:DeliveryParty": "deliver-to party (BG-13)",
    "cbc:TaxCurrencyCode": "VAT accounting currency (BT-6)",
    "cbc:AccountingCost": "accounting reference (BT-19/BT-133)",
    "cac:AdditionalItemProperty": "item attributes (BG-32)",
    "cbc:PayableRoundingAmount": "rounding amount (BT-114)",
    "cbc:CompanyLegalForm": "legal registration (BT-30/BT-47)",
    "cac:PartyIdentification": "party identifiers (BT-29/BT-46)",
    "cac:PartyName": "trading name (BT-28/BT-45)",
    "cac:PaymentMandate": "direct debit (BG-19)",
    "cac:CardAccount": "card payment (BG-18)",
    "cac:SellersItemIdentification": "item identifiers (BT-155)",
    "cac:StandardItemIdentification": "item identifiers (BT-157)",
    "cac:CommodityClassification": "item classification (BT-158)",
    "cac:OriginCountry": "item country of origin (BT-159)",
    "cbc:BaseQuantity": "price base quantity (BT-149)",
    "cac:Price/cac:AllowanceCharge": "gross price / price discount (BT-147/BT-148)",
    "cbc:TaxExemptionReasonCode": "VAT exemption reason code (BT-121)",
    "cbc:AdditionalStreetName": "address lines 2/3 and country subdivision",
    "cac:AddressLine": "address lines 2/3 and country subdivision",
    "cbc:CountrySubentity": "address lines 2/3 and country subdivision",
    "cbc:ProjectReference": "project reference (BT-11)",
    "cac:ProjectReference": "project reference (BT-11)",
    "cac:DespatchDocumentReference": "despatch advice reference (BT-16)",
    "cac:ReceiptDocumentReference": "receiving advice reference (BT-15)",
    "cac:OriginatorDocumentReference": "tender reference (BT-17)",
    "cbc:TaxPointDate": "VAT point date (BT-7)",
    "cac:InvoiceLine/cbc:Note": "line notes (BT-127)",
    "cac:InvoiceLine/cac:InvoicePeriod": "invoice line period (BG-26)",
    "cac:OrderReference/cbc:SalesOrderID": "sales order reference (BT-14)",
    "cbc:Description[not(parent::cac:Item)]": "unsupported description element",
    "cac:InvoicePeriod/cbc:DescriptionCode": "VAT point date code (BT-8)",
    "cac:InvoiceLine/cac:OrderLineReference": "order line reference (BT-132)",
    "cac:InvoiceLine/cac:DocumentReference": "line object identifier (BT-128)",
}


def _t(el, xp):
    r = el.xpath(xp, namespaces=NS)
    return r[0].strip() if r else ""


def _leer_parte(p) -> Parte:
    return Parte(nombre=_t(p, "cac:PartyLegalEntity/cbc:RegistrationName/text()"), pais=_t(p, "cac:PostalAddress/cac:Country/cbc:IdentificationCode/text()"),
                 ciudad=_t(p, "cac:PostalAddress/cbc:CityName/text()"), cp=_t(p, "cac:PostalAddress/cbc:PostalZone/text()"),
                 calle=_t(p, "cac:PostalAddress/cbc:StreetName/text()"),
                 id_iva=_t(p, "cac:PartyTaxScheme[cac:TaxScheme/cbc:ID='VAT']/cbc:CompanyID/text()"),
                 email=_t(p, "cbc:EndpointID[@schemeID='EM']/text()"), contacto=_t(p, "cac:Contact/cbc:Name/text()"),
                 telefono=_t(p, "cac:Contact/cbc:Telephone/text()"), contacto_email=_t(p, "cac:Contact/cbc:ElectronicMail/text()"),
                 id_legal=_t(p, "cac:PartyLegalEntity/cbc:CompanyID/text()"), id_legal_esquema=_t(p, "cac:PartyLegalEntity/cbc:CompanyID/@schemeID"))


def desde_xml(xml: bytes) -> Factura:
    from .validar import PARSER, seguro
    root = etree.fromstring(seguro(xml), PARSER)
    if root.tag != f"{{{INV}}}Invoice":
        raise ValueError("not a UBL Invoice / no es una factura UBL (las notas de crédito no están cubiertas)")
    faltan = sorted({v for k, v in NO_SOPORTADO.items() if root.xpath(f"//{k}", namespaces=NS)})
    if root.xpath("//cbc:EndpointID[not(@schemeID='EM')]|cac:AccountingSupplierParty//cac:PartyTaxScheme[not(cac:TaxScheme/cbc:ID='VAT')]", namespaces=NS):
        faltan.append("party ids other than VAT number / e-mail address")
    if len(root.xpath("cbc:Note", namespaces=NS)) > 1:
        faltan.append("multiple or coded notes")
    if len(root.xpath("cac:PaymentMeans", namespaces=NS)) > 1 or len(root.xpath("cac:PaymentTerms", namespaces=NS)) > 1:
        faltan.append("several payment means or terms")
    if root.xpath("cbc:Note[starts-with(., '#')]", namespaces=NS):
        faltan.append("multiple or coded notes")
    tipo = _t(root, "cbc:InvoiceTypeCode/text()")
    if tipo != "380":
        faltan.append(f"document type {tipo} (only 380)")
    if faltan:
        raise NoSoportado("not covered by the common model / no cubierto por el modelo común: " + "; ".join(sorted(set(faltan))))
    lineas = []
    for il in root.xpath("cac:InvoiceLine", namespaces=NS):
        q = il.xpath("cbc:InvoicedQuantity", namespaces=NS)[0]
        ln = Linea(id=_t(il, "cbc:ID/text()"), nombre=_t(il, "cac:Item/cbc:Name/text()"), cantidad=dec(q.text), unidad=q.get("unitCode", "C62"),
                   precio=dec(_t(il, "cac:Price/cbc:PriceAmount/text()")), iva_categoria=_t(il, "cac:Item/cac:ClassifiedTaxCategory/cbc:ID/text()"),
                   iva_tasa=dec(_t(il, "cac:Item/cac:ClassifiedTaxCategory/cbc:Percent/text()") or "0"),
                   descripcion=_t(il, "cac:Item/cbc:Description/text()"))
        declarado = _t(il, "cbc:LineExtensionAmount/text()")
        if declarado and dec(declarado) != ln.importe:
            raise NoSoportado(f"line {ln.id}: amount {declarado} is not quantity x price; not covered / importe de línea no es cantidad x precio")
        lineas.append(ln)
    motivos = {}
    for tc in root.xpath("cac:TaxTotal/cac:TaxSubtotal/cac:TaxCategory", namespaces=NS):
        m = _t(tc, "cbc:TaxExemptionReason/text()")
        if m:
            motivos[_t(tc, "cbc:ID/text()")] = m
    guia = _t(root, "cbc:CustomizationID/text()")
    f = Factura(numero=_t(root, "cbc:ID/text()"), fecha=_t(root, "cbc:IssueDate/text()"), moneda=_t(root, "cbc:DocumentCurrencyCode/text()"),
                vendedor=_leer_parte(root.xpath("cac:AccountingSupplierParty/cac:Party", namespaces=NS)[0]),
                comprador=_leer_parte(root.xpath("cac:AccountingCustomerParty/cac:Party", namespaces=NS)[0]),
                lineas=lineas, perfil="xrechnung" if guia.startswith(XRECHNUNG.split("_3.0")[0]) else "en16931", tipo=tipo,
                vencimiento=_t(root, "cbc:DueDate/text()"), entrega=_t(root, "cac:Delivery/cbc:ActualDeliveryDate/text()"),
                referencia_comprador=_t(root, "cbc:BuyerReference/text()"), nota=_t(root, "cbc:Note/text()"),
                condiciones_pago=_t(root, "cac:PaymentTerms/cbc:Note/text()"), medio_pago=_t(root, "cac:PaymentMeans/cbc:PaymentMeansCode/text()"),
                iban=_t(root, "cac:PaymentMeans/cac:PayeeFinancialAccount/cbc:ID/text()"),
                bic=_t(root, "cac:PaymentMeans/cac:PayeeFinancialAccount/cac:FinancialInstitutionBranch/cbc:ID/text()"),
                motivos_exencion=motivos, pagado=dec(_t(root, "cac:LegalMonetaryTotal/cbc:PrepaidAmount/text()") or "0"),
                referencia_pedido=_t(root, "cac:OrderReference/cbc:ID/text()"), referencia_pago=_t(root, "cac:PaymentMeans/cbc:PaymentID/text()"),
                periodo_inicio=_t(root, "cac:InvoicePeriod/cbc:StartDate/text()"), periodo_fin=_t(root, "cac:InvoicePeriod/cbc:EndDate/text()"))
    _comprobar_totales(f, dec(_t(root, "cac:LegalMonetaryTotal/cbc:PayableAmount/text()") or "0"))
    return f
