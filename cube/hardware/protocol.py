"""CZLDIY 3D8 wire format. Drawing and animation slots are one-based."""
from dataclasses import dataclass
from enum import Enum, IntEnum

SERVICE = "0000fff0-0000-1000-8000-00805f9b34fb"
CONTROL = "0000fff1-0000-1000-8000-00805f9b34fb"
IDENTIFY = bytes.fromhex("55 AA 01 00 01")
REPLY = bytes.fromhex("AA 55 01 01")
BANK_HEADER = bytes.fromhex("55 AA 04 FF 01")


def identified(packet: bytes) -> bool:
    return packet == REPLY


class Animation(bytes, Enum):
    """Home screen controls, distinct from custom drawing actions."""
    BASIC = bytes.fromhex("55 AA 02 01 0C 05")
    MUSIC = bytes.fromhex("55 AA 02 01 0D 05")
    NEXT = bytes.fromhex("55 AA 02 01 09 05")
    PREVIOUS = bytes.fromhex("55 AA 02 01 08 05")
    CUSTOM = bytes.fromhex("55 AA 02 01 0E 05")
    LEGACY = bytes.fromhex("55 AA 02 01 0F 05")


LEGACY = Animation.LEGACY.value


class Audio(bytes, Enum):
    PLAY_PAUSE = bytes.fromhex("55 AA 02 01 01 05")
    PREVIOUS = bytes.fromhex("55 AA 02 01 02 05")
    NEXT = bytes.fromhex("55 AA 02 01 03 05")
    VOLUME_UP = bytes.fromhex("55 AA 02 01 04 05")
    VOLUME_DOWN = bytes.fromhex("55 AA 02 01 05 05")
    SOURCE = bytes.fromhex("55 AA 02 01 06 05")


class Startup(bytes, Enum):
    BASIC = bytes.fromhex("55 AA 03 01 00 05")
    MUSIC = bytes.fromhex("55 AA 03 01 02 05")
    CUSTOM = bytes.fromhex("55 AA 03 01 03 05")
    # The APK emits this literal regardless of the volume dropdown selection.
    VOLUME_PRESET = bytes.fromhex("55 AA 03 01 05 07")


class Action(IntEnum):
    ROTATE = 1
    RISE = 2
    RAIN = 3
    SWEEP = 4
    FRONT = 5
    TOP = 6
    MUSIC_TOP = 7
    ADVANCE = 8
    MUSIC_JUMP = 9


def check_range(name: str, value: int, low: int, high: int):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{name} debe ser un entero de {low} a {high}")


@dataclass(frozen=True, kw_only=True)
class AnimationConfig:
    slot: int
    start_frame: int
    end_frame: int
    action: Action
    loops: int = 1
    auto_next: bool = False

    def __post_init__(self):
        check_range("slot", self.slot, 1, 20)
        check_range("start_frame", self.start_frame, 1, 48)
        check_range("end_frame", self.end_frame, self.start_frame, 48)
        check_range("loops", self.loops, 1, 9)
        if not isinstance(self.action, Action) or type(self.auto_next) is not bool:
            raise ValueError("Se requiere una Action y un auto_next booleano")

    def packet(self, active_count: int) -> bytes:
        check_range("active_count", active_count, 1, 20)
        return bytes((0x55, 0xAA, 5, 7, self.slot, self.start_frame, self.end_frame,
                      self.action, self.loops, active_count, 1 if self.auto_next else 2, 0xFF))


def pattern_bank(pixel: tuple[int, int] | None = None, *extra: tuple[int, int]) -> bytes:
    """Compatibility shortcut for a bank with only slot 1 populated."""
    data = bytearray(48 * 8)
    for x, y in ((pixel,) if pixel is not None else ()) + extra:
        check_range("columna", x, 0, 7)
        check_range("fila", y, 0, 7)
        data[y] |= 0x80 >> x
    return BANK_HEADER + data


def action_packet(first: int, count: int, action: int, loops: int = 1) -> bytes:
    """Single animation, including the experimental code 00 outside the APK menu."""
    check_range("acción", action, 0, 9)
    config = AnimationConfig(slot=1, start_frame=first, end_frame=first+count-1,
                             action=Action.FRONT if action == 0 else Action(action),
                             loops=loops).packet(1)
    return config[:7] + bytes(1) + config[8:] if action == 0 else config


def effect_packet(*, rise: bool = False, loops: int = 1, top: bool = False,
                  action: int | None = None) -> bytes:
    if sum((top, rise, action is not None)) > 1:
        raise ValueError("Selecciona una sola acción")
    if action is None:
        action = int(Action.TOP if top else Action.RISE if rise else Action.FRONT)
    return action_packet(1, 1, action, loops)


FRONT = effect_packet(rise=False)
RISE = effect_packet(rise=True)
