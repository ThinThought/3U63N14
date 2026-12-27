# Programar el ICStation 14090

[Inicio](../README.md) · [Análisis de CZLDIY](apk.md) · [Protocolo BLE](bluetooth.md)

La API reproduce las operaciones del editor y del mando de CZLDIY. El fichero YAML es la copia local del programa. Los dibujos se envían como bits y el firmware decide cómo reproducirlos. Una posición en el banco identifica un dibujo plano. La profundidad física depende del efecto.

## Editar sin Bluetooth

```python
from cube.hardware import Action, Program

program = Program(active_count=2)
program.drawings.set(1, bytes.fromhex("00 00 24 7E 7E 3C 18 00"))
program.drawings.set(2, bytes.fromhex("66 FF FF FF 7E 3C 18 00"))
program.animations.set(slot=1, start_frame=1, end_frame=2,
                       action=Action.FRONT, loops=3, auto_next=True)
program.animations.set(slot=2, start_frame=2, end_frame=2,
                       action=Action.RISE, loops=2, auto_next=True)
program.save("mi-latido.yaml")
```

- Las ranuras de dibujo van de 1 a 48. Cada dibujo ocupa ocho bytes, uno por fila, con el bit más significativo a la izquierda. Los dibujos omitidos quedan apagados.
- Para cambiar un punto usa `program.drawings.set_pixel(1, 5, 3, True)`. El orden es dibujo, columna, fila y estado. Ambas coordenadas van de 0 a 7. Lee el resultado en `program.drawings[1]`.
- Las animaciones van de 1 a 20. Ambos extremos del rango están incluidos y pueden coincidir. La API rechaza rangos invertidos. Las repeticiones van de 1 a 9. El valor predeterminado es una repetición y `auto_next=False`.
- `active_count` activa las primeras N animaciones. Si se omite, se usa el número de animaciones definidas. La carga de un programa exige que existan las posiciones 1 a N. También envía las configuraciones adicionales definidas como inactivas. Para cambiar una sola posición de un programa ya instalado usa `configure`.
- `program.packets()` devuelve el banco de 389 bytes y una configuración de 12 bytes por posición definida, en orden ascendente. Valida el conjunto antes de transmitir. Para obtener únicamente el banco usa `program.drawings.packet()`.

| Acción en Python y YAML | Código | Efecto del editor |
|---|---|---|
| ROTATE | 01 | Perímetro |
| RISE | 02 | Ascenso con cambios de color |
| RAIN | 03 | Lluvia |
| SWEEP | 04 | Barrido de ida y vuelta |
| FRONT | 05 | Dibujo frontal |
| TOP | 06 | Avance superior |
| MUSIC_TOP | 07 | Variante musical |
| ADVANCE | 08 | Avance del conjunto |
| MUSIC_JUMP | 09 | Saltos musicales |

La acción 00 sigue disponible en los experimentos. El editor usa solo las nueve acciones documentadas.

## Enviar desde Python

Este ejemplo sustituye el banco completo, configura dos animaciones y selecciona el modo personalizado. La sesión verifica el nombre BLE, el identificador de CoreBluetooth, el canal FFF0/FFF1 y la firma de identificación. Mantiene una conexión para todas las operaciones del bloque.

```python
import asyncio
import os
from cube.hardware import Cube, Program

async def main():
    program = Program.load("examples/latido.yaml")
    async with Cube.connect(os.environ["CUBO"]) as cube:
        await cube.upload(program, overwrite=True)
        await cube.play_custom()

asyncio.run(main())
```

| Operación dentro de la sesión | Efecto |
|---|---|
| `await cube.upload_drawings(program.drawings, overwrite=True)` | Sustituye los 48 dibujos en una escritura lógica |
| `await cube.configure(program.animations[2], active_count=2)` | Configura la segunda animación e indica cuántas quedan activas |
| `await cube.configure_all(program)` | Envía todas las configuraciones definidas y conserva los dibujos |
| `await cube.upload(program, overwrite=True)` | Envía banco y configuraciones |
| `await cube.play_custom()` | Selecciona personalizado, lo que puede reiniciar el recorrido |
| `await cube.mode(Animation.LEGACY)` | Selecciona el modo antiguo |
| `await cube.audio(Audio.PLAY_PAUSE)` | Alterna la reproducción de audio |
| `await cube.set_startup(Startup.MUSIC, confirm=True)` | Solicita modo musical para el próximo arranque |

Importa `Animation`, `Audio` y `Startup` desde `cube.hardware` si usas los mandos. El envío del banco o de la configuración puede modificar inmediatamente el efecto visible aunque no se seleccione custom. Si una escritura falla, se interrumpe el resto del envío. No hay reversión automática ni lectura verificada del banco instalado.

## Usar la terminal

Desde la raíz, las siguientes órdenes solo muestran su resultado previsto.

```sh
uv run python -m cube program examples/latido.yaml --play
uv run python -m cube program examples/latido.yaml --part animations
uv run python -m cube audio play_pause
uv run python -m cube startup music
```

Para transmitir, sustituye UUID por el identificador de `uv run python -m cube scan`. Elige una de las líneas de programa según quieras enviar todo, solo configuraciones o solo dibujos.

```sh
export CUBO=UUID
uv run python -m cube program examples/latido.yaml --device "$CUBO" --send --overwrite --play
uv run python -m cube program examples/latido.yaml --device "$CUBO" --send --part animations
uv run python -m cube program examples/latido.yaml --device "$CUBO" --send --part drawings --overwrite
```

Los comandos `animation basic|music|legacy|custom|next|previous` mantienen el envío directo de la CLI anterior. `audio` admite `play_pause`, `previous`, `next`, `volume_up`, `volume_down` y `source`. `startup` admite `basic`, `music`, `custom` y `volume_preset`. Para transmitir ajustes de arranque se requiere además `--confirm`. La APK emite un único paquete fijo para el volumen inicial. Se desconoce el nivel efectivo. Ningún programa cambia por sí mismo el audio ni los valores de arranque.

## Validación

En la [prueba física de Latido](bluetooth.md#latido) se confirmó el avance automático entre dos animaciones y el retorno a la primera. Quedan por validar los controles de audio y los ajustes persistentes. Los paquetes del ensayo en frío se compararon con el registro del 27 de diciembre de 2026 y coincidieron en las 78 escrituras. La confirmación GATT indica que se aceptó una escritura. Solo la observación permite validar el resultado visual.
