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
| `yara/frames.txt` | los frames de Yara que usa el juego (los corta `tools/yara_ani.py`) |
| `enemigos/piezas.txt` | piezas de los soldados, arqueros y perros del mundo 1 |
| `enemigos/frames.txt` | qué paleta usa cada frame de enemigo |
| `archivo/` | lo que ya no se usa (versiones viejas, vistas de propuestas) |

Los arqueros, carceleros, portadores, bestias y la mayoría del arte del mundo 2 no están
aquí: los dibujan scripts de `tools/` (por ejemplo `arquero2.py`, `templo.py`).
