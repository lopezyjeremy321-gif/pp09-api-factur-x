"""efx: API y librería para generar, validar y convertir facturas Factur-X / ZUGFeRD y XRechnung (EN 16931)."""
from . import cii, ubl
from .modelo import Factura, NoSoportado, desde_dict


def a_xml(f: Factura, sintaxis: str) -> bytes:
    return cii.a_xml(f) if sintaxis == "cii" else ubl.a_xml(f)


def leer(xml: bytes) -> Factura:
    from .validar import detectar
    return cii.desde_xml(xml) if detectar(xml)["sintaxis"] == "cii" else ubl.desde_xml(xml)


def convertir(xml: bytes, a: str) -> bytes:
    """CII <-> UBL a través del modelo común. Lanza NoSoportado si la factura usa algo que el modelo no cubre."""
    return a_xml(leer(xml), a)


__all__ = ["Factura", "NoSoportado", "desde_dict", "a_xml", "leer", "convertir"]
