"""Reproducible experiments. Offline unless --send is explicit."""
import argparse
import asyncio
import json
import math
import time
from dataclasses import dataclass
from pathlib import Path

from bleak import BleakClient

from cube.hardware import ble, protocol as p
from .color import MASKS


@dataclass(frozen=True)
class Step:
    name: str
    packet: bytes
    seconds: float


def display(name, first, action, seconds, count=1):
    config = p.action_packet(first, count, action, 9 if action == 6 else 1)
    yield Step(name + "/config", config, 1)
    yield Step(name, p.Animation.CUSTOM.value, seconds)


def video():
    # Keep column 0 active across all input rows while varying neighbours.
    masks = [bytes(8), bytes([255])*8, bytes([128])*8, bytes([240])*8,
             MASKS["A"], MASKS["B"]]
    yield Step("banco", p.pattern_bank()[:5] + b"".join(masks).ljust(384, b"\0"), 1)
    yield from display("negro", 1, 5, 2)
    yield from display("referencia superior", 2, 6, 5)
    for slot, name in [(3,"una"), (4,"cuatro"), (3,"una"), (5,"A"), (6,"B"), (5,"A")]:
        yield from display("pausa", 1, 5, 2)
        yield from display(name, slot, 6, 10)
    yield from display("fin", 1, 5, 2)


def cold():
    """One power cycle, one BLE connection, lighting commands only."""
    yield Step("segunda identificación sin cambios", p.IDENTIFY, 2)
    for name, packet in [
        ("básica", p.Animation.BASIC.value),
        ("siguiente", p.Animation.NEXT.value),
        ("anterior", p.Animation.PREVIOUS.value),
        ("antigua", p.LEGACY),
        ("musical", p.Animation.MUSIC.value),
        ("personalizada previa", p.Animation.CUSTOM.value),
    ]:
        yield Step(name, packet, 4)
        yield Step("id tras " + name, p.IDENTIFY, 2)

    # Keep slot 1 blank for reliable separators. Only slot 3 changes.
    rows = [bytes(0x3C if i == z else 0 for z in range(8)) for i in range(8)]
    def bank(column):
        point = p.pattern_bank((column, 3))[5:13]
        drawings = [bytes(8), bytes([255])*8, point, *rows]
        return p.pattern_bank()[:5] + b"".join(drawings).ljust(384, b"\0")

    yield Step("carga banco A", bank(3), 2)
    yield from display("negro", 1, 5, 2)
    yield from display("marca inicial", 2, 5, 2)
    yield from display("punto (3,3)", 3, 5, 3)
    yield Step("reenvío idéntico A", bank(3), 3)
    yield Step("solo banco B (5,3)", bank(5), 3)
    yield Step("id tras bancos", p.IDENTIFY, 2)

    for action in (5, 4, 8, 1, 2, 3, 6, 7, 9, 0):
        name = f"acción {action:02}"
        yield from display("negro antes de " + name, 1, 5, 1)
        # Observe both triggers separately, with the same range and loop count.
        yield Step(name + " · solo configuración", p.action_packet(4, 8, action), 5)
        yield Step(name + " · reselección custom", p.Animation.CUSTOM.value, 11)
        yield Step("id tras " + name, p.IDENTIFY, 2)

    yield from display("marca final", 2, 5, 2)
    yield from display("fin · negro", 1, 5, 2)


def layers(action=4):
    """Two distinct horizontal bars. Leave the selected action running for visual inspection."""
    from cube.hardware import Drawings

    bank = Drawings()
    bank.set(1, bytes.fromhex("00 3C 00 00 00 00 00 00"))
    bank.set(2, bytes.fromhex("00 00 00 00 00 00 3C 00"))
    yield Step("dos filas en dibujos distintos", bank.packet(), 1)
    yield Step(f"{action:02} · dibujos 1 y 2/config", p.action_packet(1, 2, action), 1)
    yield Step(f"{action:02} · dibujos 1 y 2", p.Animation.CUSTOM.value, 2)


def sweep():
    """Compare slot ranges without reselecting custom between trials."""
    blank = bytes(8)
    row = bytes.fromhex("00 00 00 3C 00 00 00 00")
    drawings = [blank, row, *([row] * 8)]
    for slot in (0, 3, 7):
        drawings.extend(row if i == slot else blank for i in range(8))
    yield Step("banco barrido", p.pattern_bank()[:5] + b"".join(drawings).ljust(384, b"\0"), 1)
    yield from display("referencia frontal", 2, 5, 3)
    for name, first, count in [("único", 2, 1), ("ocho iguales", 3, 8),
                               ("primero", 11, 8), ("cuarto", 19, 8), ("último", 27, 8)]:
        yield Step("separador", p.FRONT, 2)
        config, _ = display(name, first, 4, 12, count)
        yield Step("04 solo configuración · " + name, config.packet, 12)
    yield from display("fin", 1, 5, 2)


def webcam():
    """Side view. Encode drawing index by height, keeping row load constant."""
    blank = bytes(8)
    marker = bytes([255]) * 8
    # Four central LEDs on the same row reduce visible red column leakage.
    rows = [bytes(0x3C if z == i else 0 for z in range(8)) for i in range(8)]
    drawings = [blank, marker, rows[3], *rows, *reversed(rows)]
    # Identical row moved between first and last drawing of an eight-slot range.
    drawings.extend([rows[3], *([blank] * 14), rows[3]])
    bank = p.pattern_bank()[:5] + b"".join(drawings).ljust(384, b"\0")
    yield Step("banco webcam", bank, 1)
    yield from display("negro inicial", 1, 5, 2)
    yield from display("marca frontal inicial", 2, 5, 2)
    yield from display("referencia fila 3", 3, 5, 3)
    for action in (5, 4, 8):
        for name, first in [("escalera A", 4), ("escalera B", 12),
                            ("fila al principio", 20), ("fila al final", 28)]:
            yield from display("separador", 1, 5, 1)
            yield from display(f"{action:02} · {name}", first, action, 4, 8)
    yield from display("marca frontal final", 2, 5, 2)
    yield from display("fin", 1, 5, 2)


def walk(calibrate=False, *, action=4, front=False, seconds=2):
    """X indexes a drawing within a group, not a verified physical depth."""
    if action not in range(10) or not math.isfinite(seconds) or seconds <= 0:
        raise ValueError("Acción o duración inválida")
    if front and calibrate:
        raise ValueError("El recorrido plano no tiene profundidad")
    label = f"acción {action:02}"
    if front:
        # Keep the effect running between writes, as in the manual point test.
        for n in range(64):
            z, y = divmod(n, 8)
            name = f"{label} {n+1}/64 (Y,Z)=({y},{z})"
            yield Step(name, p.pattern_bank((y,z)), seconds if n else 1)
            if not n:
                yield from display(name, 1, action, seconds)
    else:
        targets = [(x,y,z) for z in range(8) for y in range(8) for x in range(8)]
        if calibrate:
            targets = [(x,3,3) for x in range(8)]
        for start in range(0, len(targets), 6):
            group = targets[start:start+6]
            bank = bytearray(p.pattern_bank())
            for i, (x,y,z) in enumerate(group):
                bank[5 + 64*i + 8*x + z] = 128 >> y
            yield Step(f"banco {start//6+1}", bytes(bank), 1)
            for i, xyz in enumerate(group):
                name = f"{label} {start+i+1}/{len(targets)} XYZ lógico {xyz}"
                yield from display(name, 1+8*i, action, seconds, 8)
    yield Step("vaciar", p.pattern_bank(), 1)
    yield from display("fin · apagado frontal 05", 1, 5, 2)


def probe():
    yield Step("control", p.IDENTIFY, 2)
    for mode in [p.Animation.BASIC, p.Animation.MUSIC, p.Animation.BASIC]:
        yield Step(mode.name, mode.value, 3)
        yield Step("id/" + mode.name, p.IDENTIFY, 2)
        yield Step("repetir/" + mode.name, p.IDENTIFY, 2)


def candidates(samples):
    """Stable within each mode, different across modes, common prefix only."""
    basic, music = samples["BASIC"], samples["MUSIC"]
    if len(basic) != 4 or len(music) != 2:
        return []
    return [i for i, values in enumerate(zip(*basic, *music))
            if len(set(values[:4])) == len(set(values[4:])) == 1
            and values[0] != values[4]]


async def sequence(steps):
    yield Step("identificar", p.IDENTIFY, 2)
    if hasattr(steps, "__aiter__"):
        async for step in steps:
            yield step
    else:
        for step in steps:
            yield step


async def execute(client, steps, record):
    channels = [c for s in client.services if s.uuid == p.SERVICE
                for c in s.characteristics if c.uuid == p.CONTROL]
    if len(channels) != 1 or "write" not in channels[0].properties or not (
            {"notify","indicate"} & set(channels[0].properties)):
        raise ValueError("Se necesita un único FFF1 con escritura confirmada y notificaciones")
    channel = channels[0]
    replies = []
    baseline = None
    samples = {"BASIC": [], "MUSIC": []}
    index = -1

    def receive(_, data):
        replies.append(bytes(data))
        record(index, "RX", hex=data.hex(" "), size=len(data))

    await asyncio.wait_for(client.start_notify(channel, receive), 8)
    try:
        async for step in sequence(steps):
            index += 1
            if not client.is_connected:
                raise ConnectionError("Conexión perdida")
            replies.clear()
            print(index, step.name, flush=True)
            record(index, "TX", name=step.name, hex=step.packet.hex(" "), wait_s=step.seconds)
            await asyncio.wait_for(client.write_gatt_char(channel, step.packet, response=True), 8)
            record(index, "GATT_OK")
            await asyncio.sleep(step.seconds)
            if not client.is_connected:
                raise ConnectionError("Conexión perdida")
            record(index, "window", notifications=len(replies))
            if step.packet == p.IDENTIFY:
                reply = next((r for r in replies if r.startswith(p.REPLY)), None)
                if reply is None:
                    raise TimeoutError("Sin firma de identificación en 2 s")
                mode = step.name.split("/")[-1]
                if mode in samples:
                    samples[mode].append(reply)
                if baseline is None:
                    baseline = reply
                diff = [i for i in range(max(len(reply),len(baseline)))
                        if baseline[i:i+1] != reply[i:i+1]]
                record(index, "diff", offsets=diff)
                print(len(reply), "bytes · cambios frente al inicio", diff)
            else:
                print(len(replies), "notificaciones")
        if samples["BASIC"]:
            offsets = candidates(samples)
            record(-1, "mode_candidates", offsets=offsets)
            print("Offsets candidatos de modo", offsets)
    finally:
        if client.is_connected:
            await asyncio.wait_for(client.stop_notify(channel), 4)


async def run(device, steps, record):
    target = ble.select(await asyncio.wait_for(ble.scan(6), 12), device)
    async with BleakClient(target, timeout=10) as client:
        if client.address.upper() != device.upper():
            raise ValueError("Identificador inesperado")
        await execute(client, steps, record)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    plans = {"layers": layers, "cold": cold, "sweep": sweep, "webcam": webcam, "video": video, "probe": probe, "depth": lambda: walk(True), "walk": walk}
    parser.add_argument("plan", choices=plans)
    parser.add_argument("--device")
    parser.add_argument("--send", action="store_true")
    parser.add_argument("--overwrite", action="store_true", help="Sustituir los 48 dibujos")
    parser.add_argument("--action", choices=[f"{i:02}" for i in range(10)],
                        help="Acción para layers, walk o depth (04 por defecto, 05 con --front)")
    parser.add_argument("--front", action="store_true", help="walk de 64 puntos en un dibujo")
    parser.add_argument("--seconds", type=float, help="Espera por punto (2 s por defecto)")
    args = parser.parse_args()
    if args.front and args.plan != "walk":
        parser.error("--front solo se aplica a walk")
    if args.plan == "layers":
        if args.seconds is not None:
            parser.error("--seconds solo se aplica a walk y depth")
        steps = list(layers(int(args.action or "04")))
    elif args.plan in ("walk", "depth"):
        action = int(args.action or ("05" if args.front else "04"))
        seconds = 2 if args.seconds is None else args.seconds
        if not math.isfinite(seconds) or seconds <= 0:
            parser.error("--seconds debe ser positivo y finito")
        steps = list(walk(args.plan == "depth", action=action, front=args.front, seconds=seconds))
        print(f"Acción {action:02} ·", "un dibujo" if args.front else "X es el índice de dibujo, profundidad sin verificar")
    else:
        if args.action is not None or args.seconds is not None:
            parser.error("--action se aplica a layers, walk y depth. --seconds solo a walk y depth")
        steps = list(plans[args.plan]())
    print(len(steps), "órdenes tras identificar · espera mínima", 2+sum(s.seconds for s in steps), "s")
    if not args.send:
        for step in steps:
            print(step.name, step.packet[:12].hex(" "), len(step.packet), "bytes")
        return
    if not args.device or (args.plan != "probe" and not args.overwrite):
        parser.error("Indica --device UUID y, para dibujos, --overwrite")
    capture(args.plan, args.device, steps)


def capture(plan, device, steps):
    path = Path("captures") / f"{plan}-{time.time_ns()}.jsonl"
    path.parent.mkdir(exist_ok=True)
    print(path)
    with path.open("x") as out:
        if plan == "cold":
            input("Inicia el vídeo. Di «ya» y pulsa Intro para empezar el escaneo. ")
        start = time.monotonic()
        def record(index, event, **fields):
            print(json.dumps(dict(t=time.monotonic()-start, index=index,
                                  event=event, **fields)), file=out, flush=True)
        try:
            record(-1, "start", plan=plan)
            asyncio.run(run(device, steps, record))
            record(-1, "complete")
        except (KeyboardInterrupt, Exception) as exc:
            record(-1, "error", reason=repr(exc))
            raise SystemExit(f"Interrumpido · {exc!r}") from exc


if __name__ == "__main__":
    main()
