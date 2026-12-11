# gfx/ — gráficos fuente en texto

Todo lo de aquí lo lee `make` (por `tools/gfx.py`, `tools/yara_ani.py`,
`tools/enemigos.py`, `tools/nivel.py`...) y se puede editar con el editor de sprites:

```
python tools/editor_sprites.py
```

| Archivo | Qué es |
|---|---|
| `paletas.txt` | las paletas de fondo (f0-f3) y de sprite (s0-s5), RGB444 |
| `fondo/tiles.txt` | patrones de 8x8 del fondo, los sprites fijos y el HUD (bloques `b`, `s`, `y`) |
| `fondo/metatiles.txt` | los metatiles de 16x16 (4 tiles) con sus propiedades |
| `yara/animaciones.txt` | piezas (`parte`) y animaciones de Yara |
| `yara/partes.txt` | piezas extra de Yara (rodando, ...) |
| `yara/piernas.txt` | piernas con botas y trenzas de Yara al caminar, correr, saltar y golpear (las usa también `enemigos/piezas.txt`) |
| `yara/trepar.txt`, `yara/agachar.txt` | Yara trepando y agachándose |
| `yara/frames.txt` | los frames de Yara que usa el juego (los corta `tools/yara_ani.py`) |
| `enemigos/piezas.txt` | piezas de los soldados, arqueros y perros del mundo 1 |
| `enemigos/frames.txt` | qué paleta usa cada frame de enemigo |
| `enemigos/soldado.txt`, `soldado_frames.txt` | soldado y arquero del mundo 1 |
| `enemigos/perro.txt`, `perro_frames.txt` | el perro del yelmo |
| `jefe/cazador.txt` | las poses del Cazador (jefe del 1-5); `tools/exportar_cazador.py` las crea, `tools/cazador.py` las lee |
| `objetos/ARQ.txt`... | cuadros de los sprites que dibuja un script, para retocarlos a mano (ver abajo) |

La lanza de Yara (`LANZA_V`, `LANZA_H` en `yara/animaciones.txt`) usa tres colores propios, `a`,
`b` y `c` (los de la línea `arma` del archivo). En el editor son los colores 4, 5 y 6 (teclas 4-6).

**Yara completa.** En el editor, el enlace «Yara completa →» (o `http://localhost:8765/yara.html`)
muestra cada cuadro montado, por movimientos, y deja dibujar encima: el píxel va a la pieza original,
en el archivo en que esté. Los colores son aproximados (el juego sombrea además el pelo).

**La muerte de Yara** está en `yara/muerte.txt` (la dibujaba `tools/morir.py`): cada cuadro son dos
piezas de 52x36, `MA1` (cuerpo; `r` = pelo rojo, `4` = su sombra) y `MA1_L` (la lanza). Salen en
«Yara completa», grupos «Muerte A» y «Muerte C». Límite: `tools/muerte.py` corta las piezas en
baldosas de 8x8 y las tablas caben en `MANI_MAX`; si un retoque añade demasiadas baldosas, `make`
da «las tablas de MUERTE.ANI no caben en MANI».

## Retocar a mano lo que dibuja un script

El arquero (`ARQ`), el portador (`POR`), el carcelero (`CAR`), el murciélago (`MUR`), la
piraña (`PIR`) y la culebra (`CUL`) del mundo 2 los dibuja un script. Para retocarlos:

1. `python tools/exportar_objetos.py` crea `gfx/objetos/PREFIJO.txt` (un bloque por cuadro,
   ANIMACION_k). No pisa los que ya existen (`--forzar` para volver a crearlos).
2. Se editan en el editor (carpeta `objetos`) y se guardan.
3. `make` los usa: cada cuadro del archivo sustituye los píxeles del script
   (`tools/retoques.py`). Un cuadro que borres del archivo vuelve a salir del script.

El color (la paleta de cada baldosa de 8x8) lo decide el script, salvo que lo cambies tú con la
herramienta **◧ Material** (tecla M): eliges bronce, cuero, hierro o paño y pulsas una baldosa;
queda en la línea `#=` marcada con `!` y `make` la respeta. El editor lo
muestra como en el juego (opción «colores del juego», con las líneas `#=` que deja el
exportador: no tocarlas); un píxel nuevo fuera de las baldosas que ya existían sale con el
cuero. Si el script cambia, los cuadros exportados no se actualizan solos. Los demás gráficos del mundo 2 (`templo.py`...) siguen siendo sólo del script.
