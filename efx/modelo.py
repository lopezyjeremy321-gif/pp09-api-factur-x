"""Modelo común de factura (subconjunto de EN 16931) y cálculo de importes.

Todo lo que entra (JSON de la API, CII, UBL) se convierte a este modelo; todo lo que sale (CII Factur-X, XRechnung CII,
XRechnung UBL, PDF) se genera desde él. Lo que el modelo no cubre se rechaza con un error explícito: nunca se descarta
en silencio un dato de la factura."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from decimal import ROUND_HALF_UP, Decimal

XRECHNUNG = "urn:cen.eu:en16931:2017#compliant#urn:xeinkauf.de:kosit:xrechnung_3.0"
EN16931 = "urn:cen.eu:en16931:2017"
PEPPOL_PROCESO = "urn:fdc:peppol.eu:2017:poacc:billing:01:1.0"
PERFILES = {"xrechnung": XRECHNUNG, "en16931": EN16931}
CATEGORIAS = {"S", "Z", "E", "AE", "K", "G", "O"}
CON_MOTIVO = {"E", "AE", "K", "G", "O"}  # categorías que exigen motivo de exención (BR-E-10, BR-AE-10…)


class NoSoportado(ValueError):
    """La factura usa algo que el modelo común no cubre (se rechaza en vez de perder datos)."""


def dec(x) -> Decimal:
    return Decimal(str(x))


def r2(x) -> Decimal:
    return dec(x).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def num(x: Decimal) -> str:
    """Decimal sin ceros sobrantes para cantidades y tasas ('19', '7.5', '2.5')."""
    s = format(dec(x).normalize(), "f")
    return s


@dataclass
class Parte:
    nombre: str
    pais: str
    ciudad: str = ""
    cp: str = ""
    calle: str = ""
    id_iva: str = ""
    email: str = ""          # dirección electrónica (BT-34 / BT-49), esquema EM
    contacto: str = ""
    telefono: str = ""
    contacto_email: str = ""
    id_legal: str = ""          # BT-30 / BT-47 (p. ej. SIREN en Francia, esquema 0002)
    id_legal_esquema: str = ""


@dataclass
class Linea:
    id: str
    nombre: str
    cantidad: Decimal
    unidad: str
    precio: Decimal
    iva_categoria: str
    iva_tasa: Decimal
    descripcion: str = ""       # BT-154

    @property
    def importe(self) -> Decimal:
        return r2(self.cantidad * self.precio)


@dataclass
class Factura:
    numero: str
    fecha: str                      # AAAA-MM-DD
    moneda: str
    vendedor: Parte
    comprador: Parte
    lineas: list[Linea]
    perfil: str = "en16931"         # en16931 | xrechnung
    tipo: str = "380"
    vencimiento: str = ""
    entrega: str = ""
    referencia_comprador: str = ""  # BT-10 (en XRechnung: Leitweg-ID u otra referencia, obligatoria)
    nota: str = ""
    condiciones_pago: str = ""
    medio_pago: str = "58"          # 58 = transferencia SEPA
    iban: str = ""
    bic: str = ""
    motivos_exencion: dict[str, str] = field(default_factory=dict)   # categoría -> texto (BT-120)
    pagado: Decimal = Decimal("0")  # BT-113
    referencia_pedido: str = ""     # BT-13
    referencia_pago: str = ""       # BT-83
    periodo_inicio: str = ""        # BT-73
    periodo_fin: str = ""           # BT-74

    # ---- importes (BR-CO-10, BR-CO-13, BR-CO-14, BR-CO-15, BR-CO-16) ----
    def desglose(self) -> list[dict]:
        grupos: dict[tuple[str, Decimal], Decimal] = {}
        for ln in self.lineas:
            k = (ln.iva_categoria, dec(ln.iva_tasa))
            grupos[k] = grupos.get(k, Decimal("0")) + ln.importe
        out = []
        for (cat, tasa), base in grupos.items():
            out.append({"categoria": cat, "tasa": tasa, "base": r2(base), "cuota": r2(base * tasa / 100),
                        "motivo": self.motivos_exencion.get(cat, "")})
        return out

    def totales(self) -> dict:
        neto = r2(sum((ln.importe for ln in self.lineas), Decimal("0")))
        iva = r2(sum((d["cuota"] for d in self.desglose()), Decimal("0")))
        total = r2(neto + iva)
        return {"lineas": neto, "base": neto, "iva": iva, "total": total, "pagado": r2(self.pagado), "a_pagar": r2(total - self.pagado)}

    @property
    def guia(self) -> str:
        return PERFILES[self.perfil]

    def a_dict(self) -> dict:
        d = asdict(self)
        return _json(d)


def _json(x):
    if isinstance(x, Decimal):
        return num(x)
    if isinstance(x, dict):
        return {k: _json(v) for k, v in x.items()}
    if isinstance(x, list):
        return [_json(v) for v in x]
    return x


def desde_dict(d: dict) -> Factura:
    """Construye la factura desde el JSON de la API, con comprobaciones básicas (los errores normativos los da Schematron)."""
    try:
        lineas = [Linea(id=str(l.get("id", i + 1)), nombre=l["nombre"], cantidad=dec(l["cantidad"]), unidad=l.get("unidad", "C62"),
                        precio=dec(l["precio"]), iva_categoria=l.get("iva_categoria", "S"), iva_tasa=dec(l.get("iva_tasa", 0)), descripcion=l.get("descripcion", ""))
                  for i, l in enumerate(d["lineas"])]
        f = Factura(numero=d["numero"], fecha=d["fecha"], moneda=d.get("moneda", "EUR"), vendedor=Parte(**d["vendedor"]),
                    comprador=Parte(**d["comprador"]), lineas=lineas, perfil=d.get("perfil", "en16931"), tipo=str(d.get("tipo", "380")),
                    vencimiento=d.get("vencimiento", ""), entrega=d.get("entrega", ""), referencia_comprador=d.get("referencia_comprador", ""),
                    nota=d.get("nota", ""), condiciones_pago=d.get("condiciones_pago", ""), medio_pago=str(d.get("medio_pago", "58")),
                    iban=d.get("iban", ""), bic=d.get("bic", ""), motivos_exencion=d.get("motivos_exencion", {}), pagado=dec(d.get("pagado", 0)),
                    referencia_pedido=d.get("referencia_pedido", ""), referencia_pago=d.get("referencia_pago", ""),
                    periodo_inicio=d.get("periodo_inicio", ""), periodo_fin=d.get("periodo_fin", ""))
    except KeyError as e:
        raise ValueError(f"missing field / falta el campo: {e.args[0]}") from None
    if f.perfil not in PERFILES:
        raise ValueError(f"perfil must be one of {sorted(PERFILES)}")
    if f.tipo not in ("380",):
        raise NoSoportado("only commercial invoices (type 380) are supported / solo facturas comerciales (tipo 380)")
    for ln in f.lineas:
        if ln.iva_categoria not in CATEGORIAS:
            raise ValueError(f"line {ln.id}: VAT category {ln.iva_categoria!r} unknown")
    return f
