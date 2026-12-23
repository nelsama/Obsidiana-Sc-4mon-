CC65_HOME ?= D:/cc65
CA65 = $(CC65_HOME)/bin/ca65.exe
LD65 = $(CC65_HOME)/bin/ld65.exe

# Variantes de prueba:
#   FANTASMA=1      Yara atraviesa paredes, no cae y no baja de 1 corazón
#   INMORTAL=1      el juego normal, pero Yara no baja de 1 corazón (pruebas de jefes)
#   SIN_ENEMIGOS=1  el nivel sin enemigos (pruebas de movimiento de Yara)
#   PRUEBA=1        el juego normal, pero con el nivel de prueba
#   REAL=1          con otra variante: el juego de verdad, con título y mapa
#                   (probar_menu.py, probar_rio.py; o para probarlo a mano)
#   PUERTAS=1       nivel corto de sellos y puertas (tools/probar_puertas.py)
#   RAMPAS=1        nivel de prueba de las rampas del 3-1 (tools/probar_rampas.py)
#   W3=1            directo al 3-1 (mundo 3), sin título ni mapa; W3=2, al 3-2; W3=3, al 3-3; W3=4, al 3-4
#   TEMPLO=1        directo al 2-1 (mundo 2), sin título ni mapa
# Todas las variantes usan niveles/prueba.txt (posiciones fijas que conocen
# tools/probar_*.py); el juego normal, niveles/w1l1.txt.
V =
DEF =
ifeq ($(REAL),1)
V := $(V)real
DEF += -D REAL=1
endif
ifeq ($(PUERTAS),1)
V := $(V)puertas
DEF += -D PUERTAS=1
endif
ifeq ($(RAMPAS),1)
V := $(V)rampas
DEF += -D RAMPAS=1
endif
ifeq ($(W3),1)
V := $(V)w3
DEF += -D W3=1
endif
ifeq ($(W3),2)
V := $(V)forja
DEF += -D W3=1 -D NIV_W3=2
endif
ifeq ($(W3),3)
V := $(V)murallas
DEF += -D W3=1 -D NIV_W3=3
endif
ifeq ($(W3),4)
V := $(V)colada
DEF += -D W3=1 -D NIV_W3=4
endif
ifeq ($(W3),5)
V := $(V)sala
DEF += -D W3=1 -D NIV_W3=5
endif
ifeq ($(TEMPLO),1)
V := $(V)templo
DEF += -D TEMPLO=1
endif
ifeq ($(JEFE2),1)
V := $(V)jefe2
DEF += -D TEMPLO=1 -D JEFE2=1
endif
ifneq ($(NIV),)
V := $(V)niv$(NIV)
DEF += -D TEMPLO=1 -D NIV_W2=$(NIV)
endif
ifeq ($(PRUEBA),1)
V := $(V)prueba
DEF += -D PRUEBA=1
endif
ifeq ($(ESPEJO),1)
V := $(V)espejo
DEF += -D ESPEJO=1
endif
ifeq ($(SALTA2),1)
V := $(V)salta2
DEF += -D SALTA2=1
endif
ifeq ($(SALTA3),1)
V := $(V)salta3
DEF += -D SALTA3=1
endif
ifeq ($(FANTASMA),1)
V := $(V)fantasma
DEF += -D FANTASMA=1
endif
ifeq ($(INMORTAL),1)
V := $(V)inmortal
DEF += -D INMORTAL=1
endif
ifeq ($(SIN_ENEMIGOS),1)
V := $(V)sinenemigos
DEF += -D SIN_ENEMIGOS=1
endif
B = build$(if $(V),/$(V))
O = output$(if $(V),/$(V))
G = build
MODS = main video input hud carga level camera anim player actors objetos sound salida menu mundo2 trampas mundo3 forja murallas jefe1 puente colada sala fin serpfin generalfin
OBJS = $(addprefix $(B)/,$(addsuffix .o,$(MODS)))
BIN  = $(O)/obsidian.bin

# output/sd: lo que va a la carpeta del juego en la SD de la placa (el juego
# normal; las variantes de prueba no se copian ahí).
# OBSIDIAN.DAT (tools/almacen.py): todos los datos de output/sd en un archivo,
# que el juego copia a la PSRAM al arrancar (se rehace siempre: es barato y
# sólo se escribe si cambia).
all: $(BIN)
	@$(if $(V),true,cp $(BIN) output/sd/OBSIDIAN.BIN)
	@python tools/almacen.py output/sd $(if $(V),$(O)/OBSIDIAN.DAT,output/sd/OBSIDIAN.DAT) $(BIN).ovl $(BIN).ovl3 $(BIN).ovl4 $(BIN).ovl5 $(BIN).ovl6 $(BIN).ovl7 $(BIN).ovl8 $(BIN).ovl9 $(BIN).ovl10 $(BIN).ovl11 $(BIN).ovl12
	@ls -l $(BIN)

# Yara y enemigos: las piezas (gfx/yara, gfx/enemigos) son fuentes editables a mano. Antes
# las generaban tools/piernas.py, trepar.py, agachar.py, soldado.py y perro.py; ya no hacen falta
# para compilar (siguen en tools/ por si se quiere ver cómo se dibujaron).
YARA_SRC = gfx/yara/animaciones.txt+gfx/yara/piernas.txt+gfx/yara/partes.txt+gfx/yara/trepar.txt+gfx/yara/agachar.txt
$(G)/yara.txt $(G)/yara_lanza.inc: gfx/yara/animaciones.txt gfx/yara/partes.txt gfx/yara/frames.txt gfx/yara/piernas.txt gfx/yara/trepar.txt gfx/yara/agachar.txt tools/yara_ani.py tools/animar.py
	python tools/yara_ani.py $(YARA_SRC) gfx/yara/frames.txt $@ output/yara_frames.png

# Enemigos: piezas -> patrones fijos de la VRAM (18-63) y tabla de frames.
$(G)/enemigos.txt $(G)/enemigos.inc: gfx/enemigos/piezas.txt gfx/enemigos/frames.txt gfx/yara/piernas.txt gfx/enemigos/soldado.txt gfx/enemigos/soldado_frames.txt gfx/enemigos/perro.txt gfx/enemigos/perro_frames.txt tools/enemigos.py tools/animar.py
	python tools/enemigos.py gfx/enemigos/piezas.txt+gfx/yara/piernas.txt+gfx/enemigos/soldado.txt+gfx/enemigos/perro.txt gfx/enemigos/frames.txt+gfx/enemigos/soldado_frames.txt+gfx/enemigos/perro_frames.txt $(G)/enemigos.txt output/enemigos.png

# Efectos de golpe: patrones de sprite 64+ (en W1.CHR) y sus frames.
$(G)/efectos.txt $(G)/efectos.inc: tools/efectos.py $(G)/enemigos.inc $(G)/cazador.inc
	python tools/efectos.py $(G)/efectos.txt $(G)/efectos.inc

$(G)/gfx.inc: gfx/fondo/tiles.txt $(G)/yara.txt $(G)/enemigos.txt $(G)/efectos.txt gfx/paletas.txt tools/gfx.py
	@mkdir -p $(G) output
	python tools/gfx.py gfx/fondo/tiles.txt+$(G)/yara.txt+$(G)/enemigos.txt+$(G)/efectos.txt gfx/paletas.txt $@ output/vista.png

# La aldea del 1-1: sus tiles (W1L1.CHR, encima de W1.CHR) y sus metatiles.
$(G)/aldea.json: tools/aldea.py tools/final.py tools/propuesta_finales.py gfx/paletas.txt gfx/fondo/tiles.txt
	python tools/aldea.py $@
output/sd/W1L1.CHR: $(G)/aldea.json $(G)/gfx.inc tools/chr_nivel.py
	python tools/chr_nivel.py output/sd/W1.CHR $(G)/aldea.json $@

# El final del 1-2: el sendero, el estandarte roto y la antorcha (W1L2.CHR).
$(G)/final2.json: tools/final.py tools/propuesta_finales.py gfx/fondo/tiles.txt
	@mkdir -p $(G)
	python tools/final.py $@
output/sd/W1L2.CHR: $(G)/final2.json $(G)/gfx.inc tools/chr_nivel.py
	python tools/chr_nivel.py output/sd/W1.CHR $(G)/final2.json $@

# El río del 1-4: agua, puente y troncos (W1L4.CHR, con la paleta f3 azul).
$(G)/rio.json: tools/rio.py tools/aldea.py
	python tools/rio.py $@
output/sd/W1L4.CHR: $(G)/rio.json $(G)/gfx.inc tools/chr_nivel.py
	python tools/chr_nivel.py output/sd/W1.CHR $(G)/rio.json $@

# El campamento del Cazador (1-5): sus tiles y metatiles, y los patrones y
# frames del jefe (W1L5.CHR, build/cazador.inc).
$(G)/campamento.json $(G)/cazador.inc: tools/campamento.py tools/cazador.py tools/muerte_jefe1.py tools/aldea.py $(G)/enemigos.inc $(wildcard gfx/jefe/*.txt) gfx/fondo/tiles.txt gfx/fondo/metatiles.txt
	python tools/campamento.py $(G)/campamento.json $(G)/cazador.inc
$(G)/serpfin.inc: tools/muerte_jefe2.py
	@mkdir -p $(G)
	python tools/muerte_jefe2.py $@

$(B)/serpfin.o: $(G)/serpfin.inc

$(G)/genfin.inc: tools/muerte_jefe3.py
	@mkdir -p $(G)
	python tools/muerte_jefe3.py $@

$(B)/generalfin.o: $(G)/genfin.inc $(G)/sala.inc $(G)/general.inc src/sala_vars.inc src/sala_com.inc
$(B)/sala.o: src/sala_vars.inc src/sala_com.inc

output/sd/W2L5.CHR: tools/barra2.py tools/muerte_jefe2.py tools/chr_nivel.py output/sd/W2.CHR
	python tools/barra2.py output/sd/W2.CHR $@

output/sd/W1L5.CHR: $(G)/campamento.json $(G)/gfx.inc tools/chr_nivel.py
	python tools/chr_nivel.py output/sd/W1.CHR $(G)/campamento.json $@

# El mundo 2 (templo hundido): tiles, metatiles y animaciones del juego.
$(G)/templo.json: tools/templo.py
	python tools/templo.py datos $@

# Los enemigos del mundo 2: W2.ENE (cuadros), W2S.CHR (sprites) y w2ene.inc.
$(G)/w2ene.inc output/sd/W2.ENE: tools/w2ene.py tools/arquero2.py tools/antorchero.py tools/carcelero.py tools/bestias2.py tools/muerte.py tools/serpiente2.py tools/retoques.py $(wildcard gfx/objetos/*.txt) $(G)/gfx.inc
	@mkdir -p $(G) output/sd
	python tools/w2ene.py output/sd/W2.ENE output/sd/W2S.CHR $(G)/w2ene.inc

$(B)/mundo2.o: $(G)/w2ene.inc

# Los archivos del mundo 2: W2.CHR, W2.SKY y W2.SOL.
$(G)/templo.inc output/sd/W2.CHR: tools/templo.py $(G)/templo.json $(G)/gfx.inc
	python tools/templo.py chr $(G)/templo.json $(G)/templo.inc

# El mundo 3 (volcán): W3.CHR, W3.SKY, W3S.CHR, sus metatiles y la tabla del cielo.
$(G)/volcan.json $(G)/volcan.inc output/sd/W3.CHR: tools/volcan.py tools/propuesta_w3.py $(G)/gfx.inc
	python tools/volcan.py $(G)/volcan.json $(G)/volcan.inc
$(B)/mundo3.o: $(G)/volcan.inc

# Las amazonas (editor_amazonas.py): lo que cambian lo heredan la película final, el 3-2 y los enemigos del 3-4.
AMAZ := $(wildcard graficos/amazonas/*.txt)

# El 3-2 (las forjas): W3L2.CHR y W3B.SKY encima de los del volcán.
$(G)/forjas.json $(G)/forjas.inc output/sd/W3L2.CHR: tools/forjas.py tools/propuesta_w3_2.py tools/volcan.py $(G)/gfx.inc $(AMAZ)
	python tools/forjas.py $(G)/forjas.json $(G)/forjas.inc
$(B)/forja.o: $(G)/forjas.inc

# El 3-3 (las murallas): W3L3.CHR y W3C.SKY encima de los del volcán.
$(G)/murallas.json $(G)/murallas.inc output/sd/W3L3.CHR output/sd/W3L3E.DAT: tools/murallas.py tools/propuesta_enemigos3.py tools/propuesta_w3_3.py tools/volcan.py $(G)/gfx.inc
	python tools/murallas.py $(G)/murallas.json $(G)/murallas.inc
$(B)/murallas.o: $(G)/murallas.inc $(G)/volcan.inc

# El 3-4 (La colada): W3L4.CHR y W3D.SKY encima de los del volcán.
$(G)/colada.json $(G)/colada.inc output/sd/W3L4.CHR output/sd/W3L4S.CHR output/sd/W3D.SKY output/sd/W3L4E.DAT: tools/colada.py tools/mapa_w3l4.py tools/propuesta_w3_4.py tools/propuesta_w3.py tools/volcan.py tools/forjas.py tools/murallas.py tools/propuesta_enemigos3.py $(AMAZ)
	python tools/colada.py $(G)/colada.json $(G)/colada.inc
$(B)/colada.o: $(G)/colada.inc $(G)/volcan.inc

# El 3-5 (La sala de la máscara): W3L5.CHR y W3L5.SKY encima de los del volcán.
$(G)/sala.json $(G)/sala.inc output/sd/W3L5.CHR output/sd/W3L5.SKY: tools/sala.py tools/muerte_jefe3.py tools/propuesta_lanza3.py tools/propuesta_w3_5.py tools/propuesta_w3.py tools/volcan.py
	python tools/sala.py $(G)/sala.json $(G)/sala.inc
# El General del 3-5: W3L5E.DAT (sus poses), W3L5S.CHR (paletas de sprite) y general.inc.
$(G)/general.inc output/sd/W3L5E.DAT output/sd/W3L5S.CHR: tools/general.py tools/general_rig.py tools/propuesta_general.py
	python tools/general.py $(G)/general.inc
# La animación final: FIN.CHR y FIN.SKY (el fondo) y el degradado del cielo.
$(G)/fin.inc output/sd/FIN.CHR output/sd/FIN.SKY output/sd/FIN.PAT output/sd/FIN.ANI output/sd/FIN.SPR: tools/fin.py tools/propuesta_fin.py tools/propuesta_w3.py $(AMAZ)
	python tools/fin.py $(G)/fin.inc
$(B)/fin.o: $(G)/fin.inc
$(B)/sala.o: $(G)/sala.inc $(G)/nivel.inc $(G)/general.inc

NIVELES = $(sort $(wildcard niveles/w1l*.txt)) $(sort $(wildcard niveles/w2l*.txt)) $(sort $(wildcard niveles/w3l*.txt)) niveles/prueba.txt niveles/puertas.txt niveles/rampas.txt
$(G)/nivel.inc: gfx/fondo/metatiles.txt src/hardware.s $(NIVELES) $(G)/gfx.inc $(G)/aldea.json $(G)/final2.json $(G)/rio.json $(G)/campamento.json $(G)/templo.json $(G)/volcan.json $(G)/forjas.json $(G)/murallas.json $(G)/colada.json $(G)/sala.json tools/nivel.py tools/rampas.py tools/tiles_anim.py tools/templo.py
	python tools/nivel.py gfx/fondo/metatiles.txt $(G)/gfx.inc $@ $(NIVELES)

# Tiles provisionales de las rampas (nivel de prueba, W1.CHR en los huecos de
# los sellos y las puertas).
output/sd/RAMPAS.CHR: tools/rampas.py tools/chr_nivel.py $(G)/gfx.inc
	python tools/rampas.py output/sd/W1.CHR $@

output/sd/JADE.ANM: gfx/fondo/tiles.txt tools/jade.py tools/tiles_anim.py
	python tools/jade.py gfx/fondo/tiles.txt $@

output/sd/LIANA.ANM: gfx/fondo/tiles.txt tools/liana.py tools/tiles_anim.py
	python tools/liana.py gfx/fondo/tiles.txt $@

$(G)/menu.inc $(G)/menu_anim.inc: tools/menu.py gfx/titulo/TITULO.CHR gfx/titulo/TITULO.PAN src/hardware.s tools/gfx.py tools/tiles_anim.py gfx/paletas.txt
	python tools/menu.py $@

$(G)/menu2.inc: tools/menu2.py tools/mapa_tab.py tools/menu.py src/hardware.s tools/gfx.py tools/tiles_anim.py gfx/paletas.txt $(G)/yara.txt
	python tools/menu2.py $@

$(G)/menu3.inc: tools/menu3.py tools/mapa_tab.py tools/menu.py src/hardware.s tools/gfx.py tools/tiles_anim.py gfx/paletas.txt $(G)/yara.txt
	python tools/menu3.py $@

$(G)/historia.inc: tools/historia.py src/hardware.s tools/menu.py tools/gfx.py tools/tiles_anim.py tools/propuesta_interludio1.py tools/propuesta_interludio2.py tools/propuesta_final.py $(G)/yara.txt gfx/paletas.txt
	python tools/historia.py $@

# Las frases del pórtico de salida (a la PSRAM con el almacén; ver tools/frases.py).
output/sd/FRASES.TXT: tools/frases.py
	@mkdir -p output/sd
	python tools/frases.py output/sd/FRASES.TXT

# Música y efectos (aprobados el 2026-11-30): MUSICA.SND va a la SD y
# musica.inc (efectos, notas y acordes) a sound.s.
$(G)/musica.inc output/sd/MUSICA.SND output/sd/MUSICA3.SND: tools/musica.py tools/sid_motor.py src/hardware.s
	@mkdir -p $(G) output/sd
	python tools/musica.py $(G)/musica.inc output/sd/MUSICA.SND

$(B)/sound.o: $(G)/musica.inc

# La muerte de Yara (tools/muerte.py): MUERTE.ANI a la SD y sus desplazamientos a player.s.
$(G)/muerte.inc output/sd/MUERTE.ANI: tools/muerte.py tools/morir.py tools/memoria.py src/hardware.s $(wildcard gfx/yara/muerte.txt)
	@mkdir -p $(G) output/sd
	python tools/muerte.py output/sd/MUERTE.ANI $(G)/muerte.inc output/muerte_vista.png

$(B)/player.o $(B)/carga.o: $(G)/muerte.inc

$(B)/%.o: src/%.s src/hardware.s $(G)/gfx.inc $(G)/nivel.inc $(G)/enemigos.inc $(G)/yara_lanza.inc $(G)/menu.inc $(G)/menu2.inc $(G)/menu3.inc $(G)/historia.inc $(G)/cazador.inc $(G)/efectos.inc $(G)/templo.inc
	@mkdir -p $(B) $(O)
	$(CA65) -t none --cpu 6502 $(DEF) -I src -I $(G) -g -o $@ $<

# main.o va primero: el monitor entra por $0800.
# La pantalla de carga (tools/pantalla_carga.py): la Lanza que se enciende.
output/sd/CARGA.CHR: tools/pantalla_carga.py
	python tools/pantalla_carga.py chr $@

$(BIN): $(OBJS) config/obsidiana.cfg output/sd/CARGA.CHR output/sd/RAMPAS.CHR output/sd/LIANA.ANM output/sd/JADE.ANM output/sd/W1L1.CHR output/sd/W1L2.CHR output/sd/W1L4.CHR output/sd/W1L5.CHR output/sd/W2L5.CHR output/sd/MUSICA.SND output/sd/MUERTE.ANI output/sd/W2.ENE output/sd/W3.CHR output/sd/W3L2.CHR output/sd/W3L3.CHR output/sd/W3L4.CHR output/sd/FRASES.TXT output/sd/FIN.CHR
	$(LD65) -C config/obsidiana.cfg -m $(O)/obsidian.map --dbgfile $(O)/obsidian.dbg -o $@ $(OBJS)

prueba: $(BIN)
	$(MAKE) PRUEBA=1
	$(MAKE) FANTASMA=1
	$(MAKE) SIN_ENEMIGOS=1
	$(MAKE) PUERTAS=1
	$(MAKE) FANTASMA=1 REAL=1
	$(MAKE) SIN_ENEMIGOS=1 REAL=1
	python tools/probar_motor.py $(O)/prueba
	python tools/probar_nivel.py $(O)/fantasma
	python tools/probar_yara.py $(O)/sinenemigos
	python tools/probar_enemigos.py $(O)
	python tools/probar_objetos.py $(O)
	python tools/probar_sonido.py $(O)
	python tools/probar_salida.py $(O)
	python tools/probar_niveles.py $(O)
	python tools/probar_carga.py $(O)
	python tools/probar_puertas.py $(O)/puertas
	python tools/probar_menu.py $(O)
	python tools/probar_rio.py $(O)
	python tools/probar_pozo.py $(O)
	python tools/probar_jefe.py $(O)

# Galería de los personajes (hojas PNG y GIF) en graficos/personajes.
galeria: $(G)/yara.txt $(G)/enemigos.txt
	python tools/galeria.py graficos/personajes

clean:
	rm -rf $(B) $(O)
.PHONY: all clean prueba galeria

# Prueba técnica P1 de la PSRAM (pruebas/psram.s, tools/probar_psram.py).
psram: output/pruebas/psram.bin
output/pruebas/psram.bin: pruebas/psram.s src/hardware.s config/obsidiana.cfg
	@mkdir -p build/pruebas output/pruebas
	$(CA65) -I src -g -o build/pruebas/psram.o pruebas/psram.s
	$(LD65) -C config/obsidiana.cfg -m output/pruebas/psram.map --dbgfile output/pruebas/psram.dbg -o $@ build/pruebas/psram.o
	@ls -l $@

# Prueba técnica del mundo 2: parallax por franjas y agua (pruebas/parallax.s).
parallax: output/pruebas/parallax.bin
output/pruebas/parallax.bin: pruebas/parallax.s src/hardware.s config/obsidiana.cfg
	@mkdir -p build/pruebas output/pruebas
	$(CA65) -I src -g -o build/pruebas/parallax.o pruebas/parallax.s
	$(LD65) -C config/obsidiana.cfg -m output/pruebas/parallax.map --dbgfile output/pruebas/parallax.dbg -o $@ build/pruebas/parallax.o
	@ls -l $@
