# Bluetooth del ICStation 14090

[Volver al proyecto](../README.md)

## Repetir la prueba en macOS

Enciende el cubo y concede permiso Bluetooth a la aplicación desde la que lanzas Python. El altavoz CZL-AUDI0 o CZL-AUDIO y el periférico de control CZL-3D8 cumplen funciones distintas. Basta con que el segundo anuncie su presencia.

```sh
uv run python -m cube scan
uv run python -m cube inspect
uv run python -m cube identify
```

Cada operación vuelve a escanear. Si hay varios cubos, añade `--device UUID` sustituyendo UUID por el identificador de CoreBluetooth del Mac. El filtro admite CZL-3D8, CZL-3D802, CZL-3D803, 3D802 y 3D803. El nombre filtra candidatos y la respuesta comprueba compatibilidad. Ninguno autentica al propietario.

Si no aparece el cubo, cierra otras aplicaciones que usen el canal BLE, revisa los permisos y repite con `--timeout 15`. Si aparecen TX sin RX de identificación, la herramienta termina con error al vencer el plazo y omite la orden de animación.

## GATT observado en el cubo físico

Servicio `0000fff0-0000-1000-8000-00805f9b34fb`. Para obtener el UUID de cada característica sustituye fff0 por su código.

| Código | Propiedades | Uso en la CLI |
|---|---|---|
| FFF1 | write, notify | Consulta, órdenes y notificaciones |
| FFF2 | read, notify | Solo enumeración |
| FFF3 | write | Solo enumeración |

La CLI se suscribe a FFF1 y escribe con respuesta GATT. Exige AA 55 01 01 como respuesta exacta. Con --device admite también esa firma al inicio de una notificación más larga del UUID seleccionado. Esta es la traza real de la prueba de modo musical.

```text
TX 55 AA 01 00 01
RX AA 55 01 01
TX 55 AA 02 01 0D 05
```

La última escritura terminó sin error. No llegó una confirmación específica del modo durante los 500 ms de escucha posterior. La respuesta AA 55 01 01 pertenece a la identificación.

### Resultado visual del modo musical

Tras enviar `55 AA 02 01 0D 05`, el carrusel dejó de verse. El usuario observó una animación en la cara inferior del cubo. Se iluminaban los cuatro LEDs centrales y las aristas izquierda y derecha, según su punto de vista. El cubo permaneció parcialmente iluminado. El usuario confirmó que el cubo reaccionó a la música. Queda por caracterizar el patrón en reposo.

## Órdenes de la pantalla 3D8

| Acción | Paquete hexadecimal | Evidencia |
|---|---|---|
| Anterior | 55 AA 02 01 08 05 | APK |
| Siguiente | 55 AA 02 01 09 05 | APK |
| Básica | 55 AA 02 01 0C 05 | APK |
| Musical | 55 AA 02 01 0D 05 | APK, escritura GATT y cambio visual confirmado |
| Personalizada | 55 AA 02 01 0E 05 | APK y pruebas físicas con 05 y 02 |
| Antigua | 55 AA 02 01 0F 05 | APK, ensayo cold y comando animation legacy |

El botón de reproducción y pausa corresponde al audio. La pantalla analizada no ofrece una pausa general de LEDs. El modo musical selecciona otro efecto. No garantiza oscuridad en silencio. Los [ajustes de arranque](api.md) se envían únicamente con `startup --send --confirm` y un identificador de dispositivo. Tanto `pattern` como `program` permiten sustituir los dibujos con `--overwrite`. Los ensayos de laboratorio también pueden sustituirlo con `--overwrite`.

## Procedencia y reproducción del análisis

1. Consulta el [manual, página 5](https://attach01.oss-us-west-1.aliyuncs.com/IC/DIY-Manual/14090.pdf#page=5) y descarga el [RAR del fabricante](https://attach01.oss-us-west-1.aliyuncs.com/IC/Datasheet/14090APP.rar).
2. Extrae `14090APP/CZLDIY.1.0.01.apk` sin instalarla. El SHA-256 de la copia revisada es `04f782946e85f1fcff8abc169ce5f4235775cc6677cc016bbef088fe24f6dc90`.
3. Abre la APK como archivo en [JADX](https://github.com/skylot/jadx). Busca en com.CZLDIY las cadenas 55AA02010D05 y 55AA02010905 y revisa los manejadores de los botones que las usan.

Zima identificó en su exportación de JADX los archivos C0000.java (identificación), C3D8.java (control), C00553D8.java (patrones) y C00543D8.java (secuencias). Los nombres dependen de la herramienta. En la comprobación independiente con Androguard se leyó classes.dex y se cotejaron las órdenes de la tabla en 窗口3D8主页, incluido el botón 按钮音乐动画. La APK no se ejecutó.

Según el análisis previo de Zima, la transferencia usa la cabecera `55 AA 04 FF 01` y 48 patrones planos de 8×8, ocho bytes por patrón, bit más significativo primero. Son 389 bytes en total. Se verificaron transferencias con los efectos 05 y 02. Sigue pendiente el direccionamiento volumétrico arbitrario. Tampoco se presupone RGB por LED.

## Modo personalizado del 3D8

Revisión estática independiente de la misma APK con Androguard. Los datos siguientes describen lo que construye la app. Las pruebas físicas se detallan al final.

### Dibujos y animaciones

En 窗口3D8画面设计, el botón de confirmación empaqueta 64 posiciones en ocho bytes. 位00 pesa 128 y 位01 pesa 64. El botón de transferencia recorre los 48 dibujos y antepone `55 AA 04 FF 01` a sus 384 bytes. Este es el mensaje lógico de la aplicación. La fragmentación BLE queda pendiente.

| Dibujo del editor | Ocho bytes, sin cabecera |
|---|---|
| Vacío | `00 00 00 00 00 00 00 00` |
| Solo 位00 | `80 00 00 00 00 00 00 00` |

En 窗口3D8动画设计, el manejador 按钮确认编辑 arma un mensaje de 12 bytes.

```text
55 AA 05 07  NN II FF AA RR CC SS  FF
```

Por orden, los siete campos variables son número de animación, dibujo inicial, dibujo final, acción, repeticiones, cantidad de animaciones activas y avance automático. El último FF es fijo. El editor permite igualar inicio y fin, activar solo la primera de 20 animaciones y elegir avance automático (01) o desactivarlo (02). Esto último evita pasar al siguiente efecto. El efecto actual puede seguir moviéndose. La selección de modo personalizado usa otro mensaje, `55 AA 02 01 0E 05`.

| Acción | Descripción aproximada del menú chino |
|---|---|
| 01 | Rotación por el perímetro |
| 02 | Ascenso con cambio de color |
| 03 | Dibujo por puntos en forma de lluvia |
| 04 | Barrido de ida y vuelta con ocho imágenes entre frente y fondo |
| 05 | Dibujo en el panel frontal |
| 06 | Avance por la capa superior de delante hacia atrás |
| 07 | Variante musical de 06 |
| 08 | Avance del conjunto desde el fondo hacia el frente |
| 09 | Imagen que salta al ritmo de la música |

### Cómo distinguir una imagen plana de un volumen

La prueba autorizada sustituye el banco sin copia de respaldo. La app prepara los 48 dibujos juntos y se podrían sobrescribir los existentes. No hay una lectura de respaldo verificada.

1. Con la acción 05 y un dibujo vacío, comprobar si el firmware añade luces durante el trazado o al repetir el efecto. Observar los indicadores por separado.
2. Repetir con un solo bit activo y comprobar si aparece un único punto estable en el frontal.
3. Con la acción 04, usar ocho dibujos, siete vacíos y uno con el mismo bit. Cambiar únicamente su posición en la secuencia. Observar de lado si el punto permanece a distintas profundidades o viaja con el barrido. Para distinguir persistencia de barrido, grabar también varios puntos asimétricos en capas diferentes.

El [inventario del manual, página 2](https://attach01.oss-us-west-1.aliyuncs.com/IC/DIY-Manual/14090.pdf#page=2) distingue 512 RGB de 3 mm y cuatro RGB D1–D4 de 5 mm. El dibujo contiene un bit por posición y carece de campos RGB. No se ha encontrado en los controles 3D8 una orden de apagado general, una dirección XYZ directa ni un control para D1–D4. La APK no permite descartar funciones adicionales del firmware.

## Pruebas de dibujo frontal

La aplicación llama a BluetoothLeService.writeCharacteristic con el banco completo. Bleak envía una escritura con respuesta por mensaje. La fragmentación de transporte queda en manos del sistema. El éxito de la escritura GATT no demuestra que el firmware haya aplicado el dibujo.

La CLI verifica primero la identidad. Después envía el banco de 389 bytes, espera un segundo, configura el primer efecto con `55 AA 05 07 01 01 01 05 01 01 02 FF`, espera otro segundo y selecciona el modo personalizado con `55 AA 02 01 0E 05`. Las esperas son una decisión del cliente. El efecto 05 puede añadir movimiento al dibujo.

### Color

Los manejadores 按钮00 y 按钮01 alternan 位00 y 位01 entre 0 y 1. El editor usa imágenes de interfaz como kong.jpg para representar el estado. No se encontró una selección RGB que se transmita en los dibujos. La [ficha del 14090](https://www.icstation.com/light-cube-8x8x8-cube-colorful-audio-spectrum-display-p-13961.html) describe el cambio automático de color. La ubicación de la lógica de color y el control independiente de D1–D4 siguen sin determinarse.

### Resultados físicos

- Banco vacío con acción 05. El usuario confirmó que se apagaron los 512 LEDs. Los cuatro de la base siguieron activos. Esto permite oscurecer la matriz sin apagar el dispositivo.
- Al reconectar en modo personalizado llegó una notificación de 182 bytes encabezada por AA 55 01 01 y otra con ceros. Los datos adicionales no se interpretan. Los dos primeros intentos con validación estricta terminaron antes de escribir.
- Con el mismo UUID explícito se completaron las escrituras del banco con el primer dibujo `00 00 00 10 00 00 00 00` y los otros 47 vacíos, la configuración frontal y la selección personalizada.
- Observación del usuario con el dibujo (3, 3). Se ve un punto blanco en la posición solicitada y un brillo rojo tenue en toda la columna. El banco contiene un único bit activo. No se ha demostrado aislamiento óptico del punto, selección de color ni control de la profundidad.
- En (3, 3) el punto permaneció blanco y la columna roja era vertical. Se envió (5, 3) con la misma acción 05, cambiando el cuarto byte del primer dibujo de 10 a 04 en hexadecimal. Escrituras GATT completadas. El usuario confirmó que la columna roja vertical se desplazó con el punto. El brillo sigue a la posición activa en estas dos pruebas. Su causa sigue abierta.

### Comparación de efectos y brillo

El usuario ha observado puntos sin iluminación residual de la columna en algunas animaciones de fábrica. Esto permite comparar efectos, aunque todavía se desconoce la causa de la diferencia.

- Acción 05, puntos (1, 3) y (5, 3). Dos puntos blancos y dos columnas rojas verticales, más tenues que en la prueba de un punto. Observación visual sin medición fotométrica.
- Con el mismo dibujo de dos puntos, dos consultas consecutivas devolvieron notificaciones de 182 bytes. De los 178 bytes tras la firma, 51 y 50 respectivamente eran distintos de cero. El contenido varía sin cambiar el dibujo. No hay evidencia de que represente una paleta de color.
- En el manejador 蓝牙BLE$通道数据改变 de la pantalla principal, la APK recorre los bytes para mostrarlos en hexadecimal y comprueba los índices 0 a 3 para reconocer AA 55 01 01. Esa identificación es compatible con los dos tamaños de respuesta observados.
- Acción 05, dibujo completo. El usuario confirmó la cara frontal. El blanco era desigual, con algunos puntos amarillentos y parpadeo rojizo en (5, 7). Todos recibieron el mismo valor binario. Falta comprobar si el parpadeo se repite en esa posición con otros dibujos.
- Acción 02, punto (5, 3). Escritura completada con el mismo dibujo de la prueba individual frontal. Solo cambió el byte de acción de 05 a 02 en la configuración. El usuario observó la matriz apagada. Se configuró una sola repetición, por lo que pudo haber un efecto breve antes de la observación.
- Acción 02, dibujo completo. Escritura completada con la misma configuración de una repetición. El usuario confirmó el cambio de color, señaló un posible fallo en (0, 5, 7) y observó una columna apagada. No se ha confirmado una avería.

### Prueba propuesta para separar brillo residual y color

Mantener la acción 05 y el punto (5, 3) como referencia. Comparar un segundo punto en la misma fila (1, 3) con uno en la misma columna (5, 1). Fijar exposición y balance de blancos de la cámara si se graba. Repetir con otra columna para evitar confundir un defecto local con el efecto de compartir fila o columna. Registrar por separado color del punto, brillo de vecinos y profundidad. La orientación XYZ queda por calibrar.

El [análisis de Analog Devices](https://www.analog.com/en/resources/technical-articles/eliminating-ghostimage-currents-in-colorled-display-systems-using-the-max69728211max6975-led-drivers.html) describe corrientes residuales en matrices multiplexadas con otros controladores. Es una explicación posible. Falta identificar el circuito del 14090. Los tiempos entre escrituras BLE no equivalen a los tiempos de barrido eléctrico.

### Columna frontal 5, acción 05

- (5, 1) y (5, 3). Ambos puntos blancos. El usuario observó mayor intensidad roja en la columna y el mismo brillo residual en el LED intermedio que en los demás puntos sin activar.
- Columna completa, de (5, 0) a (5, 7). Se enviaron ocho bytes 04 en el primer dibujo. El usuario observó los ocho puntos blancos sin fallos de color. El parpadeo rojizo de (0, 5, 7) observado con la cara completa no se reprodujo en esta prueba. No se ha confirmado un defecto permanente.

### Fila frontal 3, acción 05

- Fila completa. El usuario observó ocho LEDs blancos uniformes sin iluminación residual visible.
- Con uno, tres y cuatro puntos contiguos desde (0, 3), el usuario observó que el brillo rojo residual de las columnas disminuía al aumentar el número de puntos encendidos en la misma fila. Con cuatro ya no era perceptible. El umbral visual observado se limita a esta configuración.
- En contraste, al añadir un segundo punto en la misma columna y en otra fila, el brillo residual aumentó. Con cuatro puntos alternos (0, 2, 4 y 6) en la fila 3 tampoco se percibió brillo residual en las columnas. En esta fila, los patrones F0 y AA dieron el mismo resultado visual. Falta comprobar otras filas.

### Diagonal y color

Con la acción 05 y el dibujo 80 40 20 10 00 00 00 00 se vieron cuatro puntos y brillo rojo en las cuatro columnas. A igualdad de puntos totales, repartirlos entre cuatro filas cambió el resultado frente a cuatro en la misma fila. Esto apoya una dependencia de la distribución por fila sin identificar su causa eléctrica.

Se conservó el dibujo y se escribió la configuración 55 AA 05 07 01 01 01 02 09 01 02 FF seguida de la selección personalizada. Solicita nueve repeticiones del ascenso. No se contó el número de ciclos observados. No se envió un color RGB.

En la acción 02, el usuario observó la diagonal desde arriba durante el movimiento. Los cuatro puntos cambiaron de color simultáneamente, sin relación visible con la altura. La secuencia pareció aleatoria. Falta comparar varios inicios idénticos para determinar si se repite. La sincronía es compatible tanto con una señal común como con LEDs que inician su ciclo juntos. No demuestra que exista un selector RGB global o individual.

Prueba de repetibilidad propuesta. Conservar el banco y relanzar el modo personalizado tres veces con `uv run python -m cube animation custom --device UUID`. Comprobar primero que cada orden reinicia el movimiento. Anotar los primeros tres colores de cada ejecución y si algún punto se desfasa. Si la orden no reinicia el efecto, repetir la configuración con `effect rise --loops 9` y el mismo UUID.

El usuario observó cambios bruscos de color y cierta transición gradual en un LED. Antes de desconectar se enviaron el banco vacío, la configuración frontal 05 y la selección personalizada. Las escrituras GATT terminaron sin error. Esta vez no hubo confirmación visual del apagado. No se volvió a conectar el cliente durante la investigación.

El [estudio del color](color.md) contrasta el esquema eléctrico con la APK y presenta una prueba cruzada en la capa superior. La primera transmisión de 06 se documenta a continuación.

### Acción 06, primera prueba A

El cubo respondió con AA 55 01 01. Se enviaron únicamente el dibujo A en el puesto 1, otros 47 dibujos vacíos, la configuración y la selección personalizada. Se completaron las tres escrituras GATT. El dibujo B del generador local no se cargó.

```text
55 AA 04 FF 01  55 F0 55 F0 0F AA 0F AA  [376 bytes a cero]
55 AA 05 07  01 01 01 06 03 01 02  FF
55 AA 02 01 0E 05
```

La primera orden define los puntos. La segunda solicita la acción 06 y tres repeticiones. La tercera selecciona el modo personalizado. Para repetir con el mismo banco se puede usar `uv run python -m cube effect top --loops 3 --device UUID`.

**Resultado A.** El usuario observó desplazamiento por la capa superior y distintos colores simultáneos. En el último fotograma reaparecieron columnas rojas. Falta determinar si en ese instante cambió el número de puntos realmente visibles. Cuatro puntos por fila del dibujo no garantizan cuatro en cada fila durante la salida del efecto.

### Acción 06, comparación B

Se sustituyó A por B (`F0 AA F0 AA 55 0F 55 0F`) en el puesto 1, con los demás dibujos vacíos. Se mantuvo idéntica la configuración de tres repeticiones. Se completaron las escrituras. La orden para repetir el efecto usa ahora B. Esta prueba usó dos cargas individuales, a diferencia del banco conjunto del generador local.

**Resultado B.** El usuario percibió un resultado similar a A. No pudo distinguir si los colores cambiaron de posición. Las columnas rojas se observaron en el primer fotograma, solo en la cara frontal. Falta comparar a menor velocidad. La aplicación no expone un ajuste de velocidad en la configuración de 06. El mando indica 100+ para reducir la velocidad, pendiente de verificar en el modo personalizado.

### Cambio del banco durante 05

Se cargó (3,3), configuración frontal 05 y modo personalizado. Se observó el punto fijo con columna roja. Tras desconectar, reconectar e identificar el mismo UUID, solo se escribió el banco de 389 bytes con (5,3). El cuarto byte del dibujo pasó de 10 a 04. GATT confirmó la escritura y durante los dos segundos posteriores no se recibieron notificaciones FFF1. El usuario vio desplazarse el punto y la columna con un parpadeo o cambio de color.

El nuevo dibujo se hizo visible sin reenviar configuración ni modo. Queda por distinguir si el firmware reinicia el efecto al recibir el banco, si hay una pausa al actualizarlo o si influyó la reconexión. Véase el [control con banco idéntico](lab.md#navegador-interactivo).

[Cómo funciona la app Android CZLDIY](apk.md)

### Latido

El cubo respondió `AA 55 01 01`. Tras cargar el [banco de Latido](../examples/latido.yaml) se enviaron las dos configuraciones y una única selección de modo personalizado.

| Paquete | Resultado confirmado por observación directa del usuario |
|---|---|
| `55 AA 05 07 01 01 02 05 03 02 01 FF` | Tres ciclos alternando el corazón pequeño y el grande en el frontal |
| `55 AA 05 07 02 02 02 02 02 02 01 FF` | Dos ascensos del corazón grande con cambios de color |
| `55 AA 02 01 0E 05` | Reproducción de la secuencia completa y retorno automático al primer efecto |

Con dos animaciones activas y avance habilitado en ambas, el propio cubo ejecutó las transiciones sin nuevas órdenes BLE. Esta prueba valida dos ranuras. El límite de 20 procede del editor de la APK.
