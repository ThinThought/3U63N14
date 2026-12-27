# Cómo se programa el 3D8 desde CZLDIY

[Registro BLE](bluetooth.md) · [Prueba en frío](cold-0914.md) · [Archivo publicado por ICStation](https://attach01.oss-us-west-1.aliyuncs.com/IC/Datasheet/14090APP.rar)

El archivo se llama `CZLDIY.1.0.01.apk`. Su AndroidManifest.xml declara `com.CZLDIY`, versionName `1.1` y versionCode `1`. Se verificó la huella SHA-256 indicada en el registro BLE. La revisión se hizo sobre el manifiesto, los recursos y el desensamblado de classes.dex, sin instalar la aplicación.

## Recorrido del usuario

| Pantalla | Qué hace el usuario | Qué hace la app |
|---|---|---|
| 主窗口 | Conectar e identificar | Envía la consulta y habilita la pantalla del modelo reconocido |
| 窗口3D8主页 | Elegir un modo, cambiar de animación, controlar audio o ajustar el próximo arranque | Envía una orden corta según el botón |
| 窗口3D8画面设计 | Elegir una de 48 casillas, dibujar y confirmar | Guarda ocho bytes en la base de datos del teléfono |
| La misma pantalla, 下载数据 | Transferir dibujos | Lee las 48 casillas locales y escribe el banco completo en FFF1 |
| 窗口3D8动画设计 | Elegir una de 20 animaciones y confirmar sus parámetros | Envía una configuración de 12 bytes |
| 窗口3D8主页, 自定动画 | Seleccionar el modo personalizado | Envía 55 AA 02 01 0E 05 |

Estas operaciones se pueden distinguir por los manejadores de los botones. El orden de navegación del usuario puede variar.

## Qué almacena el teléfono

En 窗口3D8画面设计, el método 创建完毕 prepara mydata.db y la tabla mytable con las columnas id y value. Los registros iniciales 1–7 forman CZL-DIY, 8 y 9 representan corazones de distinto tamaño, 10–16 son los dígitos 0–6 y 17–48 están vacíos. Son ejemplos de la app. Se desconoce qué dibujos venían de fábrica en el cubo.

El botón 确认 empaqueta las 64 posiciones binarias y modifica el registro local. El botón 下载数据 recorre los identificadores del 1 al 48 y envía los 389 bytes en una llamada de la app. En la biblioteca BLE se observan setValue y writeCharacteristic. La pila Bluetooth puede fragmentar esa escritura. El mensaje de transferencia completada se muestra tras llamar a la biblioteca, sin esperar una confirmación visual del cubo ni leer el banco de vuelta.

## Cómo se programa una animación

Los botones 动画01 a 动画20 asignan la variable 动画序号. Pulsar uno cambia el destino de la edición. No hay una orden de reproducción inmediata en esos manejadores. Al confirmar, 按钮确认编辑 toma los índices de los seis desplegables y suma uno a cada uno. El único ajuste de rango observado en este método es subir el dibujo final al inicial si era menor.

| Posición desde cero | Campo | Elección del editor |
|---|---|---|
| 4 | Animación que se edita | 1–20 |
| 5 y 6 | Primer y último dibujo | 1–48, inclusive, pueden coincidir |
| 7 | Acción | 1–9, el primer elemento envía 01 |
| 8 | Repeticiones | 1–9 |
| 9 | Número de animaciones activas | 1–20, la interfaz describe las primeras N |
| 10 | Pasar a la siguiente animación | 01 sí, 02 no |

La cabecera es `55 AA 05 07` y el último byte es `FF`. El temporizador de la interfaz resalta botones mediante el color de la fuente. No transmite fotogramas. El manejador de confirmación envía solo la configuración. Seleccionar personalizado es una acción independiente. Desactivar el avance entre animaciones permite que el efecto siga moviéndose dentro de una animación.

La etiqueta 04前后往复描绘8个画面 describe un recorrido de ida y vuelta de ocho dibujos. El editor permite seleccionar un solo dibujo incluso con 04. Esto deja abierta la conducta del firmware ante rangos cortos. En los siete registros disponibles al revisar la APK, todas las configuraciones 04 usaban ocho dibujos. La primera fase 04 del plan sweep ya prepara el caso de uno solo. El resultado podría ser un dibujo que se desplaza, una imagen fija o un rango ignorado.

## Qué interpreta al recibir datos

主窗口, 蓝牙BLE$通道数据改变, recorre los bytes para formar el registro hexadecimal. Para el 3D8 compara las posiciones 0–3 con AA 55 01 01. Asigna CZL-3D802 a la variable de modelo y muestra CZL-3D803 en el aviso. La discrepancia aparece en la propia app. En esa rama no se encontró un decodificador de los 255 bytes adicionales de algunas consultas ni un mecanismo que los reúna con la notificación siguiente para recuperar dibujos.

## Consecuencia para 3U63N14

Conviene separar en la API la edición local, la carga del banco, la configuración de una animación y la selección del modo. La [prueba de Latido](bluetooth.md#latido) confirmó el encadenamiento en el cubo con dos animaciones activas. El valor de acción 00 queda fuera del menú normal. No aparece un control de profundidad fija, color por punto, pausa de la matriz ni apagado de los cuatro indicadores en estas pantallas.
