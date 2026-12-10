# Obsidiana

> 🚧 **Juego en desarrollo (WIP).** El mundo 1 está completo y jugable; el
> resto del juego y los sprites definitivos están por hacer.

Plataformas de acción con scroll lateral para una **placa casera con un 6502
en FPGA** (fpga-6502-16k), escrito entero en
**ensamblador ca65**.

**Yara**, una amazona armada con una azagaya, cree ser la última
superviviente de su aldea. Los soldados enmascarados de un imperio la
incendiaron y se llevaron la Lanza de Obsidiana, la reliquia de su pueblo;
Yara los persigue río arriba, a través de la selva, hasta el campamento del
Cazador.

<p>
  <img src="graficos/personajes/yara/corre.gif" alt="Yara corriendo" height="160">
  <img src="graficos/personajes/enemigos/soldado_anda.gif" alt="Soldado del imperio" height="160">
  <img src="graficos/personajes/cazador_propuesta/poses.png" alt="El Cazador" height="160">
</p>

## Qué hay hecho

**Mundo 1: la selva**, cinco niveles elegidos en un mapa del mundo:

| Nivel | Nombre | Lo propio |
|---|---|---|
| 1-1 | La selva | la aldea ardiendo al comienzo |
| 1-2 | Las ruinas | ruinas, pozos y lianas |
| 1-3 | Los tres sellos | sellos de piedra que abren sus puertas |
| 1-4 | El último paso | el cruce del río: puentes de cuerda, troncos que se hunden al pisarlos y agua que mata |
| 1-5 | El Cazador | el jefe del mundo, en su campamento |

**Yara**
- Corre, salta (altura variable, *coyote time*), rueda (invulnerable), trepa
  por lianas y se agacha (estocada baja contra los perros).
- Golpe de lanza y **lanza arrojadiza**, que se clava en las paredes y sirve
  de plataforma.
- 4 corazones, vidas, altares de reaparición; jade (vida extra cada 100) y
  bayas que curan.

**Enemigos:** soldados hoplitas con escudo y espada, arqueros en lo alto y
perros de guerra. **El Cazador**: guarda la distancia, dispara su ballesta de
lejos y embiste de cerca; sólo se le hiere mareado (tras estrellarse contra la
empalizada) o mientras llama a sus perros. Tiene barra de vida.

**Además:** título, historia del comienzo, mapa del mundo con el camino que se
va abriendo, partida guardada en la SD, música a tres voces por escena y efectos (SID), efectos de
golpe y tiles animados (fuego, agua, lianas).

**Detalles:** al perder una vida, Yara se apoya en la lanza y se arrodilla; al perder la
última, cae tendida (dos muertes hechas con sprites sueltos sobre un esqueleto); las pantallas se
funden a negro entre sí (hardware `FADE`), con destello blanco al vencer al Cazador.

## Por hacer

- Los mundos 2 (templo hundido) y 3 (fortaleza del volcán), con sus enemigos y
  jefes.
- Retocar los sprites y el equilibrio; música para los mundos 2 y 3.
- Probarlo a fondo en la placa real (se ha desarrollado sobre todo con el
  emulador).

El plan completo, por fases, está en [PLAN.md](PLAN.md).

## La plataforma

- CPU 6502 a 3,375 MHz, 32 KB de RAM.
- Vídeo: 320×240, tilemap de 64×32 con scroll, 256 tiles de fondo y 128
  patrones de sprite (2 bpp), 32 sprites (12 por línea), 4 paletas de fondo y
  4 de sprite.
- Sonido SID; tarjeta SD con FAT16/FAT32.
- Monitor **v3.2** o posterior (lee FAT y carpetas).

## Compilar

Hace falta:

- [cc65](https://cc65.github.io/) (`ca65` y `ld65`),
- GNU `make` (se usa desde Git Bash en Windows),
- Python 3 (los gráficos, niveles y animaciones se generan con `tools/`).

```sh
make                 # output/obsidian.bin y los datos en output/sd/
make galeria         # graficos/personajes: hojas PNG y GIF de los personajes
```

`build/` y `output/` se regeneran con `make` y no están en el repositorio.

## Ejecutar en la placa

1. Copia a la tarjeta SD `output/sd/OBSIDIAN.BIN` (el programa) y
   `output/sd/OBSIDIAN.DAT` (todos los datos en un archivo: al arrancar se
   copia a la PSRAM mientras la Lanza de Obsidiana se enciende en la
   pantalla de carga; hace falta el monitor v3.7 o posterior). Los demás
   archivos de `output/sd/` son las piezas del `.DAT` y no hacen falta.
2. Desde el monitor:

   ```
   LOAD OBSIDIAN.BIN 0800
   R 0800
   ```

   (o con un `BOOT.INI` que lo arranque solo).

La partida se guarda en `OBSIDIAN.SAV` al superar cada nivel.

## Controles

| Control | Acción |
|---|---|
| Izquierda / derecha | correr |
| Botón 2 del joystick | saltar (soltarse de la liana) |
| Arriba | agarrarse a una liana y trepar |
| Abajo | agacharse |
| FIRE | golpe de lanza (agachada: estocada baja, para los perros) |
| Arriba + FIRE | lanzar la lanza (o recuperarla) |
| Abajo + botón 2, o pulsador A | rodar |
| Pulsador B | pausa |
| Pulsadores A + B | salir (reinicia con autoarranque) |

## Estructura

```
src/        el juego en ca65 (vídeo, carga de la SD, Yara, enemigos, objetos,
            jefe, menús, sonido)
tools/      generadores de gráficos, niveles y animaciones, y las pruebas
gfx/        gráficos fuente en texto (ver gfx/LEEME.md): paletas, fondo/, yara/,
            enemigos/ y archivo/ (lo que ya no se usa)
niveles/    los niveles en ASCII (ver la leyenda en tools/nivel.py)
graficos/   imágenes generadas: personajes/ (galería), propuestas/ (arte por
            aprobar o aprobado, una carpeta por tema) y juego/ (capturas)
config/     mapa de memoria para ld65
PLAN.md     el plan del juego por fases y su estado
```

## Pruebas

Las pruebas (`tools/probar_*.py`) juegan solas en el emulador de la placa
(EmuladorFpga6502): mueven a Yara, leen la RAM, la VRAM y los tiempos, y
comprueban el resultado (física, enemigos, objetos, niveles, carga de la SD,
menús, el río, el jefe...). La batería completa:

```sh
make prueba
```

## Originalidad

Obsidiana es un juego original: historia, personajes, niveles y gráficos
propios, hechos para esta placa.
