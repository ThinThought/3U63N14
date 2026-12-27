"""CLI adapters for the CZLDIY editor and remote."""
import argparse
from pathlib import Path

from rich.table import Table

from .api import Cube
from .program import Program
from .protocol import Animation, Audio, Startup


def add_arguments(commands):
    for name, description, enum in (
        ("program", "Inspeccionar o cargar un programa YAML del 3D8", None),
        ("audio", "Enviar una orden al reproductor del cubo", Audio),
        ("startup", "Modificar un ajuste para el próximo encendido", Startup),
    ):
        sub = commands.add_parser(name, help=description, description=description)
        sub.add_argument("--device", help="UUID del 3D8, obligatorio para transmitir")
        sub.add_argument("--timeout", type=float, default=8, help="Segundos por operación BLE")
        sub.add_argument("--send", action="store_true", help="Transmitir al cubo")
        if enum is not None:
            sub.add_argument("option", choices=[m.name.lower() for m in enum])
            if enum is Startup:
                sub.add_argument("--confirm", action="store_true", help="Aceptar cambio persistente")
        else:
            sub.add_argument("file", type=Path)
            sub.add_argument("--part", choices=["all", "drawings", "animations"], default="all")
            sub.add_argument("--overwrite", action="store_true", help="Sustituir el banco completo")
            sub.add_argument("--play", action="store_true", help="Seleccionar custom al terminar")


async def run(args: argparse.Namespace, console):
    if args.send and not args.device:
        raise ValueError("--send requiere --device UUID")
    if args.command == "program":
        program = Program.load(args.file)
        if args.part == "drawings":
            packets = (program.drawings.packet(),)
        else:
            packets = program.packets(include_bank=args.part == "all")
        if args.play:
            packets += (Animation.CUSTOM.value,)
        if args.part != "animations":
            filled = [i for i in range(1, 49) if any(program.drawings[i])]
            console.print("Carga prevista · 48 dibujos ·", len(filled), "no vacíos")
            if not args.send:
                for start in range(0, len(filled), 5):
                    group = filled[start:start+5]
                    console.print("  ".join(f"Dibujo {i:<9}" for i in group))
                    for row in range(8):
                        console.print("  ".join(
                            "".join("██" if bits & (128 >> x) else "· " for x in range(8))
                            for bits in (program.drawings[i][row] for i in group)
                        ))
            if args.send and not args.overwrite:
                raise ValueError("Sustituir el banco requiere --overwrite")
        if args.part != "drawings":
            table = Table("Animación", "Dibujos", "Acción", "Ciclos", "Avance")
            for cfg in program.animations:
                table.add_row(str(cfg.slot), f"{cfg.start_frame}–{cfg.end_frame}",
                              cfg.action.name, str(cfg.loops), "Sí" if cfg.auto_next else "No")
            console.print(table)
            console.print("Activas:", program.active_count or len(program.animations))
    elif args.command == "audio":
        audio = Audio[args.option.upper()]
        packets = (audio.value,)
    else:
        startup = Startup[args.option.upper()]
        packets = (startup.value,)
        if args.send and not args.confirm:
            raise ValueError("Modificar el arranque requiere --confirm")
    if not args.send:
        console.print("Vista previa sin Bluetooth")
        for packet in packets:
            console.print(f"{len(packet)} bytes", packet.hex(" ").upper())
        return

    async with Cube.connect(args.device, log=console.print, timeout=args.timeout) as cube:
        if args.command == "audio":
            await cube.audio(audio)
        elif args.command == "startup":
            await cube.set_startup(startup, confirm=args.confirm)
        else:
            if args.part == "drawings":
                await cube.upload_drawings(program.drawings, overwrite=args.overwrite)
            elif args.part == "animations":
                await cube.configure_all(program)
            else:
                await cube.upload(program, overwrite=args.overwrite)
            if args.play:
                await cube.play_custom()
    console.print("Envío terminado. Comprueba el efecto en el cubo.")
