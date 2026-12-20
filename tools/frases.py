"""Las frases del pórtico de salida (salida.s) -> output/sd/FRASES.TXT.

Una frase por nivel, 15 registros de 64 bytes (mundo 1 a 3, niveles 1 a 5):
el primer byte es el largo y siguen las letras (tiles de la fuente). salida.s
la lee de la PSRAM (el almacén se copia allí al arrancar), así que no gasta
código residente. Un registro de largo 0 es un nivel sin frase.

Sólo con letras que los tiles del nivel no pisan (tools/probar_salida.py lo
comprueba): el 1-1 conserva  -:.0-9ABDEFILMNOPRSTUVW; el 1-5, no C G H J K Q X Y Z.
"""
import sys

FRASES = (
    # mundo 1
    "LAS PISADAS SE ADENTRAN EN LA SELVA",
    "PASARON POR AQUI HACE POCO",
    "TRAS LA PUERTA, EL RUMOR DEL RIO",
    "HUMO RIO ARRIBA: EL CAMPAMENTO",
    "",                                 # 1-5: el jefe y el final tienen su secuencia
    # mundo 2
    "LA TABLILLA TIENE EL SELLO DEL IMPERIO",
    "",
    "",
    "",
    "LA SERPIENTE CAYO. EL CAMINO SIGUE",
    # mundo 3
    "CHIMENEAS HUMEANDO: SIGUE SUBIENDO",
    "LA FORJA ARDE. CASI EN LA CIMA",
    "EL PUENTE ARDE A SUS ESPALDAS",
    "LA COLADA QUEDA ATRAS. LA CIMA ESPERA",
    "EL IMPERIO HA CAIDO",              # 3-5: tras su final (generalfin.s)
)
REG = 64


def main(salida):
    d = bytearray()
    for f in FRASES:
        assert len(f) < REG and len(f) <= 40, f
        d += bytes([len(f)]) + f.encode("ascii") + bytes(REG - 1 - len(f))
    open(salida, "wb").write(d)
    print("FRASES.TXT: %d frases, %d bytes" % (len(FRASES), len(d)))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "output/sd/FRASES.TXT")
