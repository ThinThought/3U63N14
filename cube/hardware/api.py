"""Public asynchronous interface to an identified 3D8."""
from contextlib import asynccontextmanager

from . import ble
from .program import Drawings, Program
from .protocol import Animation, AnimationConfig, Audio, Startup


class Cube:
    def __init__(self, writer):
        self._writer = writer

    @classmethod
    @asynccontextmanager
    async def connect(cls, device: str, *, log=print, timeout=8):
        async with ble.connect(device, log=log, timeout=timeout) as writer:
            yield cls(writer)

    async def upload(self, program: Program, *, overwrite: bool = False):
        """Replace the bank and configure all defined slots. Do not select a mode."""
        if overwrite is not True:
            raise ValueError("La carga sustituye los 48 dibujos. Indica overwrite=True")
        await self._writer.send(program.packets())

    async def upload_drawings(self, drawings: Drawings, *, overwrite: bool = False):
        if overwrite is not True:
            raise ValueError("La carga sustituye los 48 dibujos. Indica overwrite=True")
        await self._writer.send((drawings.packet(),))

    async def configure(self, config: AnimationConfig, *, active_count: int):
        """Change one slot while retaining the bank and other slots."""
        await self._writer.send((config.packet(active_count),))

    async def configure_all(self, program: Program):
        await self._writer.send(program.packets(include_bank=False))

    async def mode(self, mode: Animation):
        if not isinstance(mode, Animation):
            raise ValueError("Se requiere un modo Animation")
        await self._writer.send((mode.value,))

    async def play_custom(self):
        await self.mode(Animation.CUSTOM)

    async def audio(self, command: Audio):
        if not isinstance(command, Audio):
            raise ValueError("Se requiere un comando Audio")
        await self._writer.send((command.value,))

    async def set_startup(self, option: Startup, *, confirm: bool = False):
        if not isinstance(option, Startup) or confirm is not True:
            raise ValueError("El ajuste de arranque requiere una opción Startup y confirm=True")
        await self._writer.send((option.value,))
