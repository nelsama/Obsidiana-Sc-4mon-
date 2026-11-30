# CLAUDE.md — Obsidiana

Leer `PLAN.md` antes de tocar código.

- Juego en **ensamblador ca65**, no en C.
- Plataforma (sólo consulta): `D:\Proyectos\fpga-6502-16k`,
  `D:\Proyectos\monitor_6502_TN-9k_16k`.
- Referencia de código: `D:\Proyectos\juegos_6502\DeathCanyon` (se copia, no se modifica).
- Emulador: `D:\Proyectos\EmuladorFpga6502`.
- Toolchain: `D:\cc65\bin`, `D:\make\bin`; `make` desde Git Bash.
- Comentarios, documentación y respuestas en español.
- Fase a fase, con luz verde explícita del usuario.
- Diagnosticar midiendo (RAM, OAM, tilemap, ciclos). Todo el estado se inicializa
  en `reset`: la RAM no se borra.
- Un único módulo escribe la VRAM. OAM, scroll y paletas sólo en VBLANK; lo que
  no está a la vista puede escribirse fuera de él.
- Juego original: ver «Reglas de originalidad» en `PLAN.md`.
