"""Local CZLDIY editor. No Bluetooth operations or implicit device state."""
from dataclasses import asdict
from pathlib import Path

import yaml

from .protocol import Action, AnimationConfig, BANK_HEADER, check_range


class Drawings:
    def __init__(self):
        self._rows = [bytes(8)] * 48

    def __getitem__(self, slot: int) -> bytes:
        check_range("dibujo", slot, 1, 48)
        return self._rows[slot-1]

    def set(self, slot: int, rows: bytes):
        check_range("dibujo", slot, 1, 48)
        if not isinstance(rows, bytes) or len(rows) != 8:
            raise ValueError("Un dibujo requiere ocho bytes, uno por fila")
        self._rows[slot-1] = rows

    def set_pixel(self, slot: int, column: int, row: int, on: bool = True):
        check_range("columna", column, 0, 7)
        check_range("fila", row, 0, 7)
        if type(on) is not bool:
            raise ValueError("El píxel debe ser booleano")
        rows = bytearray(self[slot])
        mask = 0x80 >> column
        rows[row] = rows[row] | mask if on else rows[row] & ~mask
        self.set(slot, bytes(rows))

    def packet(self) -> bytes:
        return BANK_HEADER + b"".join(self._rows)


class Animations:
    def __init__(self):
        self._slots: dict[int, AnimationConfig] = {}

    def set(self, *, slot: int, start_frame: int, end_frame: int, action: Action,
            loops: int = 1, auto_next: bool = False):
        config = AnimationConfig(slot=slot, start_frame=start_frame, end_frame=end_frame,
                                 action=action, loops=loops, auto_next=auto_next)
        self._slots[slot] = config

    def __getitem__(self, slot: int) -> AnimationConfig:
        check_range("animación", slot, 1, 20)
        return self._slots[slot]

    def __iter__(self):
        for slot in sorted(self._slots):
            yield self._slots[slot]

    def __len__(self):
        return len(self._slots)


class Program:
    def __init__(self, *, active_count: int | None = None):
        self.drawings = Drawings()
        self.animations = Animations()
        self.active_count = active_count

    def packets(self, *, include_bank: bool = True) -> tuple[bytes, ...]:
        """Validate all active slots before submitting the first write."""
        count = len(self.animations) if self.active_count is None else self.active_count
        check_range("active_count", count, 1, 20)
        configs = {a.slot: a.packet(count) for a in self.animations}
        if not all(slot in configs for slot in range(1, count+1)):
            raise ValueError("Define todas las animaciones activas desde la 1")
        bank = (self.drawings.packet(),) if include_bank else ()
        return bank + tuple(configs.values())

    def save(self, path: str | Path):
        drawings = {i: self.drawings[i].hex(" ").upper() for i in range(1, 49)
                    if any(self.drawings[i])}
        data = {"drawings": drawings, "animations": [
            {**asdict(a), "action": a.action.name} for a in self.animations
        ]}
        if self.active_count is not None:
            data["active_count"] = self.active_count
        Path(path).write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path):
        data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
        if not isinstance(data, dict) or set(data) - {"drawings", "animations", "active_count"}:
            raise ValueError("Formato de programa desconocido")
        if not isinstance(data.get("drawings"), dict) or not isinstance(data.get("animations"), list):
            raise ValueError("Se requieren drawings (mapa) y animations (lista)")
        program = cls(active_count=data.get("active_count"))
        for slot, rows in data["drawings"].items():
            if not isinstance(rows, str):
                raise ValueError(f"Dibujo {slot}: indica ocho bytes hexadecimales entre comillas")
            program.drawings.set(slot, bytes.fromhex(rows))
        for item in data["animations"]:
            if not isinstance(item, dict):
                raise ValueError("Cada animación debe ser un mapa")
            try:
                entry = dict(item)
                entry["action"] = Action[entry["action"].upper()]
                size = len(program.animations)
                program.animations.set(**entry)
                if len(program.animations) == size:
                    raise ValueError(f"Animación repetida: {entry['slot']}")
            except (KeyError, AttributeError, TypeError) as exc:
                raise ValueError(f"Animación incorrecta: {item}") from exc
        return program
