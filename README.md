# ClipFit 2

Comprime vídeos a **20.000.000 bytes** sin salir del chat. El procesamiento es local y tú decides cuándo enviar el archivo. ClipFit funciona como aplicación de escritorio independiente.

[Descargar ClipFit para Windows o Mac](https://github.com/eloi699/ClipFit/releases/latest)

1. Extrae el ZIP. En Windows x64 conserva toda la carpeta y abre ClipFit.exe. En macOS 14 o posterior, mueve ClipFit.app a Aplicaciones y ábrela. Hay versiones para Apple Silicon e Intel.
2. Busca el triángulo verde en la barra superior del Mac o en la bandeja de Windows. Desde su menú puedes activar **Abrir al iniciar sesión**. Desactiva esta opción antes de mover o borrar la aplicación.
3. Copia un archivo de vídeo en Finder o el Explorador. Pulsa **⌘ + Mayús + D** en Mac o **Ctrl + Mayús + D** en Windows. El icono cambia a amarillo mientras trabaja. Puedes consultar el progreso o cancelar desde el menú.
4. Cuando esté listo, pega en Discord con **⌘ + V** o **Ctrl + V** y confirma el envío. Si tu cliente no acepta archivos pegados, usa **Mostrar en carpeta** y arrastra el MP4 al chat.

El resultado se guarda junto al original sin sobrescribirlo. Si ya cabe, se copia el archivo original. Si copias otra cosa mientras se procesa un vídeo del portapapeles, usa **Volver a copiar resultado**. También puedes usar **Elegir vídeo**. Al salir se libera el atajo global, que puede coincidir con el de otras aplicaciones.

Los paquetes no llevan firma de desarrollador verificada. El sistema puede mostrar una advertencia o bloquear su apertura.

## Velocidad y calidad

ClipFit intenta usar VideoToolbox en Mac o NVIDIA, Intel y AMD en Windows, según la compatibilidad de FFmpeg y tus controladores. Si falla, usa x264 en CPU con el ajuste veryfast. Calcula la tasa de bits para una pasada y vuelve a intentarlo si se pasa del límite. La velocidad depende del equipo y del vídeo.

La salida usa H.264, hasta 1080p en formato 16:9 y hasta 30 fps. Conserva la primera pista de audio en AAC estéreo si existe. Omite subtítulos y pistas adicionales. Los clips largos pierden más detalle y pueden requerir un recorte previo. Si sobran bytes, se añade un bloque MP4 estándar `free` para alcanzar el tamaño exacto sin cortar el vídeo. Ese relleno no mejora la imagen.

## Ejecutar desde el código

Con Python 3.12, ejecuta en un entorno virtual:

```sh
python -m pip install -r requirements.txt
python check.py
python app.py
```

Para generar la aplicación en tu plataforma ejecuta `python build.py`. El resultado queda en `dist/`.

## Componentes

La interfaz utiliza [PySide6 y Qt](https://doc.qt.io/qtforpython-6/licenses.html). Se distribuye FFmpeg como ejecutable independiente de [imageio-ffmpeg 0.6.0](https://github.com/imageio/imageio-ffmpeg/tree/v0.6.0), con libx264. Consulta las [fuentes y configuración de compilación](https://github.com/imageio/imageio-ffmpeg/tree/v0.6.0/binaries), el [código fuente de FFmpeg](https://ffmpeg.org/releases/) y la [licencia GPL](https://www.gnu.org/licenses/gpl-3.0.html). Puedes consultar la configuración y licencia de cada binario con las opciones `-buildconf` y `-L`.

## Publicar una versión verificada para macOS

Los ZIP de la versión 2.0 y las compilaciones de prueba de GitHub Actions carecen de notarización. Para generar una nueva distribución, usa un Mac de cada arquitectura con un certificado **Developer ID Application** y su clave privada en el llavero. Configura el perfil local de Apple una sola vez con `xcrun notarytool store-credentials ClipFit`. No guardes las credenciales en el repositorio.

Ejecuta `python release_mac.py` en el entorno de compilación. Si hay varias identidades, selecciona su huella SHA-1 con la variable `CLIPFIT_SIGN_ID`. El proceso firma la aplicación y sus binarios, solicita la notarización, adjunta el comprobante y verifica el ZIP descomprimido con Gatekeeper. Publica únicamente los ZIP de `dist/` de una ejecución terminada con «Paquete verificado». Prueba además una descarga en otro Mac.

[Documentación de notarización de Apple](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution)
