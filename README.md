# ClipFit

Comprime vídeos en tu dispositivo y elige cuándo compartirlos. El tamaño inicial es de 20 MB.

- **Windows y macOS** · [Descargar ClipFit 3.2](https://github.com/eloi699/ClipFit/releases/tag/v3.2.0)
- **Android 10 o posterior** · [Descargar el APK de prueba 0.1.0](https://github.com/eloi699/ClipFit/releases/download/android-v0.1.0/ClipFit-Android-0.1.0.apk) · [Código e instrucciones](android/README.md)

## Android

En la galería, selecciona un vídeo y pulsa **Compartir → ClipFit**. Elige el tamaño y pulsa **Comprimir**. Puedes compartir el resultado o guardarlo en Movies/ClipFit. Esta versión de desarrollo se ha probado en un emulador Android.

## Windows y macOS

### Tamaño de salida

Abre el menú del triángulo verde de ClipFit y entra en **Tamaño de salida**. Elige un valor rápido o pulsa **Personalizar…** para indicar de 1 a 2000 MB enteros. Cada MB equivale a 1.000.000 bytes. La selección se guarda en el equipo y se aplica al siguiente vídeo, tanto al arrastrar como al usar el atajo o el selector de archivos. Comprueba el límite que admite tu chat antes de elegir un tamaño mayor.

### Zona flotante

Con ClipFit abierto en segundo plano, empieza a arrastrar un archivo en Finder. La tarjeta aparece automáticamente en la pantalla del puntero, aunque Discord esté cerrado. Solo admite un vídeo local cada vez. Suéltalo dentro de la tarjeta **ClipFit**. Cuando indique **Listo**, arrastra la misma tarjeta hasta el chat y confirma el envío en Discord. No modifica el cliente, no pulsa Enviar y no cambia tu portapapeles en este modo.

Si el vídeo ya cabe, se ofrece el original sin recodificar. La tarjeta queda abierta hasta que arrastres el resultado o la cierres con ×. Durante la compresión, × cancela el proceso. Si descartas el arrastre de salida, puedes repetirlo. La copia permanece junto al original.

Si no aparece la tarjeta, elige **Mostrar zona flotante** en el menú de ClipFit. Si sueltas el archivo fuera de la zona, esta se oculta automáticamente. En Windows, el sistema confirma el tipo de archivo solo cuando entra en la tarjeta, así que otros arrastres también pueden mostrarla. El arrastre manual se ha probado en Mac. En Windows se comprueban automáticamente la compresión y el arranque.

### Atajo de teclado

1. Extrae el ZIP. En Windows x64 conserva toda la carpeta y abre ClipFit.exe. En macOS 14 o posterior, mueve ClipFit.app a Aplicaciones y ábrela. Hay versiones para Apple Silicon e Intel.
2. Busca el triángulo verde en la barra superior del Mac o en la bandeja de Windows. Desde su menú puedes activar **Abrir al iniciar sesión**. Desactiva esta opción antes de mover o borrar la aplicación.
3. Copia un archivo de vídeo en Finder o el Explorador. Pulsa **⌘ + Mayús + D** en Mac o **Ctrl + Mayús + D** en Windows. El icono cambia a amarillo mientras trabaja. Puedes consultar el progreso o cancelar desde el menú.
4. Cuando esté listo, pega en Discord con **⌘ + V** o **Ctrl + V** y confirma el envío. Si tu cliente no acepta archivos pegados, usa **Mostrar en carpeta** y arrastra el MP4 al chat.

El resultado se guarda junto al original sin sobrescribirlo. Si ya cabe, se copia el archivo original. Si copias otra cosa mientras se procesa un vídeo del portapapeles, usa **Volver a copiar resultado**. También puedes usar **Elegir vídeo**. Al salir se libera el atajo global, que puede coincidir con el de otras aplicaciones.

Los paquetes no llevan firma de desarrollador verificada. El sistema puede mostrar una advertencia o bloquear su apertura.

### Velocidad y calidad

ClipFit intenta usar VideoToolbox en Mac o NVIDIA, Intel y AMD en Windows, según la compatibilidad de FFmpeg y tus controladores. Si falla, usa x264 en CPU con el ajuste veryfast. Calcula la tasa de bits para una pasada y vuelve a intentarlo si se pasa del límite. La velocidad depende del equipo y del vídeo.

La salida usa H.264, hasta 1080p en formato 16:9 y hasta 30 fps. Conserva la primera pista de audio en AAC estéreo si existe. Omite subtítulos y pistas adicionales. Los clips largos pierden más detalle y pueden requerir un recorte previo. Si sobran bytes, se añade un bloque MP4 estándar `free` para alcanzar el tamaño exacto sin cortar el vídeo. Ese relleno no mejora la imagen.

### Ejecutar desde el código

Con Python 3.12, ejecuta en un entorno virtual:

```sh
python -m pip install -r requirements.txt
python check.py
python app.py
```

Para generar la aplicación en tu plataforma ejecuta `python build.py`. El resultado queda en `dist/`.

### Componentes

La interfaz utiliza [PySide6 y Qt](https://doc.qt.io/qtforpython-6/licenses.html). Se distribuye FFmpeg como ejecutable independiente de [imageio-ffmpeg 0.6.0](https://github.com/imageio/imageio-ffmpeg/tree/v0.6.0), con libx264. Consulta las [fuentes y configuración de compilación](https://github.com/imageio/imageio-ffmpeg/tree/v0.6.0/binaries), el [código fuente de FFmpeg](https://ffmpeg.org/releases/) y la [licencia GPL](https://www.gnu.org/licenses/gpl-3.0.html). Puedes consultar la configuración y licencia de cada binario con las opciones `-buildconf` y `-L`.

### Publicar una versión verificada para macOS

Los ZIP de la versión 2.0 y las compilaciones de prueba de GitHub Actions carecen de notarización. Para generar una nueva distribución, usa un Mac de cada arquitectura con un certificado **Developer ID Application** y su clave privada en el llavero. Configura el perfil local de Apple una sola vez con `xcrun notarytool store-credentials ClipFit`. No guardes las credenciales en el repositorio.

Ejecuta `python release_mac.py` en el entorno de compilación. Si hay varias identidades, selecciona su huella SHA-1 con la variable `CLIPFIT_SIGN_ID`. El proceso firma la aplicación y sus binarios, solicita la notarización, adjunta el comprobante y verifica el ZIP descomprimido con Gatekeeper. Publica únicamente los ZIP de `dist/` de una ejecución terminada con «Paquete verificado». Prueba además una descarga en otro Mac.

[Documentación de notarización de Apple](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution)
