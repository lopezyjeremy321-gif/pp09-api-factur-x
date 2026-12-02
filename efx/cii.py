"""UN/CEFACT CII D16B (la sintaxis de Factur-X / ZUGFeRD y de XRechnung CII): modelo común <-> XML."""
from __future__ import annotations

from decimal import Decimal

from lxml import etree

from .modelo import EN16931, PEPPOL_PROCESO, XRECHNUNG, Factura, Linea, NoSoportado, Parte, dec, num

RSM = "urn:un:unece:uncefact:data:standard:CrossIndustryInvoice:100"
RAM = "urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100"
UDT = "urn:un:unece:uncefact:data:standard:UnqualifiedDataType:100"
QDT = "urn:un:unece:uncefact:data:standard:QualifiedDataType:100"
NS = {"rsm": RSM, "ram": RAM, "udt": UDT, "qdt": QDT}


def _e(parent, tag, text=None, **attrs):
    pre, name = tag.split(":")
    el = etree.SubElement(parent, f"{{{NS[pre]}}}{name}", **attrs)
    if text is not None:
        el.text = str(text)
    return el


def _fecha(parent, tag, iso):
    w = _e(parent, tag)
    _e(w, "udt:DateTimeString", iso.replace("-", ""), format="102")


def _parte(parent, tag, p: Parte):
    tp = _e(parent, tag)
    _e(tp, "ram:Name", p.nombre)
    if p.id_legal:
        _e(_e(tp, "ram:SpecifiedLegalOrganization"), "ram:ID", p.id_legal, **({"schemeID": p.id_legal_esquema} if p.id_legal_esquema else {}))
    if p.contacto or p.telefono or p.contacto_email:
        c = _e(tp, "ram:DefinedTradeContact")
        if p.contacto:
            _e(c, "ram:PersonName", p.contacto)
        if p.telefono:
            _e(_e(c, "ram:TelephoneUniversalCommunication"), "ram:CompleteNumber", p.telefono)
        if p.contacto_email:
            _e(_e(c, "ram:EmailURIUniversalCommunication"), "ram:URIID", p.contacto_email)
    a = _e(tp, "ram:PostalTradeAddress")
    if p.cp:
        _e(a, "ram:PostcodeCode", p.cp)
    if p.calle:
        _e(a, "ram:LineOne", p.calle)
    if p.ciudad:
        _e(a, "ram:CityName", p.ciudad)
    _e(a, "ram:CountryID", p.pais)
    if p.email:
        _e(_e(tp, "ram:URIUniversalCommunication"), "ram:URIID", p.email, schemeID="EM")
    if p.id_iva:
        _e(_e(tp, "ram:SpecifiedTaxRegistration"), "ram:ID", p.id_iva, schemeID="VA")


def a_xml(f: Factura) -> bytes:
    t = f.totales()
    root = etree.Element(f"{{{RSM}}}CrossIndustryInvoice", nsmap={"rsm": RSM, "ram": RAM, "udt": UDT, "qdt": QDT})
    ctx = _e(root, "rsm:ExchangedDocumentContext")
    _e(_e(ctx, "ram:BusinessProcessSpecifiedDocumentContextParameter"), "ram:ID", PEPPOL_PROCESO)
    _e(_e(ctx, "ram:GuidelineSpecifiedDocumentContextParameter"), "ram:ID", f.guia)
    doc = _e(root, "rsm:ExchangedDocument")
    _e(doc, "ram:ID", f.numero)
    _e(doc, "ram:TypeCode", f.tipo)
    _fecha(doc, "ram:IssueDateTime", f.fecha)
    if f.nota:
        _e(_e(doc, "ram:IncludedNote"), "ram:Content", f.nota)
    tx = _e(root, "rsm:SupplyChainTradeTransaction")
    for ln in f.lineas:
        it = _e(tx, "ram:IncludedSupplyChainTradeLineItem")
        _e(_e(it, "ram:AssociatedDocumentLineDocument"), "ram:LineID", ln.id)
        prod = _e(it, "ram:SpecifiedTradeProduct")
        _e(prod, "ram:Name", ln.nombre)
        if ln.descripcion:
            _e(prod, "ram:Description", ln.descripcion)
        _e(_e(_e(it, "ram:SpecifiedLineTradeAgreement"), "ram:NetPriceProductTradePrice"), "ram:ChargeAmount", num(ln.precio))
        _e(_e(it, "ram:SpecifiedLineTradeDelivery"), "ram:BilledQuantity", num(ln.cantidad), unitCode=ln.unidad)
        st = _e(it, "ram:SpecifiedLineTradeSettlement")
        tax = _e(st, "ram:ApplicableTradeTax")
        _e(tax, "ram:TypeCode", "VAT")
        _e(tax, "ram:CategoryCode", ln.iva_categoria)
        if ln.iva_categoria != "O":
            _e(tax, "ram:RateApplicablePercent", num(ln.iva_tasa))
        _e(_e(st, "ram:SpecifiedTradeSettlementLineMonetarySummation"), "ram:LineTotalAmount", f"{ln.importe:.2f}")
    ag = _e(tx, "ram:ApplicableHeaderTradeAgreement")
    if f.referencia_comprador:
        _e(ag, "ram:BuyerReference", f.referencia_comprador)
    _parte(ag, "ram:SellerTradeParty", f.vendedor)
    _parte(ag, "ram:BuyerTradeParty", f.comprador)
    if f.referencia_pedido:
        _e(_e(ag, "ram:BuyerOrderReferencedDocument"), "ram:IssuerAssignedID", f.referencia_pedido)
    dl = _e(tx, "ram:ApplicableHeaderTradeDelivery")
    if f.entrega:
        _fecha(_e(dl, "ram:ActualDeliverySupplyChainEvent"), "ram:OccurrenceDateTime", f.entrega)
    s = _e(tx, "ram:ApplicableHeaderTradeSettlement")
    if f.referencia_pago:
        _e(s, "ram:PaymentReference", f.referencia_pago)
    _e(s, "ram:InvoiceCurrencyCode", f.moneda)
    if f.medio_pago:
        pm = _e(s, "ram:SpecifiedTradeSettlementPaymentMeans")
        _e(pm, "ram:TypeCode", f.medio_pago)
        if f.iban:
            _e(_e(pm, "ram:PayeePartyCreditorFinancialAccount"), "ram:IBANID", f.iban)
        if f.bic:
            _e(_e(pm, "ram:PayeeSpecifiedCreditorFinancialInstitution"), "ram:BICID", f.bic)
    for d in f.desglose():
        tax = _e(s, "ram:ApplicableTradeTax")
        _e(tax, "ram:CalculatedAmount", f"{d['cuota']:.2f}")
        _e(tax, "ram:TypeCode", "VAT")
        if d["motivo"]:
            _e(tax, "ram:ExemptionReason", d["motivo"])
        _e(tax, "ram:BasisAmount", f"{d['base']:.2f}")
        _e(tax, "ram:CategoryCode", d["categoria"])
        if d["categoria"] != "O":
            _e(tax, "ram:RateApplicablePercent", num(d["tasa"]))
    if f.periodo_inicio or f.periodo_fin:
        per = _e(s, "ram:BillingSpecifiedPeriod")
        if f.periodo_inicio:
            _fecha(per, "ram:StartDateTime", f.periodo_inicio)
        if f.periodo_fin:
            _fecha(per, "ram:EndDateTime", f.periodo_fin)
    if f.condiciones_pago or f.vencimiento:
        pt = _e(s, "ram:SpecifiedTradePaymentTerms")
        if f.condiciones_pago:
            _e(pt, "ram:Description", f.condiciones_pago)
        if f.vencimiento:
            _fecha(pt, "ram:DueDateDateTime", f.vencimiento)
    ms = _e(s, "ram:SpecifiedTradeSettlementHeaderMonetarySummation")
    _e(ms, "ram:LineTotalAmount", f"{t['lineas']:.2f}")
    _e(ms, "ram:TaxBasisTotalAmount", f"{t['base']:.2f}")
    _e(ms, "ram:TaxTotalAmount", f"{t['iva']:.2f}", currencyID=f.moneda)
    _e(ms, "ram:GrandTotalAmount", f"{t['total']:.2f}")
    if t["pagado"]:
        _e(ms, "ram:TotalPrepaidAmount", f"{t['pagado']:.2f}")
    _e(ms, "ram:DuePayableAmount", f"{t['a_pagar']:.2f}")
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", pretty_print=True)


# ------------------------------------------------------------------ lectura
# Elementos que el modelo común no cubre: si aparecen, se rechaza la conversión (no se pierden datos en silencio).
NO_SOPORTADO = {
    "ram:SpecifiedTradeAllowanceCharge": "allowances/charges (BG-20/BG-21/BG-27/BG-28)",
    "ram:AdditionalReferencedDocument": "supporting documents (BG-24)",
    "ram:ContractReferencedDocument": "contract reference (BT-12)",
    "ram:InvoiceReferencedDocument": "preceding invoice reference (BG-3)",
    "ram:PayeeTradeParty": "payee (BG-10)",
    "ram:SellerTaxRepresentativeTradeParty": "tax representative (BG-11)",
    "ram:ShipToTradeParty": "deliver-to party (BG-13)",
    "ram:TaxCurrencyCode": "VAT accounting currency (BT-6)",
    "ram:ReceivableSpecifiedTradeAccountingAccount": "accounting reference (BT-19/BT-133)",
    "ram:ApplicableProductCharacteristic": "item attributes (BG-32)",
    "ram:GrossPriceProductTradePrice": "gross price / price discount (BT-147/BT-148)",
    "ram:RoundingAmount": "rounding amount (BT-114)",
    "ram:GlobalID": "party global identifiers (BT-29/BT-46)",
    "ram:DirectDebitMandateID": "direct debit (BG-19)",
    "ram:ApplicableTradeSettlementFinancialCard": "card payment (BG-18)",
    "ram:SellerAssignedID": "item identifiers (BT-155)",
    "ram:BuyerAssignedID": "item identifiers (BT-156)",
    "ram:SpecifiedTradeProduct/ram:GlobalID": "item identifiers (BT-157)",
    "ram:DesignatedProductClassification": "item classification (BT-158)",
    "ram:OriginTradeCountry": "item country of origin (BT-159)",
    "ram:SellerOrderReferencedDocument": "sales order reference (BT-14)",
    "ram:SpecifiedProcuringProject": "project reference (BT-11)",
    "ram:DespatchAdviceReferencedDocument": "despatch advice reference (BT-16)",
    "ram:ReceivingAdviceReferencedDocument": "receiving advice reference (BT-15)",
    "ram:TaxPointDate": "VAT point date (BT-7)",
    "ram:DueDateTypeCode": "VAT point date code (BT-8)",
    "ram:SpecifiedTradeSettlementPaymentMeans/ram:Information": "payment means text (BT-82)",
    "ram:PayerPartyDebtorFinancialAccount": "direct debit (BG-19)",
    "ram:PayeePartyCreditorFinancialAccount/ram:AccountName": "payment account name (BT-85)",
    "ram:PayeePartyCreditorFinancialAccount/ram:ProprietaryID": "non-IBAN account (BT-84)",
    "ram:SpecifiedLineTradeAgreement/ram:BuyerOrderReferencedDocument": "order line reference (BT-132)",
    "ram:SpecifiedLineTradeSettlement/ram:BillingSpecifiedPeriod": "invoice line period (BG-26)",
    "ram:SpecifiedLegalOrganization/ram:TradingBusinessName": "trading name (BT-28/BT-45)",
    "ram:SpecifiedLineTradeSettlement/ram:AdditionalReferencedDocument": "line object identifier (BT-128)",
    "ram:SpecifiedTradeProduct/ram:SellerAssignedID": "item identifiers (BT-155)",
    "ram:SpecifiedTaxRegistration/ram:ID[@schemeID='FC']": "seller tax registration (BT-32)",
}


def _t(el, xp):
    r = el.xpath(xp, namespaces=NS)
    return r[0].strip() if r else ""


def _fecha_iso(s: str) -> str:
    s = s.strip()
    return f"{s[:4]}-{s[4:6]}-{s[6:8]}" if len(s) == 8 else s


def _leer_parte(p) -> Parte:
    return Parte(nombre=_t(p, "ram:Name/text()"), pais=_t(p, "ram:PostalTradeAddress/ram:CountryID/text()"),
                 ciudad=_t(p, "ram:PostalTradeAddress/ram:CityName/text()"), cp=_t(p, "ram:PostalTradeAddress/ram:PostcodeCode/text()"),
                 calle=_t(p, "ram:PostalTradeAddress/ram:LineOne/text()"),
                 id_iva=_t(p, "ram:SpecifiedTaxRegistration/ram:ID[@schemeID='VA']/text()"),
                 email=_t(p, "ram:URIUniversalCommunication/ram:URIID[@schemeID='EM']/text()"),
                 contacto=_t(p, "ram:DefinedTradeContact/ram:PersonName/text()"),
                 telefono=_t(p, "ram:DefinedTradeContact/ram:TelephoneUniversalCommunication/ram:CompleteNumber/text()"),
                 contacto_email=_t(p, "ram:DefinedTradeContact/ram:EmailURIUniversalCommunication/ram:URIID/text()"),
                 id_legal=_t(p, "ram:SpecifiedLegalOrganization/ram:ID/text()"), id_legal_esquema=_t(p, "ram:SpecifiedLegalOrganization/ram:ID/@schemeID"))


def desde_xml(xml: bytes) -> Factura:
    from .validar import PARSER, seguro
    root = etree.fromstring(seguro(xml), PARSER)
    if root.tag != f"{{{RSM}}}CrossIndustryInvoice":
        raise ValueError("not a CII invoice / no es una factura CII")
    faltan = sorted({v for k, v in NO_SOPORTADO.items() if v and root.xpath(f"//{k.strip()}", namespaces=NS)})
    # Partes con más de un id fiscal o direcciones electrónicas que no sean correo: tampoco se cubren.
    for p in root.xpath("//ram:SellerTradeParty|//ram:BuyerTradeParty", namespaces=NS):
        if p.xpath("ram:SpecifiedTaxRegistration/ram:ID[@schemeID='FC']|ram:ID|ram:URIUniversalCommunication/ram:URIID[not(@schemeID='EM')]", namespaces=NS):
            faltan.append("party ids other than VAT number / e-mail address")
            break
    if root.xpath("//ram:IncludedNote[count(ram:Content) > 0][position() > 1]|//ram:IncludedNote/ram:SubjectCode|//ram:IncludedSupplyChainTradeLineItem/ram:IncludedNote", namespaces=NS):
        faltan.append("multiple or coded notes")
    if root.xpath("//ram:PostalTradeAddress/ram:LineTwo|//ram:PostalTradeAddress/ram:LineThree|//ram:PostalTradeAddress/ram:CountrySubDivisionName", namespaces=NS):
        faltan.append("address lines 2/3 and country subdivision")
    if len(root.xpath("//ram:SpecifiedTradeSettlementPaymentMeans", namespaces=NS)) > 1 or len(root.xpath("//ram:SpecifiedTradePaymentTerms", namespaces=NS)) > 1:
        faltan.append("several payment means or terms")
    tipo = _t(root, "rsm:ExchangedDocument/ram:TypeCode/text()")
    if tipo != "380":
        faltan.append(f"document type {tipo} (only 380)")
    if faltan:
        raise NoSoportado("not covered by the common model / no cubierto por el modelo común: " + "; ".join(sorted(set(faltan))))
    guia = _t(root, "rsm:ExchangedDocumentContext/ram:GuidelineSpecifiedDocumentContextParameter/ram:ID/text()")
    s = root.xpath("//ram:ApplicableHeaderTradeSettlement", namespaces=NS)[0]
    lineas = []
    for it in root.xpath("//ram:IncludedSupplyChainTradeLineItem", namespaces=NS):
        q = it.xpath("ram:SpecifiedLineTradeDelivery/ram:BilledQuantity", namespaces=NS)[0]
        precio = dec(_t(it, "ram:SpecifiedLineTradeAgreement/ram:NetPriceProductTradePrice/ram:ChargeAmount/text()"))
        base_q = _t(it, "ram:SpecifiedLineTradeAgreement/ram:NetPriceProductTradePrice/ram:BasisQuantity/text()")
        if base_q and dec(base_q) != 1:
            raise NoSoportado("not covered by the common model / no cubierto por el modelo común: price base quantity (BT-149)")
        ln = Linea(id=_t(it, "ram:AssociatedDocumentLineDocument/ram:LineID/text()"), nombre=_t(it, "ram:SpecifiedTradeProduct/ram:Name/text()"),
                   cantidad=dec(q.text), unidad=q.get("unitCode", "C62"), precio=precio,
                   iva_categoria=_t(it, "ram:SpecifiedLineTradeSettlement/ram:ApplicableTradeTax/ram:CategoryCode/text()"),
                   iva_tasa=dec(_t(it, "ram:SpecifiedLineTradeSettlement/ram:ApplicableTradeTax/ram:RateApplicablePercent/text()") or "0"),
                   descripcion=_t(it, "ram:SpecifiedTradeProduct/ram:Description/text()"))
        declarado = _t(it, "ram:SpecifiedLineTradeSettlement/ram:SpecifiedTradeSettlementLineMonetarySummation/ram:LineTotalAmount/text()")
        if declarado and dec(declarado) != ln.importe:
            raise NoSoportado(f"line {ln.id}: amount {declarado} is not quantity x price; not covered / importe de línea no es cantidad x precio")
        lineas.append(ln)
    motivos = {}
    for tx in s.xpath("ram:ApplicableTradeTax", namespaces=NS):
        m = _t(tx, "ram:ExemptionReason/text()")
        if m:
            motivos[_t(tx, "ram:CategoryCode/text()")] = m
        if _t(tx, "ram:ExemptionReasonCode/text()"):
            raise NoSoportado("not covered by the common model / no cubierto por el modelo común: VAT exemption reason code (BT-121)")
    perfil = "xrechnung" if guia.startswith(XRECHNUNG.split("_3.0")[0]) else "en16931"
    if guia not in (XRECHNUNG, EN16931) and perfil != "xrechnung":
        perfil = "en16931"
    f = Factura(numero=_t(root, "rsm:ExchangedDocument/ram:ID/text()"),
                fecha=_fecha_iso(_t(root, "rsm:ExchangedDocument/ram:IssueDateTime/udt:DateTimeString/text()")),
                moneda=_t(s, "ram:InvoiceCurrencyCode/text()"),
                vendedor=_leer_parte(root.xpath("//ram:SellerTradeParty", namespaces=NS)[0]),
                comprador=_leer_parte(root.xpath("//ram:BuyerTradeParty", namespaces=NS)[0]),
                lineas=lineas, perfil=perfil, tipo=tipo,
                vencimiento=_fecha_iso(_t(s, "ram:SpecifiedTradePaymentTerms/ram:DueDateDateTime/udt:DateTimeString/text()")),
                entrega=_fecha_iso(_t(root, "//ram:ApplicableHeaderTradeDelivery/ram:ActualDeliverySupplyChainEvent/ram:OccurrenceDateTime/udt:DateTimeString/text()")),
                referencia_comprador=_t(root, "//ram:ApplicableHeaderTradeAgreement/ram:BuyerReference/text()"),
                nota=_t(root, "rsm:ExchangedDocument/ram:IncludedNote/ram:Content/text()"),
                condiciones_pago=_t(s, "ram:SpecifiedTradePaymentTerms/ram:Description/text()"),
                medio_pago=_t(s, "ram:SpecifiedTradeSettlementPaymentMeans/ram:TypeCode/text()"),
                iban=_t(s, "ram:SpecifiedTradeSettlementPaymentMeans/ram:PayeePartyCreditorFinancialAccount/ram:IBANID/text()"),
                bic=_t(s, "ram:SpecifiedTradeSettlementPaymentMeans/ram:PayeeSpecifiedCreditorFinancialInstitution/ram:BICID/text()"),
                motivos_exencion=motivos, pagado=dec(_t(s, "ram:SpecifiedTradeSettlementHeaderMonetarySummation/ram:TotalPrepaidAmount/text()") or "0"),
                referencia_pedido=_t(root, "//ram:ApplicableHeaderTradeAgreement/ram:BuyerOrderReferencedDocument/ram:IssuerAssignedID/text()"),
                referencia_pago=_t(s, "ram:PaymentReference/text()"),
                periodo_inicio=_fecha_iso(_t(s, "ram:BillingSpecifiedPeriod/ram:StartDateTime/udt:DateTimeString/text()")),
                periodo_fin=_fecha_iso(_t(s, "ram:BillingSpecifiedPeriod/ram:EndDateTime/udt:DateTimeString/text()")))
    _comprobar_totales(f, dec(_t(s, "ram:SpecifiedTradeSettlementHeaderMonetarySummation/ram:DuePayableAmount/text()") or "0"))
    return f


def _comprobar_totales(f: Factura, declarado: Decimal):
    if f.totales()["a_pagar"] != declarado:
        raise NoSoportado(f"recomputed amount due {f.totales()['a_pagar']} differs from declared {declarado}; not converted / el importe recalculado no coincide")
