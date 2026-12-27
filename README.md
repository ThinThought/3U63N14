# 3U63N14

Motor de animaciones en Python y cliente BLE para el cubo LED ICStation 14090 de 8×8×8. El simulador genera escenas propias en el ordenador. El cliente selecciona efectos del firmware original. Aún no se ha demostrado que el cubo admita fotogramas 3D arbitrarios.

## Primeros pasos

Abre una terminal en la raíz del proyecto con uv y Python 3.12 o posterior. En VS Code selecciona el intérprete `.venv/bin/python` después de sincronizar.

```sh
uv sync --locked
uv run python -m cube --help
uv run python -m cube simulate --visualize
```

La vista 3D compara la geometría con los 512 puntos del cubo. Edita [demo_show.yaml](cube/simulator/demo_show.yaml) para ajustar la demo. Para calcular un segundo sin abrir la ventana usa `uv run python -m cube simulate --end 1 --print`. Se mantiene el acceso anterior con `uv run python main.py --visualize`.

## Conectar el cubo en macOS

Enciende el cubo, concede permiso de Bluetooth a la terminal y busca el canal de control.

```sh
uv run python -m cube scan
```

Copia el identificador de **CZL-3D8**, 3D802 o 3D803. CZL-AUDI0 y CZL-AUDIO corresponden al altavoz. Sustituye UUID por el identificador completo de CoreBluetooth y conserva esta terminal para los ejemplos siguientes.

```sh
export CUBO="UUID"
uv run python -m cube inspect --device "$CUBO"
uv run python -m cube identify --device "$CUBO"
```

La firma esperada es `AA 55 01 01`. Si el cubo no aparece, cierra otros clientes BLE y repite `uv run python -m cube scan --timeout 15`. Consulta el [diagnóstico y protocolo](docs/bluetooth.md) para interpretar las respuestas largas.

## Reproducir Latido

[Latido](examples/latido.yaml) alterna dos corazones en el frontal durante tres ciclos y hace ascender el grande dos veces. El [ensayo físico](docs/bluetooth.md#latido) confirmó que el cubo vuelve al primer efecto por sí solo.

**Vista previa sin Bluetooth.** Muestra los dibujos, la configuración y los paquetes que se enviarían.

```sh
uv run python -m cube program examples/latido.yaml --play
```

**Carga y reproducción.** Sustituye los 48 dibujos, configura las dos animaciones y selecciona el modo personalizado. Conserva tus programas en YAML porque todavía no podemos recuperar el banco anterior por BLE.

```sh
uv run python -m cube program examples/latido.yaml --device "$CUBO" --send --overwrite --play
```

Si Latido sigue guardado, basta con volver a seleccionar el modo personalizado.

```sh
uv run python -m cube animation custom --device "$CUBO"
```

## Guía de comandos

| Comando | Cuándo transmite | Qué cambia |
|---|---|---|
| `animation` | Directamente | Modo o efecto actual |
| `effect` | Directamente | Reconfigura la animación 1 sobre el primer dibujo y selecciona custom |
| `pattern` | Requiere `--overwrite` | Sustituye los 48 dibujos, configura la animación 1 y selecciona custom |
| `program` | Con `--send --device UUID` | Carga un YAML. Añade `--overwrite` si incluye dibujos y `--play` para seleccionar custom |
| `audio` | Con `--send --device UUID` | Controla el reproductor de audio |
| `startup` | Con `--send --device UUID --confirm` | Solicita un ajuste para el próximo encendido |
| `simulate` | Local | Visualiza la escena 3D del ordenador |

### Cambiar de modo sin sustituir dibujos

Elige una orden. También puedes usar `animation next`, `previous` o `legacy`. El modo musical reacciona al sonido y puede mantener luces encendidas en reposo.

```sh
uv run python -m cube animation basic --device "$CUBO"
uv run python -m cube animation music --device "$CUBO"
uv run python -m cube effect front --device "$CUBO"
uv run python -m cube effect rise --loops 3 --device "$CUBO"
uv run python -m cube effect top --device "$CUBO"
```

### Dibujar y comparar acciones

Cada línea reemplaza el banco completo. `--pixel` recibe columna y fila entre 0 y 7. Repítelo para encender varios puntos en el mismo dibujo. `--face` activa sus 64 bits. `--loops` admite 1–9 repeticiones.

```sh
uv run python -m cube pattern --device "$CUBO" --pixel 3 3 --action 08 --overwrite
uv run python -m cube pattern --device "$CUBO" --pixel 1 3 --pixel 5 3 --action 05 --overwrite
uv run python -m cube pattern --device "$CUBO" --face --action 02 --loops 3 --overwrite
```

| Acción | Efecto | Acción | Efecto |
|---|---|---|---|
| 00 | Experimental, parecida a 01 | 05 | Frontal, predeterminada |
| 01 | Rotación perimetral | 06 | Avance superior |
| 02 | Ascenso con cambio de color | 07 | Variante musical |
| 03 | Lluvia | 08 | Avance del fondo al frontal |
| 04 | Barrido de ida y vuelta | 09 | Saltos musicales |

Los atajos `--rise` y `--top` equivalen a 02 y 06. Elige solo uno de ellos o `--action`. La acción determina dónde y cuándo se ve cada dibujo. Con 04 se observó una fila desplazándose por distintas profundidades.

**Apagar la matriz** también sustituye los 48 dibujos. Los cuatro indicadores de la base siguen activos.

```sh
uv run python -m cube pattern --device "$CUBO" --blank --overwrite
```

### Editar programas y controlar el audio

La [API de Python y el formato YAML](docs/api.md) permiten preparar 48 dibujos y 20 animaciones. Con `program`, omite `--play` para evitar una orden adicional de reproducción. El propio firmware puede reaccionar al cambio de configuración.

```sh
uv run python -m cube program examples/latido.yaml --part animations --device "$CUBO" --send
uv run python -m cube program examples/latido.yaml --part drawings --device "$CUBO" --send --overwrite
```

Consulta `uv run python -m cube audio --help` y `uv run python -m cube startup --help` para ver las opciones. Los controles de audio y arranque siguen pendientes de validación física. La pausa de audio no pausa las luces.

## Laboratorio

[Guía de ensayos](docs/lab.md) · [Resultados en frío](docs/cold-0914.md) · [App CZLDIY](docs/apk.md) · [Investigación del color](docs/color.md)

Para explorar sin Bluetooth, inicia el navegador local o previsualiza un plan. Los ensayos incluyen `layers`, `depth`, `walk`, `sweep`, `probe`, `cold`, `webcam` y `video`.

```sh
uv run python -m cube.experiments.navigate
uv run python -m cube.experiments.lab --help
uv run python -m cube.experiments.lab layers --action 08
```

Para comparar **dos dibujos separados** en el cubo, usa la siguiente orden. Sustituye el banco y deja el efecto activo. La sesión queda registrada en `captures/`.

```sh
uv run python -m cube.experiments.lab layers --action 08 --device "$CUBO" --send --overwrite
```

## Color por vóxel en el ordenador

La API usa RGB de 0 a 255 y negro para apagar. Por convenio provisional X representa profundidad, Y posición horizontal y Z altura. X=0 es el frontal. El dibujo BLE (5, 3) corresponde a (0, 5, 3).

```python
from cube.core import Frame
from cube.simulator.preview import preview

frame = Frame()
frame.set_voxel(0, 5, 3, (255, 0, 0))
frame.set_voxel(0, 1, 3, (0, 0, 255))
preview(frame)
```

La vista previa se ejecuta en el Mac. Para generar el banco binario sin transmitirlo, usa `cube.hardware.front.monochrome_front_bank(frame)` tras importar el módulo. Esta conversión descarta color e intensidad explícitamente y rechaza puntos fuera del frontal. La selección de un RGB concreto por BLE sigue sin resolverse.

## Estructura

- [cube/core](cube/core) contiene geometría, movimiento, composición, línea temporal y renderizado. El modelo original de nubes de puntos está en points.py.
- [cube/simulator](cube/simulator) contiene la demo y la visualización con Matplotlib.
- [cube/hardware](cube/hardware) contiene el editor local, la API del cubo, el transporte Bleak y el protocolo binario.
- [cube/experiments](cube/experiments) contiene los ensayos físicos y el análisis de vídeo.
- [cube/__main__.py](cube/__main__.py) reúne los comandos con argparse y Rich.

## Pruebas sin hardware

```sh
uv run --extra video python -m unittest -v
uv run python -m tests.checks
```
