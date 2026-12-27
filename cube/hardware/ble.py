import asyncio
import math
from contextlib import asynccontextmanager

from bleak import BleakClient, BleakScanner

from . import protocol

NAMES = {"CZL-3D8", "CZL-3D802", "CZL-3D803", "3D802", "3D803"}


async def scan(seconds):
    results = await BleakScanner.discover(timeout=seconds, return_adv=True)
    return [(dev, adv.local_name or dev.name or "", adv.rssi)
            for dev, adv in results.values()]


def select(rows, identifier):
    matches = [
        dev for dev, name, _ in rows
        if name.upper() in NAMES and (dev.name or "").upper() not in {"CZL-AUDIO", "CZL-AUDI0"}
        and (identifier is None or dev.address.upper() == identifier.upper())
    ]
    if len(matches) != 1:
        raise ValueError(f"{len(matches)} cubos compatibles. Revisa scan y usa --device UUID.")
    return matches[0]


@asynccontextmanager
async def verified(client, log, *, pinned_id=None, timeout=8):
    """Keep notifications active until the last command, even across a batch."""
    channels = [c for service in client.services if service.uuid == protocol.SERVICE
                for c in service.characteristics if c.uuid == protocol.CONTROL]
    if len(channels) != 1:
        raise ValueError("Se requiere un único canal FFF0/FFF1.")
    channel = channels[0]
    props = set(channel.properties)
    if not props.intersection({"notify", "indicate"}) or not props.intersection(
        {"write", "write-without-response"}
    ):
        raise ValueError("FFF1 requiere notificación o indicación y escritura.")

    confirmed = asyncio.Event()
    requested = False

    def receive(_, data):
        extended = len(data) > len(protocol.REPLY) and data.startswith(protocol.REPLY)
        if extended:
            log(f"RX ({len(data)} bytes, firma AA 55 01 01, {sum(bool(b) for b in data[4:])} bytes adicionales no nulos)")
        else:
            log("RX " + data.hex(" ").upper())
        if requested and extended and pinned_id and client.address.upper() == pinned_id.upper():
            confirmed.set()
        if requested and protocol.identified(data):
            confirmed.set()

    await asyncio.wait_for(client.start_notify(channel, receive), timeout)
    try:
        log("TX " + protocol.IDENTIFY.hex(" ").upper())
        requested = True
        async with asyncio.timeout(timeout):
            await client.write_gatt_char(channel, protocol.IDENTIFY, response="write" in props)
            await confirmed.wait()
        log("Identificación confirmada")
        yield _Writer(client, channel, log, timeout)
    finally:
        if client.is_connected:
            await asyncio.wait_for(client.stop_notify(channel), 3)


class _Writer:
    def __init__(self, client, channel, log, timeout):
        self.client = client
        self.channel = channel
        self.log = log
        self.timeout = timeout
        self.lock = asyncio.Lock()

    async def send(self, packets):
        response = "write" in self.channel.properties
        if not response and any(len(packet) != 6 or packet[2] != 2 for packet in packets):
            raise ValueError("Se requiere escritura con respuesta")
        async with self.lock:
            for packet in packets:
                if not self.client.is_connected:
                    raise ConnectionError("Conexión BLE perdida")
                self.log(f"TX ({len(packet)} bytes) " + packet.hex(" ").upper())
                async with asyncio.timeout(self.timeout):
                    await self.client.write_gatt_char(self.channel, packet, response=response)
                await asyncio.sleep(1 if len(packet) > 6 else 0.5)


@asynccontextmanager
async def connect(device: str, *, log=print, timeout=8):
    if not device or not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("Se requiere identificador y timeout positivo finito")
    rows = await asyncio.wait_for(scan(timeout), timeout + 5)
    target = select(rows, device)
    async with BleakClient(target, timeout=timeout) as client:
        if client.address.upper() != device.upper():
            raise ValueError("Identificador de cubo inesperado")
        async with verified(client, log, pinned_id=device, timeout=timeout) as writer:
            yield writer


async def identify(client, log, animation: protocol.Animation | None = None, *, bank=None,
                   pinned_id=None, rise=False, top=False, effect_loops=None, effect_action=None, timeout=8):
    """Compatibility path for the original one-shot CLI commands."""
    packets = []
    if animation is not None and not isinstance(animation, protocol.Animation):
        raise ValueError("Animación desconocida")
    if bank is not None or effect_loops is not None:
        if animation is not protocol.Animation.CUSTOM:
            raise ValueError("Se requiere modo personalizado")
        if bank is not None:
            if len(bank) != 389 or bank[:5] != protocol.BANK_HEADER:
                raise ValueError("Banco inválido")
            packets.append(bank)
        packets.append(protocol.effect_packet(
            rise=rise, top=top, action=None if effect_action is None else int(effect_action),
            loops=1 if effect_loops is None else effect_loops))
    if animation is not None:
        packets.append(animation.value)
    async with verified(client, log, pinned_id=pinned_id, timeout=timeout) as writer:
        await writer.send(packets)
