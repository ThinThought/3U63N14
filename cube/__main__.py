import argparse
import asyncio
import math

from bleak import BleakClient
from rich.console import Console
from rich.table import Table

from .hardware import ble, cli, protocol

console = Console(markup=False, highlight=False)


async def run(args):
    if args.command in {"program", "audio", "startup"}:
        await cli.run(args, console)
        return
    async with asyncio.timeout(args.timeout + 5):
        rows = await ble.scan(args.timeout)
    if args.command == "scan":
        table = Table("Nombre", "Identificador", "dBm", "Candidato")
        for dev, name, signal in rows:
            table.add_row(name or "—", dev.address, str(signal),
                          "Sí" if name.upper() in ble.NAMES else "")
        console.print(table)
        return
    device = ble.select(rows, args.device)
    console.print("Conectando", device.address)
    async with asyncio.timeout(args.timeout * 2 + 5):
        async with BleakClient(device, timeout=args.timeout) as client:
            for service in client.services:
                console.print("Servicio", service.uuid)
                for char in service.characteristics:
                    console.print("  ", char.uuid, ", ".join(char.properties))
            if args.command != "inspect":
                async with asyncio.timeout(args.timeout):
                    await ble.identify(
                        client, console.print, args.animation, bank=args.bank,
                        pinned_id=args.device, timeout=args.timeout, rise=getattr(args, "rise", False),
                        effect_action=getattr(args, "effect_action", None),
                        top=getattr(args, "top", False), effect_loops=getattr(args, "loops", None),
                    )


def main():
    parser = argparse.ArgumentParser(prog="python -m cube", description="3U63N14 · Cubo LED 8×8×8")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, help_text in [
        ("scan", "Buscar dispositivos BLE cercanos"),
        ("inspect", "Enumerar servicios GATT"),
        ("identify", "Verificar la respuesta del cubo"),
        ("effect", "Reconfigurar la animación 1 sin sustituir los dibujos"),
        ("pattern", "Reemplazar los 48 dibujos y configurar la animación 1"),
        ("animation", "Cambiar de modo o de animación tras identificar el cubo"),
    ]:
        sub = commands.add_parser(name, help=help_text)
        sub.add_argument("--timeout", type=float, default=8, help="Segundos por fase")
        if name != "scan":
            sub.add_argument("--device", help="UUID mostrado por scan")
        if name == "effect":
            sub.add_argument("effect", choices=["front", "rise", "top"])
            sub.add_argument("--loops", type=int, choices=range(1, 10), default=1)
        if name == "pattern":
            group = sub.add_mutually_exclusive_group(required=True)
            group.add_argument("--blank", action="store_true", help="Banco vacío")
            group.add_argument("--face", action="store_true", help="Dibujo completo de 8×8")
            effects = sub.add_mutually_exclusive_group()
            effects.add_argument("--action", dest="effect_action", choices=[f"{i:02}" for i in range(10)],
                                 help="Acción del dibujo (05 por defecto, 00 experimental)")
            effects.add_argument("--top", action="store_true", help="Desplazamiento superior 06")
            sub.add_argument("--loops", type=int, choices=range(1, 10), default=1)
            effects.add_argument("--rise", action="store_true", help="Acción 02 en lugar de 05")
            group.add_argument("--pixel", action="append", nargs=2, type=int, choices=range(8), metavar=("X", "Y"))
            sub.add_argument("--overwrite", action="store_true", required=True,
                             help="Aceptar la sustitución del banco personalizado")
        if name == "animation":
            sub.add_argument("action", choices=[a.name.lower() for a in protocol.Animation],
                             help="custom = personalizado, basic = carrusel, music = musical, next / previous = cambiar")
    cli.add_arguments(commands)
    from cube.simulator.run_show import add_arguments
    add_arguments(commands.add_parser("simulate", help="Previsualizar sin Bluetooth"))
    args = parser.parse_args()
    if args.command == "simulate":
        from cube.simulator.run_show import simulate
        simulate(args)
        return
    args.animation = protocol.Animation[args.action.upper()] if args.command == "animation" else None
    args.bank = None
    if args.command == "effect":
        args.animation = protocol.Animation.CUSTOM
        args.rise = args.effect == "rise"
        args.top = args.effect == "top"
    if args.command == "pattern":
        args.animation = protocol.Animation.CUSTOM
        points = [(x, y) for y in range(8) for x in range(8)] if args.face else (args.pixel or [])
        args.bank = protocol.pattern_bank(*points)
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error("--timeout requiere un valor positivo y finito")
    try:
        asyncio.run(run(args))
    except KeyboardInterrupt:
        raise SystemExit(130)
    except TimeoutError:
        parser.exit(1, "Tiempo agotado durante el diagnóstico BLE. Revisa conexión y RX.\n")
    except Exception as exc:
        parser.exit(1, f"{type(exc).__name__}: {exc}\n")


if __name__ == "__main__":
    main()
