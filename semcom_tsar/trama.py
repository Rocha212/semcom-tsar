"""
Trama semantica de 60 bits para el diagnostico del T-SAR.

Implementa la Tabla 4 del informe: cada fractura detectada se describe con
una trama compacta de 60 bits (8 bytes) que incluye un CRC-8 para deteccion
de errores. El receptor, que comparte la misma base de conocimiento
(taxonomia F1-F10, codificacion de campos, criterios NSR-10), reconstruye el
significado completo a partir de esos 60 bits.

Referencia: Tabla 4 y Figura 3 del informe.
"""

from __future__ import annotations

from dataclasses import dataclass

# ---------------------------------------------------------------------------
# Base de conocimiento compartida (diccionarios de codigos -> significado).
# Ambos extremos del enlace conocen estas tablas; por eso un codigo corto
# evoca un concepto complejo.
# ---------------------------------------------------------------------------

TIPO_ELEMENTO = {
    0: "columna",
    1: "viga",
    2: "muro",
    3: "nodo",
    4: "mamposteria",
    5: "losa",
    6: "cimentacion",
}

TIPO_FRACTURA = {
    0: "ninguna",
    1: "F1 cortante en X",
    2: "F2 flexion",
    3: "F3 aplastamiento",
    4: "F4 columna corta",
    5: "F5 nodo viga-columna",
    6: "F6 torsion",
    7: "F7 deslizamiento",
    8: "F8 adherencia y empalmes",
    9: "F9 asentamiento diferencial",
    10: "F10 mamposteria de relleno",
    11: "indeterminada",
}

HUMEDAD = {
    0: "seca (R>0)",
    1: "humeda (R<0)",
    2: "indeterminada",
}

# Clases de ancho de grieta w (mm). Tabla 4.
CLASE_ANCHO = {
    0: "<=0.4",
    1: "0.4-1",
    2: "1-2",
    3: "2-3",
    4: "3-5",
    5: ">5",
}

POSICION_REFUERZO = {
    0: "recubrimiento",
    1: "alcanza acero",
    2: "nucleo",
}

HIPERBOLAS = {
    0: "integras",
    1: "deformadas",
    2: "interrumpidas",
}

DECISION = {
    0: "verde",
    1: "amarillo",
    2: "rojo",
    3: "ensayo adicional",
}

# Definicion de los campos de la trama en orden de serializacion.
# (nombre, numero de bits). Suma = 60 bits.
CAMPOS = [
    ("continua", 1),          # otra fractura del mismo elemento
    ("piso", 4),              # 0-15
    ("elemento", 8),          # eje, 256 por piso
    ("tipo_elemento", 3),     # columna, viga, ...
    ("tipo_fractura", 4),     # F1-F10, ninguna, indeterminada
    ("orientacion", 4),       # psi, 16 niveles de 11.25 grados
    ("humedad", 2),           # seca, humeda, indeterminada
    ("clase_ancho", 3),       # 6 clases de ancho
    ("profundidad", 6),       # z, 0-63 cm paso 1 cm
    ("posicion_refuerzo", 2), # recubrimiento, acero, nucleo
    ("seccion", 7),           # p, 0-100 %
    ("hiperbolas", 2),        # integras, deformadas, interrumpidas
    ("confianza", 4),         # 16 niveles
    ("decision", 2),          # verde, amarillo, rojo, ensayo adicional
    ("crc8", 8),              # deteccion de errores
]

TOTAL_BITS = sum(b for _, b in CAMPOS)  # == 60
CAMPOS_SIN_CRC = [(n, b) for n, b in CAMPOS if n != "crc8"]
BITS_SIN_CRC = sum(b for _, b in CAMPOS_SIN_CRC)  # == 52


@dataclass
class Fractura:
    """Descripcion semantica de una fractura (campos de la Tabla 4)."""

    continua: int = 0
    piso: int = 0
    elemento: int = 0
    tipo_elemento: int = 0
    tipo_fractura: int = 0
    orientacion: int = 0
    humedad: int = 0
    clase_ancho: int = 0
    profundidad: int = 0
    posicion_refuerzo: int = 0
    seccion: int = 0
    hiperbolas: int = 0
    confianza: int = 0
    decision: int = 0

    def _validar(self) -> None:
        for nombre, bits in CAMPOS_SIN_CRC:
            valor = getattr(self, nombre)
            maximo = (1 << bits) - 1
            if not (0 <= valor <= maximo):
                raise ValueError(
                    f"Campo '{nombre}'={valor} fuera de rango [0, {maximo}]"
                )

    def descripcion(self) -> str:
        """Traduce la trama a lenguaje natural usando la base de conocimiento."""
        psi_grados = self.orientacion * 11.25
        return (
            f"Piso {self.piso}, elemento {self.elemento} "
            f"({TIPO_ELEMENTO.get(self.tipo_elemento, '?')}): "
            f"{TIPO_FRACTURA.get(self.tipo_fractura, '?')}, "
            f"psi={psi_grados:.2f} grados, "
            f"{HUMEDAD.get(self.humedad, '?')}, "
            f"ancho {CLASE_ANCHO.get(self.clase_ancho, '?')} mm, "
            f"z={self.profundidad} cm, "
            f"{POSICION_REFUERZO.get(self.posicion_refuerzo, '?')}, "
            f"{self.seccion} % de seccion, "
            f"hiperbolas {HIPERBOLAS.get(self.hiperbolas, '?')}, "
            f"confianza {self.confianza}/15, "
            f"decision: {DECISION.get(self.decision, '?').upper()}"
        )


# ---------------------------------------------------------------------------
# CRC-8 (polinomio 0x07, ATM/CCITT). Detecta errores en el canal.
# ---------------------------------------------------------------------------

def _crc8_bytes(data: bytes) -> int:
    reg = 0
    for byte in data:
        reg ^= byte
        for _ in range(8):
            if reg & 0x80:
                reg = ((reg << 1) ^ 0x07) & 0xFF
            else:
                reg = (reg << 1) & 0xFF
    return reg


def _bits_a_bytes(bits: list[int]) -> bytes:
    """Agrupa bits (MSB primero) en bytes; rellena con ceros al final."""
    out = bytearray()
    for i in range(0, len(bits), 8):
        chunk = bits[i : i + 8]
        chunk = chunk + [0] * (8 - len(chunk))
        val = 0
        for b in chunk:
            val = (val << 1) | (b & 1)
        out.append(val)
    return bytes(out)


def _crc8_de_bits(bits: list[int]) -> list[int]:
    val = _crc8_bytes(_bits_a_bytes(bits))
    return [(val >> (7 - i)) & 1 for i in range(8)]


# ---------------------------------------------------------------------------
# Serializacion: Fractura <-> lista de 60 bits.
# ---------------------------------------------------------------------------

def _int_a_bits(valor: int, bits: int) -> list[int]:
    return [(valor >> (bits - 1 - i)) & 1 for i in range(bits)]


def _bits_a_int(bits: list[int]) -> int:
    val = 0
    for b in bits:
        val = (val << 1) | (b & 1)
    return val


def codificar(fractura: Fractura) -> list[int]:
    """Serializa una Fractura a 60 bits (52 de carga + 8 de CRC-8)."""
    fractura._validar()
    bits: list[int] = []
    for nombre, nbits in CAMPOS_SIN_CRC:
        bits.extend(_int_a_bits(getattr(fractura, nombre), nbits))
    bits.extend(_crc8_de_bits(bits))
    assert len(bits) == TOTAL_BITS, f"{len(bits)} != {TOTAL_BITS}"
    return bits


def decodificar(bits: list[int]) -> tuple[Fractura, bool]:
    """
    Reconstruye una Fractura a partir de 60 bits.

    Devuelve (fractura, crc_ok). Si crc_ok es False, la trama llego con un
    error detectado por el CRC y debe descartarse y pedirse de nuevo.
    """
    if len(bits) != TOTAL_BITS:
        raise ValueError(f"Se esperaban {TOTAL_BITS} bits, llegaron {len(bits)}")

    carga = bits[:BITS_SIN_CRC]
    crc_recibido = bits[BITS_SIN_CRC:]
    crc_calculado = _crc8_de_bits(carga)
    crc_ok = crc_recibido == crc_calculado

    campos: dict[str, int] = {}
    i = 0
    for nombre, nbits in CAMPOS_SIN_CRC:
        campos[nombre] = _bits_a_int(carga[i : i + nbits])
        i += nbits

    return Fractura(**campos), crc_ok


# ---------------------------------------------------------------------------
# Ejemplo del informe (Tabla 4):
#   piso 1, C-3, columna, F1, psi=45 grados, seca, 2-3 mm, 22 cm, nucleo,
#   40 %, hiperbolas interrumpidas, rojo.
# ---------------------------------------------------------------------------

def ejemplo_f1() -> Fractura:
    return Fractura(
        continua=0,
        piso=1,
        elemento=3,              # C-3
        tipo_elemento=0,         # columna
        tipo_fractura=1,         # F1 cortante en X
        orientacion=4,           # 4 * 11.25 = 45 grados
        humedad=0,               # seca
        clase_ancho=3,           # 2-3 mm
        profundidad=22,          # 22 cm
        posicion_refuerzo=2,     # nucleo
        seccion=40,              # 40 %
        hiperbolas=2,            # interrumpidas
        confianza=12,
        decision=2,              # rojo
    )


if __name__ == "__main__":
    f = ejemplo_f1()
    bits = codificar(f)
    print(f"Trama de {len(bits)} bits:", "".join(map(str, bits)))
    print("Bytes:", _bits_a_bytes(bits).hex())
    f2, ok = decodificar(bits)
    print("CRC ok:", ok)
    print("Descripcion:", f2.descripcion())
    assert f == f2, "La trama decodificada no coincide con la original"
    print("Ida y vuelta OK.")
