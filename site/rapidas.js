// Revisión rápida EN 16931 / XRechnung en el navegador: 20 reglas de campos obligatorios y aritmética.
// Misma lógica que efx/rapidas.py (un test la compara con node). La factura no sale de su navegador.
// No sustituye a la validación oficial (XSD + Schematron) de la API.
"use strict";
const EFX = {
  REGLAS: ["BR-01", "BR-02", "BR-03", "BR-05", "BR-06", "BR-07", "BR-09", "BR-11", "BR-16", "BR-25", "BR-27", "BR-CO-09", "BR-CO-10",
    "BR-CO-14", "BR-CO-15", "BR-CO-16", "BR-CO-17", "BR-CO-25", "BR-DE-15", "XR-SCENARIO"],
  XR_IDS: (() => {
    const xr = "urn:cen.eu:en16931:2017#compliant#urn:xeinkauf.de:kosit:xrechnung_3.0";
    return [xr, xr + "#conformant#urn:xeinkauf.de:kosit:extension:xrechnung_3.0", xr + "#compliant#urn:xeinkauf.de:kosit:xrechnung:cvd_0.9"];
  })(),
  roundHalfUp(x) { return Math.floor(x + 0.5 + 1e-9); },
  cent(s) {
    s = (s || "").trim();
    if (!EFX.NUM.test(s)) return null;
    return EFX.roundHalfUp(parseFloat(s) * 100);
  },
  NUM: /^[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?$/,
  tasa(s) { s = (s || "").trim(); return EFX.NUM.test(s) ? parseFloat(s) : 0; },
  revisar(d) {
    const t = d.totales, lineas = d.lineas, desg = d.desglose;
    const sumaLineas = lineas.reduce((a, l) => a + (l.importe || 0), 0);
    const sumaCuotas = desg.reduce((a, x) => a + (x.cuota || 0), 0);
    const xr = d.guia.toLowerCase().includes("xrechnung");
    const okIva = (v) => !v || (v.length > 2 && /^[A-Za-z]{2}$/.test(v.slice(0, 2)) && v.slice(0, 2).toUpperCase() === v.slice(0, 2));
    const nn = (...xs) => xs.every((x) => x !== null && x !== undefined);
    const r = {
      "BR-01": !!d.guia, "BR-02": !!d.numero, "BR-03": !!d.fecha, "BR-05": !!d.moneda,
      "BR-06": !!d.vendedor.nombre, "BR-07": !!d.comprador.nombre, "BR-09": !!d.vendedor.pais,
      "BR-11": !!d.comprador.pais, "BR-16": lineas.length > 0, "BR-25": lineas.every((l) => !!l.nombre),
      "BR-27": lineas.every((l) => (l.precio || 0) >= 0),
      "BR-CO-09": okIva(d.vendedor.id_iva) && okIva(d.comprador.id_iva),
      "BR-CO-10": nn(t.lineas) && t.lineas === sumaLineas,
      "BR-CO-14": !nn(t.iva) || t.iva === sumaCuotas,
      "BR-CO-15": nn(t.total, t.base) && t.total === t.base + (t.iva || 0),
      "BR-CO-16": nn(t.a_pagar, t.total) && t.a_pagar === t.total - (t.pagado || 0),
      "BR-CO-17": desg.every((x) => nn(x.cuota, x.base) && x.cuota === EFX.roundHalfUp(x.base * x.tasa / 100)),
      "BR-CO-25": !((t.a_pagar || 0) > 0) || !!(d.vencimiento || d.condiciones),
      "BR-DE-15": !xr || !!d.referencia_comprador,
      "XR-SCENARIO": !xr || EFX.XR_IDS.includes(d.guia),
    };
    return EFX.REGLAS.map((k) => ({ regla: k, ok: !!r[k] }));
  },
  // Extracción con DOM (solo navegador). Mismo resultado que efx/rapidas.py:extraer (comprobado en verify_site.py).
  extraer(doc) {
    const R = doc.documentElement;
    const NS = {
      rsm: "urn:un:unece:uncefact:data:standard:CrossIndustryInvoice:100",
      ram: "urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100",
      udt: "urn:un:unece:uncefact:data:standard:UnqualifiedDataType:100",
      inv: "urn:oasis:names:specification:ubl:schema:xsd:Invoice-2",
      cac: "urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2",
      cbc: "urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2",
    };
    const res = (p) => NS[p] || null;
    const x = (ctx, path) => doc.evaluate("string(" + path + ")", ctx, res, XPathResult.STRING_TYPE, null).stringValue.trim();
    const all = (ctx, path) => { const it = doc.evaluate(path, ctx, res, XPathResult.ORDERED_NODE_SNAPSHOT_TYPE, null); const o = []; for (let i = 0; i < it.snapshotLength; i++) o.push(it.snapshotItem(i)); return o; };
    if (R.namespaceURI === NS.rsm && R.localName === "CrossIndustryInvoice") {
      const s = "//ram:ApplicableHeaderTradeSettlement", ms = s + "/ram:SpecifiedTradeSettlementHeaderMonetarySummation";
      const parte = (tag) => ({ nombre: x(R, `//ram:${tag}/ram:Name`), pais: x(R, `//ram:${tag}/ram:PostalTradeAddress/ram:CountryID`), id_iva: x(R, `//ram:${tag}/ram:SpecifiedTaxRegistration/ram:ID[@schemeID='VA']`) });
      return {
        sintaxis: "cii", guia: x(R, "//ram:GuidelineSpecifiedDocumentContextParameter/ram:ID"), numero: x(R, "/rsm:CrossIndustryInvoice/rsm:ExchangedDocument/ram:ID"),
        fecha: x(R, "/rsm:CrossIndustryInvoice/rsm:ExchangedDocument/ram:IssueDateTime/udt:DateTimeString"), moneda: x(R, s + "/ram:InvoiceCurrencyCode"),
        vendedor: parte("SellerTradeParty"), comprador: parte("BuyerTradeParty"),
        lineas: all(R, "//ram:IncludedSupplyChainTradeLineItem").map((it) => ({ nombre: x(it, "ram:SpecifiedTradeProduct/ram:Name"),
          importe: EFX.cent(x(it, "ram:SpecifiedLineTradeSettlement/ram:SpecifiedTradeSettlementLineMonetarySummation/ram:LineTotalAmount")),
          precio: EFX.cent(x(it, "ram:SpecifiedLineTradeAgreement/ram:NetPriceProductTradePrice/ram:ChargeAmount")) })),
        desglose: all(R, s + "/ram:ApplicableTradeTax").map((t) => ({ categoria: x(t, "ram:CategoryCode"), tasa: EFX.tasa(x(t, "ram:RateApplicablePercent")), base: EFX.cent(x(t, "ram:BasisAmount")), cuota: EFX.cent(x(t, "ram:CalculatedAmount")) })),
        totales: { lineas: EFX.cent(x(R, ms + "/ram:LineTotalAmount")), base: EFX.cent(x(R, ms + "/ram:TaxBasisTotalAmount")), iva: EFX.cent(x(R, ms + "/ram:TaxTotalAmount")),
          total: EFX.cent(x(R, ms + "/ram:GrandTotalAmount")), pagado: EFX.cent(x(R, ms + "/ram:TotalPrepaidAmount")), a_pagar: EFX.cent(x(R, ms + "/ram:DuePayableAmount")) },
        referencia_comprador: x(R, "//ram:ApplicableHeaderTradeAgreement/ram:BuyerReference"),
        vencimiento: x(R, s + "/ram:SpecifiedTradePaymentTerms/ram:DueDateDateTime/udt:DateTimeString"), condiciones: x(R, s + "/ram:SpecifiedTradePaymentTerms/ram:Description"),
      };
    }
    if (R.namespaceURI === NS.inv && R.localName === "Invoice") {
      const lm = "/inv:Invoice/cac:LegalMonetaryTotal";
      const parte = (tag) => ({ nombre: x(R, `/inv:Invoice/cac:${tag}/cac:Party/cac:PartyLegalEntity/cbc:RegistrationName`), pais: x(R, `/inv:Invoice/cac:${tag}/cac:Party/cac:PostalAddress/cac:Country/cbc:IdentificationCode`),
        id_iva: x(R, `/inv:Invoice/cac:${tag}/cac:Party/cac:PartyTaxScheme[cac:TaxScheme/cbc:ID='VAT']/cbc:CompanyID`) });
      const iva = all(R, "/inv:Invoice/cac:TaxTotal/cbc:TaxAmount[@currencyID=/inv:Invoice/cbc:DocumentCurrencyCode]");
      return {
        sintaxis: "ubl", guia: x(R, "/inv:Invoice/cbc:CustomizationID"), numero: x(R, "/inv:Invoice/cbc:ID"), fecha: x(R, "/inv:Invoice/cbc:IssueDate"),
        moneda: x(R, "/inv:Invoice/cbc:DocumentCurrencyCode"), vendedor: parte("AccountingSupplierParty"), comprador: parte("AccountingCustomerParty"),
        lineas: all(R, "/inv:Invoice/cac:InvoiceLine").map((il) => ({ nombre: x(il, "cac:Item/cbc:Name"), importe: EFX.cent(x(il, "cbc:LineExtensionAmount")), precio: EFX.cent(x(il, "cac:Price/cbc:PriceAmount")) })),
        desglose: all(R, "/inv:Invoice/cac:TaxTotal/cac:TaxSubtotal").map((t) => ({ categoria: x(t, "cac:TaxCategory/cbc:ID"), tasa: EFX.tasa(x(t, "cac:TaxCategory/cbc:Percent")), base: EFX.cent(x(t, "cbc:TaxableAmount")), cuota: EFX.cent(x(t, "cbc:TaxAmount")) })),
        totales: { lineas: EFX.cent(x(R, lm + "/cbc:LineExtensionAmount")), base: EFX.cent(x(R, lm + "/cbc:TaxExclusiveAmount")), iva: iva.length ? EFX.cent(iva[0].textContent) : null,
          total: EFX.cent(x(R, lm + "/cbc:TaxInclusiveAmount")), pagado: EFX.cent(x(R, lm + "/cbc:PrepaidAmount")), a_pagar: EFX.cent(x(R, lm + "/cbc:PayableAmount")) },
        referencia_comprador: x(R, "/inv:Invoice/cbc:BuyerReference"), vencimiento: x(R, "/inv:Invoice/cbc:DueDate"), condiciones: x(R, "/inv:Invoice/cac:PaymentTerms/cbc:Note"),
      };
    }
    throw new Error("not a CII or UBL invoice");
  },
};
if (typeof module !== "undefined") module.exports = EFX;

if (typeof document !== "undefined") {
  const form = document.getElementById("revisor");
  if (form) {
    const D = JSON.parse(document.getElementById("datos-revisor").textContent);
    const T = D.textos;
    const out = document.getElementById("rv-salida");
    const el = (tag, cls, txt) => { const e = document.createElement(tag); if (cls) e.className = cls; if (txt !== undefined) e.textContent = txt; return e; };
    const pintar = (xmlTexto, muestra) => {
      out.replaceChildren();
      let datos;
      try {
        if (/<!DOCTYPE|<!ENTITY/i.test(xmlTexto)) throw new Error(T.doctype);
        const doc = new DOMParser().parseFromString(xmlTexto, "application/xml");
        if (doc.getElementsByTagName("parsererror").length) throw new Error(T.malformado);
        datos = EFX.extraer(doc);
      } catch (e) {
        out.append(el("p", "rv-estado mal", T.no_leida + " " + e.message));
        out.dataset.resultado = "error";
        return;
      }
      const res = EFX.revisar(datos);
      const fallos = res.filter((r) => !r.ok);
      const cab = el("p", "rv-estado " + (fallos.length ? "mal" : "bien"), fallos.length === 1 ? T.falla1 : fallos.length ? T.fallan.replace("{n}", fallos.length) : T.todo_ok.replace("{n}", res.length));
      out.append(cab, el("p", "rv-meta", `${datos.sintaxis.toUpperCase()} · ${datos.guia || "—"} · ${datos.numero || "—"}`));
      const ul = el("ul", "rv-reglas");
      for (const r of res) {
        const li = el("li", r.ok ? "ok" : "ko");
        li.append(el("span", "rv-icono", r.ok ? "✓" : "✗"), el("code", "", r.regla), el("span", "", r.ok ? D.descripciones[r.regla] : (D.explicaciones[r.regla] || D.descripciones[r.regla])));
        ul.append(li);
      }
      out.append(ul);
      if (muestra && muestra.oficial) {
        const o = muestra.oficial;
        const p = el("p", "rv-oficial");
        p.append(el("strong", "", T.oficial + " "), document.createTextNode(o.valida ? T.oficial_ok : T.oficial_ko.replace("{r}", o.reglas.join(", "))));
        out.append(p);
      }
      out.dataset.resultado = fallos.length ? "fallos" : "ok";
      out.dataset.fallos = fallos.map((r) => r.regla).join(" ");
    };
    form.addEventListener("submit", async (ev) => {
      ev.preventDefault();
      const archivo = document.getElementById("rv-archivo").files[0];
      if (archivo) { pintar(await archivo.text(), null); return; }
      const sel = document.getElementById("rv-muestra").value;
      const m = D.muestras.find((x) => x.archivo === sel);
      const r = await fetch("/muestras/" + sel);
      pintar(await r.text(), m);
    });
  }
}
