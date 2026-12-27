# Control del color en el ICStation 14090

[Proyecto](../README.md) · [Registro de las pruebas BLE](bluetooth.md) · [Experimento reproducible sin hardware](../cube/experiments/color.py)

**Objetivo**. Que una orden de Python pueda hacer que un LED físico concreto se vea de un color elegido, en un instante elegido, conservando el firmware original.

**Resultado de la investigación**. Podemos mandar la posición de un punto frontal y seleccionar un efecto que cambia de color. No hemos encontrado cómo enviar sus tres componentes de color al cubo. La vía con más posibilidades de obtener algún control cromático con el hardware actual es medir si el tono depende del tiempo que lleva encendido cada punto. Si funciona, la primera meta será elegir entre unos pocos colores durante ventanas de tiempo reproducibles.

## 1. Qué hay conectado realmente

El [esquema oficial, página 3](https://attach01.oss-us-west-1.aliyuncs.com/IC/DIY-Manual/14090.pdf#page=3) permite seguir las señales hasta los conectores. El dibujo representa dos STC8A8K64S4A12, U1 y U2. Las serigrafías de la unidad concreta no se han verificado. El manual representa un módulo CZL-BT01, mientras que la foto de la página 14 muestra CZL-BT02. Hay que contar con posibles diferencias de revisión.

| Señales del esquema | Conexión física | Qué permite deducir |
|---|---|---|
| X-OUT00…07, 10…17, hasta 70…77 | 64 columnas verticales | Una línea por columna |
| Y-IN0…Y-IN7 | Ocho planos horizontales | Un común por altura, con Y0 arriba |
| LED0…LED3 | Cuatro indicadores KD1…KD4 con ánodos a VCC | Van a U1 por separado y quedan fuera del dibujo |

Las [páginas 16 a 18](https://attach01.oss-us-west-1.aliyuncs.com/IC/DIY-Manual/14090.pdf#page=16) muestran dos patillas por LED, la larga positiva hacia la placa. La [página 22](https://attach01.oss-us-west-1.aliyuncs.com/IC/DIY-Manual/14090.pdf#page=22) muestra cómo se reúnen los retornos de cada altura. Así, un LED recibe la diferencia de tensión entre una columna y una capa. Las coordenadas de la API son una convención de software, independiente del nombre de esas señales.

En una [matriz RGB multiplexada de referencia de Texas Instruments](https://www.ti.com/tool/TIDA-00161), cada posición tiene tres emisores controlables. El controlador selecciona una fila y, durante ese turno, modula por separado la corriente de R, G y B mediante [PWM por canal](https://www.ti.com/product/TLC5958). Por ejemplo, para rojo puro solo habilita el canal rojo del punto. La selección de la fila decide **dónde** y las tres intensidades deciden **qué color**. El esquema del 14090 no presenta esos tres canales accesibles por punto. Tampoco muestra una entrada de datos RGB separada en cada LED.

Dos terminales no bastan para identificar el circuito interno. [Tim documentó con osciloscopio](https://cpldcpu.github.io/2022/01/23/controlling-rgb-leds-with-only-the-powerlines-anatomy-of-a-christmas-light-string/) una familia que decodifica pulsos sobre la alimentación. Era una guirnalda diferente. Para aplicar ese mecanismo aquí haría falta evidencia del mismo tipo de receptor y de una función del firmware que genere los pulsos. El tiempo entre escrituras BLE no equivale al tiempo eléctrico entre pulsos de una columna.

## 2. Qué permite la aplicación

Se revisaron las llamadas de escritura en el código Dalvik de [CZLDIY 1.0.01](https://attach01.oss-us-west-1.aliyuncs.com/IC/Datasheet/14090APP.rar), sin ejecutar el APK. El [registro BLE](bluetooth.md) incluye su huella y los formatos. Para reproducir la revisión hay que contar sitios de llamada a 写入数据, no asumir que cada llamada representa un comando distinto.

| Pantalla | Sitios | Contenido |
|---|---:|---|
| 主窗口 | 1 | Identificación compartida |
| 窗口3D8主页 | 16 | Audio, efectos y ajustes de arranque |
| 窗口3D8画面设计 | 1 | 48 dibujos binarios, ocho bytes por dibujo |
| 窗口3D8动画设计 | 1 | Secuencia de dibujos, efecto, repeticiones y avance |

Las cuatro rutas usan FFF0/FFF1. Hay además una utilidad genérica de entrada hexadecimal en la pantalla de conexión. No define una orden de color. No se hallaron parámetros para una paleta, una intensidad por canal, una duración eléctrica ni un control de los cuatro indicadores en los mandos 3D8. Las características FFF2 y FFF3 observadas por el Mac tampoco aparecen como destinos explícitos de estos mandos. El firmware podría tener funciones ajenas a esta versión de la app.

El efecto 02 se llama 画面变色的上升, ascenso con cambio de color. La etiqueta de 06 es 顶层从前往后推进, avance por la capa superior de delante hacia atrás. El 06 es especialmente útil porque podría mantener la misma altura mientras cambia el tiempo durante el que cada punto queda activo.

## 3. Por qué el blanco fijo y los cambios de color pueden coexistir

La [ficha de ICStation para el 14090](https://www.icstation.com/light-cube-8x8x8-cube-colorful-audio-spectrum-display-p-13961.html) describe cambio automático de color. Otros componentes ayudan a plantear mecanismos comprobables, sin atribuirles la identidad del LED del cubo.

- [SparkFun comercializa un RGB de 3 mm](https://www.sparkfun.com/led-3mm-cycling-rgb-fast.html) cuyo ciclo autónomo combina degradados y saltos de color. Ver ambos comportamientos no demuestra aleatoriedad.
- [SDG Electronics, ensayo a partir de 4 min 49 s](https://www.sdgelectronics.co.uk/electronics-projects/rgb-auto-colour-change-led-hack-pwm-christmas-star/), observó en otro modelo un destello blanco en cada arranque, seguido de rojo. En determinadas condiciones la lógica interna seguía avanzando sin luz visible. Por eso un intervalo oscuro no prueba que el ciclo se haya reiniciado.
- La [ficha XL-2835RGBC-KS, página 2](https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/6472/5962_XL-2835RGBC-KS%20%20%202835%E4%B8%83%E5%BD%A9%E5%BF%AB%E9%97%AA.pdf#page=2) muestra un programa interno que incluye blanco, cian, azul y después otras combinaciones y saltos. Es un encapsulado SMD diferente. Sirve para buscar secuencias repetidas, no para asignar tiempos al cubo.
- [La inspección de un chip RGB por Mikhail Svarichevsky](https://3.14.by/en/read/candle-flicker-LED-LFSR-RC-oscillator-RGB) encontró una secuencia determinista con variaciones de frecuencia entre unidades. Dos puntos que arrancan juntos podrían separarse gradualmente.

**Hipótesis de trabajo.** Con el efecto frontal 05, un barrido que interrumpa la alimentación podría dejar visible sobre todo el blanco inicial. Con 02, el firmware podría permitir intervalos de alimentación más largos o conservar la fase del ciclo entre barridos. El cambio simultáneo de los cuatro puntos encaja tanto con arranques simultáneos como con una orden de color común. Aún no hemos medido las señales. Una fila horizontal completa con 05 seguía blanca aunque ocupase una sola altura. Por eso la geometría por sí sola no explica el cambio.

El rojo residual merece una medida aparte. [Analog Devices describe corrientes parásitas en matrices multiplexadas](https://www.analog.com/en/resources/technical-articles/eliminating-ghostimage-currents-in-colorled-display-systems-using-the-max69728211max6975-led-drivers.html). La foto de la página 17 del manual muestra un LED rojo durante la prueba con multímetro, antes del montaje del controlador. Es compatible con que aparezca rojo sin una orden digital de rojo. Ni la foto ni la correlación con los puntos activos identifican la causa exacta. No contaremos la luz residual como un color solicitado.

## 4. Prueba A/B para separar tiempo y posición

**Preparada sin conexión.** Desde la raíz, `uv run python -m cube.experiments.color` calcula los mensajes y muestra las secuencias sin escanear ni transmitir. Se probaron A y B por separado en la ranura 1. Se vieron colores simultáneos con A y un aspecto similar con B. Falta comparar los mismos puntos en vídeo. Una futura transferencia del banco reemplazaría los 48 dibujos. El banco propuesto coloca A y B en las posiciones 1 y 2 para poder cambiar entre ellas sin reescribir los dibujos.

| Dibujo | Ocho filas en hexadecimal | Punto de la línea 0 | Punto de la línea 1 |
|---|---|---|---|
| A | `55 F0 55 F0 0F AA 0F AA` | `01010101` | `11110000` |
| B | `F0 AA F0 AA 55 0F 55 0F` | `11110000` | `10101010` |

Los dos dibujos tienen **32 puntos, cuatro por fila y cuatro por columna**. Ambos son simétricos al intercambiar los ejes. Si 06 desplaza una fila o columna por paso, cada LED de una línea recorrida ve cuatro pasos activos de ocho. En A, cuatro líneas reciben encendidos aislados y las otras cuatro reciben cuatro pasos seguidos. En B intercambian sus papeles. Se conserva el número de puntos por línea, aunque la corriente y el tiempo de alimentación real podrían variar. En la entrada y salida del dibujo puede verse solo parte del patrón.

1. **Verificar el movimiento.** Mirar desde arriba y confirmar que las filas pasan por una posición fija. Si la matriz salta entera o el efecto modifica el dibujo, no interpretar las secuencias como tiempos.
2. **Comparar A, B y A de nuevo.** Observar las mismas posiciones físicas, idealmente en vídeo con exposición y balance de blancos fijos y sin saturar. Seguir un LED fijo, no el punto que parece desplazarse. Comparar el último paso encendido de cada grupo y separar tono de brillo. Repetir con otra frecuencia de grabación si aparecen bandas.
3. **Variar únicamente la velocidad.** El [mando del kit, página 4](https://attach01.oss-us-west-1.aliyuncs.com/IC/DIY-Manual/14090.pdf#page=4) asigna menor y mayor velocidad a 100+ y 200+. Comprobar si afectan a 06. Si el mismo cambio cromático llega tras un tiempo parecido pero en otro paso, apoyaría un reloj independiente del avance del dibujo.
4. **Buscar un resultado predictivo.** Si un tono sigue al encendido largo y cambia de posición al invertir A/B, repetir con otras duraciones. Estimar para cada tono un intervalo desde el encendido y probar en otro dibujo antes de ofrecer ese color en la API. Si solo cambia el brillo, no hay evidencia de selección cromática. Si los tonos siguen al mismo LED, estudiar diferencias físicas. Si todos cambian juntos independientemente de su historial, estudiar una secuencia global.

Un resultado positivo permitiría intentar programar **cuándo** aparece un tono concreto en la capa superior. Para un instante objetivo T y un retardo de color medido d, la idea sería activar el punto en T − d. Hay que comprobar además si se puede conservar el tono, si el estado se reinicia y si el firmware permite combinar esos tiempos en otros planos. Hasta entonces, RGB arbitrario e independiente en los 512 puntos sigue sin demostrarse.

## 5. Corriente y selección de color

Se verificaron los 64 manejadores de los botones 00 a 77 de 窗口3D8画面设计 y se cotejaron las 64 lecturas del empaquetador. Cada botón almacena 0 o 1 en su variable 位. Ninguno guarda un nivel. En la configuración transmitida para la [prueba A](bluetooth.md#acción-06-primera-prueba-a), 06 selecciona un efecto y 03 es el número de repeticiones. No hay un valor de corriente ni un índice de paleta identificado.

La [nota de Analog Devices sobre regulación de LEDs](https://www.analog.com/en/resources/technical-articles/high-voltage-boost-led-controller-led-dimming.html) distingue variación de corriente durante el encendido y modulación del tiempo encendido. La corriente puede modificar la cromaticidad. No conocemos la respuesta de los componentes de esta unidad. Un cambio de tonalidad no demuestra una selección independiente de rojo, verde y azul.

Para separar los dos efectos de forma indirecta, mantener un punto en la misma ubicación y con la misma secuencia de pasos en 06. Variar solo el número de otros puntos activos en el mismo paso. Comparar después A y B con el mismo número de puntos por fila. Una dependencia de los vecinos sugeriría estudiar la carga compartida. Una dependencia del historial sugeriría estudiar el tiempo de activación. La confirmación eléctrica requeriría medir la corriente durante los pulsos.

## 6. Identificar el LED del kit

El [manual de 14090](https://attach01.oss-us-west-1.aliyuncs.com/IC/DIY-Manual/14090.pdf#page=1) especifica RGB difuso de 3 mm. La página 8 distingue revisiones de placa. La ficha de ICStation indica cambio automático sin precisar dónde se genera. Falta el número de parte. Existen LEDs difusos de dos patillas de 3 mm con ciclo [lento](https://www.smcomponents.com.au/products/3mm-rgb-slow-flashing-led-light-emitting-diode-100pcs-f3-diffused-round-top) y [rápido](https://www.smcomponents.com.au/products/3mm-rgb-fast-flashing-led-light-emitting-diode-100pcs-f3-diffused-round-top). Una foto exterior por sí sola difícilmente distinguirá estos modelos.

La [ficha del Lumimax LED3RGBFF](https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/8915/LED3RGBFF.pdf) ofrece una comparación concreta. Tiene lente transparente, circuito integrado y un ciclo nominal de 12,5 s ±20 % con degradados y saltos. Su tensión directa típica a 20 mA es inferior para rojo que para verde y azul. Son datos de otro componente. No permiten inferir la corriente admisible del kit ni seleccionar un tono aplicando esa tensión.

### Ensayo decisivo con un sobrante original

1. Buscar la etiqueta de la bolsa y un LED de matriz sobrante, evitando los indicadores de 5 mm. Conservar una foto de ambos lados y la etiqueta. No desmontar el cubo.
2. Si se dispone de un probador de LED con corriente limitada compatible con el componente, grabar 60 s de alimentación constante a exposición fija. Evitar la conexión directa a USB, pilas o GPIO. Sin especificaciones o equipo adecuado, pasar al ensayo óptico del cubo.
3. Repetir tres arranques tras 10 s sin alimentación. Registrar primer tono, orden, tiempo hasta el rojo y deriva. Si se repite, comparar pausas más cortas. Si hay dos sobrantes, comparar sus ciclos por separado.
4. Si cambia por sí solo con alimentación continua, hay generación autónoma en el componente. Si queda rojo con el multímetro, la excitación puede ser insuficiente para el ciclo. Un resultado negativo en esas condiciones es inconcluyente.
5. Contrastar la secuencia con el vídeo del cubo. Un retardo repetible al rojo daría una ventana temporal que habría que reproducir en un ensayo independiente. Mantener el rojo a voluntad exigiría además controlar el ciclo o descubrir una orden específica.

Para pedir confirmación a [ICStation](https://www.icstation.com/contact_us.php), adjuntar foto de la revisión y preguntar por el número de parte, ficha, secuencia de arranque, tiempo mínimo de reinicio sin alimentación y posibilidad de fijar un color por FFF1 en el 14090. No se ha contactado al proveedor.
