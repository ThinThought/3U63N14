"""Offline crossover design for the 3D8 top-layer effect, without BLE.

The eight rows are candidate time steps at a fixed point IF action 06
shifts a drawing by one row per step. They are not electrical PWM pulses.
"""

from cube.hardware import Action, AnimationConfig, Drawings, protocol

# Each drawing is symmetric under transposition. Every row and column has
# four ones. Consecutive and isolated runs trade places in every lane.
MASKS = {
    "A": bytes.fromhex("55 F0 55 F0 0F AA 0F AA"),
    "B": bytes.fromhex("F0 AA F0 AA 55 0F 55 0F"),
}



def bank() -> bytes:
    """One full replacement bank, A in slot 1 and B in slot 2."""
    drawings = Drawings()
    drawings.set(1, MASKS["A"])
    drawings.set(2, MASKS["B"])
    return drawings.packet()


def configuration(trial: str, loops: int = 3) -> bytes:
    """Only slot and action change relative to the tested frontal effect."""
    slot = {"A": 1, "B": 2}[trial]
    return AnimationConfig(slot=1, start_frame=slot, end_frame=slot,
                           action=Action.TOP, loops=loops).packet(1)


def histories(mask: bytes) -> list[str]:
    """Read each column from top to bottom, bit 7 first across the drawing."""
    rows = [f"{byte:08b}" for byte in mask]
    return ["".join(col) for col in zip(*rows)]


def main():
    print("Solo cálculo local. No se abre Bluetooth.")
    print("Banco de 389 bytes · cabecera y dibujos A/B, seguidos de 368 ceros")
    print(bank()[:21].hex(" ").upper())
    for name in MASKS:
        print(f"Configuración {name} · {configuration(name).hex(' ').upper()}")
    print("Modo personalizado ·", protocol.Animation.CUSTOM.value.hex(" ").upper())
    print("\nSecuencias previstas si el desplazamiento avanza una fila por paso")
    print("Línea     A           B")
    for i, (a, b) in enumerate(zip(histories(MASKS["A"]), histories(MASKS["B"]))):
        print(f"{i:>3}       {a}    {b}")


if __name__ == "__main__":
    main()
