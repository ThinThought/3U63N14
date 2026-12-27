"""Exploración interactiva del 3D8 con una sola conexión BLE."""
import argparse
import asyncio

from .lab import Step, capture, display
from cube.hardware import protocol as p

MENU = """
Modos   basic · music · custom · legacy · next · previous
Acciones sobre el banco actual
  00 experimental · efecto desconocido, sin documentar en la APK
  01 perímetro       02 ascenso       03 lluvia
  04 barrido 1–8     05 frontal       06 superior
  07 musical         08 avance        09 salto musical
Banco   p Y Z  sustituye los 48 dibujos sin seleccionar modo ni acción
        blank  envía solo el banco vacío
Otros   id · ? ayuda · q salir conservando el estado
"""


def commands(line, overwrite):
    parts = line.lower().split()
    if parts == ["id"]:
        return [Step("consulta", p.IDENTIFY, 2)]
    if len(parts) == 1 and parts[0].upper() in p.Animation.__members__:
        return [Step(parts[0], p.Animation[parts[0].upper()].value, 1)]
    if len(parts) == 1 and parts[0] in {f"{i:02}" for i in range(10)}:
        action = int(parts[0])
        return list(display("acción " + parts[0], 1, action, 1, 8 if action == 4 else 1))
    if parts == ["blank"] or (len(parts) == 3 and parts[0] == "p"):
        if not overwrite:
            raise ValueError("Se necesita --overwrite para sustituir los 48 dibujos")
        point = None if len(parts) == 1 else (int(parts[1]), int(parts[2]))
        return [Step("solo banco " + str(point), p.pattern_bank(point), 1)]
    raise ValueError("Orden desconocida. Pulsa ? para ver el menú.")


async def interactive(overwrite):
    print(MENU)
    while True:
        try:
            line = (await asyncio.to_thread(input, "3D8 > ")).strip().lower()
        except EOFError:
            return
        if line == "q":
            return
        if line in ("?", ""):
            print(MENU)
            continue
        try:
            steps = commands(line, overwrite)
        except ValueError as exc:
            print(exc)
            continue
        for step in steps:
            print("TX previsto", step.packet[:13].hex(" "), len(step.packet), "bytes")
            yield step


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", help="UUID del 3D8")
    parser.add_argument("--send", action="store_true", help="Conectar y enviar órdenes")
    parser.add_argument("--overwrite", action="store_true", help="Permitir sustituir el banco")
    args = parser.parse_args()
    steps = interactive(args.overwrite)
    if args.send:
        if not args.device:
            parser.error("Se requiere --device UUID")
        capture("navigate", args.device, steps)
    else:
        print("Simulación local sin Bluetooth")
        async def preview():
            async for _ in steps:
                pass
        asyncio.run(preview())


if __name__ == "__main__":
    main()
