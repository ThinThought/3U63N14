# Laboratorio del 3D8

Desde la raíz del proyecto, en la misma terminal del Mac, sustituye UUID por el identificador de control que muestra el escaneo.

```sh
uv run python -m cube scan
export CUBO="UUID"
```

Quitar --send permite revisar cada plan sin Bluetooth. Las pruebas con --overwrite reemplazan los 48 dibujos y reconfiguran la animación 1. El ensayo layers deja el efecto activo al terminar. Las demás pruebas con dibujos solicitan oscuridad en la matriz. Si se interrumpen con Ctrl+C o falla la conexión, puede quedar activo el último efecto. Para apagar la matriz reemplazando el banco usa `uv run python -m cube pattern --device "$CUBO" --overwrite --blank`.

## Vídeo de color

```sh
uv run python -m cube.experiments.lab video --device "$CUBO" --send --overwrite
```

Graba desde arriba, con el frontal abajo en la imagen. Separa visualmente los 64 puntos superiores. Apoya el móvil, usa 1080p a 60 fps en SDR si es posible, bloquea foco, exposición y balance de blancos. Baja la exposición hasta distinguir colores en los centros. Empieza antes de lanzar la orden y deja dos segundos al terminar. Conserva el original y el JSONL indicado en pantalla. El plan incluye 99 s de esperas más escaneo, conexión y escrituras.

Tras el negro inicial debería pasar un plano lleno por arriba. Después se alternan negro y seis ensayos de diez segundos con 06. Una línea, cuatro líneas, una línea, A, B y A. Usamos las ranuras 1 a 6 en una única transferencia. Si la referencia o las pausas fallan, comprobar primero la selección de ranuras. Las esperas son ventanas de observación y pueden cortar un efecto. Alinear vídeo y registro por la referencia visible, admitiendo retardo de firmware.

Comparar el mismo punto de la primera línea en los tres primeros ensayos y dos puntos vecinos en A/B/A. Buscar cambios en proporciones de color frente a cambios de brillo. Verificar que A se repite antes de atribuir diferencias a B. El barrido y la cámara pueden generar bandas o falsos cambios.

### Análisis local opcional

```sh
uv run --extra video python -m cube.experiments.measure toma.mov
uv run --extra video python -m cube.experiments.measure toma.mov --point 420 300 --point 500 300 --radius 3
```

La primera orden genera toma.mov.png con el máximo temporal por canal para localizar puntos. Sus colores son sintéticos. Sustituye las coordenadas de ejemplo por centros en ese PNG desde arriba a la izquierda. La segunda crea toma.mov.csv con segundos desde el primer fotograma, medias RGB de cuadrados de 7×7, proporciones y fracción de píxeles con algún canal ≥250. Descartar sombras profundas y saturación. Son medidas relativas de cámara. Usar nombres nuevos para conservar resultados anteriores.

## Respuestas del firmware

```sh
uv run python -m cube.experiments.lab probe --device "$CUBO" --send
```

Termina en modo básico. Conserva los dibujos. En captures/ se guarda un JSONL con segundos monotónicos relativos, índice, TX, confirmación GATT, notificaciones FFF1 completas y ventanas incluso sin respuesta. El índice RX indica la última orden enviada. Una notificación tardía puede pertenecer a otra orden. GATT_OK solo confirma la escritura. El registro puede incluir datos desconocidos del dispositivo. Revisar antes de publicarlo.

Tras identificar y repetir como control, solicita básico, musical y básico. Dos consultas por modo. mode_candidates lista offsets desde cero que coinciden en las cuatro muestras básicas y tienen otro valor estable en las dos musicales, usando la primera notificación con firma de cada consulta. Repetir en otra conexión antes de interpretar un campo. No se prueban comandos desconocidos ni ajustes de arranque.

## Comparar dos dibujos con layers

```sh
uv run python -m cube.experiments.lab layers --action 04 --device "$CUBO" --send --overwrite
uv run python -m cube.experiments.lab layers --action 08 --device "$CUBO" --send --overwrite
```

Ejecuta una línea cada vez y observa desde el lateral. Se envían dos dibujos independientes con cuatro puntos centrales en las filas 1 y 6 respectivamente. Solo cambia el byte de acción. Se admite 00–09 y por defecto se usa 04. El programa se desconecta dejando el efecto activo.

Con 04 el usuario observó filas alternas. Con 08 vio un plano entero que avanzaba del fondo al frontal. Para comparar con un solo punto usa `uv run python -m cube pattern --device "$CUBO" --pixel 3 3 --action 08 --overwrite`. En este último caso la configuración usa un único dibujo.

## Recorridos con acciones 00–09

```sh
uv run python -m cube.experiments.lab walk --front --action 05 --device "$CUBO" --send --overwrite
uv run python -m cube.experiments.lab depth --action 05 --device "$CUBO" --send --overwrite
uv run python -m cube.experiments.lab walk --action 05 --device "$CUBO" --send --overwrite
```

Elige una línea. Sustituye 05 por cualquier código de 00 a 09. El efecto de 00 sigue sin identificar. Añade --seconds 0.5 para reducir la espera por objetivo de dos segundos a medio segundo. La configuración, el transporte y la carga inicial añaden tiempo. Al finalizar se vacía el banco y se selecciona 05 para oscurecer la matriz.

- **walk --front** recorre 64 posiciones de un dibujo por filas. Configura la acción una vez y luego solo actualiza el banco. Por defecto usa 05, la acción con la que se han observado puntos frontales fijos.
- **depth** prueba ocho dibujos con el punto (3,3) en uno distinto cada vez. Graba de lado para ver si el punto cambia de profundidad, se mueve o desaparece.
- **walk** prueba 512 combinaciones (índice de dibujo, columna, fila). Cada grupo activo de ocho dibujos tiene un bit. Seis grupos por banco, 86 cargas más vaciado y 512 configuraciones, unos 27 minutos más latencias con la espera original. Tanto depth como walk usan 04 si se omite la acción.

El índice de dibujo podría corresponder a tiempo en lugar de profundidad. La cobertura física depende del firmware. El recorrido admite acciones sin calibrar para comparar su comportamiento. Se retiró --depth-verified. Evita repetir en bucle mientras se desconozca si las escrituras son persistentes.

## Navegador interactivo

```sh
uv run python -m cube.experiments.navigate --device "$CUBO" --send --overwrite
```

Sin --send se simula localmente. Sin --overwrite se bloquean p y blank. Cada código 00 a 09 reconfigura la animación 1 y selecciona custom con el banco existente. Se usa el primer dibujo salvo en 04, que usa ocho. La acción 06 pide nueve repeticiones y las demás una. Los modos basic, music, custom, legacy, next y previous envían una sola orden. id consulta la identificación. Pulsa ? para consultar el menú y q para desconectar dejando el último estado. La sesión real registra los paquetes en captures/.

Para controlar el parpadeo con una sola conexión, introduce una orden cada vez y espera unos segundos entre ellas.

```text
p 3 3
05
p 3 3
p 5 3
p 5 3
p 3 3
q
```

Cada p sustituye los 48 dibujos y solo deja un punto en el primero. Compara los dos reenvíos idénticos con los saltos. Si parpadea incluso al repetir el mismo banco, el cambio de posición no es necesario para provocar el transitorio. Si solo parpadea al moverse, investigar el apagado y encendido de cada LED. blank sustituye el banco por ceros sin cambiar el modo.

### Acción experimental 00

El editor de la APK no documenta 00. Con un punto visible, prueba `05`, `00` y `05` dejando unos segundos entre órdenes. Se conserva el banco y solo cambia el byte de acción de la configuración. Cada orden vuelve a seleccionar custom. Anota movimiento, color, columna residual y respuesta al volver a 05. Si nada cambia, el firmware podría haber ignorado la acción. Repite desde 06 para distinguir ese caso de una imagen fija.

## Webcam lateral para distinguir profundidad y tiempo

```sh
uv run python -m cube.experiments.lab webcam --device "$CUBO" --send --overwrite
```

En QuickTime Player inicia una nueva grabación de vídeo con la cámara integrada. Apunta a un lateral del cubo, casi a la altura de su centro. Deja el frontal a la izquierda o derecha de la imagen. Un giro pequeño ayuda a separar los cuatro LEDs de cada fila. Mantén visibles los ocho niveles y toda la profundidad. Basta la velocidad normal de la webcam. Evita reflejos de la pantalla. Graba desde antes de ejecutar hasta dos segundos después del final. Conserva el vídeo original y captures/webcam-*.jsonl.

Se carga un solo banco para evitar reescrituras durante las comparaciones. Las esperas suman 103 s más escaneo, conexión y latencias. La marca inicial y final es la cara frontal completa durante dos segundos. Vista de lado parece una barra vertical. La referencia siguiente a la marca inicial es la fila 3 con cuatro puntos centrales. Si la marca no aparece, comprobar la selección de dibujos antes de interpretar el vídeo.

Cada acción (05 como control, luego 04 y 08) recibe los mismos cuatro rangos de ocho dibujos. Antes de cada ensayo se solicita negro con 05. Se observan cuatro segundos a partir de la selección de custom. Guardar también los intervalos de configuración porque el efecto podría empezar antes.

| Ensayo | Dibujos | Señal que se busca de lado |
|---|---|---|
| A | 4–11 | Una fila por dibujo, alturas 0 a 7 |
| B | 12–19 | Mismas filas en orden inverso |
| Primero | 20–27 | Fila 3 solo en el primer dibujo |
| Último | 28–35 | Fila 3 solo en el último dibujo |

Las filas de cuatro puntos redujeron la luz residual en pruebas frontales. Si A y B forman diagonales estables de pendientes opuestas y la fila cambia de extremo físico entre Primero y Último, habrá indicios de que el índice selecciona profundidad. Si el mismo lugar se ilumina en momentos distintos, estudiar la secuencia temporal. Si las figuras viajan, registrar trayectoria y sentido. Analizar fotogramas individuales y sus vecinos. Una webcam puede integrar varios pasos del barrido y una imagen aparentemente fija no demuestra simultaneidad eléctrica. Los tiempos TX del JSONL son referencias del Mac, no instantes de encendido.

### Resultado de la toma de las 08:50 y control del reinicio

Registro local webcam-1798357842344277000.jsonl. El cubo acababa de encenderse. La identificación devolvió AA 55 01 01 en cuatro bytes. Única notificación registrada. Ambas marcas frontales se ven aproximadamente en 00:17,4 y 01:52. El frontal queda a la derecha de la imagen. Los tiempos siguientes son del vídeo.

- 05 mantiene la profundidad y cambia la altura cada 1,1 s aproximadamente. La ventana de cuatro segundos resulta demasiado corta para ocho dibujos.
- 04 muestra una fila a la vez. A empieza arriba al fondo en 00:55,6, cambia en 00:56,1 y regresa al inicio en 00:56,6. Hacia 01:00,5 alcanza el frontal abajo. B invierte la progresión vertical. La fila aislada del primer dibujo se ve al fondo en 01:10,3 y la del octavo en el frontal hacia 01:22,5. Los datos son compatibles con una relación entre dibujo, profundidad y tiempo de barrido. No demuestran retención estática.
- 08 produce superficies en movimiento muy brillantes hacia 01:28 y 01:34. La saturación impide contar emisores.
- El intervalo entre configuración y selección custom es de 1,08 s. El retorno al principio con 04 encaja con una segunda activación. Para aislarla, probar el siguiente plan desde el mismo ángulo.

```sh
uv run python -m cube.experiments.lab sweep --device "$CUBO" --send --overwrite
```

Tras la referencia 05, solo se envían configuraciones hasta el cierre. Cada ensayo 04 dura 12 s, con dos segundos de negro solicitados antes. Compara un único dibujo, ocho iguales y una fila aislada en el primero, cuarto y octavo. Si la fila queda inmóvil con un único dibujo, comprobar en qué plano. Si viaja con ocho iguales, medir el recorrido. Si no responde a las configuraciones, revisar la necesidad de reseleccionar custom. No se presupone que 04 admita un único dibujo.

## Repaso desde el encendido en frío

Con el cubo apagado, cierra otros clientes BLE y deja preparada la terminal. La orden espera un segundo Intro antes de escanear. La simulación sin --send no espera ni abre Bluetooth.

```sh
uv run python -m cube.experiments.lab cold --device "$CUBO" --send --overwrite
```

1. Graba con audio desde el mismo lateral que en la primera toma, incluyendo matriz y base. Enciende el cubo. Deja que arranque y se conecte el audio si lo hace normalmente. Evita abrir CZLDIY, ejecutar identify o cambiar de modo antes del ensayo.
2. Di «ya» y pulsa Intro en el aviso de la terminal. Ese instante inicia el reloj del JSONL, antes del escaneo. Solo la primera identificación mide una conexión nueva. Todo lo demás ocurre en la misma sesión.
3. Deja que termine sin tocar los controles. Reserva cinco minutos. Para comparar la respuesta musical, mantén el mismo ambiente y anota si había audio. Guarda el vídeo con sonido y el archivo captures/cold-*.jsonl incluso si se interrumpe.

El ensayo comienza con dos identificaciones y después comprueba básica, siguiente, anterior, antigua (0F), musical y personalizada con el banco previo. Vuelve a consultar la identificación después de cada orden. La prueba sobrescribe después los 48 dibujos y la animación 1. Compara dos envíos idénticos y un cambio de un solo byte con 05. La marca frontal completa delimita el comienzo de las pruebas de dibujo y vuelve a aparecer al final.

Las acciones 05, 04, 08, 01, 02, 03, 06, 07, 09 y 00 usan la misma escalera de ocho dibujos y una repetición. Se solicita negro antes de cada una. Se esperan cinco segundos tras configurar y once tras reseleccionar custom. Después se consulta la identificación. El código 00 es experimental. No se modifican ajustes de arranque, audio ni firmware. El cierre solicita negro con el primer dibujo vacío y 05. Una interrupción puede mantener activo el último efecto.

El registro separa tiempos TX, confirmaciones GATT y notificaciones. Una falta de firma de identificación detiene la sesión. La duración mínima de las esperas es de 266 s, más escaneo, conexión y latencias. Para alinear, usa la voz como origen aproximado y contrasta las dos marcas frontales con las órdenes de configuración y selección.

[Resultados y subtítulos de la sesión en frío de las 09:14](cold-0914.md)
