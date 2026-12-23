# Obsidiana — plan

Plataformas de acción con scroll horizontal, original, para la placa 6502
(Tang Nano 9K), escrito entero en ca65. Nombre provisional.
Binario: `OBSIDIAN.BIN`, se carga con `LOAD OBSIDIAN.BIN 0800` y `R 0800` (o con `BOOT.INI`).

Referencia técnica: `D:\Proyectos\juegos_6502\DeathCanyon` (misma placa, ca65,
probado). Se reutiliza su infraestructura; ver §6.

> **Estado: BETA 1 (2026-12-18).** El juego está completo de principio a fin: historia,
> mundos 1 a 3 (jefes: Cazador, Serpiente y General), páginas del final y animación
> final con música. Se cierra como beta: seguirán las pruebas jugando y es probable
> que haya cambios. Etiqueta de git: `beta-1`. Pendientes conocidos (sin verificar
> jugando): frase rara tras vencer al General, espada tras las 3 baldosas, flujo real
> 3-5 → final (probado por tramos), destello del cuadro 92 de la animación.

## 1. El juego

**Yara** es la última guerrera de un pueblo de amazonas de la selva. Un imperio
de conquistadores con máscaras de bronce arrasó su aldea y se llevó la **Lanza
de Obsidiana**, reliquia de su pueblo. Yara los persigue río arriba, por templos
hundidos, hasta la fortaleza del volcán.

**Hilo de la historia (aprobado el 2026-12-06):**

- **Comienzo** (hecho): Yara cree ser la única superviviente («nadie quedó en
  pie»: las que no murieron fueron llevadas, no quedaron en la aldea).
- **Mundo 1, Selva:** persigue a los saqueadores. Al vencer al Cazador
  sólo encuentra su recibo, la tablilla («LA TABLILLA TIENE EL SELLO DEL
  IMPERIO», final del 1-5). **La Lanza la tiene el General hasta el final**
  (decidido por el usuario el 2026-12-09; Yara sigue con su azagaya).
- **Interludio 1 → 2:** en el campamento del Cazador descubre que **no es la
  última**: el imperio se llevó amazonas cautivas hacia el volcán. Desde aquí
  el objetivo es liberarlas.
  - Cómo se entera: al vencerlo, el Cazador suelta una **tablilla de bronce**
    con el sello de la máscara (rebota, brilla; Yara la recoge y entonces
    llegan la fanfarria y la frase del 1-5). Es su recibo del imperio, en
    grabados: mujeres con trenza encadenadas con una marca por cabeza, la
    serpiente enroscada (el templo) y el volcán con la máscara. Hace de mapa:
    por eso Yara va al templo. La 1.ª página del interludio es la tablilla en
    primer plano, con los grabados encendiéndose a la luz del fuego.
  - Arte del interludio aprobado el 2026-12-06 (`tools/propuesta_interludio1.py`
    → `graficos/propuestas/interludio1/`): 1 la tablilla (grabados que se
    encienden: un color de la paleta 1), 2 Yara de perfil junto a la hoguera
    con la tablilla y las jaulas vacías (fuego en tiles por fases), 3 la
    columna de cautivas y soldados con antorchas ante el sol, entrando en el
    templo (agua y antorchas por fases: hoy el motor anima un solo grupo de
    tiles por página). Tablilla en el juego: sprite de 16x16, 17 patrones.
- **Enemigos del mundo 2** (propuestas): la escolta del General (carcelero
  con látigo, portador de antorcha, arquero de las cornisas) y las bestias de
  las ruinas (murciélago, piraña, culebra). La escolta comparte 4 paletas de
  sprite, elegidas por celda de 8x8 con el oscuro común: bronce (máscara),
  cuero rojizo, paño carmesí, hierro.
  - Carcelero aprobado el 2026-12-06 (`tools/carcelero.py`): 16x40, piernas
    propias por esqueleto (ciclo de Yara, más largas), brazo por esqueleto y
    látigo de 14 tramos que siguen al anterior con retraso (llega a 40 px).
    ANDA 6, PREPARA 2, CHASQUIDO 3, RECOGE 2, HERIDO 1: 114 patrones.
  - Portador de antorcha aprobado el 2026-12-06 (`tools/antorchero.py`, usa
    las piernas del carcelero): yelmo-máscara con velo carmesí (el bronce
    queda en la 1.ª fila de sprites), gambesón carmesí, calzas de cuero, haz
    de antorchas a la espalda; la llama va en la paleta del bronce. ANDA 6,
    PREPARA 2, LANZA 2, SACA 3, HERIDO 1: 99 patrones; antorcha que gira (4)
    y fuego en el suelo (3): 27.
  - Arquero de las cornisas aprobado el 2026-12-06 (`tools/arquero2.py`):
    rodilla en tierra, yelmo con cresta, jubón de cuero, capa carmesí y
    aljaba; brazos por cinemática inversa, el arco se curva con la tensión;
    tira en horizontal y en diagonal hacia abajo. QUIETO 2, APUNTA 3, SUELTA
    2, APUNTA_ABAJO 3, SUELTA_ABAJO 1, HERIDO 1: 84 patrones; flechas: 3.
  - Bestias aprobadas el 2026-12-06 (`tools/bestias2.py`, sustituyen a las
    de `tools/enemigos2.py`): murciélago gigante 32x24 (alas con húmero,
    antebrazo y 3 dedos; pelo pardo y alas vinosas; CUELGA 2, SUELTA 2,
    VUELA 8, PICA 3, HERIDO 1: 104 patrones), piraña 24x16 (perfil que se
    dobla sobre 6 vértebras; una paleta, plata con vientre rojo; SALTA 8,
    HERIDA 1, chapoteo 3: 70) y culebra de agua 48x24 (16 vértebras con onda;
    se alza en S y lanza la cabeza; NADA 6, ATACA 4, HERIDA 1: 95). Cada
    nivel cargaría sólo las bestias que use.
- **Trampas del mundo 2** aprobadas el 2026-12-06 (`tools/trampas2.py`,
  sustituyen al boceto de `trampas_hoja.png`). Todas avisan antes de herir.
  Lo fijo es fondo (metatiles con variantes, como los troncos del 1) en las
  paletas piedra/oro/agua; el aviso cambia un tile a la paleta del oro. Lo
  que vuela o cae es sprite en las paletas de la escolta (bronce, hierro).
  - Losa de presión + boca de dardos: la losa baja 2 px y su glifo se dora;
    la cabeza de serpiente (pared, 2x2 metatiles) parpadea los ojos en oro
    30 frames, abre la mandíbula (6) y escupe un dardo 16x8 a la altura del
    pecho: se esquiva agachada.
  - Losa que se hunde (2 metatiles sobre el agua): se agrieta y suelta polvo
    20 frames, baja 4-8-12-16 px, queda bajo el agua con burbujas 180 y
    vuelve a subir.
  - Colmillos de piedra (2 metatiles de suelo, 3 colmillos curvos): ciclo
    fijo ocultos 90, puntas con polvo 20, medio 4, fuera (16 px) 40.
  - Estalactita (1x2 metatiles): al pasar Yara debajo tiembla y suelta
    piedrecitas 24 frames, cae acelerando como sprite 16x32 y se rompe en 3
    trozos con polvo; queda el muñón.
- **Mundo 2, Templo hundido:** las columnas de cautivas cruzan la montaña por
  el templo de la Serpiente; Yara las sigue. Enemigos: las tropas del General
  que las custodian, las bestias de las ruinas y la Serpiente de piedra,
  guardiana del paso.
- **Interludio 2 → 3** y **mundo 3, Volcán:** las cautivas trabajan en la
  fortaleza; el General de la máscara las tiene. Final: Yara lo vence y las
  libera; con la Lanza vuelven a la selva.
  - **Decidido por el usuario el 2026-12-12:** Yara **recupera la Lanza durante
    la pelea con el General** y con ella gana poder para vencerlo (sin la Lanza
    no puede dañarlo). Vencerlo termina el juego: sigue el final ilustrado (4
    páginas), sin más niveles. Falta decidir cómo la recupera y el diseño de
    las fases del jefe y de los niveles 3-1 a 3-4.
  - **Decidido por el usuario el 2026-12-12:** la Lanza **se queda en poder de
    Yara** (ya no la tiene el General al terminar). Tras las 4 páginas
    ilustradas del final, **animación final de buena calidad** (aprovechando
    el vídeo al máximo: capas, sprites, paletas, scroll) con Yara y algunas
    de las cautivas liberadas en la aldea ya recuperada. **Aprobada el
    2026-12-13** (`tools/propuesta_fin.py`): pantalla sin HUD, amanecer en 3
    franjas (cielo cam/8, selva y cascada cam/3, aldea cam 1), Yara y 4
    amazonas en sprites (2 más en el fondo), la Lanza en alto, guacamayos y
    FIN; todas con rebote sutil (1 px) del busto (pedido del usuario; el
    sprite de Yara en el juego no cambia). 488 patrones, 48 sprites justos.
    Falta su música y pasarla al código.
  - **Las amazonas (cautivas y aldeanas) no son iguales:** distintos peinados,
    color de pelo y ropa, y siempre de aspecto atractivo (el usuario lo pidió
    expresamente). Hay que diseñarlas como variantes, con el presupuesto de
    sprites en cuenta (cuerpo común + cabeza/pelo/ropa con paleta propia).
  - **Enemigos nuevos aprobados el 2026-12-13**
    (`tools/propuesta_enemigos3.py`), de perfil, por esqueleto y con las 4
    paletas de la escolta: **Forjador** (37-38 px, 49 con el martillo alzado;
    ANDA 6, GOLPE 5, HERIDO 1; 14 sprites, hasta 20), **Escudero** (32-35 px;
    ANDA 6, ATAQUE 3, HERIDO 1; 12-15) y **Arquero de las murallas** (33-34 px,
    flechas incendiarias; ESPERA 2, TIRO 4, ARRIBA 2, HERIDO 1; 11-13). Con
    Yara caben dos a la vez con holgura, tres muy justos. El Forjador va a
    resolución normal (sin `SCALE2X`). **Lancero** del 3-2, aprobado el mismo
    día (~34 px; ANDA 6, ATAQUE 3, ALTA 1, HERIDO 1; 11-15 sprites): la lanza
    llega unos 40 px por delante, a 15-19 px del suelo (se esquiva rodando;
    agachada no) y la estocada alta, en diagonal, castiga los saltos. Falta
    pasarlos al juego y medir sus patrones.
  - **Amazonas aprobadas el 2026-12-13** (`tools/propuesta_amazonas.py`), sobre
    el cuerpo de Yara: Naia, Irupé, Amancay, Taina, Suyai y Karai. Al pasarlas
    al juego: 3 colores por sprite y 8 paletas; unos 8-10 sprites cada una,
    así que con Yara se mueven unas 4 a la vez (las quietas, como fondo).
  - **Mundo 3 y final: el más épico, aprovechando todo el vídeo (pedido del
    usuario, 2026-12-12).** Presupuestar con **48 sprites** (0-47; 16 por línea)
    y usar: tabla de scroll por línea (parallax de varias franjas, ondas de
    calor sobre la lava), IRQ de línea (cielo con degradado de brasa, lava de
    otro color), paletas escribibles (lava palpitante, bronce al rojo), fundido
    a blanco (erupción, impacto de la Lanza), prioridad de sprites frente al
    fondo (humo y columnas que tapan) y `SCALE2X` (jefe y llamas grandes).
    Medir el coste en VBLANK de cada efecto al implementarlo.
  - **Jefe del 3-5, El General (cerrado el 2026-12-12), 3 fases:** (1) sin la
    Lanza: está protegido por la armadura y la máscara; Yara esquiva mientras
    el suelo se derrumba. (2) La Lanza cambia de manos: Yara esquiva su
    estocada más fuerte, la desvía con la azagaya, la Lanza cae en un trozo de
    suelo (fondo, sin sprites) y Yara corre a por ella con el General detrás.
    (3) Con la obsidiana: Yara rompe armadura y máscara (tres golpes). El poder
    de la Lanza dura **sólo la pelea**; al vencerlo, final ilustrado y
    animación final, y la Lanza queda en poder de Yara. Demo (borrador, no es
    el arte): `tools/propuesta_jefe3.py`. Falta el arte definitivo del General
    (propuestas a tamaño de juego), el de las amazonas variadas y el diseño de
    los niveles 3-1 a 3-4 (aprobados abajo).
  - **Diseño del General (elegido el 2026-12-12):** el de la imagen de
    referencia del usuario (yelmo dorado con cuernos y moño oscuro, máscara
    dorada de rejilla, hombreras de acero con borde de oro, peto y faldón
    rojos, grebas con rodilleras, postura abierta, la Lanza en una mano y la
    otra abierta con resplandor), **reducido** a ~40x56 px (unos 35 sprites).
    **Sustituye** a la máscara de la página 3 del interludio 2 (corona de
    rayos y colmillos): la página 3 y la 1 del final (la máscara partida) se
    rehicieron con la máscara nueva (`mascara_oro`), **aprobadas el
    2026-12-13**; la 3 ya está en el juego (sin probar en el emulador) y la del
    final sigue como propuesta. **Diseño aprobado el 2026-12-12** (a 32x48 px = 24 sprites, con el medallón
    redondo en la frente): `tools/propuesta_general.py` (`variante_k`). Falta
    pasarlo a `gfx/` (para el editor de sprites) y hacer sus poses (guardia,
    estocada, desarmado, aturdido).
  - **Niveles del mundo 3, aprobados el 2026-12-12** (sin código aún):
    - **3-1 Las rampas** (atardecer): plataformas que se derrumban sobre lava;
      carros de mineral que bajan por las rampas; parallax de 4 franjas con la
      tabla de scroll por línea y brasas con los sprites 32-47. Soldados y
      Perros de guerra. **Arte aprobado el 2026-12-13**
      (`tools/propuesta_w3.py`), **con rampas inclinadas 1:2** (el motor no
      tiene pendientes: hay que programarlas). Franjas: HUD 8-23, nubes 24-55
      (cam/8), volcán y fortaleza 56-111 (cam/4), murallas 112-143 (cam/2),
      juego 144-231 (cam; unas 5 losas de alto). Cielo y sombra del fondo con el
      color de fondo cambiado por IRQ cada 4 líneas (coste sin medir; la
      entrada 15 es el color 3 de la paleta 3, que queda con 2 colores). Las 8
      paletas de fondo (el HUD usa la del bronce) y 232 patrones. Losa que se
      derrumba, carro de mineral (6 sprites), brasas (16; reducir con enemigos).
    **Dificultad (pedido del usuario, 2026-12-13):** como en los clásicos,
    mayor que la de los mundos 1 y 2, y creciente dentro del mundo 3 (3-1 <
    3-2 < 3-3 < 3-4 < jefe). Ningún camino es gratis: si Yara salta o sube
    para esquivar una trampa, arriba hay otro obstáculo o enemigo.
    **Diseño de niveles (hecho el 2026-12-13):** por nivel, un mapa
    con los caminos de Yara, enemigos, trampas, reglas y trofeos ocultos.
    En el 3-2 ya se quieren dos niveles: se trepa por una cadena (como las
    lianas) a la viga de hierro, con su propio peligro arriba
    (`tools/propuesta_w3_2.py`).
    **Trofeos:** 3 «cuentas del cordón» ocultas por nivel; las 3 de un nivel
    dan una vida extra y las de todo el mundo 3 añaden una amazona a la
    animación final (propuesto junto al 3-1).
    - **3-1, diseño aprobado el 2026-12-13** (`tools/mapa_w3l1.py`, dibuja el
      mapa y comprueba las reglas de salto; aún no es un `niveles/w3l1.txt`):
      176 columnas en seis tramos (aprender la rampa; losas y flechas; el
      primer carro; arriba o abajo; carros cruzados; la huida), 12 enemigos,
      altares en las columnas 88 y 149. Cuentas: tablón roto bajo la primera
      rampa, lanza clavada sobre la lava, losa baja fuera del camino.
    - **3-2, diseño aprobado el 2026-12-13** (`tools/mapa_w3l2.py`): 176
      columnas, suelo (fila 11) y viga (fila 6) unidos por cadenas; 14
      enemigos; martillos y chorros por tiempo; canales de 3 columnas; en la
      viga, un gancho con un lingote a la altura de la cabeza (agacharse o
      rodar); la reja de la celda cierra el paso y la llave está en la viga
      (mecanismo de sello y puerta); altares en 75 y 124. Cuentas: el primer
      yunque, las bóvedas (segunda cadena) y la viga hacia atrás. **El arte
      del 3-2 sube 8 px** para que viga y suelo caigan en la rejilla.
    - **3-3, diseño aprobado el 2026-12-13** (`tools/mapa_w3l3.py`): 180
      columnas de torres y puentes; el fuego de los puentes avanza desde
      atrás, algo más lento que Yara; ráfagas de tres flechas a ritmo fijo;
      15 enemigos (escuderos, arqueros y 4 murciélagos; como mucho 2 de a pie
      en pantalla); altares en 68 y 127. Cuentas: el puesto de vigía (cuerda),
      en alto sobre el puente largo y tras una columna de primer plano. La
      comba de los puentes usa el código de alturas de las rampas; si sale
      caro, van rectos.
    - **3-4, diseño aprobado el 2026-12-13** (`tools/mapa_w3l4.py`): 180
      columnas; balsas sobre el río; dos subidas de lava (columnas 60-95 y
      135-163, a saltos de 4 px, con altar antes); tres calderos por tiempo;
      19 enemigos de todos los tipos (como mucho 2 grandes en pantalla);
      altares en 55, 99 y 128. Cuentas: sobre el río (desde una balsa), arriba
      de una cadena en plena subida y en una repisa bajo un caldero.
      **Ajustes del 2026-12-15:** balsas hundibles (fijas, se mecen, se hunden
      ~1,5 s al pisarlas y vuelven; arte aprobado, `tools/propuesta_balsas.py`);
      **sin Forjador** (sus tres puestos pasan a Lanceros o Escuderos);
      la lava sube por tabla de scroll en Y (fase 2). La repisa de la columna
      80 baja a la fila 5; la banda de juego empieza en la línea 88 (filas
      4-12 del nivel) y la ladera sólo conserva 16 líneas (72-87).
      **Fase 1 hecha** (módulo OVL8 `src/colada.s`, `W34.OVL`; arte en
      `tools/colada.py`; `niveles/w3l4.txt` sale de `mapa_w3l4.py --nivel`;
      `make W3=4`): fondo, basalto, repisas, cadenas, pórtico y la lava quieta
      en la fila 12. Faltan: lava que sube, balsas, calderos, enemigos,
      erupción y salida (fases 3-6).
      **Fase 2 hecha** (2026-12-16): la lava sube por la tabla de scroll en
      Y (`LS_CTRL` = 3): desde la línea `lava_l` hasta la 239, cada bloque de
      8 líneas apunta a la fila 27 (cresta) y luego a la 28 (costra repetida),
      sin escribir tiles. Objetivo = `LAVA4_TAB[columna de Yara]` (generado
      por `colada.py` desde `mapa_w3l4.lava`); sube 1 px cada 4 frames y baja 1
      cada 2. Yara pierde una vida si `y_wy >= línea - 50` (pies 6 px dentro),
      y al reaparecer la lava vuelve a la altura de su columna
      (`pierde_vida` se exporta desde player.s). Medido en el emulador: sube
      sin cortes ni artefactos y mata; el módulo ocupa ~0,6 KB.
      **Fase 4 hecha** (2026-12-16): tres calderos (chorros en las columnas 105,
      112 y 123; el de la 112 junto a la repisa de la cuenta, no encima): cuelgan
      de cadenas en las filas 4-5 (metatiles CAL_*, el mapa los trae) y el módulo
      pone el chorro con `cambia` en un ciclo de 150 frames (0-69 fríos, 70-99
      aviso: rojo y gota, 100-149 chorro, cuadro nuevo cada 16 frames); quema con
      `jug_dano` si Yara lo cruza. Cada caldero empieza en un punto distinto.
      **La lava se mueve despacio** (pedido del usuario: no es agua): sube 1 px
      cada 8 frames y baja 1 cada 4; la cresta cambia de cuadro cada 20 frames;
      burbujas cada 4. Vale para cualquier lava en movimiento que se añada.
      **Fase 5 hecha en parte** (2026-12-16): enemigos en el mapa (`ENEMIGOS`
      de `mapa_w3l4.py`; letras s p a l e en el txt; el Forjador pasa a Lancero
      en la 102 y a Escudero en la 168). Soldado y Perro como siempre
      (`dibuja_w1`); Arquero con el dibujo del 3-1; Lancero (3-2) y Escudero
      (3-3) son soldados con marca en la fila de la lista (bit 6 Lancero, bit 7
      Escudero) y se dibujan con `W3L4E.DAT` (21 cuadros, 4 búferes en los
      patrones 18, 63, 83 y 127; `N_ENE` = 3). Con balsas a la vista (cámara en
      x 208-847) los enemigos se quedan en los sprites 11-31; sin ellas pueden
      llegar al 47 y `balsas` no se dibuja. **Los 4 murciélagos** (letra m: 36, 48,
      78 y 148; cuadros desde `F_MUR` en `W3L4E.DAT`) caben tras compactar
      calderos y tablas. Probado el 2026-12-16: con las 4 balsas a la vista,
      el Arquero y los murciélagos (hasta 44 sprites activos) se ven las 4
      balsas completas; máximo 16 sprites en la línea de las balsas (el tope
      del hardware): si Yara se hunde con una, sus sprites bajan a esa línea
      y podría faltar alguna pieza de balsa un instante (no se vio).
      **Fase 6 hecha en parte** (2026-12-16): la erupción (`erupcion` en
      colada.s) sale cada 512 frames (8,5 s): destello blanco por `vid_fade`
      (nivel $18, 3 frames por paso), `FX_IMPACTO` y 60 frames de temblor de
      3 px en X (`sacude` suma `sh_l/sh_h` al scroll de cada franja);
      medido en el emulador (imagen 100-145 de brillo y 3 px de
      desplazamiento). Para hacer sitio: `bal_x` común a las balsas, variables
      de las balsas sobre las de los enemigos y la tabla del cielo ignora
      saltos de una unidad de color (15 cambios en vez de 21).
      **Al módulo OVL8 le quedan 3 bytes**: cualquier cosa nueva exige sitio.
      Salida (2026-12-16): las frases del pórtico de **todos** los mundos
      salen ya de la PSRAM: `tools/frases.py` genera `FRASES.TXT` (15 registros
      de 64 bytes, largo + letras; mundo * 5 + nivel; largo 0 = sin frase) y
      `salida.s` lo abre con `abre`, suma el desplazamiento al puerto y escribe
      2 letras por frame releyendo el puntero. Liberó ~100 bytes del residente
      (RODATA acaba en $5956 de $59BF). En el volcán el texto se centra con el
      scroll de su fila (tabla `sh_cam`: cam / 4 en el 3-1 y el 3-4, / 2 en
      el 3-2, / 8 en el 3-3); comprobado en pantalla el 3-2, 3-3, 3-4 y el 1-1
      (`probar_salida.py`: todo bien salvo «pórtico al final del nivel», del
      nivel fantasma y ajeno a este cambio). El 3-1 no se pudo ver (un soldado
      mata a Yara junto al pórtico en la prueba; usa el mismo cam / 4 que el
      3-4). Los registros vacíos (1-5, 2-2 a 2-4, 3-5) no
      muestran frase. Progreso 14 comprobado (2026-12-16, `make`: CONTINUAR entra al 3-4,
      lo supera, progreso 14 y vuelve al título).
      **Fase 3 hecha** (2026-12-16): 4 balsas fijas de 2 columnas (33, 37, 45 y
      49; `mapa_w3l4.BALSAS`, 'b' en el txt = suelo invisible de la fila 11) con
      el arte aprobado: 4 sprites de 8x8 cada una (32-47; los enemigos del 3-4
      deberán quedarse en el 11-31: `actors.s` llega hasta el 39 y el residente
      no tiene bytes para recortarlo), roca en la paleta 4 (la 5 es el pelo de Yara; `W3L4S.CHR`, que el
      módulo vuelve a leer al reaparecer) y fuego en la 6. La costra de la lava
      son 3 filas de tiles (28-30 del tilemap; las 29 y 30 van en `W3D.SKY`) y
      la paleta de fondo 3 lleva el color vivo primero: su 3.er color es la
      entrada 15, el fondo que cambia la IRQ por líneas. Se mecen 1 px; al
      pisarlas ceden 2 px, avisan (tiemblan y parpadean al rojo, ~1 s), se
      hunden (a los 62 frames pierden el suelo) y quedan burbujas y vapor; a
      los 200 frames vuelven. La lava descansa en el río (columnas 29-54) a la
      línea 205, 5 px bajo las balsas, y sus tiles llevan prioridad (índices
      240+): la cresta tapa a la balsa al hundirse. Yara se dibuja hundida con
      ella (`y_hunde`). Los 16 sprites son todos los del 3-4 fuera de los
      enemigos; con Arquero y murciélagos en el río hay que vigilar el límite
      de 16 por línea.
    - **3-5, reglas del jefe aprobadas el 2026-12-13** (tiempos de partida,
      sin probar). Yara con 4 corazones; cada golpe quita 1; si muere, se
      reinicia **la fase en la que estaba**.
      Fase 1 (sin la Lanza, el General es invulnerable y los golpes rebotan):
      estocada (aviso: echa la lanza atrás y le brillan los ojos; se salta),
      patada voladora (se agacha; se rueda por debajo) y barrido bajo (gira;
      se salta y rompe dos losas); caídos los tres pares de losas, fase 2.
      Fase 2: su estocada más fuerte, con aviso largo; FIRE de cara a él en
      una ventana de ~0,2 s la desvía con la azagaya (si falla, -1 y repite);
      la Lanza vuela al otro extremo y Yara corre a por ella, saltando un
      hueco, con el General detrás. Pista de la cautiva del 3-2: «cuando le
      brillen los ojos, no huyas».
      Fase 3: sólo se le hiere justo después de fallar un ataque. Golpe 1
      rompe la armadura (después caen brasas del techo; aviso 0,5 s, ventana
      1 s), golpe 2 agrieta la máscara (salta lava por los huecos; 0,4 s y
      0,75 s), golpe 3 la parte y cae de rodillas (0,3 s y 0,6 s).
    **Diseño de niveles del mundo 3 completo.** Faltan la música, el nombre del
    General, los cuadros de Yara con la Lanza, pasar el arte a `gfx/` y el
    código (rampas, losas, carros, lava que sube, balsas, fuego de puentes,
    gancho, martillos y chorros, escudero, jefe, trofeos).
    **Programación del 3-1, por fases:** (1) rampas; (2) arte, parallax y el
    nivel `w3l1.txt`; (3) losas que se derrumban; (4) carros; (5) enemigos,
    altares, cuentas, salida y el paso desde el mapa.
    - **Fase 1, rampas 1:2, hecha el 2026-12-13** (probada en el emulador,
      falta la placa): `//` y `\\` en el nivel = metatiles 252-255, que
      `player.s` reconoce por el índice; Yara anda, rueda, salta y cae en
      ellas. Nivel de prueba `niveles/rampas.txt` (`make RAMPAS=1`,
      `tools/probar_rampas.py output/rampas`), con tiles provisionales
      (`tools/rampas.py`). Los enemigos no andan por rampas y la lanza no se
      clava en ellas. Quedan unos 390 B libres de código: lo que sigue del
      mundo 3 irá en un overlay.
    - **Fase 2, arte, parallax y nivel, hecha el 2026-12-13** (probada en el
      emulador, falta la placa). `make W3=1` entra directo al 3-1
      (`tools/probar_w3.py output/w3`). `niveles/w3l1.txt` sale del mapa
      aprobado; `tools/volcan.py` pasa `propuesta_w3.py` a `W3.CHR`, `W3.SKY`,
      `W3S.CHR`, los metatiles y la tabla del cielo. El código va en
      `src/mundo3.s` (overlay `OVL4`, `W3.OVL`): tabla de scroll por línea,
      IRQ de línea para el cielo (32 cambios por frame) y 16 brasas en los
      sprites 32-47.
      - Cambios sobre la propuesta: el volcán y las murallas suben 8 px (nubes
        24-47, volcán 48-103, murallas 104-135, juego 136-231) para que el
        juego empiece en la rejilla. La banda de juego sólo tiene las paletas
        0-3, así que jade, fruta y altar van en bronce o lava (sin verde).
      - Falta: enemigos, losas que se derrumban (ahora son fijas), carros,
        cuentas, música propia (suena la del templo) y entrar desde el mapa.
      - Espacio: quedan 285 B de código en el juego normal y 96 B en la
        variante `FANTASMA=1 REAL=1`. `OBSIDIAN.DAT` sube a 175 KB y la carga
        tarda más (`yara_dbg.carga` espera ahora hasta 25 s).
    - **Fase 3, losas que se derrumban, hecha el 2026-12-13** (probada en el
      emulador, `tools/probar_derrumbe.py output/w3`; falta la placa). Las 7
      del mapa: al pisarla tiembla 30 frames (esté Yara encima o no), cae a la
      lava en 8 sprites (40-47, que las brasas le prestan) y salpica; vuelve a
      los 150 frames si no hay nadie en su hueco. Van en la lista del nivel
      (tipo 26, como las trampas del mundo 2) y las lleva `w3_juego`
      (`mundo3.s`). Las variables del módulo están en la ventana: en la RAM
      quedan 24 B.
    - **Fase 4, carros de mineral, hecha el 2026-12-13** (probada en el
      emulador, `tools/probar_carros.py output/w3`; falta la placa). El usuario
      descartó la primera versión (carro quieto sin daño que arrancaba por
      cercanía). Ahora: en cada sitio (columnas 69, 130 y 147) cuelga un tiro
      (tolva de 32x32, 4 sprites al doble, 16-23; arte sin aprobar) y suelta
      un carro tras otro, esté Yara donde esté: cae a la plataforma, rueda
      (2 px/frame, 3 cuesta abajo; Yara, 1,75), se hunde en la lava y sale
      otro. Tocarlo cuesta un corazón. Para que los de 130 y 147 acaben en la
      lava se abrió un pozo de 2 columnas (138-139) en el valle; el enemigo
      previsto en la 139 pasa a la 140. Carros en 24-35 (arte aprobado, con
      una fila menos de caja); las brasas bajan de 16 a 12 (36-47).
    - **Fase 5, enemigos, cuentas y paso, hecha el 2026-12-13** (probada en el
      emulador: `probar_cuentas.py` y `probar_paso3.py`; falta la placa).
      - Enemigos: 12 (soldados, perros y arqueros, letras s p a en el mapa;
        el perro del valle pasó a la col. 51 por el pozo). No andan por
        rampas: están en tramos llanos.
      - Sprites del mundo 3 repartidos sobre la marcha: los enemigos desde el
        11 hasta el 39, y detrás (`toma`, mundo3.s) los tiros y los carros;
        brasas y losa que cae, 40-47. `NSPR` pasa de 32 a 48 (la tabla `x5`
        no llegaba más allá del 31: escribía en el sprite 0).
      - Patrones de sprite: losa 245-252, carro 53-61, tiro 126-127 (la mitad,
        en espejo). Los 102-125 son del soldado y el arquero: no estaban libres.
      - Cuentas = los sellos del motor (HUD ya los muestra); las 3 de un nivel
        dan una vida (`w3_juego`). Arte propio de la cuenta, sin aprobar. La de
        la lanza clavada no es posible (la lanza sale a la altura del pecho y
        pasa por encima de la pared): saliente sobre la lava en la col. 74,
        como el de la col. 24 (tras la 1.ª rampa); la tercera, en la losa baja.
        No se hizo el tablón roto de la rampa.
      - Paso: 2-5 superado (progreso 10) -> 3-1; superarlo = progreso 11 y
        título. CONTINUAR con progreso >= 10 entra al 3-1. Sin mapa del mundo 3.
      - **Arqueros: el Arquero de las murallas** (pedido del usuario,
        2026-12-13; `probar_arquero.py`). Conducta la del arquero de siempre;
        dibujo propio (`w3_arq`), 3 cuadros (espera, tensa, suelta) de 11-12
        sprites con 27 patrones; flecha con llama. Paletas: bronce s1, cuero y
        hierro s2 (aproximados), carmesí en la s7. No se pasaron el 2.º cuadro
        de espera, los intermedios del tensado, el tiro alto ni el de herido
        (parpadea). El cuadro de espera va en patrones que la muerte de Yara
        no pisa, y es el único que se usa mientras muere. Con dos arqueros y
        los carros a la vista los sprites van justos (no medido).
    **Programación del 3-2, por fases:** (1) arte, parallax, nivel, viga y
    cadenas; (2) martillos, chorros y gancho; (3) la reja, la llave y la
    cautiva; (4) Lanceros y Forjadores; (5) cuentas, altares y cierre.
    - **Fase 1, hecha el 2026-12-14** (probada en el emulador,
      `tools/probar_forja.py output/forja`; falta la placa). `make W3=2` entra
      directo al 3-2. `niveles/w3l2.txt` sale de `tools/mapa_w3l2.py`;
      `tools/forjas.py` pasa `propuesta_w3_2.py` a `W3L2.CHR`, `W3B.SKY`, los
      metatiles y el cielo: bóvedas y hornos en parallax, sin brasas.
      - Cambios sobre lo aprobado: el juego empieza en la línea 104 (no en la
        128) para que se vea la fila que hay sobre la viga; las bóvedas pierden
        16 líneas. La repisa y la 2.ª cadena de la columna 58 (con su cuenta)
        no caben en pantalla: rehacerlas en la fase 5. Jade y fruta que iban
        más altos, en la fila 5.
      - La cadena es una liana; donde pasa por la viga, al trepar Yara queda
        de pie encima. Desde la viga no se baja por la cadena (se salta).
      - Paso: el 3-1 superado entra al 3-2 (progreso 11); superarlo = 12 y
        título. CONTINUAR con 11 o más entra al 3-2.
      - Aún sin trampas, reja, llave, enemigos ni cuentas; suena la música del
        templo. La variante
        `FANTASMA=1 REAL=1` del juego normal no enlaza: ya se pasaba 108 B
        antes de esta fase y ahora 153 B.
    - **Fase 2, martillos, chorros y gancho, hecha el 2026-12-14** (probada en
      el emulador, `tools/probar_forja.py output/forja`; falta la placa).
      - El 3-2 tiene **módulo propio**, `src/forja.s` (OVL5, `W3B.OVL`):
        `mundo3.s` vuelve a ser sólo del 3-1. Los dos empiezan con la misma
        tabla de saltos (`W3_ENTRA`..., `hardware.s`) y `carga_w3` elige. El
        del 3-2 ocupa 1,6 KB de 4 (quedan para los enemigos).
      - 5 martillos (ciclo de 194 frames: quieto, tiembla, cae, aguanta, sube;
        es una plancha caliente: aplasta desde media caída y quema al saltar
        contra ella aunque esté arriba, pedido del usuario) y 4 chorros (180: nada, gota, metal). Son de
        fondo: los dibuja el código en el tilemap, con tiles en el banco 1, y el
        mapa tiene ahí aire. El crisol es de metatiles.
      - 4 ganchos: un lingote al rojo (5 sprites) que va y viene sobre la viga
        a la altura de la cabeza; agachada o rodando se pasa por debajo.
      - Arte hecho a partir del aprobado (`propuesta_w3_2.py`); el lingote y su
        cadena son nuevos y están sin aprobar. Los martillos de las columnas 14
        y 160 no tienen viga encima. Se quitaron las columnas y yunques que
        pisaban las trampas.
      - Los sprites del lingote van en `W3L2S.CHR`, que `forja.s` vuelve a leer
        tras cada muerte (la recarga de `W3S.CHR` los pisa con los del carro).
        Lo mismo habrá que hacer con los de los enemigos de la fase 4.
      - **Código casi lleno:** al juego normal (`make`) le quedan 11 B entre
        `CODE` y `RODATA` (la cifra de 247 B anotada en la fase 1 era la de la
        variante directa). `FANTASMA=1 REAL=1` se pasa ahora 178 B. Antes de
        la fase 3 hay que hacer sitio.
    - **Fase 3, la reja, la llave y la cautiva, hecha el 2026-12-14** (probada
      en el emulador con `probar_forja.py`; falta la placa). Todo en `forja.s`.
      - La llave está sobre la viga (columna 105). Sin ella la reja de la
        columna 117 cierra el paso y la cautiva dice «LA LLAVE ESTA EN LA
        VIGA». La reja sólo sube cuando Yara llega con la llave, y se queda a
        tres filas, para que se siga viendo la jaula.
      - La escena: al entrar, Yara se queda quieta (el juego lleva el mando,
        `cine_on`) mientras la cautiva dice «CUANDO LE BRILLEN LOS OJOS, NO
        HUYAS»; el jugador sigue andando, se abrazan (dibujo conjunto, Yara
        oculta) y la cautiva huye por la izquierda.
      - La cautiva es la NAIA de `propuesta_amazonas.py` con la paleta de Yara:
        quieta en los patrones 38-45; zancada y abrazo desde el 131 (los de
        los perros, que no salen en el 3-2), todo en `W3L2S.CHR`. No quita
        sprites a nadie. Llave, dintel, barrotes y estos dibujos, sin aprobar.
      - El aviso del martillo tiembla 2 px (antes 8, un tile entero): la cabeza
        desplazada es un cuadro aparte en `MART_T`.
      - Desde la viga, ABAJO sobre una cadena baja por ella (`forja.s`, en la
        ventana: no gasta CODE).

    - **Fase 4, Lanceros y Forjadores, hecha el 2026-12-14** (probada en el
      emulador con `probar_enemigos_w3.py`; falta la placa).
      - 14 enemigos en los sitios de `mapa_w3l2.py` (letras L y F del nivel).
        Para `actors.s` los dos son soldados; el Forjador lleva el bit 7 en la
        fila. `forja.s` les da alcance (Lancero 44 px, Forjador 40), golpe,
        vida (2 y 4) y dibujo. El Lancero tira la estocada alta si Yara salta.
      - No caben todos en la memoria de sprites: cada uno en pantalla (hasta 3)
        carga sólo el cuadro que muestra, en 4 búferes de 20 patrones (18, 87,
        107 y 233; del 155 al 232 están los frames fijos de Yara) (como mucho un cuadro nuevo por frame). `W3L2E.DAT` (47 KB, en la
        PSRAM). Están los 23 cuadros aprobados, con sus 4 paletas.
      - En el 3-1, `actors.s` pasa soldados y perros por `mundo3.s`, que los
        devuelve a `dibuja_w1`.
      - El 3-2 usa los 48 sprites; `actors.s` sólo apaga hasta el 40, así que
        `w3_juego` apaga los que sobran del 40 al 47 (sin eso quedaban trozos
        del lingote congelados en pantalla).
      - La ventana del 3-2 queda casi llena: 51 B libres de 4 KB (la fase 5,
        cuentas, altares y cierre, tendrá que hacer sitio).

    - **Fase 5, cuentas, altares y cierre, hecha el 2026-12-14** (probada en el
      emulador: `probar_cierre_w3.py` y `probar_paso3.py`; falta la placa).
      - Las 3 cuentas: bajo el primer martillo (col. 15), al fondo de la viga
        (col. 21) y bajo el chorro del segundo crisol (col. 81). La de las
        bóvedas (col. 55, con su 2.ª cadena y repisa) no cabía en pantalla.
      - Altares en 75 y 124, la vida por las tres cuentas y la salida por el
        pórtico ya funcionaban con el motor.
      - El 3-2 queda completo salvo su música (suena la del templo).
      - Arreglo: en la viga los enemigos se veían dobles. `tope` (actors.s) sólo
        contaba como suelo lo macizo y se giraban en cada cuadro; ahora cuentan
        también las plataformas que se atraviesan desde abajo (todos los niveles).
      - Arreglo: el lingote del gancho se borraba cuando varios enemigos agotaban
        los 48 sprites. Ahora cada lingote reserva sus 5 desde el final (sigue
        detrás de los enemigos); si faltan, pierde un trozo el último enemigo.

    **Programación del 3-3, por fases:** (1) arte, parallax, nivel y puentes;
    (2) el fuego de los puentes; (3) las ráfagas de flechas; (4) Arqueros,
    Escuderos y murciélagos; (5) columnas y humo por delante de Yara, comba de
    los puentes y cierre.
    - **Fase 1, hecha el 2026-12-14** (probada en el emulador,
      `tools/probar_murallas.py output/murallas`; falta la placa). `make W3=3`
      entra directo al 3-3. `niveles/w3l3.txt` sale de
      `tools/mapa_w3l3.py --nivel`; `tools/murallas.py` pasa
      `propuesta_w3_3.py` a `W3L3.CHR`, `W3C.SKY`, los metatiles y el cielo;
      el módulo es `src/murallas.s` (OVL6).
      - Cambios sobre lo aprobado: el juego empieza en la línea 120 (no en la
        136) para que se vean las cornisas y el pórtico; el cielo pierde 16
        líneas. La cornisa y la cuerda de la columna 29 bajan para caber. Los
        puentes van rectos (sin comba) y no hay aún columnas ni humo delante.
      - Los puentes quedan un escalón bajo las torres: para salir se salta.
        Sin fuego no hay todavía por dónde caer a la lava.
      - El módulo de cada nivel del mundo 3 se carga por su número
        (`W31.OVL`, `W32.OVL`, `W33.OVL`): añadir niveles ya no cuesta sitio
        en el programa principal.
      - Paso: 3-2 superado entra al 3-3 (progreso 12); superarlo = 13 y
        título. Suena la música del templo.
    - **Fase 2, el fuego, hecha el 2026-12-14** (mismo test; falta la placa).
      - Arden 4 puentes (columnas 33, 79, 141 y 155; `%` en el nivel). Prende
        45 frames después de pisarlo y avanza una columna cada 12 (Yara corre
        una en 9); cada columna se hunde dos pasos después de prender. Las
        llamas hieren (se salta por encima) y abajo está la lava. Al perder
        una vida el puente vuelve.
      - Las llamas son fondo animado (con las de la ciudad): no gastan sprites.
        Ritmo y tiempos, sin ajustar jugando en la placa.
    - **El puente cede bajo Yara, hecho el 2026-12-14** (elegida la opción B
      de `tools/propuesta_puente.py`; mismo test; falta la placa).
      - Se hunde 4 px donde pisa (junto a las torres casi nada), la soga baja
        la mitad y al caer de un salto rebota hasta 6 px. Yara y la lanza bajan
        con él (`y_hunde`). Son tiles del fondo: no gasta sprites; se escriben
        como mucho 6 columnas por frame. Pico medido del frame: 6,4 ms.
      - Donde había un jade ya recogido sobre un puente, vuelven la soga y el
        poste (el motor dejaba ahí una casilla del muro lejano del mundo 1).
    - **Fase 3, las ráfagas de flechas, hecha el 2026-12-15** (mismo test;
      falta la placa).
      - Cuatro zonas (`RAFAGAS` de `mapa_w3l3.py`; en `murallas.s`, `raf_a` y
        `raf_h`): mientras Yara está entre la columna `hasta` y tres antes del
        Arquero, entran por el borde derecho tres flechas a 3 px/frame, con
        45 frames entre ellas y 120 de pausa (30 antes de la primera; 90 tras
        perder una vida). Alturas sobre el último suelo que pisó: alta 27 px
        (se agacha), baja 7 y media 16 (se saltan). Una ráfaga no daña si
        rueda (`jug_dano`). 3 flechas a la vez como mucho (9 sprites).
      - Son propias del módulo, no actores: las del motor se rompen contra
        cualquier muro y aquí chocarían con las torres. Pasan por delante de
        ellas. No hay Arquero aún: en la fase 4 saldrán de él y, si muere, la
        ráfaga se para.
      - CPU: el pico del frame sigue en 6,4 ms.
      - Quitada la cadena de la columna 28 (2026-12-15): la cornisa 29-31 se
        alcanza de un salto desde la torre; el puesto de la cuenta sigue.

    - **Fase 4a, los Arqueros, hecha el 2026-12-15** (`probar_murallas.py`;
      falta la placa).
      - Las ráfagas ya salen de un Arquero de verdad (actor T_ARQUERO de la
        lista del nivel, letra `a` del txt): `busca_arq` toma el que está de
        80 a 255 px a la derecha de Yara; la flecha nace en su arco y se
        acerca a la altura de la ráfaga (alta/baja/media). Si muere o queda
        fuera de alcance, la ráfaga se para y se reinicia al cambiar de
        Arquero. Ya no hay zonas fijas.
      - Dibujo propio en `murallas.s` (copia del sistema de enemigos del 3-2:
        `W3L3E.DAT`, 3 búferes de patrones, un cuadro por frame, tabla `lay`).
        Cuadros: quieto ×2 (respira), tensa ×3, suelta, alto y alto_suelta,
        herido. El actor no dispara solo (`a_t` forzado a 100).
      - Sprites: las flechas reservan 4 cada una (`en_lim` = 48 − reserva) y
        los enemigos no pasan de ahí. OVL6 ocupa 3.487 B de 4.096.
      - Pruebas: dispara desde la columna 50, una estocada lo mata y no quedan
        flechas. Pendiente: 4b Escuderos (bloquean de frente; se hieren desde
        arriba o por detrás) y 4c murciélagos.
      - El emulador tarda ahora ~30 s en arrancar (también el 3-1 y el 3-2),
        así que `yara_dbg.carga` espera hasta 90 s.

    - **Fase 4b, los Escuderos, hecha el 2026-12-15** (`probar_murallas.py`;
      falta la placa).
      - Son soldados de actors.s (letra `e`: andan, persiguen, se plantan);
        el módulo añade su estocada (alcance 34, golpe del a_t 12 al 5) y los
        dibuja (cuadros 0-9 de `W3L3E.DAT`: andar ×6, bloquea, prepara,
        estocada, herido).
      - Escudo: gancho en `hiere` (actors.s, sólo mundo 3 y T_SOLDADO) que
        llama a `W3_ESCUDO` (`$E012`, nueva entrada de la tabla de saltos;
        3-1 y 3-2 devuelven C = 0). Rebota (chispa y espada) si Yara está del
        lado al que mira y la punta cae a a_y + 6 o más; pasa si está
        detrás o si la punta va por encima (Yara saltando). Cuadro «bloquea»
        12 frames. Coste residente: ~21 B.
      - OVL6: 3.798 B de 4.096. Pruebas: rechaza estocadas de frente; saltando
        lo hiere.

    - **Fase 4c, los murciélagos, hecha el 2026-12-15** (`probar_murallas.py`;
      falta la placa). Con esto la fase 4 queda completa.
      - Cuatro, en las columnas 40, 86, 116 y 156 (letra `m` del txt; la de la
        119 pasó a la 116 para no pisar la cuenta). En la lista del nivel son
        un Arquero (tipo 3) con el bit 7 de la fila: actors.s les da una vida,
        la caja de golpe, el daño al tocar y el humo al morir; `murcielago`
        (murallas.s) los mueve y `cual_mur` los dibuja. `busca_arq` los salta
        (no disparan).
      - Vuelo (a_vx: 0 colgado, 1 vuela, 2 pica): despiertan con Yara a menos
        de 120 px y 96 de altura; la siguen a 1,5 px/frame 20 px por encima en
        onda (si están a menos de 56 px siguen de largo); a menos de 40 px y
        con ella más abajo pican 20 frames y esperan 90.
      - Arte: el murciélago de 24 x 16 del mundo 2 (`enemigos2.py`, aprobado)
        con la s7 carmesí; 6 cuadros de vuelo y 2 de picada (cuadros 19-26 de
        `W3L3E.DAT`, ahora 55.296 B; 9 sprites como mucho). Comparte los 3
        huecos de búfer con Arquero y Escudero.
      - OVL6: 4.088 B de 4.096 (quedan 8): lo siguiente que haga falta en
        este módulo obliga a sacar código o variables.
      - Pruebas: se suelta y muerde (vida 4 → 3) y una estocada lo mata.

    - **Memoria residente, 2026-12-15: el Cazador es un módulo (OVL7).** La
      IA y el frame del jefe del mundo 1 (`jefe`, `j_*`, `frame_jefe`, `jefe_tab`;
      ~470 B) salieron de `actors.s` a `src/jefe1.s`, que carga `W1J.OVL` en la
      ventana $E000 al entrar al 1-5 (`carga_jefe`; entradas `W1_JEFE`/`W1_FRAME`
      en `hardware.s`). Quedan ~450 B libres en el programa residente. Probado
      con `probar_jefe.py`: igual que antes (apunta, embiste, se marea, silba y
      llegan los perros); el bot de esa prueba ya no llegaba a vencerlo antes
      del cambio (falla igual en el commit anterior).
    - **Fase 5, prioridad de tiles (2026-12-15).** `level.s` pone el bit 7 de
      atributo (PRIO) a las celdas de los metatiles 240-251 (`MT_PRIO0`,
      `MT_PRIO_N`): tapan a los sprites. Columnas rotas (`c` en el txt: pie,
      fuste y rotura A/B) y jirones de humo (`h`, 3 tramas) en el 3-3, con 15
      tiles de juego (las que quedaban libres): fuste de 14 px con raya de luz,
      plinto, rotura y tramas de humo de medio punto. Seis columnas y ocho
      jirones (`COLUMNAS`, `HUMOS` en `mapa_w3l3.py`). Pendiente: verlo con
      Yara delante en la placa.
    - **Puentes del 3-3 (2026-12-15)**. Casilla de soga bajo la cornisa
      (`CORNISA_SOGA`); al arder, el poste y la soga de arriba quedan
      ennegrecidos (`POSTE_N`, `SOGA_N`). **Comba**: el piso baja hasta 4 px
      hacia el centro (seno por mitades de 8 px; `PV_<izq><e>` = MT_MU_PUENTE
      (128) + hondura izquierda | e << 3; el caído es la casilla + 32, vacío:
      `hunde` hace `ora #$20` y `repone` `and #$DF`). Cede bajo Yara sumándose
      a la comba, con tope en 6 px (`base_puente`). Los tiles son los del
      puente que cede: ninguno nuevo. **La soga de arriba también tiene comba**
      (baja la mitad que el piso, 0-2 px): variantes k de `ROPE_PAIRS` del
      poste (192 + k), de la soga (208 + k), ennegrecidas (+ 8, al arder) y de
      la cornisa con soga sobre un puente (huecos de los caídos, 165-175, `CS_HUECO`; corregido 2026-12-19: en 128-159 el motor la tomaba por puente al pisarla);
      `ROPE_VAR` da la variante por casilla del piso. **El peso del Escudero**: el puente tiene dos fuentes
      de peso (`sg_*` de 2 bytes: 0 = Yara, 1 = el primer Escudero de pie en un
      puente, `enemigo_pesa`); cada columna baja lo de la que más la hunde, y
      `pinta` baja al Escudero lo que baja su columna (`sg_ex`, `sg_dy + 1`);
      `fuente` vive en el residente y `sg_r` ya no existe (la fila del puente
      se busca: 10 o 9). `rehace`/`ennegrece`/
      `barre` (residente) las ponen: jades recogidos (se repasa una columna por
      frame), reposición del puente y quemaduras. Para que cupiera, `base_puente`,
      `es_puente`, `tope_`, `pon_tile`, `plano` y `mira_mt` están en el
      residente (`src/puente.s`, usan las variables del módulo por su
      dirección). OVL6: unos 18 B libres; el residente acaba en $5869.

    - **3-2 Las forjas** (interior rojo y bronce): martillos y chorros de metal
      fundido por tiempo; una cautiva tras una reja que Yara libera y que
      prepara el giro del jefe (le ayuda o le da una pista); paletas
      escribibles para el bronce al rojo. Forjadores con martillo (`SCALE2X`)
      y Lanceros.
    - **3-3 Las murallas** (noche, lava abajo): puentes de cuerda que arden;
      asedio con Arqueros en ráfaga y Escuderos; humo y columnas por delante
      de Yara (prioridad frente al fondo); cielo con degradado por IRQ de línea.
      Murciélagos. **Arte general aprobado el 2026-12-13**
      (`tools/propuesta_w3_3.py`): HUD 8-23, cielo 24-95 (cam/8: luna, humo),
      ciudad ardiendo 96-135 (cam/4), juego 136-231 (torres a varias alturas,
      puentes de cuerda, lava; el segundo puente arde y cae); columnas y humo
      con prioridad delante de Yara. 256 patrones, hasta 46 sprites: los
      enemigos se alternan, no se suman.
    - **3-4 La colada** (río de lava): lava que sube y plataformas flotantes;
      persecución vertical con calderos que vuelcan; ondas de calor por línea,
      fundido a blanco en erupciones y lava palpitante por paleta; mezcla
      densa de todos los enemigos (aprovecha los 48 sprites). **Arte general
      aprobado el 2026-12-13** (`tools/propuesta_w3_4.py`), con la lava
      líquida (cresta, burbujas y costra negra con grietas): HUD 8-23, cráter
      24-71 (cam/8), ladera 72-103 (cam/4, ondas de calor), juego 104-231
      (cornisas, cadena, caldero). Falta programar la lava que sube (a saltos
      de 4 px) y las balsas (sprites de 32x8). 302 patrones, hasta 44 sprites.
    - **3-5 La sala de la máscara:** el jefe, ya cerrado. **Sala y
      coreografía de las 3 fases aprobadas el 2026-12-13**
      (`tools/propuesta_w3_5.py`): pantalla fija; máscara gigante dorada
      (`mascara_oro`) que se agrieta y se parte, columnas, braseros,
      estandartes, ventanas, losas sobre lava que caen; barra de vida del
      General (3). 375 patrones, hasta 44 sprites. Faltan cuadros de Yara con
      la Lanza y decidir ritmo, ataques y reglas en el diseño de niveles.
      **Fase 1 hecha** (2026-12-16; `make W3=5`): la sala quieta en el módulo
      OVL9 (`src/sala.s`, `W35.OVL`, 0,3 KB; arte en `tools/sala.py` a partir de
      `propuesta_w3_5.sala(0, 0)`; `niveles/w3l5.txt`, 20 columnas, sale a
      mano): fondo en `W3L5.SKY` (22 filas, 233 tiles en el banco 1), losas y
      lava como metatiles (filas 11 y 12), cielo por IRQ, sin scroll. Paletas:
      2 = oro (HUD), 3 = sombra (entrada 15 = fondo), 6 = fuego (corazones).
      Salida provisional: x >= 296 en el suelo llama a `sal_inicia` (a quitar
      con el jefe). El juego normal ya enlaza 3-4 -> 3-5 (progreso 15).
      **Fase 2 hecha** (2026-12-16, entorno; en el emulador): llamas de los
      braseros (cuadros 0, 1 y 3 de la propuesta, ida y vuelta 0-1-2-1; cada 8
      frames un brasero y a los 4 el otro; son 32 celdas de tile+atributo por
      cuadro en la cola de vídeo, y los cuadros extra suman 20 tiles de fondo:
      253 de 256 en el banco 1); lava animada con 4 tiles de `W3L5.AN1` (la
      cresta corre 8 px por paso, 24 frames por paso: despacio; paleta de la
      lava, la del oro la ensuciaba); losas que se rompen: `losa_rompe` (A =
      columna 0-19) pone la grieta (a los 2 frames), los trozos que ya no
      sostienen (a los 42) y el hueco (a los 54) con `cambia`
      (`MT_SA_LOSA/_G/_R`; Yara cae a la lava). Falta engancharlas al combate
      (fase 1 del jefe). OVL9: 0,75 KB.
      **Fase 3 hecha** (2026-12-16, el General en pantalla; en el emulador):
      las 12 poses aprobadas de `general_rig.py` (guardia, respira, carga,
      estocada, barrido 1-3, patada 1-3, desarmado, aturdido; hasta 30 sprites
      y 30 patrones cada una) pasan a `output/sd/W3L5E.DAT` (1 KB por pose:
      patrones + colocación) con `tools/general.py`, que también busca las 5
      mejores paletas de sprite (s1, s2, s4, s6 y s7, en `W3L5S.CHR`; la s3 es
      la lanza de Yara y la s0 y s5, Yara). Mira a la izquierda. `sala.s` sube
      la pose pedida (`g_p`) a uno de dos búferes de patrones (18-47 y 63-92)
      a 8 por frame mientras se ve la otra, y la dibuja con los sprites 13-47.
      Ahora está quieto en guardia en x = 250 (`g_x`, `g_y` = 200). Sin
      colisión ni daño aún. OVL9: 1,5 KB.
      **Fase 4 hecha** (2026-12-16, barra de vida; en el emulador): 8 segmentos
      en el HUD (columnas 22-29, tiles 254/255 de `W3L5.CHR`, paleta del
      fuego: roja) que dibuja el módulo (`barra`, `g_vida` 0-8; sólo
      redibuja si cambia; el HUD residente no la toca porque no hay actor
      jefe). Vida entera al entrar. Repartir en la fase 3: golpe 1 quita 3,
      golpe 2 quita 3 y golpe 3 los 2 últimos.
      **Fase 5 hecha** (2026-12-16, la fase 1 del combate; en el emulador):
      `ia` en `sala.s`. Descansa 45 frames (guardia y respira) en x = 270 y
      encadena estocada, patada y barrido, tres veces. Aviso y golpe: estocada
      32 + 18 frames (pose carga; zona a 6-70 px a su izquierda, 14-30 px de
      altura: se salta), patada 24 + 28 (pose patada 1; vuela 56 px a 2 px/frame;
      zona 0-48 px y 20-42 px de altura: se agacha o rueda), barrido 28 + 12
      (zona 0-72 px y 0-10 px de altura: se salta). Cada golpe llama a
      `jug_dano` (-1 corazón). A los 28 frames de cada barrido se rompe un par
      de losas (cols 4-5, 7-8 y 10-11: `losa_rompe`, aviso de grieta de 0,7 s).
      Tras vencer a los tres barridos pasa al estado 5 (fase 2: aún nada; se
      queda en guardia). Si Yara muere y reaparece (se detecta que `y_vida`
      sube de 0), la fase empieza de nuevo con las losas enteras. Probado: se
      queda quieta a 220 px y la hieren y muere (4 golpes) y reaparece; el
      ciclo rompe los tres pares. **Esquivas probadas** con un robot
      (`make W3=5 ESPEJO=1` copia g_e, g_t y g_n a $7FF0-$7FF2, que el emulador
      sí lee: la ventana $E000 no): con un salto completo (botón 2 mantenido
      0,6 s; uno corto aterriza dentro del barrido) a los 16-18 frames de la
      estocada o 12-16 del barrido, y agachada desde los 9 de la patada hasta
      los 60, esquiva los 7 ataques seguidos sin un rasguño y llega a la fase 2.
      Sin probar: rodar, y la salida provisional con los huecos.
      **Fase 6 hecha** (2026-12-16, la fase 2 del combate; en el emulador, con
      `make W3=5 SALTA2=1`, que empieza ya en la fase 2 con las seis losas
      rotas): los pares de losas pasan a las columnas 4-5, 8-9 y 12-13 (islas de
      32 px: un salto completo, ~58 px, salva un hueco de 32 si se pulsa a
      menos de ~8 px del borde). Tras 50 frames de guardia, estocada fuerte:
      aviso de 56 frames (pose carga) y embestida de 34 a 3 px/frame; hiere
      desde el frame 62 (zona 6-64 px, alturas 100-176: no se salta ni se
      esquiva agachada, sólo se rueda o se desvía). Se desvía si Yara está en
      E_GOLPE, de cara (y_izq = 0) y a menos de 96 px: sonido, 24 frames de
      choque (retrocede, pose desarmado) y la Lanza de Obsidiana queda en las
      columnas 1-2 de la fila 10 (metatiles LANZA_A/B). Después él corre
      (poses corre_1/2 nuevas en general.py: la zancada de propuesta_w3_5) a
      1,5 px/frame, saltando los huecos (g_y 184 sobre una losa rota), y hiere
      si la alcanza. Al llegar Yara a x < 48 en el suelo se quita la Lanza y
      pasa al estado 9 (la fase 3: por hacer; queda en pose desarmado). Si la
      estocada falla, hiere y repite; si Yara muere (o cae a la lava), la
      fase 2 vuelve a empezar (con las losas rotas y sin Lanza); se detecta
      que y_vida sube. Probado con un robot: estocada, desvío con FIRE
      (pulsado a los 46-48 frames del aviso), choque, los tres saltos y la
      recogida, sin perder corazones. Sin hacer: los ojos que brillan, que
      Yara tome visiblemente la Lanza (cuadros nuevos) y los destellos del choque.
      **Fase 7 hecha** (2026-12-16, la fase 3 del combate; en el emulador con
      un robot): al recoger la Lanza (g_f = 3) el General vuelve a su sitio y
      ataca por turnos (estocada, patada, barrido: los mismos de la fase 1, sin
      romper losas). Cada ataque que falla lo deja 54 frames aturdido (pose
      aturdido; estado 10): si Yara está en E_GOLPE, de cara y a menos de 48 px,
      recibe el golpe (barra -3, -3 y -2; 20 frames de retroceso, estado 12). El
      tercero lo deja de rodillas (estado 13) y a los 120 frames empieza la
      salida (`sal_inicia`; se quitó la provisional del borde). Si Yara muere,
      la fase 3 empieza de nuevo (barra llena). Probado: barra 8-5-2-0, estado
      de victoria y reinicio del nivel tras la salida. Arreglado: tras el
      retroceso podía quedar más allá de su sitio y huir sin parar (`@atras`).
      **Efectos del General hechos** (2026-12-16): `mascara` y `brasas` en
      sala.s. La máscara del fondo cambia 22 celdas (tools/sala.py, 6
      variantes = grietas*2 + ojos; patrones nuevos en el banco 0, que tiene
      sitio: el 1 está a 253/256): los ojos se encienden mientras dura el
      aviso de cada ataque (estocada 32 frames, patada 24, barrido 28, estocada
      fuerte 56); con el 2.º golpe, dos grietas; con el 3.º, cinco. Se
      reponen 8 celdas por frame. Desde el 1.er golpe caen cinco brasas
      (sprites 43-47, patrón 110, paleta de sprite 1; sólo adorno, no hieren).
      Visto en el emulador. OVL9: 3,7 KB de 4. **No cabe** la máscara partida
      en dos de la propuesta (55 patrones nuevos: sólo quedan ~15) ni la lava
      por las grietas; el 3.er golpe la deja con cinco grietas.
      **La Lanza de Yara en la fase 3** (2026-12-17): la misma Lanza de Obsidiana
      del General (asta de madera con nudos, empalme y hoja de obsidiana con el
      filo que brilla), de 40 px (propuesta aprobada en
      `graficos/propuestas/mundo3/lanza_obsidiana.png`, `tools/propuesta_lanza3.py`).
      Desde que la recoge (`g_f` >= 3, `es_obs` en player.s: 3-5, Yara viva),
      `w3_frame` recolorea la paleta de sprite 3 (hoja 224, asta 863, filo CDF/68B
      que parpadea) y `pon_lanza` la dibuja con 5 sprites (patrones de sprite
      112-117 en `W3L5.CHR`): en horizontal (estocada, agachada, en vuelo y
      clavada) con los sprites 8-12; en la mano, vertical y **delante** de Yara (los
      sprites 0-4; los de ella pasan a los 8-12 con una copia del OAM), tapando la
      azagaya de los cuadros con lanza. Con ella, `act_dibuja` empieza en el
      sprite 13. `pon_lanza` es ahora un bucle con tablas por modo (azagaya, obsidiana
      horizontal, vertical y la diagonal de agacharse, que así ya no tiene código
      aparte). La Lanza del suelo (`LANZA_A/B`, fase 2) usa los mismos patrones.
      Visto en el emulador (en mano, estocada, agachada y lanzada; con la ficticia
      g_f >= 1). **Sin hacer:** la diagonal de agacharse sigue siendo la azagaya (con la
      paleta nueva), y no se ha visto la Lanza del suelo.
      **Ajustes del combate del 3-5** (2026-12-17, `df7d3ab`; probados sólo
      en parte, sin llegar a la fase 3 en el emulador):
      - Zonas de golpe y choque más cortas (medidas de las poses: estocada 43 px,
        patada 24, barrido 37; choque a menos de 72 px). Tabla `zona`.
      - **Fase 1:** las parejas de losas (`g_par` cuenta las rotas) se rompen en el
        barrido sólo si Yara ya está cerca de la pareja (`pares_x` 40/104/168); la
        fase 2 llega con las tres rotas, no a los 9 ataques. Si Yara está a más de
        150 px, el General **tira su lanza** (estado 14: aviso de 28 frames, vuela
        4 px/frame hasta el final de la sala, daña a la altura del pecho; se
        esquiva saltando o agachada) y la recupera. Se dibuja con los sprites 38-42
        (`lanza_ia` en player.s, paleta 4).
      - **Fase 3:** estrellitas del mareo (patrones 126/127, sprites 38-40) sobre
        su cabeza. Barra de 8 segmentos: la estocada quita 1; la lanza arrojada de
        Yara, medio (dos lanzazos = 1; `g_lz`). Grietas y brasas por la vida que
        le queda (`etapa`), no por el número de golpes.
      - La Lanza del suelo, en un nicho de las columnas 0-1 (el fondo queda
        vacío ahí, sin romper la plataforma). Tras morir se recargan los gráficos
        del nivel (`carga_spr_tras_morir`): los patrones 110-117 ya no se pisan.
      - OVL9 estaba lleno: sus variables y `lay` van ahora fuera del módulo
        ($5E00-$5F7C, libres con el mapa de 20 columnas); quedan unos 55 bytes.
      **Más ajustes del 3-5** (2026-12-17, sin probar del todo en juego):
      - General: **carrera de 4 poses** (`corre_1..4`, piernas alternadas) y **patada
        voladora lateral de 5 poses** (impulso, subida, pierna horizontal, bajada,
        caída); 18 poses, máx. 30 sprites (`MAX_SPR`). Alcance de la patada 28 px.
      - Arreglo de los «trozos naranja» junto al pie: el índice de 8 bits de `lay`
        se desbordaba con la pose en el búfer B (`G_LAY = 122`).
      - Las variables de sala.s se ponen a cero en `w3_entra` (la RAM no se borra);
        tras morir en el 3-5 no se recarga W3S.CHR (pisaba patrones del General).
      - Choque que suelta la Lanza: alcance a 80 px (las puntas se tocan a ~75).
      - salida.s: el acarreo al calcular el registro de la frase se perdía.
      **Páginas del final** (2026-12-17, sin comitear; vistas en el emulador, falta
      jugarlas desde el 3-5): `tools/historia.py` (`final()`) pasa a H10-H13 (HA-HD)
      las cuatro páginas aprobadas de `propuesta_final.py`; `menu.s` tiene `final`
      (N_FINAL), que `main.s` llama al vencer al General, y `pag_car` (carga.s) da la
      letra del archivo (1-9, A-D). Los grupos de tiles animados no cruzan una
      página de 32 patrones (los fijos rellenan el hueco); las tablas de color
      iguales se comparten. **Memoria:** el código llega a $5A3F (+$80): NIVEL,
      MTT_*, ACT_LISTA, YANI, MANI y MUS suben $80 y MUS_MAX baja a 2904 B (la
      música ocupa 2779). Queda: la animación final aprobada y su música.
      **Animación final: plan por fases** (2026-12-17; arte aprobado el 2026-12-13,
      `tools/propuesta_fin.py`: 488 patrones, 48 sprites justos; hay que mirar si
      caben, y la música no cabe en la RAM actual: MUS_MAX tiene 21 B de margen).
      1. `tools/fin.py`: exporta el arte (patrones, paletas, tiles por franja, sprites
         y el guion por cuadro) a archivos de la PSRAM; mide patrones y sprites.
      2. Módulo `src/fin.s` (OVL10, como los del mundo 3): las tres franjas de
         scroll por IRQ (cielo cam/8, selva cam/3, aldea cam), degradado del cielo,
         sol que sube; sin sprites. Se entra desde `main.s` tras las 4 páginas.
      3. Sprites: Yara, la Lanza, cuatro amazonas y dos guacamayos, con el guion.
      4. FIN, destello y música (hay que hacer sitio para ella).
      **Fase 1, medida** (`python tools/medir_fin.py`, 2026-12-17): fondo 385 patrones
      base (+106 de estados, que se cambian en su sitio), sprites 388 patrones
      distintos en total pero **sólo 54 como mucho a la vez** y unos 20 nuevos por
      cuadro: se suben de la PSRAM con dos búferes (como el General) y entran:
      385 + 2 x 54 = 493 de 512 patrones. **Sprites: 49-56 en los cuadros 110-129
      contra 48** (5 figuras x 8 = 40, la Lanza 6-9 en la rejilla —en el juego,
      5—, 2 guacamayos 2-4 cada uno, chispas): hay que recortar (un guacamayo, o
      menos chispas, mientras Yara alza la Lanza). Falta medir los 16 por línea.
      **Decidido el 2026-12-17: un solo guacamayo** (`propuesta_fin.py`). Cuenta del
      juego: 5 figuras x 8 = 40 + la Lanza 5 + guacamayo 3 (fijo) = 48; las
      chispas (92-111) se hacen con 3 sprites y se quitan cuando entra el guacamayo.
      (El medidor da más porque trocea en rejilla la Lanza girada y las chispas.)
      **Fase 2, hecha** (2026-12-17; vista en el emulador): `tools/fin.py` genera
      `FIN.CHR` (382 patrones del fondo en los dos bancos: 255 + 127) y `FIN.SKY`
      (mapa de 64 x 30 tiles con sus atributos) y el degradado del cielo (`fin.inc`,
      26 cambios por IRQ). `src/fin.s` (OVL10, `W36.OVL`; carga.s lo trae con
      `carga_w3` y niv_num = 6) corre su propio bucle: tres franjas de scroll por
      línea (cielo cam/8, selva cam/3, aldea cam), la cámara quieta 48 frames y
      luego medio píxel por frame hasta 192; acaba a los 900 frames o con FIRE.
      `main.s` lo llama tras las cuatro páginas. **Falta:** los tiles que cambian
      (sol que sube, cascada, llamas, estandartes, FIN), los sprites (fase 3) y la
      música (fase 4). El fondo se ve en su primer estado, sin FIN.
      **Fase 2b, hecha** (2026-12-17; vista en el emulador: sol que sube, cascadas,
      llamas, estandartes y FIN): lo que cambia son 202 celdas con su sitio propio
      en los bancos (509 de 510 patrones en total: casi sin margen). `tools/fin.py`
      saca de `propuesta_fin` el contenido de cada celda por cuadro y escribe
      `FIN.PAT` (180 patrones nuevos) y `FIN.ANI` (por frame: cuántos y cuáles,
      como mucho 10; 27 KB). `fin.s` los sube en el VBLANK (`parches`), sin
      `vid_anim`. Lo que no cabe en un frame espera su turno (el sol tarda ~1 s en
      cambiar). Sin medir aún `tarde` ni el tiempo del VBLANK.
      **Fase 3, hecha** (2026-12-17; vista en el emulador, caminan, llegan, saludan,
      aparece FIN y el guacamayo): `tools/fin.py` recoge de `propuesta_fin` los
      sprites de cada cuadro (5 figuras x 8 + la Lanza 6 + guacamayo 2-3 = 48 como
      mucho; se recorta un trozo de guacamayo si pasa), con casillas del banco de
      sprites (patrones o su espejo, con FLIP_X; se suben de FIN.PAT en el cuadro
      anterior, antes que los del fondo) y escribe `FIN.SPR` (por cuadro: 8 anclas
      con velocidad —el cuadro se interpola frame a frame, la cámara aparte— y los
      sprites). `fin.s`: `spr_paso`/`dibuja` escriben la OAM. **Recortes respecto a la
      propuesta:** sin las chispas de la Lanza y sin su destello (no caben los 48
      sprites). Falta: el destello blanco de los cuadros 0 y 92 (`DESTELLO`), la
      música y medir el VBLANK (`tarde`) con todo a la vez.
      **Fase 4, hecha** (2026-12-17): música `PISTA_VOLCAN_FIN` (fiesta de las
      amazonas, Re mayor, ~16 s, en MUSICA3.SND: 1947 B de 2800) que suena al empezar
      la animación; destello blanco por fundido en el cuadro 92. `tarde` quedó a 0.
      **Destellos** (2026-12-16): `chispas` (cuatro sprites 43-46, patrón 111,
      que se abren en diagonal 8 frames; pisan a las brasas mientras duran) en el
      choque de la fase 2 (en g_x-22, 178) y en cada golpe de la fase 3 (g_x-8,
      166); y el destello: la IRQ del cielo pone el color de fondo blanco
      (fl_on 3 = dos frames blancos y uno casi; 1 = sólo el casi) en el choque,
      al empuñar la Lanza (2) y en cada golpe (1; 3 con el tercero). Chispas
      vistas en el emulador; el destello no se llegó a capturar (la captura
      tarda más que él). No hay temblor de pantalla (no cabe en OVL9: 3,9 KB) ni
      el destello de toda la imagen de la propuesta (necesitaría tablas de
      paletas).
      **Espejo del General** (2026-12-16): se vuelve hacia Yara (g_mi, g_mf)
      salvo en pleno ataque (queda fijado desde que lo empieza). Con él se
      espejan los sprites (dx -> -dx-8 y FLIP_X), la zona de golpe (`golpe`; el
      daño viene entonces de la izquierda), su avance y su retroceso
      (`avanza1`, `retira`), la ventana de herirlo y la de desviar (`dist_y`,
      con Yara de cara a él). Visto en el emulador: Yara rueda por debajo y
      al otro lado él mira a la derecha. Las chispas siguen saliendo por su
      izquierda. OVL9 en el límite: 49 bytes libres.
      Sin hacer: música.
      Faltan: la fase 2 y la 3, que mire a la derecha (con
      el espejo de sprites), los ojos que brillan en el aviso y los cuadros de
      Yara con la Lanza.
    Cada nivel con su música (hacen falta 3-4 pistas nuevas).
  - Arte del interludio 2 → 3 aprobado el 2026-12-06
    (`tools/propuesta_interludio2.py` → `graficos/propuestas/interludio2/`):
    1 la señal: a la salida del templo, la luna y las tres trenzas del pueblo
    pintadas con jade en una estela y un cordón con cuentas en un nicho (una
    cautiva la dejó; el jade late: un color), 2 Yara de espaldas a contraluz
    mira el volcán: lava que late (un color), la fortaleza negra a contraluz y
    una fila de antorchas que sube (tiles por fases), 3 el General de la
    máscara en la muralla, iluminado desde abajo: corona de rayos, frente en
    sombra, brasas por ojos, colmillos, hombreras con púas; la luz de la lava
    parpadea (un color) y suben chispas (fases). Tiles: 106+1, 121+3, 125+3.
  - Arte del final aprobado el 2026-12-06 (`tools/propuesta_final.py` →
    `graficos/propuestas/final/`): 1 la máscara del General partida en dos
    sobre el basalto, con la Lanza clavada (lava en las grietas: un color),
    2 las cautivas salen de la fortaleza al amanecer y Yara las mira pasar;
    cadenas rotas en primer plano (el sol sube: un color), 3 las canoas bajan
    el río al alba, Yara de pie en la primera con la Lanza en alto (agua y
    remos por fases: 125 tiles de fases), 4 FIN: la Lanza clavada ante la
    aldea que renace (filo y fuegos: un color; humo por fases). Tiles:
    123+4, 117+1, 127+1, 102+2.
- Entre mundos hay **interludios ilustrados** (2-3 páginas como la historia
  del comienzo, con animación) que cuentan el paso de un mundo al siguiente.

**Tono:** serio y adulto, de aventura y venganza, en la línea de las películas
de espada y brujería de los 80. Paleta oscura y terrosa, sin humor infantil.
Hay violencia de combate, sin sangre explícita. Yara es una guerrera atlética y
sensual al estilo del género: bikini de armadura, curvas marcadas y un leve
rebote del busto al moverse; nada explícito.

**Arte de Yara (aprobado el 2026-11-28, se seguirá puliendo):** perfil de
16×32, trenza larga castaña, bikini y botas en castaño oscuro (comparten
color con el pelo), piel en dos tonos sin contorno. Estilo inspirado en una
hoja de referencia del usuario, con dibujo propio. Fuente:
`gfx/yara/animaciones.txt` (cabeza, peinados, torsos) y `tools/piernas.py`
(piernas por esqueleto: caminar y correr de 8 frames). Vista previa con
`python tools/animar.py gfx/yara/animaciones.txt+build/piernas.txt output/animaciones`.
Hechos: reposo (4), caminar (8), correr (8), salto (4, del primer diseño).
Faltan en este estilo: golpe, lanzar, rodar, trepar, herida, muerte y la
lanza en la mano (vertical) como sprite.

Reglas de originalidad: nombre, personajes, mundo, enemigos, niveles, gráficos,
música y textos son propios. Se toman ideas de *diseño* del género (mapa del
mundo, llaves, secretos, combate cuerpo a cuerpo), no gráficos, niveles, sonidos,
personajes ni tablas de ningún otro juego. No se usa código de otros proyectos
salvo el propio (DeathCanyon).

### Mecánicas

| Mecánica | Detalle |
|---|---|
| Correr y saltar | con peso: aceleración y frenada cortas, salto de altura variable, *coyote time* y salto en cola |
| Golpe de lanza | ataque cuerpo a cuerpo al frente, combo de 2 golpes; también hacia arriba y hacia abajo en el aire |
| Lanza arrojadiza | se lanza y **se clava en las paredes**: sirve de plataforma para subir. Hay que recogerla (o vuelve sola tras unos segundos); mientras no la tiene, Yara pelea con un cuchillo de menos alcance |
| Rodar | esquiva corta e invulnerable; pasa por huecos bajos |
| Trepar | lianas y cuerdas, en vertical |
| Vida | 4 corazones por nivel; vidas limitadas y reaparición en altares |
| Recolectables | piedras de jade (puntos, vida extra cada 100) y fruta (cura), como **tiles** del fondo |
| Llaves | 3 sellos de piedra; abren puertas del mismo sello |
| Secretos | paredes falsas y lianas ocultas |
| Elementos | troncos que flotan en el río, plataformas que se derrumban, trampas de dardos, losas que se hunden, puentes de cuerda |
| Peligros | pinchos, agua profunda, lava, caídas |

### Mundos (cada uno con sus tiles, paleta y enemigos, cargados de la SD)

| Mundo | Ambiente | Elemento propio | Jefe |
|---|---|---|---|
| 1 Selva | aldea quemada, río y árboles gigantes | lianas y troncos en el río | El Cazador (mercenario con perros) |
| 2 Templo hundido | ruinas inundadas | trampas de dardos y losas | La Serpiente de piedra |
| 3 Fortaleza del volcán | murallas de bronce sobre la lava | plataformas que se derrumban y lava | El General de la máscara |

Cada mundo: 4 niveles + jefe, elegidos desde un **mapa del mundo** con scroll.

### Enemigos (máquinas de estados, §4)

| Enemigo | Comportamiento |
|---|---|
| Soldado | patrulla, al verla avanza y golpea con espada |
| Lancero | mantiene distancia y ataca con alcance largo; hay que rodar |
| Arquero | quieto en lo alto, dispara cada N frames |
| Perro de guerra | corre hacia ella y salta |
| Murciélago o insecto gigante | vuela en onda, ignora el suelo |
| Escudero | bloquea por delante; hay que golpear desde arriba o por detrás |
| Jefe | por mundo, combinación de estados con varias fases |

### Controles (desde el 2026-12-01)

Joystick de 2 botones (el 2.º, pin 35, en el bit 2 de `$C000`) + pulsadores A
y B de la placa, como en los plataformas de dos botones: botón 2 = saltar,
FIRE = golpe de lanza, ARRIBA = agarrarse a una liana y trepar, ABAJO =
agacharse (y FIRE agachada = estocada baja, para los perros), ARRIBA + FIRE =
lanzar o recuperar la lanza, ABAJO + botón 2 o pulsador A = rodar. Pulsador
B = pausa; A + B = salir. El emulador tiene el botón 2 desde el 2026-11-30
(`fire2` en `/joy`; teclas X o Shift izquierdo).

## 2. Plataforma

Fuentes (2026-11-28): manual de vídeo v3.1 (`fpga-6502-16k/docs/07-MANUAL-PROGRAMACION.md`),
monitor v2.9.0 (`monitor_6502_TN-9k_16k/README.md`).

| Dato | Valor | Consecuencia |
|---|---|---|
| CPU | 3,375 MHz, ~56.250 ciclos por frame | lógica holgada |
| VBLANK | ~4.826 ciclos (medido en DeathCanyon) | sólo OAM, scroll y lo que esté en pantalla |
| RAM de usuario | `$0800-$7FFF`, 30 KB | código + nivel + cachés |
| Patrones de fondo | 256 (la fuente ocupa `$20-$7F`) | ~160 libres para el mundo; se pueden pisar las minúsculas |
| Patrones de sprite | **64** de 8×8 | el recurso más escaso, ver §3 |
| Sprites | 32 en OAM, 12 por línea | máx. 4 enemigos por línea |
| Paletas | 4 de fondo + 4 de sprite, 4 colores cada una | una paleta por mundo |
| Mapa de VRAM | 64×32 tiles, con envoltura | scroll horizontal en anillo |
| Puerto de VRAM | indirecto, **sin auto-incremento** | ~20 ciclos por escritura |
| Bandas de raster | 3, con scroll propio | HUD fijo arriba |
| ROM API | MicroFS (`$BF00`), vídeo (`$BE40`) | carga de mundos y partida guardada |

**Cuándo hace falta VBLANK:** según el manual §1.1, escribir en la VRAM nunca la
corrompe; sólo produce *tearing* en lo que está a la vista. Por eso:
- en VBLANK: OAM, registros de scroll y paletas;
- **fuera** de VBLANK: columnas del tilemap que aún no se ven y patrones de sprite
  que no está usando ningún sprite (doble búfer, §3).

Las rutinas de vídeo de la ROM destruyen A, X, Y y `$16-$1F` y no son reentrantes:
sólo en código frío (menús, carga). En el frame, primitivas propias.

## 3. Presupuestos

### Pantalla

| Filas | Uso |
|---|---|
| 0 | margen (overscan y desfase de la fila 0) |
| 1-2 | HUD: banda superior (`RASTER_LINE0 = 24`, `BAND2_X = 0`) |
| 3-28 | juego: banda media, 26 filas = 208 px = 13 metatiles de alto |
| 29 | margen |

El scroll sólo es horizontal: el nivel mide **13 metatiles de alto**. El anillo
sólo reescribe las filas 3-28, así que las filas 1-2 (HUD) no se tocan nunca.
El scroll vertical choca con la envoltura de 32 filas y el HUD: ver §8.

### Nivel

- **Metatiles** de 16×16 (2×2 tiles): definición 256 × 4 tiles + 1 byte de
  propiedades + 1 de paleta.
- Mapa del nivel: 1 byte por metatile, **13 de alto × hasta 224 de ancho**
  (2.912 B, 3.584 px ≈ 11 pantallas; el límite lo pone el anillo de `camera.s`).
- Capa de información aparte y dispersa: lista de actores y objetos
  (tipo, x, y), no un plano entero.
- Propiedades por metatile: sólido, sólido sólo por arriba, mortal, recolectable,
  puerta, liana (se trepa), agua, lava, se derrumba, pared donde se clava la lanza.
- Colisión **por software** contra el mapa en RAM (la del hardware es global y no
  dice qué sprite choca).

### Memoria

| Rango | Uso | Tamaño |
|---|---|---|
| `$0028-$00EF` | zero page del juego (desde la fase 5) | 200 B |
| `$0200-$07FF` | monitor y su pila: no tocar | |
| `$0800-$5DBF` | código y constantes (hasta `$42BF` el 2026-12-05; `$44BF`, `$4EBF` con la fase PSRAM P3 y `$5DBF` con la P4 el 2026-12-07) | 21,4 KB |
| `$5DC0-$66FF` | mapa del nivel (182 columnas como mucho; las del mundo 1, 180) | 2,4 KB |
| `$6700-$6CFF` | metatiles: tiles, propiedades, paletas | 1,5 KB |
| `$6D00-$6D7F` | lista de enemigos del nivel (32 como mucho: 97 B) | 128 B |
| `$6D80-$727F` | `YANI`: las tablas de `YARA.ANI` (frames, baldosas de pelo, 9.º bit; 988 B el 2026-12-07); sus patrones, en la PSRAM | 1,25 KB |
| `$7280-$75DF` | `MANI`: las tablas de `MUERTE.ANI` (764 B); sus patrones, en la PSRAM | 864 B |
| `$75E0-$7C3F` | `MUS`: las canciones (`MUSICA.SND`, 1.627 B el 2026-11-30) | 1,6 KB |
| `$7C40-$7FFF` | variables, actores, colas de vídeo (BSS, 795 B; quedan unos 165 B) | 0,95 KB |

El 2026-11-30 el código llegó a `$37FF` (las variantes de prueba, con menús
y medidor, ya no cabían): la lista de enemigos tenía 2 KB y usaba menos de
100 B, así que todo lo de debajo subió `$600` y el código ganó 1,5 KB. Las
herramientas y las pruebas leen las direcciones de `src/hardware.s`
(`tools/memoria.py`). El 2026-12-07, para el mundo 2 (el nombre del mundo y
las frases de salida pasaban la variante de prueba 30 B del límite), todo lo
de `CARGA` a `ANI` subió `$200` más con el hueco que dejaba `YARA.ANI`.
Los enemigos de los mundos 2 y 3 no cabrán así: harán falta módulos de código
por mundo cargados de la SD (por decidir).

Zero page: la ROM API usa `$02-$27` y `$F0-$F7`. Desde el monitor v2.9.0 su pila
está en `$0660-$07FF` (antes en `$3E00`), así que `$3E00-$3FFF` es del juego.

**Caché de Yara sin tope de 256 (2026-12-05):** cada frame guarda 8 índices de 1 byte
y, aparte, 1 byte por frame con su 9.º bit (`alto_tabla` en `anim.s`, tras `pelo_tabla`):
hasta 512 patrones. Desde la fase PSRAM P3 los patrones están en la PSRAM: el techo
es `YANI_MAX` para las tablas (12 B por frame).

**Salto por esqueleto (2026-12-05):** 7 fases (`SJ1`-`SJ7`, generadas en `tools/piernas.py`
como caminar y correr): agacharse para el impulso (2 frames antes de despegar,
`PREP_SALTO`), empuje, despegue, apogeo, bajada con las piernas estiradas y
amortiguar al aterrizar (3 frames). Son frames **residentes**: sus 77 patrones (con
las versiones con lanza) viven en la VRAM de sprites, **155-231**, y se cargan con
`W1S.CHR`; no ocupan caché de RAM ni se copian al cambiar de frame (`anim_pon`
los reconoce por `alto_tabla` = `$FF`; `pon_yara` toma sus 8 patrones del frame).
Libres en la VRAM de sprites: 232-255 (y 125-127, 53-62).

### Patrones de sprite (256 en la placa; antes 64 y 128)

La placa pasó de 64 a 128 patrones de sprite (FPGA e4c959b, monitor v3.2.2;
el emulador también). Los de fondo siguen siendo 256.

| Patrones | Uso |
|---|---|
| 0-15 | Yara 16×32 (8 patrones) × 2: **doble búfer** |
| 16-17 | lanza arrojadiza |
| 18-47, 63 | soldado y arquero (`W1S.CHR`); en el campamento, del Cazador (`W1L5.CHR`) |
| 48-62 | perro, flecha y humo (también en el campamento) |
| 64-86 | efectos de golpe (`W1S.CHR`) |
| 87-101 | soldado y arquero (el Cazador pisa 87-90 en su campamento) |
| 102-125 | libres |
| 126-127 | estrellas del mareo del Cazador (`W1L5.CHR`) |

**Animación de Yara:** con 16×32 tiene proporciones de adulta. Cada frame son
8 patrones × 16 B = 128 B. Se escribe en la mitad que no se ve (fuera de VBLANK)
y en el VBLANK sólo se cambia el `TILE` de sus 8 sprites. Con el espejo
horizontal por hardware sólo se guardan los frames mirando a la derecha:
6 KB de caché = 48 frames (correr 8, saltar y caer 4, golpes 6, lanzar 3,
rodar 4, trepar 4, quieta y herida 6, morir 4 y reserva). Si el golpe necesita
más alcance, la punta de la lanza va en un sprite aparte.

Los enemigos no hacen streaming: 2-4 frames precargados por tipo, se anima
cambiando `TILE`. Los soldados miden 16×32 como Yara; los jefes grandes van
con tiles de fondo.

### Sprites (32 en OAM, 12 por línea)

| Slots | Uso |
|---|---|
| 0-7 | Yara (2×4) |
| 8-9 | lanza o punta del golpe |
| 10-29 | enemigos: hasta 5 de 16×16, o 2 soldados de 16×32 (8 slots) más 1 de 16×16 |
| 30-31 | flechas y efectos |

Peor línea: Yara 2 + lanza 2 + 4 enemigos × 2 = 12. La lógica impide más de
4 enemigos en la misma franja de 16 px.

### Tiempo por frame

| Momento | Trabajo | Objetivo |
|---|---|---|
| VBLANK | OAM (sólo cambios), scroll X, TILE de Yara, paleta si hay efecto | ≤ 4.300 ciclos |
| Resto | entrada, física, actores, cámara, columna nueva de metatile (2 columnas de tiles: medido ~1.800 µs ≈ 6.000 ciclos), siguiente frame de Yara (~2.500 ciclos), música | ≤ 45.000 ciclos |

Se mide en la fase 2 (como en DeathCanyon: contador de frames tarde).

## 4. Motor

| Módulo | Función |
|---|---|
| `main.s` | arranque, comprobación de RAM y ROM API, bucle principal |
| `video.s` | **único** módulo que escribe la VRAM; colas de celdas y paletas, OAM sombra (`$D900`, un `STA $D81D` la copia entera al empezar el VBLANK), espera de VBLANK |
| `camera.s` | sigue a Yara con zona muerta; anillo horizontal: columna nueva cada 8 px |
| `level.s` | carga de nivel y mundo desde la SD; consulta de metatile y propiedades |
| `physics.s` | velocidades en punto fijo 8.8, gravedad, colisión por ejes contra metatiles |
| `player.s` | estados de Yara: quieta, corre, salta, cae, golpea, lanza, rueda, trepa, herida, muere |
| `actors.s` | tabla de actores; cada estado = (frame, duración, función de pensar, siguiente) |
| `anim.s` | caché de frames y doble búfer de patrones |
| `items.s` | recolectables y puertas: cambian el metatile en RAM y en la VRAM |
| `worldmap.s` | mapa del mundo, progreso y partida guardada |
| `hud.s` | corazones, vidas, jade, lanza, sellos |
| `sound.s` | efectos y reproductor de música propio para el SID |
| `input.s` | joystick y pulsadores con antirrebote |

Los actores sólo se activan cerca de la cámara (ventana de ±1 pantalla).

## 5. Archivos en la SD

Nombres 8.3 en mayúsculas.

| Archivo | Contenido |
|---|---|
| `OBSIDIAN.BIN` | el programa (desde la fase 6a, sólo código: ~8,5 KB) |
| `YARA.ANI` | caché de patrones de Yara (se queda en la PSRAM) + tabla de frames (11 B por frame; a `YANI`) |
| `W1.CHR` … `W3.CHR` | patrones de fondo **y de sprite** (enemigos) y paletas del mundo: entradas tipo, índice, 16 B hasta `$FF`; paletas entrada, bajo, alto hasta `$FF` |
| `W1L1.LVL` … | mapa, tablas de metatiles y actores de cada nivel (formato en `tools/nivel.py`); sus tiles animados, en `W1Ln.AN1/.AN2` (desde la fase PSRAM P4) |
| `W1L1.CHR`, `W1L4.CHR` | tiles propios del nivel (la aldea; el río, con la paleta f3 azul), encima de `W1.CHR` |
| `PRUEBA.LVL` | el nivel de prueba (sólo para las variantes de prueba) |
| `MUSICA.SND` | todas las canciones (`tools/musica.py`), se carga al arrancar en `MUS` |
| `MENU.CHR` | tiles y paletas del título y del mapa del mundo |
| `TITULO.PAN`, `MAPA.PAN` | las dos pantallas (40×30: tile y paleta de cada celda) |
| `OBSIDIAN.SAV` | partida guardada (32 B, ver la fase 7b): se crea una vez y se reescribe en su sitio |
| `OBSIDIAN.DAT` | **desde la fase PSRAM P2:** todos los anteriores (salvo el programa y la partida) en uno (`tools/almacen.py`): directorio de 17 B por archivo y los datos. Al arrancar va entero a la PSRAM (`$010000`); en la SD sólo hacen falta `OBSIDIAN.BIN` y `OBSIDIAN.DAT` |

## 6. Herramientas

- **Reutilizado de DeathCanyon:** `Makefile`, `config/*.cfg`, `hardware.s`,
  la cola de vídeo de `video.s`, `input.s`, la base de `sound.s`, la lectura y
  escritura de la SD de `menu.s`, `tools/emu.py` y el esquema de `tools/probar_*.py`.
- **Gráficos:** LibreSprite (ya en `juegos_6502`) → PNG → `tools/gfx.py`
  (patrones 2bpp planares y paletas RGB444).
- **Niveles:** Tiled (editor libre) → JSON → `tools/nivel.py` → `.LVL`.
- **Emulador:** `D:\Proyectos\EmuladorFpga6502`, con servidor de depuración HTTP.

## 7. Fases

1. **Plan y presupuestos** (este documento).
2. **Motor base:** copiar la infraestructura, arranque, cola de vídeo, HUD en
   banda, entrada, medición de ciclos.
3. **Scroll y nivel:** metatiles, anillo horizontal, cámara, un nivel de prueba
   incrustado.
4. **Yara:** física, colisión, salto, golpe, lanza clavada, rodar, trepar, animación con doble búfer.
5. **Actores:** máquina de estados, 3 enemigos, combate, daño y muerte. ✅
5b. **Corte vertical del nivel 1-1** (antes de producir en serie): un nivel
   terminado como el juego final, para fijar la receta de producción.
   - [x] Arte definitivo de soldado, arquero y perro (aprobado el
         2026-11-28): soldado de 4 frames, perro de 3, arquero con arco en
         reposo y tenso. Usan 45 de los 46 patrones libres (18-62).
   - [x] Yara: herida (tambaleo) y muerte en el suelo (de rodillas y se
         derrumba), 31 frames y 164 patrones en la caché.
   - [ ] Yara: la lanza en la mano (sprite vertical). No cabe hasta que cada
         mundo cargue sus enemigos de la SD (fase 6).
   - [x] Objetos: jade (vida extra cada 100, contador BCD en el HUD) y
         fruta (cura un corazón). Son metatiles con propiedades J y F
         (`src/objetos.s`); al recogerlos queda el aire de esa fila y se
         redibujan en el VBLANK. El 1-1 tiene 18 jades y 2 frutas.
   - [x] Altares de reaparición (propiedad X): se encienden y guardan el
         punto; al perder una vida se vuelve al último, con 1,5 s de
         invulnerabilidad. Fin de partida: el nivel se recarga entero.
   - [x] Sonido (`sound.s`, a partir del de DeathCanyon): voz 1 = efectos
         de Yara (salto, estocada, lanzar, clavar, rodar, herida, muerte,
         jade, fruta, altar, vida extra); voz 2 = ritmo de la música (bajo y
         tambores), que cede a los efectos de enemigos (herido, vencido,
         flecha, estocada del soldado, salto del perro); voz 3 = melodía.
         Pista de la selva: 64 pasos a 9 frames, la menor pentatónica sobre
         lam-lam-sol-lam-fa-sol-lam-lam. Contadores `fx_n` para las pruebas
         (`tools/probar_sonido.py`). Grabación: `output/sonido/selva.wav`.
   - [x] Final del nivel: pórtico de ruinas de 3×3 metatiles (letra `E` en
         el ASCII; arte en `tools/portico.py` → bloque `T_PORTAL`, 36 tiles).
         El hueco central tiene la propiedad E (`P_SALIDA = $80`); al tocarlo
         (`salida.s`) Yara entra en la oscuridad, todo se queda quieto, suena
         la fanfarria (`PISTA_VICTORIA`, 32 pasos) y sale «SELVA SUPERADA»;
         a los ~4,3 s se recarga el nivel con las vidas y el jade que tenga
         (la fase 6 cargará el siguiente). `tools/probar_salida.py`.
   - [x] Repaso de los tiles de la selva (aprobado el 2026-11-29): borde de
         la copa de 16 px con racimos y hojas sueltas que cuelgan, en 4
         metatiles alternos (64 px de período); troncos lejanos con corteza y
         horquilla de ramas en la fila 2 (`LEJOS_ALTO`). Los genera
         `tools/selva.py` (bloques `T_COPA_B`, `T_LEJOS`, `T_LEJOS_ALTO`).
         Tiles de fondo ocupados hasta el 233 (libres 134-135 y 234-255).
   - [x] Equilibrio del 1-1 (propuesta del 2026-11-29, por jugar): 140
         columnas en 5 tramos (aprender; pozo y pilar de la lanza; ruinas y
         perro; escalera alta; pozo con arquero, dos soldados y pórtico).
         8 enemigos (máx. 3 por pantalla), 27 jades, 2 frutas, 3 altares,
         pozos de 3 columnas como mucho, plataformas a 2 filas como mucho.
         El nivel viejo queda como `niveles/prueba.txt` para las variantes
         de prueba (`PRUEBA=1`, `FANTASMA=1`, `SIN_ENEMIGOS=1`);
         `tools/probar_w1l1.py` revisa las reglas del 1-1 de verdad.
         Lianas (tras jugarlo el usuario): las de adorno acaban en la fila 4
         y no se alcanzan; las útiles bajan a la fila 6 con un escalón
         delante: col 85, opcional, a la plataforma alta del jade; col 108,
         obligatoria, sobre un pozo de 5 que no se salta (probado en el
         emulador: se aterriza en las cols 113-114, donde hay jade).
         `REAL=1` compila una variante con el 1-1 de verdad para probarlo.
         Las lianas se balancean con el viento (aprobado): 8 fases, el cuerpo
         ±1 px y la punta ±2 px (`tools/liana.py`), que `video.s` copia en
         los patrones 136-137 cada 12 frames dentro del VBLANK (~170 µs).
         Una onda que bajaba por la liana se veía girar: descartada.
         Binario: 16.061 B (quedan ~320 B hasta `$47FF`: lo siguiente que
         crezca de verdad necesita la fase 6).
   - [ ] Prueba en la placa real.
6. **SD y contenido:** carga de mundos y niveles, `nivel.py`, objetos, sellos y puertas.
   - [x] 6a, carga desde la SD (2026-11-29): `carga.s` lee con la ROM API
         del monitor v3 (`mfs_open`/`mfs_get_size`/`mfs_read`, carpeta
         actual) `YARA.ANI` en `ANI`, `W1.CHR` en `CARGA` (y `vid_gfx` lo
         pasa a la VRAM) y el `.LVL` en `CARGA`. Pantalla «SELVA 1-1 /
         CARGANDO»; si falta un archivo o no cabe, «FALTA nombre» y B vuelve
         al monitor. `make` deja en `output/sd/` todo lo de la carpeta del
         juego; `tools/emu.py` sube esos archivos a la tarjeta del emulador
         antes de cada `/run`. `tools/probar_carga.py` (7 pruebas).
         Binario: 16.061 → 8.523 B. Carga en el emulador: ~0,2 s.
   - 6b:
     - [x] Niveles encadenados: el pórtico lee `W1L(n+1).LVL` (`sig_nivel`);
           tras el último vuelve al 1-1 hasta la fase 7. `nivel.py` cuenta
           los `w1l*.txt` (`N_NIV_W1`). HUD y pantalla de carga con el número.
     - [x] Sellos y puertas (arte aprobado el 2026-11-29, `tools/sellos.py`):
           sellos `1` sol (f2), `2` luna (f0), `3` serpiente (f1), que se
           recogen como el jade; puertas `7` `8` `9`, columnas de 3 (losa,
           medallón = el propio sello, losa), sólidas. Con su sello, al
           tocarla de frente se hunde de arriba abajo en 3 pasos de 8 frames
           y queda el aire de esas filas (muro lejano en las 7-9). Sellos por
           nivel (`obj_nivel`), 3 casillas en el HUD (fila 2, cols 17-19).
           Sin bits de propiedad libres: JF = sello, SJF = puerta. Probado en
           el emulador con un nivel temporal; falta su prueba fija.
     - [x] La lanza en la mano (aprobada el 2026-11-29): azagaya vertical
           dibujada dentro de los frames de Yara, en la mano de delante
           (`TORSO_LANZA` + `LANZA_V` en x = 17, colores de s0). La línea
           `LANZA =` de `gfx/yara/frames.txt` da los 23 frames con versión
           `_L` (reposo, caminar, correr, salto, caída, herida);
           `tools/yara_ani.py` los genera y la tabla `LANZA_FRAMES`, y
           `jug_dibuja` muestra la versión con lanza si `l_est` = 0 (`y_frame`
           sigue siendo el frame base). 54 frames, 226 patrones: `YARA.ANI`
           de 4.210 B en `ANI` (6 KB). También: el brazo de atrás de
           `TORSO_ATRAS` ya no flota (antebrazo unido al hombro).
     - [x] Niveles 1-2 (160 columnas: presenta sellos y puertas; la del Sol
           en el camino, la de la Luna en un camino alto que guarda jade) y
           1-3 (180 columnas: los tres sellos y sus puertas en el camino).
           11 y 12 enemigos, 3 altares, 2 frutas y dos pozos de 5 con liana
           cada uno. `tools/probar_niveles.py` revisa las reglas de diseño en
           todos los `w1l*.txt` (pozos, lianas, alturas, pilares, enemigos
           por pantalla, cada puerta con su sello antes, pórtico).
           `tools/probar_puertas.py` (variante `PUERTAS=1`, nivel corto
           `PUERTAS.LVL`): sello, puerta que se abre y puerta que no.
           Encadenado 1-1 → 1-2 → 1-3 → 1-1 comprobado con
           `make FANTASMA=1 REAL=1`. 168 pruebas en `make prueba`.
     - [x] Arreglos tras jugarlo (2026-11-29): el perro saltaba a través de
           lo sólido y el herido retrocedía dentro de los muros (ahora
           `pared` mira hacia donde se mueven; probado con un perro tras la
           puerta cerrada de `PUERTAS.LVL`, que sin el arreglo la cruzaba);
           la lanza en vuelo atravesaba a un enemigo que parpadeaba tras una
           estocada (ahora `golpe_lanza` le da también entonces); rodar no
           protegía, y el plan dice que es una esquiva invulnerable (ahora
           `jug_dano` no hace nada rodando). 171 pruebas.
7. **Mundo y partida:** mapa del mundo, jefes, guardar, menú.
   - [x] 7a, título y mapa del mundo (arte aprobado el 2026-11-29):
         `tools/menu.py` dibuja con tiles las dos pantallas y genera
         `MENU.CHR` (74 tiles y sus paletas; la 3 sólo tiene 2 colores, su
         color 3 es el fondo), `TITULO.PAN` y `MAPA.PAN` (40×30: 1200 bytes
         de tile y 300 de paleta) y `build/menu.inc` (nodos, nombres).
         `src/menu.s`: título (NUEVA PARTIDA / VOLVER AL MONITOR, cursor,
         Yara con la lanza) y mapa (nodos superado / abierto / cerrado según
         `progreso`, Yara sobre el elegido, su nombre abajo, FIRE entra).
         `main.s`: título → mapa → `jugar` (C = 1 superado: abre el
         siguiente y vuelve al mapa; C = 0 fin de partida: al título). Las
         variantes de prueba (`NIVEL_FIJO`) siguen entrando directas a su
         nivel. Cargas: arranque → título ~0,47 s, mapa → nivel ~0,38 s.
         Pruebas: `tools/probar_menu.py` (18, con `FANTASMA=1 REAL=1` para
         el progreso); `probar_carga.py` y `probar_niveles.py` pasan por el
         menú (`yara_dbg.al_nivel`). 192 pruebas. Código hasta `$2DE9`.
         Después (a petición del usuario): el río del mapa fluye y el camino
         se ve por tramos. Tiles animados generales en `video.s`
         (`vid_anim` con una estructura de `tools/tiles_anim.py`: la liana
         en los niveles, el agua en el mapa; `vid_init` la apaga, porque en
         el mapa los tiles 136-137 de la liana eran el brillo del río y el
         camino y se movían). El camino no está en `MAPA.PAN`: `menu.s` dibuja
         los tramos de los niveles superados y anima, celda a celda, el que
         se acaba de abrir (`p_visto`); luego Yara salta al nivel nuevo.
         196 pruebas. Código hasta `$30BD`.
   - [x] 7b, partida guardada: `OBSIDIAN.SAV` de 32 bytes ('O','B',
         versión 1, progreso, vidas, jade, ceros y la suma de los 31
         primeros), en `carga.s` (`sav_lee`, `sav_guarda`): se crea la
         primera vez (`mfs_create`) y luego se reescribe en su sitio. Se
         guarda al superar cada nivel. El título lee la partida y, si es
         válida, muestra CONTINUAR entre NUEVA PARTIDA y VOLVER AL MONITOR
         (el cursor se la salta si no hay); continuar abre el mapa con el
         progreso, el camino, las vidas y el jade guardados. El emulador
         lista los nombres de 8 letras sin punto (`OBSIDIANSAV`).
         `probar_menu.py` (28). 202 pruebas. Código hasta `$3224`.
   - [x] Historia del comienzo (aprobada el 2026-11-29): tras NUEVA
         PARTIDA, tres páginas (la aldea quemada; el robo de la lanza; Yara,
         la última de las amazonas, río arriba). `tools/historia.py` genera
         `H1-H3.CHR` (tiles y paletas propios de cada página) y `.PAN`; las
         tildes (á é í ó ú ñ ¡ ¿) son tiles propios sobre la fuente de la
         placa. Las llamas de la página 1 y el río de la 3 se animan; los
         datos de la animación van tras la pantalla en el `.PAN` (y el agua
         del mapa, tras `MAPA.PAN`), en `CARGA` + 1500, para no gastar código.
         Los tiles 0-31 y las letras de la fuente que no se usen también
         sirven para gráficos (hasta ahora sólo se usaban los 128-255).
   - [x] Arreglo (2026-11-29, lo vio el usuario): con dos o más tramos del
         camino hechos, el mapa se colgaba al entrar (sin Yara ni nombre,
         sin responder): `tramo` guardaba su modo en `m_t`, el contador del
         bucle que lo llama. Ahora usa `m_modo`. Además el camino sólo se
         dibuja hacia niveles que existen (el 1-4 y el campamento, cuando
         los haya). `probar_menu.py` (35) cubre el caso.
   - [x] Aldea ardiendo al comienzo del 1-1 (aprobada el 2026-11-30): dos
         chozas redondas con el fuego repartido distinto, empalizada,
         brasas, humo y el resplandor del incendio (`tools/aldea.py`,
         variante D, compuesta tile a tile como en la placa). 115 tiles en
         los huecos del 1-1 (patrones 1-31, libres de la selva, los de
         sellos y puertas, 234-249, y las letras de la fuente que el nivel no
         usa: se conservan las de `TEXTO_1_1`); `W1L1.CHR` (sólo esos tiles,
         `tools/chr_nivel.py`) se carga encima de `W1.CHR` (`chr_propio`).
         51 metatiles propios del 1-1 (`nivel.py`, `build/aldea.json`) en sus
         24 primeras columnas (múltiplo de 6: los troncos lejanos no se
         mueven); el 1-1 pasa a 164 columnas. Carga del nivel ~0,62 s.
         Llamas animadas, versión ligera: 6 tiles de las puntas (4 fases),
         en dos grupos de 3 (huecos 1-3 y 4-6); sus fases van al final de
         `W1L1.LVL` (versión 3), en `CARGA` + `$C00` y + `$D00`. El motor de
         tiles animados de `video.s` tiene ahora 3 huecos (0: liana o agua;
         1-2: llamas) y copia como mucho uno por VBLANK. Medido en el 1-1:
         peor VBLANK 584 µs. Para que cupieran, la C de la fuente es de la
         aldea en el 1-1 (el medidor «CPU» de las pruebas sale raro allí).
   - [x] El 1-4, el cruce del río (aprobado el 2026-11-30): 170 columnas,
         tres ríos (puente de 9 + 5 con un hueco; cinco troncos sin puente;
         tres tramos de 5 con dos huecos y un tronco). `tools/rio.py` genera
         sus 62 tiles (`W1L4.CHR`, en los huecos de la aldea, con la paleta
         f3 en azul nocturno: `chr_nivel.py` admite paletas) y 26 metatiles
         que `nivel.py` añade tras los del mundo (caracteres `~ = O`; el
         grupo «detrás», la barandilla, primero: hasta `MT_DETRAS_FIN`).
         Sobre el río el muro lejano acaba una fila antes. `W1L4.LVL` es de
         versión 4: tiles animados en `CARGA` + `$C00` (la superficie del
         agua, 4 fases) y + `$D00` (la línea del agua de los troncos, 4
         tiles: con los 8 del tronco entero el VBLANK llegaba a 1.338 µs;
         así, 913).
         - El agua es mortal (`M`): con la cabeza en ella Yara pierde una
           vida (`despues`, player.s); antes se va hundiendo por detrás.
         - Barandilla delante de Yara: el bit PRIO de sus sprites (`y_prio`)
           cuando está de pie en el puente (celda de las piernas en el grupo
           «detrás») o en el agua; las celdas de la cuerda son
           transparentes salvo la cuerda.
         - Troncos que se hunden (`rio`, objetos.s): al pisarlo pasa por los
           metatiles hundidos 1-4 px (tabla `caida`: baja a 4, aguanta y
           sube despacio a 2, donde se queda; lo pidió el usuario para que
           parezca real); Yara se dibuja otro tanto más abajo (`y_hunde`);
           al dejarlo vuelve a flotar. La mitad de arriba de troncos y
           tablones es madera (f0) y la de abajo agua (f3), con lo sumergido
           del tronco como sombra: sin huecos negros bajo ellos.
         - `probar_rio.py` (18; variante SIN_ENEMIGOS=1 REAL=1, con una
           partida guardada con el 1-3 superado). `probar_niveles.py` cuenta
           el agua como pozo. Código hasta `$3262`. 236 pruebas.
   - [x] Arreglo (2026-11-30, lo vio el usuario en el 1-3): el perro que
         saltaba hacia Yara por encima de un pozo «aterrizaba» a la altura de
         la que salió y se quedaba flotando (y un golpe podía empujar a un
         soldado o un perro más allá del borde). Ahora un soldado o un perro
         sin suelo bajo el centro pasa a `A_CAE`: cae y, al salir por abajo,
         muere y no vuelve (`sin_suelo` y `cae`, actors.s).
         `probar_pozo.py` (3). El jade sobre los pozos sí flota a propósito.
   - [x] 7c, el jefe del mundo 1: El Cazador (arte y campamento aprobados
         el 2026-11-30; los sprites se retocarán al final).
         - Arte: 24x32 con una paleta de sprite por franja (capucha de
           jaguar s1, cara y manto s0, chaleco s2, grebas s1); 6 poses
           (quieto, camina, apunta con la ballesta en una 4.ª columna,
           embiste, mareado, silba) en 28 patrones (`tools/cazador.py`).
           En su campamento no hay soldados ni arqueros: sus patrones
           (18-47) son del jefe, que vienen en `W1L5.CHR` (entradas de tipo
           1, sprite). Sus frames van tras los de los enemigos en
           `en_frames` (`build/cazador.inc`): ancho 3 o 4 y las paletas de
           las 4 filas empaquetadas (`dibuja_uno`).
         - Campamento: el nivel `W1L5` (5.º nodo del mapa, «EL CAZADOR»),
           una pantalla de 20 columnas: claro de noche, dos tiendas, la
           hoguera animada (como las llamas de la aldea), un cráneo en una
           estaca y la empalizada sólida a los lados (`tools/campamento.py`:
           84 tiles y 40 metatiles propios, como la aldea). Sin pórtico.
         - Combate (`jefe`, actors.s): camina hacia Yara y alterna apuntar
           y disparar un virote (dos con poca vida) con embestir hasta
           estrellarse contra la empalizada y quedarse mareado. Sólo se le
           hiere apuntando, mareado o silbando; andando o embistiendo para el
           golpe. 8 de vida; a media vida silba y salen dos perros. Si Yara
           pierde una vida, el jefe conserva el daño (`j_vida`). Al vencerlo:
           la secuencia de fin de nivel («SELVA SUPERADA») y el mundo 1 queda
           superado (progreso 5).
         - `probar_jefe.py` (11): un bot que esquiva y ataca a tiempo lo vence
           en ~40 s. Código hasta `$354A` (~690 B libres). 257 pruebas.
   - [x] Efectos de golpe (aprobados el 2026-11-30), en los patrones nuevos
         (64-86, `tools/efectos.py`): un destello rojizo (s0) cuando la
         estocada o la lanza hieren y chispas de metal (s1) cuando el Cazador
         para el golpe. Actor `T_CHISPA` de 9 frames (3 dibujos de 16x16) que
         nace en `hiere`, en el lado del enemigo que da a Yara; sus frames van
         tras los del Cazador en `en_frames` (llega a 245 de 256 bytes).
         Código hasta `$360B` (~500 B libres). Arreglo (lo vio el usuario):
         salían en el suelo (un dibujo de 16 de alto va abajo en la caja de
         32); ahora, en el centro de la caja de golpe de cada tipo.
   - [x] Barra de vida del jefe (pedida por el usuario el 2026-11-30): en
         la fila 2 del HUD, columnas 22-29, 8 segmentos (lleno y vacío: tiles
         254 y 255 del nivel del jefe, `W1L5.CHR`) con la paleta de los
         corazones. `hud_frame` la redibuja cuando cambia la vida que da
         `act_jefe` (0 = sin jefe: en los demás niveles no se dibuja); al
         vencerlo queda vacía. `probar_jefe.py` (14). Código hasta `$3667`
         (~410 B libres).
   - [x] La ballesta del Cazador (2026-11-30, lo pidió el usuario: parecía un
         palo): arco alto y curvo, culata gruesa con empuñadura y la cuerda
         en color claro, tensa en V con el virote cargado (APUNTA) o recta
         tras soltarlo (DISPARA, pose nueva: el estado `J_DISPARO`, 12
         frames; el 2.º virote con poca vida sale después). El virote nace
         en la punta de la ballesta, a la altura de la culata. 33 patrones
         del jefe (también puede usar los nuevos desde el 87).
         `enemigos.py` comparte los frames iguales (el soldado repetía 2):
         `en_frames` queda en 242 de 256 bytes. `probar_jefe.py` (15) lee
         las tablas de actores de una vez. Código hasta `$369A` (~350 B).
   - [x] IA del Cazador (2026-11-30, la pidió el usuario: atacaba con la
         ballesta de cerca): guarda la distancia con Yara (se acerca si está
         a más de 120 px, retrocede mirándola si está a menos de 80) y ataca
         según dónde esté: desde 90 px apunta y dispara; más cerca, embiste.
         El mareo tras estrellarse dura 160 frames (~2,7 s): embiste de cerca
         y, si Yara lo salta, se estrella al otro lado de la arena. El bot de
         `probar_jefe.py` (16) guarda la distancia al principio (dispara) y
         luego provoca la embestida; lo vence en ~1 min.
   - [x] Estrellitas del mareo (aprobadas el 2026-11-30): 3 sprites (patrones
         126 y 127 de `W1L5.CHR`, grande y pequeña, s1) que giran sobre la
         cabeza del Cazador mientras está mareado (`estrellas`, al final de
         `dibuja_uno`; la vuelta de 16 posiciones sigue a su contador).
         `probar_jefe.py` (17). Código hasta `$3738` (~200 B libres).
   - [x] Arreglo (2026-11-30, lo vio el usuario: se le mataba a lanzazos
         mientras apuntaba, sin que llegara a disparar): ahora sólo se le
         hiere mareado o silbando; andando, apuntando, embistiendo o con la
         ballesta disparada para el golpe. `probar_jefe.py` (18).
   - [x] Pulido de Yara (2026-11-30, lo pidió el usuario): el top era una
         mancha; ahora son dos copas separadas por una línea de piel y algo
         más de escote (variante D, 3 píxeles en los 4 torsos de
         `gfx/yara/animaciones.txt`). El reposo pasa de 4 dibujos de 13 frames a 8
         pasos de 6: el busto se retrasa sólo un paso al bajar y al subir y
         luego se asienta con el cuerpo (un dibujo nuevo, TRENZA_QUIETA 4).
         YARA.ANI: 62 frames, 228 patrones, 4.330 bytes.
         La lanza arrojadiza (en vuelo, clavada o en la estocada) mide 24 px
         en vez de 16: un tercer sprite (el 10) con el asta de S_LANZA detrás;
         la punta, lo que hiere y dónde se clava no cambian. Los enemigos
         usan los sprites 11-31.
         Llamas: la aldea anima 14 tiles (2 grupos de 7, 4 fases, una cada 5
         frames: «más fuego»); la hoguera del campamento, 14 tiles con 8
         fases (una cada 4 frames). Con grupos de 8 el VBLANK llegaba a 1.290
         µs; con 7, 1.164 (aldea) y 1.179 (campamento). Los datos de las fases
         los reparte `nivel.py` en los huecos del búfer (sólo las cabeceras
         van fijas en `CARGA` + `$C00` y + `$D00`): el 1-1 ocupa 3.788 de
         4.096 bytes.
         Jade y fruta, que parecían pelotas: el jade es una piedra con musgo
         (arriba f1, abajo f0; el icono del HUD, una piedrecita) y la fruta,
         una mata con una copa de bayas (arriba f2, abajo f1); al recogerla
         queda la mata (`fruta`, objetos.s). Sin tiles nuevos.
   - [x] Soldado y arquero rediseñados (aprobados el 2026-11-30,
         `tools/soldado.py`): un hoplita con casco corintio de cresta,
         coraza, falda de tiras, escudo oblicuo de cara clara con un sol y
         espada corta; piernas del esqueleto de `tools/piernas.py` vestidas
         de soldado (muslo de cuero, greba, sandalia). Anda en 6 fases (el
         cuerpo, 2 alturas), ataca en 3 tiempos (guardia, golpe, recupera) y
         tiene dibujo de herido. El arquero, del mismo ejército (casco y
         piernas compartidos): túnica, carcaj y arco largo; reposo, apunta y
         suelta (12 frames tras disparar). 69 patrones entre los dos.
         - Patrones de enemigos por zonas (`enemigos.py`): perro, flecha y
           humo en 48-62 (el Cazador pisa 18-47, el 63 y desde el 87 en su
           campamento, donde sí hay perros); soldado y arquero en 18-47, 63 y
           87-125.
         - Los patrones de sprite van aparte, en `W1S.CHR` (W1.CHR + ellos ya
           no cabían en los 4 KB de CARGA): `chr_a_vram` en carga.s.
         - `en_frames` (enemigos, 175 bytes) y `en_frames2` (el Cazador y los
           efectos): juntos pasaban de 256. Código hasta `$3815`.
   - [x] Música nueva (2026-11-30). Propuesta escuchada en WAV y aprobada,
         con la música a la mitad que los efectos. Cinco canciones en
         `MUSICA.SND` (cargado al arrancar en `MUS = $7400`): historia
         (título, historia y mapa; re menor), aldea (1-1; mi frigio, bordón
         filtrado y tambores), viaje (1-2 a 1-4; la menor, bajo y batería,
         acordes en arpegio), Cazador (1-5; si menor, rápida) y victoria
         (fanfarria, no se repite).
         - Motor nuevo (`sound.s`): tres voces con listas de órdenes
           (patrón, transporte) y patrones de eventos; instrumentos con
           gate corto (la música a la mitad), vibrato, arpegio, barrido del
           ancho de pulso y filtro paso bajo cuyo corte va y viene.
         - Efectos rediseñados (salto, estocada, herida, jade, fruta, altar,
           vida extra, enemigo herido, sello, fin de partida), con arpegio y
           deslizamiento. Toman una voz (la que diga la canción) y la música
           sigue en las otras dos.
         - `tools/sid_motor.py`: compilador, un modelo del motor frame a
           frame y un SID (con la curva del filtro del NetSID). Los WAV de
           `graficos/propuestas/musica/` (`python tools/musica.py --wav`)
           salen de él; probar_sonido y probar_salida comprueban que las
           notas del juego son las del modelo.
         - Punteros de lectura en `$F0-$F3` (la página cero está llena: son
           de la ROM API, que sólo los usa durante sus llamadas).
         - Segunda versión, tras oírla en la placa (lenta, sin percusión,
           efectos largos): tempos más rápidos (historia 7, aldea 8, viaje
           6, Cazador 4, victoria 5 frames por semicorchea); golpes de
           percusión con tabla de (onda, frecuencia alta) por frame (bombo,
           caja, timbal, charles: el ruido a frecuencia baja no suena en el
           SID real); efectos de bayas, jade, altar, vida y sello más cortos.
           Y un fallo del motor: la duración de las notas salía un paso
           corta (una nota de 1 paso esperaba 256); probar_sonido mide
           ahora que las tres voces avanzan un compás cada 16 × m_fp frames.
   - [x] Placa nueva (2026-12-01, FPGA 16a51b0, monitor v3.4.0): paletas
         8+8, flips y prioridad por celda, 512 tiles de fondo y 256
         patrones de sprite; joystick de dos botones (el 2.º en el bit 2 de
         `$C000`). La batería entera pasa con el emulador nuevo (270).
   - [x] Trepar de espaldas (2026-11-30): ciclo de 4 frames mano sobre mano
         (`tools/trepar.py`, esqueleto), un frame cada 4 px trepados y sin
         espejo; los brazos van detrás de la cabeza (la liana está delante).
   - [x] Controles de dos botones (2026-12-01, §1): botón 2 = saltar,
         ARRIBA + FIRE = lanzar, ABAJO + botón 2 = rodar. Las pruebas pulsan
         `fire2` (el emulador lo tiene desde el 2026-11-30; la A del mando
         del PC, desde el 2026-12-01).
   - [x] Agacharse y estocada baja (2026-12-01, `tools/agachar.py`): las
         rodillas se doblan con el torso de pie y el cuerpo baja 8 px (los
         patrones de arriba son los de estar de pie: la caché de Yara está
         en 255 de 256). La lanza en la mano se ve desde el principio: a
         45 grados (3 sprites, `S_LANZA_D`, patrones 128-130) y luego
         horizontal; la estocada baja hiere a la altura de un perro
         (`y_wy + 22`). `y_agacha` cuenta los frames (BSS).
   - [x] Perro del imperio (2026-12-01, `tools/perro.py`): 24x16 con yelmo y
         peto de bronce, cuerpo y patas con esqueleto y la cabeza a mano;
         galope de 4 frames y salto con las fauces abiertas. Patrones 131+ y
         la paleta de sprite 4 (`s4`, FLAGS `$08`). En actors.s el jefe se
         distingue por su tabla de frames (el perro también mide 3 tiles).
   - Memoria (2026-12-01): el código sube hasta `$3FFF` (niveles de 216
         columnas como mucho), ANI baja a `$6180` (anim.s ya no exige que
         empiece en una página) y la música sube a `$74A0`.
   - [x] «CARGANDO» sin letras rotas (2026-12-01): los tiles propios del
         nivel van en huecos de la fuente (la C y la G, entre otros: la
         aldea los necesita todos); carga.s borra «CARGANDO» antes de subirlos.
   - [x] Yara pelirroja (2026-12-01): paleta de sprite 5 (`C42` pelo, `821`
         sombra caoba, `E86` piel). `yara_ani.py` marca, por frame, las
         baldosas en las que manda el pelo (un byte tras la tabla de frames
         de YARA.ANI) y `pon_yara` les pone esa paleta; sombrea la trenza y
         el pelo de atrás (la coronilla no: pasaba de 256 patrones) y en esas
         baldosas lo oscuro que no es pelo (bikini, lanza) pasa a caoba.
   - [x] Yara apoyada en el suelo y sin la cabeza cortada (2026-12-01): sus
         dibujos acababan en la fila 30 (flotaba 1 px); cada animación se
         dibuja más abajo con el dy de sus frames, sin cambiar los dibujos.
         Al caminar y correr la cabeza no sube de la fila 0: el cuello se
         acorta ese instante (`piernas.py`). La pose quieta, con botas
         enteras como las demás (sus pies de piel se probaron en todos: no
         cabían sin quitar la herida con la lanza).
   - Memoria (2026-12-01): las variables empiezan en `$7B40` (sobraban), la
         música en `$74E0` y la caché de Yara llega a `$74DF`.
   - `probar_jefe` y `probar_pozo` fallan a veces por sus bots.
8. **Acabado:** música, efectos, equilibrado y los 3 mundos completos.
   - **2-1, Templo hundido (en curso, 2026-12-07).** Plan aprobado en 5
     pasos: 1 motor de varios mundos (hecho: `mundo`, `TEMPLO=1`, textos);
     2 tiles del mundo 2 (aprobados); 3 leyenda del templo en `nivel.py` y
     mapa `niveles/w2l1.txt`; 4 parallax y agua en `video.s`; 5 prueba en el
     emulador. Sin enemigos ni trampas (fase siguiente).
     - Arte aprobado (`tools/templo.py vista` → `graficos/juego/templo/`):
       cielo de atardecer a cam/4 (banco 1, paletas 4-7, 128 tiles; nubes a
       cam/6 con deriva), el volcán, la montaña de la Serpiente con las
       antorchas de la columna, la puerta del templo y la ciudad ahogada.
       **El sol es un sprite** (2, al doble: medio disco de 32x16, paleta s6)
       a cam/16: más lento que la montaña, que pasa por delante gracias a
       celdas PRIO en las filas 9-10 de la franja (la falda en terrazas y
       una pirámide de gradas de 8 px, para que el corte siga su borde).
       Un solo mar: el aire del juego es el color de fondo (el mar) y el
       agua cercana son crestas de ola que avanzan hacia la izquierda (la
       superficie lenta, la honda al doble); la piedra bajo la superficie
       se pinta hundida (azules de f3, con las olas encima) y junto a cada
       muro hay espuma, burbujas y arcos (4 pasos; a la derecha con
       FLIP_X). Todo se anima reescribiendo ~17 patrones en el VBLANK cada
       4 frames (~270 B); las líneas 224-239 tiemblan con la tabla X.
     - Mapa aprobado (`templo.py mapa`): 150 columnas; sólo se ven las
       filas 6-12. Saltos medidos con la física de Yara: hueco máximo de 4
       columnas, subida máxima de 2 metatiles. La puerta de salida es
       provisional.
     - Datos (paso 3, hecho): `templo.py datos` → `build/templo.json` (tiles
       del juego con su índice, metatiles y los 16 pasos de los animados);
       `nivel.py` tiene la leyenda del mundo 2 (`construye_w2`, el nombre de
       cada celda lo da `templo.nombre_celda`, el mismo que dibuja el mapa)
       y escribe `W2L1.LVL` (2.491 B). La tabla del mundo 2 guarda los
       índices que nombra el código (VACIO, jade, fruta, altar, sellos,
       puertas; el pórtico es la puerta del templo); el decorado de la selva
       y del 46 al 71 (grupo «detrás» y troncos del río) quedan vacíos, y lo
       del templo va del 72 en adelante. Los 44 tiles del juego van en los
       huecos del decorado de la selva (128-149, 154-163, 178-233): los del
       HUD, los objetos y los sellos se quedan donde están. Los W1L*.LVL
       salen idénticos.
     - Para el paso 4: 16 tiles animados (agua, orilla, piedra hundida) con
       hasta 8 pasos distintos (~100 patrones, ~1,6 KB): no caben con el
       nivel en `CARGA`; el agua y las crestas se pueden girar en el código
       (rotar los bytes de cada fila). La orilla derecha lleva sus propios
       tiles (el formato de metatile no tiene FLIP_X). El tile 0 es el aire
       (transparente): el HUD opaco necesita otro tile oscuro. Jade, fruta y
       altar usan aún los tiles y paletas de la selva.
     - **Antes del paso 4: fase PSRAM (aprobada el 2026-12-07).** La placa
       tiene 4 MB de PSRAM (manual de vídeo §2.8: ventana de 4 KB en
       `$E000` con `BK_WIN` `$C060-$C061`, puerto `PS_PTR` `$C063-$C065` /
       `PS_DATA` `$C066`; ROM API `ps_load` `$BFA0`, monitor v3.7). Pasos:
       P1 prueba técnica; P2 todos los archivos a la PSRAM al arrancar y las
       cargas desde ella; P3 la caché de Yara en la PSRAM (libera `ANI`,
       4,6 KB); P4 niveles y tiles animados sin el búfer (libera `CARGA`,
       3,75 KB); P5 overlay de enemigos por mundo en `$E000` (`W1.OVL`,
       `W2.OVL`; libera 3-4 KB de código). Durante el juego la ventana queda
       en el overlay y el resto se lee por el puerto.
       - **P1 hecha** (`pruebas/psram.s`, `make psram`,
         `tools/probar_psram.py`), en el emulador: `ps_load` copia
         YARA.ANI y W1L1.LVL enteros (17 KB/s: 262 y 218 ms); lo leído por
         el puerto y por la ventana es igual a `R_READ`; escribir por el
         puerto y leer por la ventana, bien. Copiar 4.668 B al bucle simple
         del puerto: 47 ms (34 ciclos/B, mejorable); 8 patrones de sprite
         de la PSRAM a la VRAM: 969 µs (~3.300 ciclos, como hoy desde la
         RAM). Los ~60 KB del juego tardarían ~3,5 s en cargarse al
         arrancar. Falta probarlo en la placa.
       - **P2 hecha:** `OBSIDIAN.DAT` (`tools/almacen.py`, lo rehace `make`:
         26 archivos, 59.873 B) se copia a la PSRAM al arrancar con
         `ps_load` (~2,8 s en el emulador, medido con el timer; en la placa
         a 23 KB/s, ~2,6 s); `lee` busca el nombre en su directorio por el
         puerto y copia a la RAM (sin la SD: la carga del 1-1 baja a
         ~250 ms). Si falta el `.DAT`, «FALTA OBSIDIAN.DAT». El código
         creció 154 B (FANTASMA, 323 B libres). `ps_load` no toca la RAM
         del programa (comprobado llenando `$1000-$7FFF`). Pruebas:
         `probar_carga` (ahora la del arranque y la del `.DAT` que falta),
         `probar_yara` y `probar_enemigos` (morir y reaparecer), bien.
       - **P3 hecha:** los patrones de `YARA.ANI` (230) y de `MUERTE.ANI`
         (119) se quedan en la PSRAM; al arrancar `carga_yara` sólo copia
         sus tablas a `YANI` (988 B) y `MANI` (764 B) y guarda dónde están
         (`yara_ps`, `muerte_ps`). `anim_pon` y `muerte_dibuja` apuntan el
         puerto al patrón y `vid_spat_ps` (`video.s`) lo pasa a la VRAM. La
         muerte ya no lee de la SD ni hay que releer la caché al reaparecer
         (fuera `carga_ani`/`carga_muerte`). `ANI` desaparece; todo lo de
         `CARGA` a la lista de enemigos sube `$A00` y el código llega a
         `$4EBF`: FANTASMA tiene 2.663 B libres (antes 323). Pruebas:
         `probar_carga`, `probar_yara` (34 OK), `probar_enemigos`,
         `probar_menu` y `probar_psram`, bien; la muerte (variante C) se ve
         bien en una captura.
         **Fallo hallado después (2026-12-07, lo vio el usuario):** Yara salía
         con baldosas rotas. La VRAM de patrones es de palabras: el plano 0
         se queda en un latch y la palabra se escribe con el plano 1, y
         `vid_spat_ps` escribía los 8 planos 0 y después los 8 planos 1 (el
         plano 0 de la fila 7 en todas las filas). Ahora lee los 16 bytes a
         `spat_buf` y usa `vid_spat` (fila a fila). Ni las pruebas (miran el
         estado, no los píxeles) ni la captura a escala 1 lo detectaron;
         medido comparando con `798bcba` y con lo leído de la PSRAM. (La
         medida de P1, «8 patrones en 969 µs», tenía el mismo fallo: sólo
         midió el tiempo.)
       - **P4 hecha (2026-12-07):** desaparece el búfer `CARGA` (3,75 KB). Los
         `.CHR` (`vid_gfx`), las pantallas (`menu.s`: primero las 1200 celdas
         y después las paletas) y el nivel (`niv_carga`, desde `niv_ps`) se
         leen en orden por el puerto. Los tiles animados son archivos aparte
         del almacén (`LIANA.ANM`, `MAPA.AN1`, `Hn.AN1`, `WmLn.AN1/.AN2`;
         formato en `tools/tiles_anim.py`, con los dos planos intercalados) y
         `anima` los lee de la PSRAM en el VBLANK; fuera los huecos que
         `nivel.py` rellenaba dentro del búfer. El código llega a `$5DBF`:
         FANTASMA tiene unos 5,9 KB libres. Comparado con `88a8f3b`: tilemap,
         atributos y píxeles iguales en título, historia, mapa (las 8 fases
         del agua) y 1-1; `probar_carga`, `probar_menu`, `probar_niveles`,
         `probar_rio`, `probar_yara` y `probar_enemigos` bien (peor frame
         46 %, igual que antes). Falta probarlo en la placa.
       - **Pantalla de carga aprobada (2026-12-07,
         `tools/pantalla_carga.py` → `graficos/propuestas/carga/`):** la
         Lanza de Obsidiana (30 x 3 tiles, 52 distintos) se enciende de la
         contera a la punta: el `.DAT` se carga en 15 trozos de 4 KB y tras
         cada uno cambia la paleta de dos columnas (apagada → encendida; las
         dos del frente, oro). Al acabar la hoja destella y «CARGANDO» se
         dora. 6 paletas de fondo. Sus tiles van en `CARGA.CHR` (~1 KB), que
         se lee antes que el `.DAT`. Se programa tras P3 (hace falta el
         código que libera).
       - **Pantalla de carga hecha (2026-12-07):** `tools/pantalla_carga.py
         chr` escribe `CARGA.CHR` (986 B: el mapa de 30 x 3, los colores del
         destello, 46 tiles del banco 1 y las paletas 1, 4-7; la 2 es la del
         texto y la 3 no se usa, su color 3 es el de fondo global).
         `almacen.py` lo pone el primero en el `.DAT`, así que llega en el
         primer trozo y en la SD siguen bastando dos archivos. `almacen`
         (`carga.s`) llama a `ps_load` con desplazamiento, 4 KB cada vez;
         tras el primero lee `CARGA.CHR`, dibuja la Lanza y la funde a la
         vista; tras cada trozo enciende las columnas que tocan (Bresenham
         con el tamaño que devuelve `ps_load`, sin dividir) en el VBLANK.
         Al acabar: «CARGANDO» dorado, la hoja destella (paleta 6 en el
         VBLANK: oro claro, oro y la suya), fundido a negro y la pantalla
         limpia para el título. `vid_gfx` admite el tipo 2 (banco 1);
         `vid_colores` (`video.s`) escribe 3 colores; `falta` funde para que
         su aviso se vea (al arrancar la pantalla está a oscuras). Medido en
         el emulador: ~0,25 s por trozo (17 KB/s; el coste de cada llamada
         es de ~20 ms), el arranque hasta el título, 5,3 s (~1,5 s son los
         fundidos y el destello); el código creció 531 B. «CARGANDO» va en
         la fila 17 (la 18 es la de «FALTA»). `yara_dbg.carga` ya no se fía
         del título que dejó la ejecución anterior en la VRAM.
     - **Llegada (decidido el 2026-12-07):** tras el fundido Yara entra
       caminando sola desde el borde izquierdo hasta la columna 3 y entonces
       el jugador toma el control (sigue a «bajó hacia el agua» del
       interludio). Sirve para los demás niveles.
     - **Pasos 4 y 5 hechos (2026-12-07, sólo en el emulador).**
       `templo.py chr` escribe `W2.CHR` (tiles, HUD opaco, 128 tiles de cielo
       en el banco 1), `W2S.CHR` (copia de `W1S.CHR` por ahora), `W2.SKY` (la
       franja) y `W2.SOL` (196 recortes del medio sol). `carga_fondo`
       (`carga.s`) los pone; `lineas` (`video.s`) escribe la tabla de scroll
       X (nubes cam/8 + deriva, cielo cam/4, juego cam, ondas en las líneas
       224-239) y `vid_sol` mueve el sol (sprites 30 y 31).
       - **El sol no usa celdas PRIO** (taparían a Yara al saltar): se
         recorta de antemano contra la montaña y se suben sus 2 patrones
         cuando cambia el recorte.
       - Cambios sobre el arte aprobado: el color 1 de f0-f2 pasa a `$123`
         (el HUD opaco lo necesita) y las nubes van a cam/8 (era cam/6).
       - La llegada caminando es sólo del 2-1; al morir antes del primer
         altar reaparece en la columna 3.
       - Medido (`REAL=1 TEMPLO=1 FANTASMA=1`, nivel entero): peor frame
         ~38 %, ningún VBLANK tarde. Pruebas del mundo 1 afectadas, bien,
         salvo el arranque de `probar_carga`: 6,9 s (límite 6 s), porque el
         `.DAT` creció a 80 KB con el mundo 2.
       - Al caer al agua Yara se hunde por detrás, como en el 1-4: el color
         0 de los tiles de agua pasa al 3 de f3 (el mismo azul del mar, pero
         tapa a los sprites con PRIO) y `rio` (`objetos.s`) corre también en
         el mundo 2.
       - Pendiente: jade, fruta y altar con el arte de la selva; puerta de salida provisional; enemigos y trampas
         (el sol ocupa los sprites 30-31: ajustar `SLOT_FIN`); la placa.
     - **Enemigos del mundo 2 (plan aprobado el 2026-12-07).** Quedan 17
       sprites para ellos: en pantalla, uno de la escolta o dos bestias. Pasos:
       1 motor (módulo del mundo 2 en `$E000` y patrones desde la PSRAM) con
       el arquero; 2 portador de antorcha; 3 carcelero; 4 piraña, murciélago
       y culebra; 5 mapa del 2-1 (arquero, portador, piraña y murciélago),
       equilibrio y pruebas. Trampas y la Serpiente de piedra, después.
       - **Paso 1 hecho (2026-12-07, en el emulador).**
         `src/mundo2.s` va en el segmento `OVL2`: viaja dentro del `.BIN` y
         `carga_fondo` lo copia al banco 8 de la ventana (`$E000`); así no hay
         archivo aparte que deba coincidir con cada compilación. 958 B de
         4 KB. `tools/w2ene.py` escribe `W2.ENE` (cuadros; patrones
         entrelazados para `vid_spat_i`) y `W2S.CHR` (flechas en 36-38).
         Búferes de la escolta: patrones 18-35 y 87-104. Paletas s1, s2, s4 y
         s7. En pantalla, un solo arquero: el siguiente no aparece mientras
         haya otro activo (separarlos 28 columnas o más).
       - Arquero (2 de vida; cols 38 y 123 del 2-1): tira recto si Yara está
         a su altura (agachada del todo, la flecha le pasa por encima) y en
         diagonal de 45 grados si está más baja y a la distancia justa.
       - Medido: peor frame 44 %, ningún VBLANK tarde. `probar_enemigos`,
         `probar_yara`, `probar_objetos`, `probar_niveles` y `probar_jefe`
         (falló una vez por su bot), bien; `probar_carga`, el arranque en
         7,2 s (límite 6 s).
       - **Paso 2 hecho (2026-12-07, en el emulador).** Portador de antorcha
         (2 de vida; col 71 del 2-1): se acerca andando sin salirse de la
         repisa y, entre 24 y 110 px, la lanza en arco; al caer arde 150
         frames y quema, y en el agua se apaga. No lanza otra mientras tanto
         (13 sprites suyos + 4 = los 17 libres). La antorcha y el fuego usan
         22 patrones fijos (39-47, 53-62, 105-107). `w2_clase` (`actors.s`)
         dice qué es cada tipo: escolta, no se golpea, se rompe al dar.
         Módulo: 1,8 KB de 4. Los cuadros de la escolta se copian un frame
         más tarde si la cámara está pintando columnas: sin eso el peor frame
         pasaba del 50 %; queda en 49,5 %, sin margen. Pruebas de enemigos,
         jefe, Yara, objetos y niveles, bien.
       - **Paso 3 hecho (2026-12-07, en el emulador).** Carcelero (tipo 14,
         letra `c`; 3 de vida): se acerca sin salirse de la repisa y, a menos
         de 45 px, prepara el látigo (30 frames de aviso), lo chasquea y lo
         recoge. El látigo llega 40 px por delante y da en las filas 6-9 de
         su caja: se esquiva agachada, saltando o rodando. Hasta 17 sprites,
         justo los libres. Los cuadros de la escolta se copian ahora a 6
         patrones por frame (dos registros: el visible y el pendiente); el
         chasquido de golpe llevaba el frame a 8.435 µs y así el peor con él
         queda en 7.604 (46 %). El recorrido del 2-1 daba 7,3 u 8,5 ms según
         la pasada (pico junto al arquero del final): arreglado, ver abajo.
         Corregido de paso `pared`: todos los tipos desde el jefe miraban la
         pared a 24 px, no sólo él. No está en el mapa del 2-1 (es del 2-2 en
         adelante); se probó puesto temporalmente en la col 10. Pruebas de
         enemigos, jefe, Yara, objetos y niveles, bien (jefe y Yara fallaron
         una vez y pasaron al repetirlas).
       - **Paso 4 hecho (2026-12-07, en el emulador).** Las bestias:
         murciélago (tipo 15, letra `m`, 1 de vida: colgado, se suelta, vuela
         en onda y pica hasta la altura de Yara), piraña (16, `p`, 1: avisa
         con un chapoteo, salta del agua y vuelve) y culebra de agua (17, `v`,
         2: nada, se alza en S como aviso y lanza la cabeza). El mordisco hace
         daño 8 frames después de salir la cabeza: ahí se la para con la
         estocada agachada, empezada al final del aviso; al atacar su caja se
         alarga 16 px hacia delante. Usan las paletas de la escolta porque las
         8 de sprite están ocupadas (piraña carmesí, culebra dorada,
         murciélago pardo con alas carmesí). Para el mapa: como mucho 2 de
         escolta o bestias en pantalla (hay dos canales de cuadros) y la
         culebra necesita agua ancha, unas 5 columnas o más. Peor frame con
         dos bestias 7.204 µs (43 %); recorrido del 2-1, 7.123. W2.ENE: 12.237 B
         (OBSIDIAN.DAT, 93 KB); quedan unos 1.050 B de código. No están en el
         mapa del 2-1 (paso 5); se probaron puestas temporalmente. Pruebas de
         enemigos, jefe, Yara, objetos y niveles, bien.
         GIF: `graficos/juego/templo/emulador_2-1_bestias.gif`.
       - **Paso 5 hecho (2026-12-08, en el emulador).** Mapa del 2-1 con
         todo: arqueros (cols 38 y 123), portador (71), piraña en el primer
         salto (col 13, centrada en el hueco de 2 columnas) y, entre el
         portador y el segundo arquero, otra piraña (col 94, en el agua de
         4 columnas con el tocón) y un murciélago (col 102) colgado de una
         cornisa rota nueva (fila 6, cols 102-103). Regla de pantalla
         (20 columnas), ahora comprobada por `separa_w2` en `tools/nivel.py`:
         uno de la escolta solo, o dos bestias; entre dos de la escolta, 28
         columnas o más. Sin esa separación faltarían sprites (arquero 13 +
         murciélago 10 > 19). La piraña acecha a menos de 80 px y salta cada
         ~2,5 s: se cruza justo después de su chapoteo; un robot de prueba
         lo logró sin daño en las dos zonas. Recorrido del 2-1 (`REAL=1
         TEMPLO=1 FANTASMA=1`): peor frame 7.7 ms (46 %), ningún VBLANK
         tarde. Pruebas de enemigos, Yara, objetos, niveles y jefe, bien (la del
         jefe falló dos veces seguidas por su robot y pasó a la tercera).
         GIF: `graficos/juego/templo/emulador_2-1_bestias_mapa.gif`.
         Culebra y carcelero quedan para el 2-2 en adelante.

**Arreglo del Cazador (2026-12-07, lo vio el usuario).** Con los dos perros al
jefe le faltaban las piernas: la escena pedía hasta 42 sprites y hay 32. Venía
de agrandar el perro (de 4 a 6 sprites, 2026-12-01) y de reservar el 11 y el 12
para la muerte (2026-12-06). Ahora los perros llegan de uno en uno (el segundo
cuando no queda ni el humo del primero, por el lado más lejos de Yara), el jefe
se dibuja primero y las chispas las últimas, y los sprites 11 y 12 vuelven a
los enemigos salvo mientras Yara muere. `probar_jefe` comprueba que se le ve
entero con un perro en pantalla. (Un golpe mientras silba corta la llamada y
no vienen perros; ya era así.)

**El pico del 2-1 (2026-12-07).** Cronometrado por tramos, el frame lento
juntaba la copia de los 8 patrones de Yara (2,7 ms), pintar columnas (1,3) y la
animación del agua (1 ms, un frame de cada dos: de ahí que diera 7,3 u 8,5 ms
según la pasada). Desenrolladas `vid_spat_ps` y `anima` (`video.s`): 1,8 y
0,75 ms; el recorrido queda entre 6,5 y 7,3 ms (39-44 %) y el mundo 1 también
gana (enemigos: de 8,2 a 7,0 ms). El binario crece 450 B (19.851 de 21.952).
Ojo: las variables (VARS) van justas (en el paso 4 se liberaron unos 150 B).

**Interludio 1 → 2 en el juego (2026-12-09, en el emulador).** Al caer, el
Cazador suelta la tablilla (`salida.s`, sprites 28-31, patrones 53-62 y 245+
de `W1L5.CHR`): salta, rebota donde murió, brilla y a los 48 frames Yara puede
recogerla; entonces suenan la fanfarria y la frase del 1-5. Siguen las 3
páginas (`H4`-`H6`, las pinta `menu.s` como la historia; `tools/historia.py`
las saca del arte aprobado, juntando 7 tiles de la 2.ª que difieren en 2
píxeles como mucho) y el 2-1. «Continuar» con el mundo 1 superado entra
directo al 2-1 (no hay mapa del mundo 2); al superarlo o perder la partida se
vuelve al título. Binario 21.510 de 21.952 B; `OBSIDIAN.DAT`, 107 KB.
Arreglado de paso un fallo de la misma tarde: `efectos.py` contaba la tabla de
la tablilla como del Cazador y las chispas del golpe salían como sprites
sueltos flotando (lo vio el usuario). Pruebas de jefe (ahora llega
hasta el 2-1), Yara, enemigos, menú, salida, objetos, niveles, PSRAM y río,
bien. Falta la placa.

**Espacio de código (2026-12-09).** El módulo del mundo 2 (`OVL2`, 3.258 B)
ya no va dentro del `.BIN`: ld65 escribe su imagen aparte (`obsidian.bin.ovl`,
`config/obsidiana.cfg`) y `tools/almacen.py` la mete en `OBSIDIAN.DAT` como
`W2.OVL`; `carga_modulo` la copia de la PSRAM a la ventana `$E000`. Como el
módulo depende de cada compilación, las variantes de prueba escriben su propio
`output/<variante>/OBSIDIAN.DAT` y `emu.sube_datos` lo sube en su lugar.
`OBSIDIAN.BIN`: 18.264 B (era 21.517; ~3,7 KB libres de 21.952). Probado:
menú, enemigos, recorrido del 2-1 (7,0 ms, ningún VBLANK tarde); el arranque
mide 9,5 s (pasaba ya de los 6 s).

**Trampas del mundo 2, paso 1: colmillos de piedra (2026-12-09, en el emulador).**
Letra `WW` en el mapa (dos sillares de suelo con aire encima): `tools/templo.py`
dibuja 8 metatiles (`COLM_I/D` y `ALTO4/10/16_I/D`, 24 tiles) con el arte
aprobado; `nivel.py` mete cada par en la lista del nivel como tipo 20
(`T_TRAMPA`, no es un enemigo: `aparece` lo salta). `w2_trampas` (módulo del
mundo 2, desde `act_frame`) lleva el ciclo de 158 frames con desfase por
columna: ocultos 90, puntas 20 (aviso), medio 4, fuera 40, medio 4; el estado
se lee del metatile de arriba (no se guarda). Con 10 o 16 px fuera hieren
(`jug_dano`) a quien pisa esas celdas; saltando por encima no pasa nada. 2-1:
pares en las columnas 6, 88 y 130. Medido: enemigos 41 %, recorrido 7,5 ms, ningún
VBLANK tarde; `obsidian.bin.ovl` 3.592 B de 4 KB. Quedan: losa de presión con
boca de dardos, losa que se hunde y estalactita.

**Trampas del mundo 2, paso 2: losa de presión y boca de dardos (2026-12-09,
en el emulador).** Letras `Z` (losa, a ras del suelo, aire encima) y un bloque
`BB`/`BB` (la boca: sale de una pared a su derecha, mira a la izquierda y su
fila de arriba es la de la losa menos 3; `nivel.py` lo comprueba). Cada boca va
con la losa más cercana a su izquierda (tipos 21 y 22 de la lista; hasta 4
parejas). Al pisar la losa: la boca avisa 30 frames (el ojo cambia a la paleta
f2), abre la mandíbula 14 y suelta un dardo, que es una flecha del arquero
(el mismo sprite): hiere de pie y se esquiva agachada. La losa no vuelve a
disparar hasta que Yara sale de ella. Los cambios de metatile se limitan a 6
por frame (cola de VRAM). 2-1: losa en la col 5, boca en las cols 9-10 (filas
6-7) sobre la columna de la col 11; los colmillos del principio pasan a la
col 24. Cambios de arte respecto a lo aprobado: sin el estado «medio» de los
colmillos (no cabían los tiles: quedan 3 libres) y el ojo de la boca en rojo
ladrillo (el oro de la propuesta no está en las paletas del fondo); el dardo
no tiene su sprite propio. `obsidian.bin.ovl` 3.935 de 4.096 B: para la
losa que se hunde y la estalactita hizo falta repartir el módulo (ver más abajo). Pruebas: enemigos, objetos, niveles, Yara y el recorrido del 2-1
(7,8 ms, ningún VBLANK tarde), bien.

**El módulo del mundo 2, repartido en dos (2026-12-09).** Para dar sitio a las
trampas que faltan, el código de las trampas (`src/trampas.s`, segmento
`OVL3`, `W2.OVT` en el almacén, 677 B) ya no comparte banco con el de los
enemigos (`mundo2.s`, `OVL2`, `W2.OVL`, 3.258 B de 4.096): `carga_modulo` copia
cada uno a su banco de la ventana `$E000` (`BANCO_OVL` = 8, `BANCO_TRA` = 9) y
`w2_trampas` (en la RAM, la llama `act_frame`) pone el banco de las trampas,
las lleva y vuelve a poner el de los enemigos. Cada módulo tiene ahora sitio
de sobra (3,4 KB libres en el de las trampas). `OBSIDIAN.BIN`: 18.354 B.
Probado: colmillos, losa y dardos, enemigos, objetos, niveles y el recorrido del
2-1 (8,1 ms: el 48 %, ningún VBLANK tarde).

**Trampas del mundo 2, paso 3: la losa que se hunde (2026-12-09, en el
emulador).** Letras `HH` (dos sillares con una serpiente tallada, aire encima;
debajo, agua o el vacío). Tipo 23 de la lista; hasta 4. Estados (`hunde`, en
`trampas.s`): entera; al pisarla se agrieta (el mismo dibujo en la paleta f2,
rojo ladrillo) y, a los 40 frames y en cuanto Yara se baja de ella (si se
queda, no se hunde), desaparece 150 frames (Yara cae); vuelve cuando no hay
nadie sobre sus dos columnas. Cambios respecto a lo aprobado: no baja 4-8-12-16
px (haría falta un metatile por paso y no quedan tiles) sino que desaparece
entera, sin polvo ni burbujas; tampoco hay mandíbula abierta en la boca de
dardos (se libraron tiles: quedan 6). 2-1: `HH` en la fila 9, cols 111-112
(entre el patio y la columna de la col 113). Probado el comportamiento en un
sitio alcanzable (agrietada con Yara encima, desaparece al bajarse, vuelve) y,
en el mapa real, enemigos, objetos, niveles, losa y dardos y el recorrido
(8,2 ms, ningún VBLANK tarde); la losa en su sitio del 2-1 no se ha cruzado
con un bot. Falta: la estalactita.

**Trampas del mundo 2, paso 4: la estalactita (2026-12-09, en el emulador).**
Letra `K` (cuelga de una `S`/`C` y con aire debajo). Tipo 24 de la lista; hasta 4.
Cambios respecto a lo aprobado (1x2 metatiles): es un solo metatile de 16x16
(la punta queda a 32 px del suelo, para que Yara pase de pie por debajo) y no
hay polvo ni piedrecitas. `estalactita` (trampas.s): cuelga hasta que el centro
de Yara está a menos de 20 px por debajo; tiembla 24 frames (parpadea en verde,
paleta f1); se suelta: deja el muñón (`EST_M`, la mitad de arriba) y crea un
actor `T_ESTAL` (18, un clavo de 8x16: 2 patrones, 126-127, bronce) que acelera
y da daño si toca a Yara (`choques`); al dar en el suelo pasa a `T_ESTAL2` (19)
y salta en 3 trozos 14 frames. Una sola vez por nivel. 4 tiles de fondo (quedan 2
libres). 2-1: `K` en la fila 7, col 103, junto al murciélago. Pruebas: enemigos
(42 %), objetos, niveles, losa y dardos y recorrido (8,2 ms, 0 VBLANK tarde);
caída y rotura comprobadas en un mapa de prueba (118 -> 128, trozos, fin); no
se ha cruzado en su sitio real con un bot. Con esto, las 4 trampas del mundo 2
están hechas.

**Jefe del mundo 2, paso 1: la arena (2026-12-09, en el emulador).** El arte y
el combate de la Serpiente de piedra son los de `tools/propuesta_jefe2.py`
(cabeza 32x24 con 3 poses y 3 fases de daño, 8 segmentos de cuerpo con SCALE2X,
20 sprites; acecha, embiste, se clava aturdida, Yara la hiere y se retira).
Hecho: el nivel `niveles/w2l5.txt` («TEMPLO 2-5»: 20 columnas, suelo a los lados
y una poza de 6 columnas, sin enemigos) y la entrada: tras el 2-1 el juego
normal pasa al 2-5 (no hay mapa del mundo 2) y `make JEFE2=1` va directo a él.
Carga y se ve bien. Quedan: cuadros de la Serpiente en `W2.ENE` (20 sprites:
el máximo de enemigos es 17, pero en la arena no hay otros), su IA y su vida,
la barra de vida, el fin del nivel al vencerla y la música.

**Jefe del mundo 2, paso 2: la Serpiente de piedra (2026-12-09, en el emulador).**
Letra `Q` en `w2l5.txt` (entrada 25 de la lista, `T_TRAMPA_SERP`): `serp_nace`
crea el actor `T_SERP` (20) si no está vencida. Su código va en el módulo de
las trampas (`OVL3`, ahora 2,2 KB) y se llama desde `w2_piensa`/`w2_dibuja` por
dos puentes en la RAM (`w2_serp_piensa/dibuja`, ponen el banco y lo devuelven).
Cabeza: 12 sprites de 8x8, 9 cuadros en `W2.ENE` (pose x fase de daño, de
`tools/serpiente.py`: piedra en el hierro, ojo y colmillos en el bronce,
lengua y grietas en el carmesí), copiados de golpe al búfer 18/87 al cambiar de
cuadro. Cuerpo: 7 sprites 16x16 (patrón 240 con SCALE2X) en una curva de la
poza al cuello (el sprite 30-31 es el sol: no caben 8). Ciclo (`a_est`, estados
`S_*`): acecha sobre Yara, se echa atrás abriendo la boca, embiste donde estaba
Yara, queda clavada aturdida 100 frames (sólo entonces la hiere la lanza:
`hiere`), se retira; 6 de vida, 3 fases (acecha menos cuanto más herida).
Vencida parpadea 90 frames y llama a `sal_inicia`. Barra de vida: `act_jefe`
también la cuenta y `W2L5.CHR` trae los tiles 254-255. Probado con un bot: la
vence en ~45 s y se acaba el nivel; la embestida hiere; enemigos y niveles, bien.
Cuidado: `S_CLAVADA` no puede ser 3 (= `A_HERIDO`, `choques` lo trata aparte).
Cambios sobre la propuesta: cuerpo de 7 segmentos sin banda de oro, y la
Serpiente no tiene aún música propia ni polvo del impacto. Pendiente: pulir el
arte del cuerpo, su mensaje de fin de nivel (hoy el de la selva), el
daño guardado entre vidas (sí: `j_vida`) y la placa.

**Jefe del mundo 2, paso 3: arte nuevo de la Serpiente (2026-12-09, aprobado por
el usuario, en el emulador).** La primera versión se veía robótica e infantil:
`tools/serpiente2.py` (propuesta en `tools/propuesta_serp2.py`,
`graficos/propuestas/serpiente/`) la sustituye (y borra `serpiente.py`): cabeza de
reptil con cuenca oscura y ojo amarillo, colmillos y lengua, en marrón rojizo y
naranja (cuero; bronce para ojo y colmillos; carmesí para grietas); cuerpo de
placas con púa, anillos alternos cuero/carmesí, punta de cola más pequeña y una
ola de +-3 px. Patrones 240-242 y `FL_SERPC/FL_SERPC2` en `w2ene.inc`. Para que el
cuerpo (7 sprites) no se parta, la base pasa a la col. 176 y la cabeza sólo va de
la X 32 a 130 (Yara tiene que estar a partir de la X ~14 para alcanzarla clavada).
Comprobado con un bot: la vence y acaba el nivel; enemigos, bien.

**Jefe del mundo 2, paso 4: música (2026-12-09, en el emulador).** Pista nueva
`PISTA_SERPIENTE` (5, `serpiente()` en `tools/musica.py`; WAV en
`graficos/propuestas/musica/serpiente.wav`): Mi frigio dominante, `fp` 5, bajo de
sierra filtrado que repta (Mi-Fa) con bombo, timbal y charles, golpes de pulso
espaciados con la caja y una melodía de 8 compases que se repite. `main.s` la
pone en el 2-5. Para que cupiera (431 B más) se movió el mapa de la RAM:
`YANI_MAX` $3E0 (usa 988), `MANI` $7160 y `MANI_MAX` $300 (usa 764), `MUS`
$7460 y `MUS_MAX` $7E0 (MUSICA.SND, 1.986 B). Probado: la pista 5 suena en el 2-5;
sonido, Yara, objetos y enemigos, bien. Sin margen en YANI/MANI: si crecen esas
tablas, hay que volver a repartir.

**Jefe del mundo 2, paso 5: polvo del impacto (2026-12-09, en el emulador).** Al
clavarse la cabeza (embestida), dos nubes de polvo en bronce (patrones 243-244,
SCALE2X) salen a los lados y suben 14 frames; usan los sprites 30-31 (el sol),
que en el 2-5 no se dibuja (`sol_nivel` en `main.s`). `polvo` en `trampas.s`.

**Jefe del mundo 2, paso 6: golpe pesado (2026-12-09).** Al clavarse la cabeza
suena `FX_IMPACTO` (19: ruido grave que baja, 48 frames, voz 1, prioridad 7;
antes se usaba el agudo `FX_EN_HERIDO`) y el suelo tiembla: `vid_tiembla`
(`video.s`) sacude en X la banda de juego de la tabla de scroll por línea,
+-1..5 px alternando y a menos durante 22 frames (los sprites no tiemblan).

**Jefe del mundo 2, paso 7: aparición (2026-12-09).** Con la vida entera (primera
vez o tras reaparecer sin daño), la Serpiente nace en `S_SURGE` (7): 60 frames
quieta, luego sube de la poza a 1 px por frame (la cabeza desde bajo la pantalla
hasta Y 40, el cuerpo estirándose en vertical; los segmentos bajo la base no se
dibujan y la cabeza no envuelve por abajo), con el suelo retumbando cada 8
frames, un golpe grave al empezar y otro al llegar arriba, 90 frames erguida y
pasa a `ACECHA`. En `S_SURGE` no daña (como CLAVADA o más). La música del jefe
suena desde que empieza el nivel. Si ya está herida, vuelve directa a `ACECHA`.
Para que salga *del agua*: en el 2-5 (`niv_tapa`, puesto en `main.s` antes de
`niv_carga`) `niv_columna` marca las filas 11-12 con PRIO de celda ($80 en el
atributo), así que el agua tapa a los sprites y la cabeza y el cuerpo salen de
ella con recorte exacto. Sólo se apagan a mano los sprites que caerían en la
franja de 232-239 (sin PRIO). La base del cuerpo (`s_by`) arranca a 216 y sigue
al cuello a 112 px hasta quedar en 168, así no hay segmentos flotando a medias.

**Jefe del mundo 2, paso 8: mensaje de fin de nivel (2026-12-09).** `salida.s`
leía la frase del 2-5 fuera de la tabla (índice 9 de `t_ini`, que sólo tenía 6
frases). Ahora hay 10 entradas: 2-2 a 2-4 vacías (aún no existen) y la del 2-5,
«LA SERPIENTE CAYO. EL CAMINO SIGUE» (cabe en las 40 columnas). Comprobado con el
bot que vence al jefe: la frase sale centrada con la fanfarria.

**Sonidos del Cazador y dificultad del 1-4 (2026-12-09, a petición del usuario).**
- `FX_SILBIDO` (20): triángulo agudo (C7) que sube 8 semitonos en 44 frames; lo
  usa el Cazador al silbar (antes `FX_PERRO`, que sigue siendo el ladrido).
- `FX_GOLPE` (21): ruido que cae de $2400, 16 frames, voz 1: al herirse el
  Cazador (y la Serpiente) y cuando el Cazador se estrella; el chillido
  `FX_EN_HERIDO` queda para soldados, perros y arqueros.
- `snd_play` ya no usa `A * 13` en 8 bits (con 20 o más efectos se salía de
  la página): suma 13 en 16 bits a `m_p` y copia la fila a `s_row`.
- 1-4: de 7 a 14 enemigos (perro col 15, soldado 56 al final de la isla,
  arqueros 95/119/157, soldado 106, perro 150).

**`LS_COUNT` en la tabla de scroll por línea (2026-12-09, núcleo 3.8; a probar en la placa).**
`franja` y la puesta a cero de `vid_init` escriben cada franja con una escritura
(`LS_COUNT` = N líneas por `LS_HI`, `$D828`) y lo dejan en 1 para el agua, que va
línea a línea. Medido en el emulador en el 2-1 (corriendo a la derecha): volcado
máximo en el VBLANK 1.102 -> 607 µs (de 1.430), frame máximo 7.596 -> 7.094 µs, código
32 B más corto (19.439 -> 19.407); el mundo 1 no cambia (483 µs, sin tabla). La
imagen del 2-1 (cielo, nubes, montaña, suelo, agua) es la misma. Riesgo en la placa:
tras la última franja se reescribe `LS_LINE` (agua) enseguida; el manual dice que
el núcleo guarda 4 escrituras en cola, pero hay que mirar que el agua y el suelo
no salgan corridos. No se usó la ROM API (`vc_line_scroll_run`): el juego escribe
los registros directamente.

**Yara y enemigos del mundo 1 pasan a ser fuente (2026-12-10).** Lo que antes generaban
tools/piernas.py, trepar.py, agachar.py, soldado.py y perro.py se copió a `gfx/yara/{piernas,
trepar,agachar}.txt` y `gfx/enemigos/{soldado,soldado_frames,perro,perro_frames}.txt`; el
Makefile ya no ejecuta esos scripts y el DAT sale idéntico (mismo SHA-1). Se editan en el editor.

**Retoques a mano (2026-12-10).** `tools/exportar_objetos.py` vuelca los cuadros de ARQ, POR,
CAR, MUR, PIR y CUL (los que dibujan scripts) a `gfx/objetos/*.txt`; el editor los abre y
`tools/retoques.py` (llamado desde `w2ene.py`) los aplica al compilar. Comprobado: con los
archivos exportados sin tocar, el DAT sale idéntico (mismos SHA-1); con un píxel cambiado en
ARQ cambia W2.ENE y al devolverlo vuelve igual. Los colores por baldosa siguen siendo del
script; el editor los muestra como el juego (las líneas `#=` del exportador). Falta lo mismo para Yara (ya editable por piezas), la Serpiente y el Cazador.

**Assets ordenados (2026-12-10).** `gfx/` en carpetas (ver `gfx/LEEME.md`): `paletas.txt`,
`fondo/` (tiles, metatiles), `yara/` (animaciones, partes, frames), `enemigos/` (piezas,
frames) y `objetos/`. Lo que no usa nadie se borra (queda en git): `archivo/` se eliminó,
y de Yara el pelo suelto, la melena y las animaciones _V2.
`graficos/` en `personajes/` (galería), `propuestas/` (una carpeta por tema, sin el prefijo
`propuesta_`) y `juego/` (salto, templo, trenza). Se actualizaron todas las rutas (Makefile,
tools, README, este plan) y el editor lista las subcarpetas. Comprobado: tras borrar
`build/` y `output/sd`, `make` y `make REAL=1` dan los mismos SHA-1 que antes (83
archivos). Los `niveles/` (wNlM.txt) y los scripts de `tools/` siguen donde estaban.

**Editor de sprites (2026-12-10).** `python tools/editor_sprites.py` abre en el navegador
(localhost:8765) un editor de los dibujos de `gfx/*.txt` (tiles.txt: bloques b/s/y;
enemigos.txt, yara_partes.txt, animaciones.txt: bloques `parte`): píxel a píxel, 4 colores
con las paletas de `paletas.txt` (se pueden editar y guardar), línea, rectángulo, relleno,
selección rectangular con copiar/cortar/pegar/sellar, girar, voltear, mover, deshacer,
vista ×1/×3/volteada, PNG, bloques nuevos/duplicados/redimensionados. Guarda sobre el
mismo texto sin tocar lo que no entiende (comprobado byte a byte con
`node tools/editor/probar_formato.js`) y deja `.bak`. No edita lo que genera código Python
(arquero, soldados nuevos...): para eso se edita el script.

**Arquero de rodillas, piernas (2026-12-10).** El pie de la pierna arrodillada se salía
por la izquierda de los 16 px y la espinilla acostada parecía el zapato; las botas eran de
hierro (la última fila de sprites usa esa paleta). Ahora: espinillas más cortas (`esp=6.2`
en `carcelero.piernas`), pierna lejana con la rodilla adelantada (`RODILLA` en
`arquero2.py`), botas de cuero (`greba="l"`), y retoques a mano del pie delantero (un píxel
fuera, 2 filas más abajo, caña acortada). Aprobado por el usuario con ampliaciones.

**Enemigos que entran por los lados (2026-12-10).** Soldados y perros «aparecían» a la
vista, sobre todo tras perder una vida: la cámara salta al altar y `aparece` despertaba
de golpe a todos los de la ventana (-32..352). Ahora, salvo en el primer fotograma de un
nivel (`a_ini`, con el fundido), sólo despierta a los que están en las franjas fuera de la
pantalla (x - cam < -16 o >= 320). Los que quedan sobre la pantalla al reaparecer esperan
a que la cámara los deje fuera y entonces salen por el lado. Medido en 1-1 yendo a la
derecha: todos nacen a x >= 329. No probado: la muerte (el fantasma no muere). Lo de salir
de detrás de arbustos queda como idea (haría falta un tile en primer plano).

**Agua del mundo 2 sin «panales» (2026-12-10).** El usuario vio en la placa el agua de
los niveles (la de las losas y sillares hundidos, y la de la franja de abajo) como
celdas de abeja: las olas eran arcos con sombras en diagonal (`templo.cresta`) y,
repetidos en filas y columnas, formaban una trama hexagonal. Ahora son rayas de 3 px
con un punto de sombra debajo, sin diagonales; el tile del mapa también (`menu2.py`).
En el emulador se ven rayas sueltas. Las juntas de los sillares bajo el agua siguen
viéndose como finas líneas verticales cada 16 px; si molestan, aclarar la junta en
`hundido`. A ver en la placa.

**Agua del mapa del mundo 2 (2026-12-09, a ver en la placa).** El usuario la vio
«como panales de abeja» al moverse: eran tres tiles distintos (AGUA0, AGUA1, BRILLO,
en damero) que se enrollaban cada uno sobre sí mismo al desplazarse, y en los bordes
de los tiles quedaban costuras. Ahora es un solo tile (AGUA0, periódico cada 8 px) y
el movimiento es continuo (`tools/menu2.py`; 77 tiles, `OBSIDIAN.DAT` 153.731 B). Si
el agua de los niveles del mundo 2 (`W2Ln.AN1`) también se ve así, tiene el mismo
problema y habría que rehacerla igual.

**Mapa del mundo 2 e interludio 2 → 3 (2026-12-09, a revisar en la placa).**
- Mapa: `tools/menu2.py` (a partir de `propuesta_mapa2.py`, pero con tiles: 79)
  escribe `MENU2.CHR`, `MAPA2.PAN`, `MAPA2.AN1` (el agua se desliza) y
  `build/menu2.inc` (nodos, nombres «LA ORILLA, LOS CANALES, LAS GALERIAS, LA MESETA,
  LA SERPIENTE» y las 58 celdas del camino). `menu.s` (`mapa`) sirve a los dos
  mundos según `mundo` (`m_w2`, `m_prog` = niveles del mundo superados). El 2-1 se
  entra caminando y sin mapa; al superarlo, mapa → nivel → mapa hasta el 2-5. Se
  elige el nivel con el mapa, y continuar abre el mapa en el último abierto.
- Interludio 2 → 3 (`historia.py`, `interludio2`, páginas H7-H9): la señal, el
  volcán y el General, tras vencer a la Serpiente; después, al título (aún no hay
  mundo 3). Sólo late un color por página (jade, lava, luz de la lava; las
  antorchas y las chispas, 4 fases: la propuesta tenía 16 y 12) y las chispas van
  con un solo grupo de tiles.
- `OBSIDIAN.DAT` sube a 154 KB: el arranque tarda más y `probar_menu.py`, que no
  espera a que termine, falla si se lanza sin pausa tras `Y.carga` (36 OK con 3 s
  de pausa). Habría que esperar al título en `yara_dbg.carga`.
- Probado en el emulador: continuar con progreso 6 → mapa del mundo 2 con el 2-2
  elegido; superar el 2-2 (Yara fantasma) → mapa con el 2-3 abierto y el camino
  dibujado; interludio 2 → 3 por separado (tres páginas). Sin probar: el camino
  entero 2-1 → 2-5 → interludio, y la placa.

**Mundo 2, nivel 2-4: diseño (2026-12-09, a revisar).**
`niveles/w2l4.txt`, 150 columnas, «las cámaras de la meseta»: 0-32 antecámara con
colmillos y carcelero (col 20); 33-62 meseta una fila más alta (losa Z col 38,
portador col 50, colmillos col 56); 63-74 descenso; 75-95 canal de cinco losas que
se hunden y una culebra (col 85); 96-149 sala final con colmillos, arquero en la
cornisa (col 108), murciélago (col 135) y la puerta (E). Compila y se recorre con
Yara fantasma (capturas bien); sin comprobar con física real. `make REAL=1 NIV=4`.
Sin boca de dardos ni estalactita (las filas 0-5 no se ven: no cabían sobre la
meseta). Los niveles 2-1 a 2-5 ya existen; falta enlazarlos en el juego normal.

**Mundo 2, nivel 2-3: diseño (2026-12-09, a revisar).**
`niveles/w2l3.txt`, 150 columnas, «las galerías altas»: 0-30 losa de presión (Z, col 2)
y boca de dardos (BB) sobre un pilar de 3, portador de antorcha (col 18); 31-48 canal
de cuatro losas que se hunden con dos pirañas (cols 40 y 46); 49-110 sala con
estalactita (col 56), plataforma con arquero (col 67), colmillos y un murciélago bajo
una cornisa (col 95); 111-127 piedras sueltas; 128-149 última sala y puerta (E).
Compila y se recorre con Yara fantasma (capturas bien); sin comprobar con física
real. Se juega con `make REAL=1 NIV=3`. Aún sin enlazar en el juego normal.

**Mundo 2, nivel 2-2: diseño (2026-12-09, a revisar por el usuario).**
`niveles/w2l2.txt`, 140 columnas, «los canales y calabozos»: 0-24 antecámara
(colmillos, carcelero en la col 21, jade, fruta); 25-45 canal con cinco losas que
se hunden (HH, huecos de 2 columnas) y una culebra de agua (col 42); 46-70 sala con
altar, estalactita (K, col 58), colmillos y otro carcelero (col 66); 71-87 segundo
canal de piedras sueltas (3 columnas, huecos de 2, a una fila más alta que el
suelo) con otra culebra (col 86); 88-139 la gran sala con colmillos, el tercer
carcelero (col 110), un altar y la puerta de salida (E, cols 128-130). 5 jades,
2 frutas, 2 altares. Sin la losa de presión y la boca de dardos (para el 2-3 o el
2-4). Compila (las reglas de `nivel.py`: carceleros a 28 columnas o más, culebras a
20 o más) y se recorre con Yara fantasma (capturas bien: terreno, carceleros,
colmillos, estalactita, culebras). Saltos: huecos de 2 columnas (32 px) y subidas
de 1 fila (alcance ~65 px y 49 px de altura). **Sin comprobar con física real:** el
robot de pruebas no esquiva (los colmillos y el látigo lo matan), así que no pasó
del 1.er canal ni vale como prueba; falta jugarlo. Para jugarlo en el emulador
o la placa: `make REAL=1 NIV=2` (`NIV=n` = directa al 2-n; el juego normal aún no
llega al 2-2: pasa del 2-1 al 2-5 y `N_NIV_W2` ya cuenta 3 niveles). El
`OBSIDIAN.DAT` normal crece a 125 KB por incluir el 2-2.

**48 sprites (2026-12-08).** Hardware, monitor v3.8.0 y emulador pasan de 32 a
48 sprites; el juego, que sólo usa 0-31, sigue igual. Usarlos (más enemigos a
la vez, los dos perros juntos) está sin decidir.

Cada fase termina con una prueba en el emulador y la luz verde del usuario.

## 8. Por decidir o comprobar

### Para revisar (anotado el 2026-12-09, a pedido del usuario)

Lo que el usuario revisará él mismo, en la placa, de lo hecho el 2026-12-09:
- **Jefe del mundo 2 (2-5):** la aparición saliendo del agua (recorte con PRIO
  de celda), el retumbar del suelo y el golpe grave al clavarse, el polvo, la
  música `PISTA_SERPIENTE`, y que el combate se sienta justo (6 de vida, 3
  fases). El suelo tiembla pero Yara y la Serpiente no (sólo el fondo).
- **Guardado del mundo 2:** `gana` (main.s) guarda progreso 6 al superar el
  2-1 y 7 al vencer a la Serpiente; «Continuar» va al 2-1 o, con el 2-1 hecho,
  al 2-5. Sin probar ni en el emulador (hay que pasar el mundo 1 entero).
- **Cazador:** el silbido nuevo (`FX_SILBIDO`, tono que sube; ¿suena a silbato
  de perros?) y el golpe (`FX_GOLPE`) al herirlo.
- **1-4 (el río):** ahora 14 enemigos (eran 7); sin jugarlo: puede quedar
  demasiado difícil, o seguir fácil. Los huecos entre troncos (3 columnas =
  48 px) ya están cerca del alcance del salto (~65 px): no se ensancharon.
- **`snd_play`** ahora suma 13 en 16 bits y copia la fila a `s_row` (con 20+
  efectos `A * 13` se salía de la página): si algún efecto suena mal, mirar ahí.
- **Copiar a la SD de la placa:** el monitor no deja escribir archivos de más
  de 65.535 B (el `OBSIDIAN.DAT` pesa ~120 KB), así que no se puede por el
  puerto serie: hay que sacar la SD y copiar `OBSIDIAN.BIN` y `OBSIDIAN.DAT`
  (`output/copiar_a_sd/`) a `micr6502/obsid/` con un lector.
- **`probar_jefe.py` es intermitente:** «apunta de lejos y embiste de cerca»
  falla a veces por los tiempos de su robot (ya había fallado antes, y pasó
  igual con el código anterior a los sonidos nuevos).
- Pendientes del mundo 2: 2-2 a 2-4 (el carcelero y la culebra ya existen en
  `mundo2.s`, sin nivel que los use), mapa del mundo 2, interludio 2 → 3, una
  música propia para la aparición de la Serpiente (en `MUS` quedan ~30 B: habría
  que mover más RAM), arranque lento (9,5 s), los 48 sprites y el sprite propio
  del dardo.

- **Controles:** con dos botones desde el 2026-12-01 (§1). Falta probarlos en
  la placa.
- **Scroll vertical:** el mapa envuelve cada 32 filas y el HUD necesita filas
  fijas. Opciones: HUD con sprites, o niveles algo más altos (hasta 30 filas)
  sin anillo vertical. De momento, alto fijo y secciones unidas por puertas.
- **Parallax (probado y quitado del 1-1, 2026-11-29):** girar el contenido de
  los patrones del muro lejano (se repite cada 16 px) a 3/4 de la cámara
  funcionaba, pero al jugarlo el dibujo parecía «hervir» en vez de deslizarse
  y los troncos lejanos (uno cada 96 px, no se pueden girar) se quedaban
  quietos junto a un muro que se movía. Además llenaba el VBLANK.
  **Para otro mundo** (río o templo, fase 8): parallax por bandas. Pantalla
  en tres franjas: HUD fijo arriba; en medio, sólo paisaje (copa, troncos
  lejanos, muro) dibujado una vez en las 64 columnas con un dibujo que se
  repita cada 512 px, con su propio scroll más lento; abajo, el juego. Cuesta
  un registro por frame, pero la zona de juego baja a 7-8 filas de metatile
  y los árboles de primer plano no pueden cruzar la línea de corte. El truco
  de los patrones sólo vale para dibujos anchos y suaves sin nada delante
  (cielo, agua).
  Lo ideal sería una segunda capa de fondo en la placa, pero su BSRAM ya está
  llena (ver la documentación de `fpga-6502-16k`).
  **Prueba técnica del mundo 2 (2026-12-06, `pruebas/parallax.s`, `make
  parallax`, `tools/probar_parallax.py`):** franjas de parallax con la IRQ de
  línea (monitor v3.6+, vector en `$077E`) y agua que ondula con la tabla de
  scroll **Y** por línea, sin tocar la X. HUD en la banda superior; lejos
  (líneas 24-87) a 1/4 con `$D804`; la IRQ de la línea 87 pone el medio (1/2)
  y la de la 135, el juego (1/1); el agua es la banda inferior (192-239, X =
  cámara) y la segunda IRQ escribe sus 48 entradas Y (onda de 0-3 px), que aún
  no se han dibujado. Medido en el emulador: VBLANK 27 µs (sólo 3 registros);
  la onda, 288 µs dentro de la IRQ (acaba mucho antes de la línea 192); las
  franjas se corren 10/21/42 px (1/4, 1/2, 1). Escribir las 48 líneas en el
  VBLANK costaba 402 µs: por eso va en la IRQ.
  - La línea de la IRQ (la 87 y la 135) sale ya con el valor nuevo (en la
    placa, según el manual, cambia a mitad de línea): esa línea del dibujo
    tiene que ser lisa (un color o vacía) para que no se vea el corte.
  - La IRQ no puede usar el timer si el programa lo está leyendo (el latch es
    uno): en el juego, el medidor `DEPURA` y la IRQ no deben medir a la vez.
  - Falta probarlo en la placa (`PARALLAX.BIN`: A o B vuelve al monitor).
  - **Segunda versión (2026-12-07), aprobada:** el agua con rayas que
    subían y bajaban (tabla Y) no parecía agua. Ahora todo va con la tabla de
    scroll **X** por línea (`LS_CTRL = 1`) y sin IRQ: tras el VBLANK se
    escriben las líneas 24-239 de arriba abajo (lejos cam/4, medio cam/2,
    juego cam, desenrollado; agua cam + onda de -2..+2 px por línea, que
    tiembla de lado). Los cortes caen en la línea exacta, sin línea lisa.
    El agua tiene dibujo propio: una fila de superficie con cresta clara y
    tres tiles hondos alternados (olas y destellos) en la paleta del agua.
    Medido en el emulador: 879 µs por frame (cabe en el VBLANK de 1.430 µs,
    aunque no hace falta: va por delante del haz); franjas 10/20/40 px.
    En el juego, ese coste sale del frame: si aprieta, el agua puede
    escribirse cada 2 frames o con menos líneas distintas.
- **Versión normal sin medidor:** el medidor de tiempos (VBL y CPU en el HUD)
  y su medición sólo existen en las variantes de prueba (`DEPURA`); las
  pruebas las cargan. Libera ~110 bytes.
- **Velocidad de la SD:** medir cuánto tarda en cargar un mundo (objetivo < 1 s).
- **Fila 0 del mapa:** el manual dice que se ve corrida; no se usa (margen).
- **Emulador:** confirmar que reproduce el monitor v2.9.0 y la pila en `$0660`.

## 9. Estado (2026-11-28)

- **Fase 1:** plan aprobado.
- **Fase 2 (motor base):** hecha y probada en el emulador; falta la placa real.
  Binario: 3.009 B. `make prueba` ejecuta `tools/probar_motor.py` (20 pruebas).
  - Módulos: `main.s`, `video.s` y `input.s` (adaptados de DeathCanyon),
    `hud.s`, `data.s`; gráficos en `gfx/fondo/tiles.txt` → `tools/gfx.py` (admite
    bloques de AxH tiles).
  - Pantalla: HUD en las filas 1-2 (banda superior quieta en 0,0) y juego en
    las filas 3-28 con scroll X; el mapa da la vuelta a los 512 px.
  - Yara: 8 sprites 2×4 con espejo y una paleta de sprite por franja
    (cabeza s0, cuerpo s1, piernas s2). Frames: quieta, correr ×4 (los de paso
    suben 1 px) y salto; comparten la cabeza y combinan brazos y piernas
    (24 patrones en total). En esta fase FIRE sólo muestra el frame de salto.
  - Arte: `gfx/paletas.txt` (fuente única de las paletas) y `gfx/fondo/tiles.txt`
    con bloques, `p=` para la vista previa y líneas `f` de frames.
    `tools/gfx.py` genera `GFX_TABLA`, `PAL_TABLA` y `FRAME_TABLA` y la vista
    `output/vista.png`. Escena de prueba: selva de noche con niebla, árboles
    lejanos, muro de follaje, sotobosque oscuro, árboles grandes, lianas,
    matas y ruinas, pintada con una tabla de rectángulos.
  - Tiempos medidos con el contador de µs del timer (latch en `$C03C`) y
    mostrados en el HUD en hex: volcado del VBLANK ~95-200 µs (objetivo
    1.274 µs) y frame completo ~1.150 µs (7 % de 16,7 ms).
  - Pulsador A = `J_BOT_A` (no es FIRE), B = pausa, A + B = salir (reinicio con BOOT.INI, desde el 2026-11-30).
  - El pulsador A pone a cero los máximos medidos (sólo en esta fase).
- **Fase 3 (nivel y scroll):** hecha y probada en el emulador; falta la placa
  real. Binario: 4.685 B. `make prueba` ejecuta además `tools/probar_nivel.py`
  (16 pruebas, 36 en total).
  - Metatiles en `gfx/fondo/metatiles.txt` (4 tiles, una paleta por tile y
    propiedades S/A/M/L). Niveles en ASCII en `niveles/*.txt`;
    `tools/nivel.py` decora solo el aire (copa, selva lejana, muro) y genera
    `build/nivel.inc` y `output/niveles/W1L1.LVL` (mismo formato que irá en
    la SD). `level.s` lo copia a la RAM (`NIVEL` y tablas `MTT_*`).
  - Anillo: la columna de nivel c va a las columnas de tile (2c) & 63 y
    (2c+1) & 63; siempre están bien las columnas k-4 .. k+24 de la cámara, así
    que se escribe sin esperar al VBLANK (`vid_col`).
  - Cámara con zona muerta de 120 a 184 px y límites del nivel.
  - Medido: el frame que dibuja una columna nueva usa ~2.970 µs (17 %). Si
    hiciera falta, `vid_col` se puede desenrollar.
  - Sin física: Yara camina a 2 px por frame sobre la fila de inicio (pasa
    por encima de los pozos).
- **Fase 4 (Yara):** hecha y probada en el emulador; falta la placa real.
  Binario: 6.988 B. `make prueba` compila además la variante `FANTASMA=1`
  (sin paredes ni gravedad, para que `probar_nivel.py` recorra el nivel) y
  ejecuta `tools/probar_yara.py` (25 pruebas, 60 en total).
  - `player.s`: posición X 16.8, Y 8.8, velocidades 8.8 con signo; colisión
    por ejes contra las propiedades de los metatiles (caja x+3..x+12,
    y+2..y+31). Valores en la cabecera del módulo: salto de 49 px (18 px
    soltando ARRIBA), 1,75 px/frame corriendo, coyote y salto en cola de
    6 frames.
  - Estados: normal, trepar (lianas, se suelta con izq./der.), golpe (con la
    punta de la lanza en sprites 8-9), lanzar, rodar (3 px/frame, caja baja).
  - Lanza: vuela a 5 px/frame, se clava 4 px en lo sólido, hace de
    plataforma de un solo sentido y vuelve sola a los 8 s, al pasar de
    220 px o con ABAJO + FIRE.
  - `anim.s`: caché de 47 patrones (752 B en `ANI`) y doble búfer en los
    patrones de sprite 0-7 / 8-15. 12 frames. La caché viene de los
    bloques `y` de `gfx/fondo/tiles.txt` (irá en `YARA.ANI`).
  - Nivel 1-1: pilar de ruinas de 4 bloques (col 44) más alto que el salto:
    se pasa clavando la lanza.
  - Controles provisionales: ARRIBA salta, FIRE golpea, ABAJO + FIRE lanza,
    pulsador A o ABAJO corriendo rueda. **Por confirmar en la placa.**
  - Medido: peor frame jugando ~4.900 µs (29 %). Al caer en un pozo se
    reaparece al principio (la fase 5 pondrá vidas) y la cámara redibuja la
    ventana entera en un frame (~33 ms); ese frame no cuenta en el máximo.
  - Pendiente visual: la lanza clavada queda detrás de los pies de Yara
    (los sprites de menor índice se ven delante).
- **Yara nueva en el juego (2026-11-28):** 27 frames (reposo 4, caminar 8,
  correr 8, salto, caída, golpe 2, rodar 2, trepar), 146 patrones = 2.336 B de
  caché. Cadena: `tools/piernas.py` -> `gfx/yara/animaciones.txt` +
  `gfx/yara/partes.txt` -> `gfx/yara/frames.txt` -> `tools/yara_ani.py` ->
  `build/yara.txt` (bloques `y` y líneas `f`) -> `tools/gfx.py`. Todo lo hace
  `make`. Una sola paleta de sprite (s0); s1 y s2 quedan libres para enemigos.
  Caminar por debajo de 1 px/frame, correr desde ahí (conserva la fase del
  paso). `frame_tabla` se recorre con puntero de 16 bits (`anim_dir`).
  Binario: 8.801 B. 60 pruebas OK.
  - Pendiente: lanza en la mano como sprite (vertical en reposo), herida y
    muerte; pulir golpe, rodar y trepar.
- **Fase 5 (enemigos):** hecha y probada en el emulador; falta la placa
  real. Binario: 11.871 B. `make prueba`: 79 pruebas (19 en
  `tools/probar_enemigos.py`).
  - `actors.s`: 8 casillas; los enemigos del nivel (letras `s`, `p`, `a` en
    el ASCII, formato .LVL versión 2) aparecen cuando la cámara se acerca y
    vuelven a la lista al alejarse; los muertos no vuelven hasta el fin de
    partida. Soldado (patrulla, persigue, estocada con 12 px de alcance,
    2 de vida), perro (corre y salta, 1), arquero (apunta y dispara flechas
    horizontales, 1). Humo al morir.
  - Combate: la estocada (26 px con lanza, 18 con cuchillo) y la lanza en
    vuelo hieren; el enemigo herido retrocede y parpadea 16 frames.
  - Yara: 4 corazones, 3 vidas, 90 frames de invulnerabilidad con parpadeo y
    retroceso; sin corazones salta hacia arriba, cae y pierde una vida; un
    pozo también. Sin vidas, partida nueva. HUD con corazones y vidas reales.
  - Arte de enemigos con piezas (`gfx/enemigos/piezas.txt`, piernas del esqueleto)
    -> `tools/enemigos.py` -> patrones fijos 18-55 (quedan 56-63 libres) y
    tabla `EN_FRAMES` ($FF = tile vacío, no gasta sprite). Paletas s1
    (bronce) y s2 (perro y humo).
  - Zero page ampliada a `$28-$EF` (comprobar con la ROM API en la fase 6).
  - Medido: peor frame ~5,9 ms (35 %) con columnas nuevas y enemigos.
  - Pendiente: frames de herida y muerte propios de Yara (usa el de caída),
    arte de enemigos más trabajado, jefe del mundo 1 (fase 7) y límite de
    enemigos por línea en el diseño de niveles.
- **Variantes de prueba:** `FANTASMA=1` (atraviesa todo, no muere) para la
  cámara y los enemigos lejanos; `SIN_ENEMIGOS=1` para las pruebas de
  movimiento de Yara. `make prueba` compila las dos.
- **SD del emulador:** el `LOAD` del monitor lee unos 4 KB/s (8,8 KB en
  ~2,2 s). Las pruebas esperan a que el PC salga de la ROM
  (`emu.espera_programa`). Tenerlo en cuenta al cargar mundos (fase 6).
- **En la placa:** copiar `output/sd/` (sin `PRUEBA.LVL`) a una carpeta de
  la SD, por ejemplo `/OBSIDIAN`, entrar en ella (`CD OBSIDIAN`) y cargar
  `OBSIDIAN.BIN` en `$0800`. Medir allí el tiempo de carga.
- **Monitor v3.2.0 (2026-11-29):** FAT16/FAT32 con carpetas (`CD`, `MKDIR`,
  `fat_readdir`). El emulador ya lee FAT y las 109 pruebas pasan con su ROM por
  defecto. Página cero: el monitor usa `$02-$27` y la ROM API `$F0-$F7` para
  parámetros; el juego usa `$28-$EF`, sin choque. En la fase 6, cargar los
  mundos con la ROM API de la v3 (los nombres `mfs_*` siguen en la tabla).
  `tools/emu.py` acepta `EMU_ROM` para probar con otra ROM.
- **Grabar el sonido:** arrancar el emulador con `EMU_WAV=ruta.wav`. Si se
  cierra a la fuerza, la cabecera queda con tamaño 0 y hay que corregirla.
- **Observado:** el `/run` del emulador guarda el archivo como `OBSIDIAN.BI`
  (recorta la extensión). Revisar en la fase 6 cómo nombra los archivos de
  datos.

## OAM sombra (2026-12-05, placa con 16 sprites por línea)

`spr_prepara` pasa `spr_*` a la OAM sombra (`$D900-$D99F`) y escribe `$D81D`; el
vídeo la copia entera al OAM al empezar el VBLANK. Se quitaron la caché del OAM
(`c_*`) y la cola de OAM (`oq_*`) y su volcado de `vid_flush`.
Medido con `probar_motor` (compilación PRUEBA): volcado del VBLANK 591 µs
(1.994 ciclos) → 401 µs (1.353); frame completo 7.886 µs → 7.606 µs; código
−133 B; variables −384 B. Disponible y sin usar: 16 sprites por línea (el límite
de enemigos por línea podría subir) y la tabla de scroll por línea
(`$D819-$D81C`: ondas del agua del 1-4, calor del fuego, más franjas de parallax).

### La muerte de Yara (2026-12-05)

Tras el dibujo de herida (20 frames) hay dos muertes (`y_mvar`): **C** (se apoya en
la lanza, se arrodilla y se derrumba sobre ella) cuando le quedan vidas, y **A** (cae
hacia delante y queda tendida) cuando pierde la última (pedido por el usuario el
2026-12-07; antes salían al azar). Salen de `tools/morir.py` (esqueleto
completo: pelvis, torso, cabeza, trenza, brazos, piernas y lanza, apoyado en el
suelo; con la trenza y el bikini como en el juego) y `tools/muerte.py` los
cuantiza a baldosas de 8x8 y escribe `MUERTE.ANI` (2.668 B, 119 patrones, 12
frames) y `build/muerte.inc`.
- Cada frame es una lista de hasta 13 sprites sueltos (0-12) con su propio
  desplazamiento, patrón y paleta (cuerpo, pelo o lanza), no la rejilla de 2x4:
  los tumbados miden 36 px de ancho. Los enemigos empiezan ahora en el sprite 13
  (`SLOT0`).
- (Hasta la fase PSRAM P3; desde entonces sus patrones están en la PSRAM y sus tablas
  en `MANI`.) Al empezar la muerte (pasados los 20 frames de herida) `MUERTE.ANI` se lee de la
  SD en ANI, encima de la caché de Yara, que no hace falta mientras muere; al
  reaparecer o acabar la partida (`pierde_vida`) se vuelve a leer `YARA.ANI`. (Se probó
  en CARGA, al empezar el nivel, sin pausas, pero los datos de las fases de las llamas
  (`nivel.py`) van en los huecos de CARGA y se estropeaban; 2.668 B más no caben ahí.)
  `muerte_dibuja` (`player.s`) copia los patrones del frame al búfer de VRAM que no se
  ve (patrones 0-12 o 232-244) y escribe la OAM sombra.
- Para el código: el mapa del nivel baja a 192 columnas y NIVEL y CARGA suben `$140`
  (el código llega hasta `$423F`). Se quitaron los frames MUERE1-3.

### Sin arrays de sprites (2026-12-05)

La lógica ya no tiene `spr_x/xh/y/t/f` (160 B de variables): escribe directo en la
OAM sombra legible (`OAM_X/Y/T/F + 5·n`; el índice sale de la tabla `x5` de
`video.s`; el bit 8 de X va en FLAGS con `SPR_X8`). `spr_prepara` quedó en un
`sta OAM_COMMIT`. Medido con `make prueba`: frame completo 7.606 µs → 7.204 µs (43 %),
volcado del VBLANK 399 µs. Variables: 641 B (quedan unos 320 B). El código creció
unos 80 B (los accesos con `Y` y saltos largos), así que el límite del código sube a
`$40FF` y el búfer CARGA pasa a `$4100-$4FFF` (3.840 B; lo mayor, W1S.CHR, 3.656 B).

## Fundidos con el hardware nuevo (2026-12-05)

`FADE` (`$D825`, nivel 0-15, bit 4 = a blanco; el core lo aplica al empezar el VBLANK
siguiente). Todo en `video.s`, con un paso por `vid_flush`:

- `vid_fade` (A = nivel, X = frames por paso, Y = 1: al llegar vuelve a 0), la máquina de
  estados `fade_tick` (variables `fd_*` en bss) y `vid_fundido` / `vid_negro`, que esperan
  el fundido siguiendo la música. De un color al otro se pasa siempre por 0.
- `vid_fade_ini` en el arranque: negro, y cada pantalla se hace a oscuras.
- Título, mapa e historia: a negro antes de borrar la VRAM (`pantalla`) y a la vista con la
  pantalla hecha. Al salir de cada una, a negro. ~0,5 s a cada lado (2 frames por paso).
- Niveles: el mapa se apaga, la carga (SD) se hace a oscuras y el nivel sale del negro; al
  superarlo o al acabarse la partida, a negro. «CARGANDO» sigue dibujándose pero ya no se ve.
- El Cazador vencido: destello blanco (`$1F`, 1 frame por paso: sube y vuelve).
- Código: hasta `$42BF` (+$80 por los fundidos y las variantes de prueba); NIVEL
  en `$51C0`, mapa de 182 columnas como mucho (los niveles del mundo 1 miden 180).
- Pruebas: `Y.vista()` espera a que no haya fundido; `al_nivel`, probar_menu, probar_carga y
  probar_jefe esperan los fundidos. La carga del nivel se cuenta desde que se apaga la pantalla.

### Corazones rojos en el mundo 3 (2026-12-15)
Con la paleta 2 (bronce) salían marrones. `hud.s` los pinta con `PAL_ROJA` = 6 en el
mundo 3 (marcador `PAL_COR` en la tabla del HUD): el 3-1 ya tenía `fuego` en la 6; el
3-2 gana `rojo` como 7.ª paleta (`forjas.py`) y el 3-3 también (`murallas.py`, 'lejos'
pasa a la 7). Los demás mundos, como antes.

### Mapa del mundo 3, «Volcán» (2026-12-16)
Arte aprobado con la propuesta `tools/propuesta_mapa3.py` (`graficos/propuestas/mundo3`),
pasado a tiles con `tools/menu3.py` (65 tiles): mar de lava (tile único que se desliza,
16 frames por fase: despacio), islas de basalto, volcán de 6 filas con cráter, vetas y
humo, camino de bronce, nodos con llama y la sala de la máscara (3x3). Niveles: 3-1 LA
CANTERA, 3-2 LA FORJA, 3-3 LAS MURALLAS, 3-4 LA COLADA, 3-5 LA MASCARA.
- Los mapas de los mundos 2 y 3 comparten código: sus tablas (nodos, nombres, tiles de
  los nodos y celdas de cada tramo) van en `MAP2.TAB`/`MAP3.TAB` (`tools/mapa_tab.py`)
  y `carga_tab` las copia a `NIVEL` al abrir el mapa (`MB_*` en `menu.s`); los archivos
  se eligen cambiando el dígito por `mundo` (`MENUm.CHR`, `MAPAm.PAN`, `MAPAm.AN1`).
  Se quitó `menu2.inc` del código (ahora sólo un comentario).
- `main.s`: tras el interludio 2→3 (o al continuar con progreso ≥ 10) se pasa por el
  mapa; el 3-5 superado vuelve al título. Desde el 3-1 no se vuelve al mapa del 2.
- Probado en el emulador: progreso 11 → mapa del 3 con el 3-1 superado, el 3-2 abierto y
  elegido; izquierda/derecha entre nodos, derecha bloqueada ante el 3-3 cerrado y FIRE
  entra al 3-2; el mapa del 2 (progreso 8) sigue igual. Sin probar: el camino que se
  dibuja al superar un nivel y la lava en movimiento (no se vio), ni en la placa.

### Música del mundo 3 (2026-12-16)
Tres pistas graves aprobadas por WAV (`graficos/propuestas/musica3`): `PISTA_VOLCAN_A` (3-1 y 3-2: Mi
menor, motivo del tiburón que se acelera y tema grave de metal), `PISTA_VOLCAN_B` (3-3 y 3-4: Do
menor, bajo cromático en semicorcheas, tritonos) y `PISTA_VOLCAN_JEFE` (3-5: Fa# menor, la más rápida,
el tiburón acelera hasta el golpe y entra el tema heroico con redobles de timbal). Definidas en
`tools/musica.py` (`volcan_a/b/jefe`).
- No caben con las otras en `MUS` (2.779 B de 3.032): van en `MUSICA3.SND` (1.609 B). `snd_pista`
  cambia el archivo de `MUS` (`carga_musica`, `mus_set`) al pasar de una pista < 9 a una ≥ 9 y al
  revés (la fanfarria, el mapa y el título son del primero); en el segundo la pista cuenta desde 0.
  Comparten la tabla de acordes del código: `musica.py` comprueba que las del 3 no añaden ninguno.
- `main.s` elige la pista por nivel. Probado en el emulador: en el mapa del 3 `MUS` tiene
  `MUSICA.SND` y al entrar al 3-2 `MUSICA3.SND`. Sin oír en la placa; sin probar el 3-3 a 3-5 ni la
  vuelta a `MUSICA.SND` tras la fanfarria.

## Mapa del mundo 1 rehecho (2026-12-18)
Propuesta aprobada (`tools/propuesta_mapa1.py`, `graficos/propuestas/mundo1`) pasada a tiles en
`tools/menu.py`: selva de 12 variantes de copa (`JUNGLA0-11`), claros de hierba (`HIERBA0-4`), calzada
de tierra clara (`CAMINO0-2`), río que ondula, puente, nodos con losa y anillo (nuevos
`NODO_*`) y el campamento con suelo pisado. Nodos nuevos: 1-1 (22,3), 1-2 (15,10), 1-3 (21,17),
1-4 (15,30) y el campamento (7,30); los caminos son rutas rectas por esquinas (`RUTAS`, 46 celdas).
La paleta 2 (tierra) pasa a 0x631, 0xB95, 0xEDB. El título no cambia (sigue con `SELVA0-3`).
**Memoria:** las tablas de los tramos ocupan más RODATA: el código llega hasta $5A8F y NIVEL sube
a $5AB0 (181 columnas de metatiles caben hasta $63ED; los niveles miden 180 como mucho). Queda
margen para $10 más como mucho antes de chocar con MTT_TL ($6400).
Además: el mapa 2 pasa al 3 con la derecha desde el 2-5 superado (niv_num = $FF en main).


## Pantalla de título nueva (2026-12-19)

Yara de espaldas con la Lanza mirando al volcán, logo de obsidiana y NELSOFT. La dibuja `tools/titulo.py` (Pillow; no entra en el build) y deja `gfx/titulo/TITULO.CHR` y `.PAN` en el repositorio; `tools/menu.py` los copia a la SD como `HT.CHR` y `TITULO.PAN`. 228 tiles en los patrones que el título no usa (128-255, 1-31 y letras de la fuente sin uso). La lava late con la tabla del fuego de la historia (entrada 7).

## Final de los jefes (2026-12-19)

Aprobados los tres GIF de `tools/propuesta_muerte_jefes.py` (`graficos/propuestas/jefes_muerte/`).
Cada jefe vencido da algo que ver y algo que ganar:

- **Cazador (hecho, probado en el emulador):** destello, sale despedido (vuelan la capucha y la
  ballesta), cae de rodillas y de bruces; su bolsa salta, tiembla y revienta en 5 gemas de jade
  (cada una, +1 jade) y suelta la tablilla. Al recogerla: **+1 vida** y «1 VIDA MAS». Código en
  `jefe1.s` (OVL7, 2,5 KB de 4; la tablilla salió de `salida.s`, que libera ~375 B del código
  residente); arte en `tools/muerte_jefe1.py` (patrones 89-107 de `W1L5.CHR`, paleta s7).
  La tablilla usa los sprites 16-19 y el resto del final, del 20 al 47.
  Pendiente: medir ciclos y probar en la placa.
- **Serpiente (hecho, probado en el emulador):** destello, la cabeza se yergue sacudiéndose, el
  cuerpo revienta anillo a anillo en cascotes, la cabeza se enciende de oro y cae a la poza
  (columnas de agua y temblor); salen la copa (**+1 vida**), corona y collar (5 jades cada uno) y gema
  (1 jade). Se recogen al tocarlos o solos a los 4 s; entonces acaba el nivel, con la frase del 2-5
  y «1 VIDA MAS». Módulo nuevo OVL11 (`src/serpfin.s`, `W2F.OVL`, banco 10 de la ventana,
  1,8 KB); arte en `tools/muerte_jefe2.py` (patrones 126-143 de `W2L5.CHR`, paletas s6 y s7; la s2
  pasa a jade cuando salen). Sprites 11-47. Pendiente: medir ciclos y probar en la placa.
- **General (hecho, probado en el emulador):** destello; de rodillas con la Lanza en el pecho; se
  levanta y ruge; la máscara de su cara salta en dos mitades; se deshace en ceniza de arriba abajo
  (se borran sus patrones fila a fila); la Lanza cae y queda clavada; géiseres de lava; Yara va sola
  a recogerla y sale «EL IMPERIO HA CAIDO» (frase del 3-5 en `FRASES.TXT`), las páginas del final y
  la animación. La sala vuelve a tener todas sus losas bajo el destello. Módulo OVL12
  (`src/generalfin.s`, `W3G.OVL`, 2,3 KB, banco 10): al vencerlo `main.s` lo pone en el lugar de
  `sala.s` (la IRQ del cielo va en los dos: `sala_com.inc` y `sala_vars.inc` son lo compartido).
  Arte en `tools/muerte_jefe3.py` (patrones 200-211 de `W3L5.CHR`). No da vidas: el juego termina.
  Pendiente: medir ciclos y probar en la placa.

**Pruebas:** `make INMORTAL=1` (juego normal, Yara no baja de 1 corazón) y
`python tools/probar_finales.py` (Cazador) o `python tools/probar_finales.py output/inmortal 2`
(Serpiente). El General: `make INMORTAL=1 SALTA3=1` (entra en su fase 3 y a un golpe) y
`python tools/probar_finales.py output/salta3inmortal 3`.

## Retoques pedidos (2026-12-21)

- **Pirañas**: saltan más alto (`PIR_VY` en `mundo2.s`: de unos 54 px a unos 79).
- **Bayas (mundos 2 y 3)**: al coger la fruta queda la mata, como en la selva. La mata
  usa los patrones 158-159 (reservados también en los mundos 2 y 3) y el pie de la
  fruta (170-171). Las 6 frutas que colgaban en el aire (2-1 y 3-4) están en el suelo.
- **Jade**: flota (±2 px) en todos los niveles: `tools/jade.py` → `JADE.ANM`, hueco 3
  de `vid_anim` (`N_ANIM` = 4).
- **Losa de dardos (mundo 2)**: son dos, a una baldosa de separación (la gemela, a la
  derecha); cualquiera dispara y sólo se hunde la pisada.
  El aviso de la boca antes del dardo baja de 30 a 16 frames.
- **2-3**: segundo murciélago (col 87), entre los colmillos.
- **2-4**: la losa estaba sin boca; la trampa (dos losas y boca en su pilar) pasa a la
  antecámara (Z col 4, BB cols 8-9) y se quitan los bloques de la meseta.
- **3-2**: fuera el yunque de las cols 20-21.

## Yara del título, dibujada a mano (2026-12-21)

- `gfx/titulo/yara.txt` (80x128 desde (48,64)) es la figura del título; se dibuja con
  `python tools/editor_titulo.py` (guarda `graficos/yara_titulo/mio.txt`; se copia a
  `yara.txt` cuando se aprueba). `tools/titulo.py` pone en el fondo la gama mayoritaria
  de cada celda y las demás en sprites (patrones 32+, paletas 0-2), listados al final
  de TITULO.PAN; `menu.s` (`figura`) los coloca.

## El General, retoques del 2026-12-22 (`src/sala.s`, OVL9 al límite: 1-2 bytes libres)

- **La Lanza del suelo**: Yara la coge sólo si la toca (`y_wx` < 29; antes < 48 y la cogía a 16 px).
- **Carrera por la Lanza (fase 2)**: el General corre a 2,5 px/frame (Yara, 1,75) hacia la Lanza,
  sin ir tras Yara; si llega antes (`g_x` < 44) la recoge y repite la estocada fuerte (`g_f` sigue
  en 2). Piernas más lentas: 8 frames por pose (antes 4).
- **Se acerca antes de atacar** (estado 15, `@acerca`): si Yara está a más de 70 px (`lejos`) corre
  hacia ella hasta 52 px; en las tres fases (en la 1, entre 70 y 150 px; más lejos tira la lanza).
- **Altura** (`en_altura`: `y_wy` entre 114 y 189): sólo se le hiere (fase 3) o se desvía la estocada
  (fase 2) desde el suelo o la losa baja, no desde las plataformas de arriba.
- Para caber: despacho de estados por tabla, `golpe` con una sola cuenta de distancia, ojos de la
  máscara por tabla (`avisos`) y `nuevo` (estado + g_t = 0). Pruebas: `make SALTA2=1 INMORTAL=1` y
  `python tools/probar_general.py output/salta2inmortal B|C` (B: gana él; C: gana Yara).
