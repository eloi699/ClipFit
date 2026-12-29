# ClipFit

Comprime un vídeo a **20.000.000 bytes** para compartirlo en Discord. Funciona en tu equipo, sin subir el vídeo a ningún servidor.

[Descargar ClipFit para Windows o Mac](https://github.com/eloi699/ClipFit/releases/latest)

1. Descarga el ZIP de tu equipo. En Windows x64, extrae la carpeta completa y abre `ClipFit.exe`. En Mac, elige Apple Silicon (M1 o posterior) o Intel y abre `ClipFit.app`.
2. Pulsa **Elegir vídeo** y selecciona un archivo local en una carpeta donde puedas guardar archivos.
3. Pulsa **Mostrar en carpeta** para encontrar el MP4 junto al original. Si el vídeo ya ocupa 20 MB o menos, puedes enviar el original.

Los paquetes no llevan firma de desarrollador verificada. El sistema puede mostrar una advertencia o bloquear su apertura.

## Velocidad y calidad

ClipFit intenta usar VideoToolbox en Mac o NVIDIA, Intel y AMD en Windows, según la compatibilidad de FFmpeg y tus controladores. Si falla, usa x264 en CPU con el ajuste veryfast. Calcula la tasa de bits para una pasada y vuelve a intentarlo si se pasa del límite. La velocidad depende del equipo y del vídeo.

La salida usa H.264, hasta 1080p en formato 16:9 y hasta 30 fps. Conserva la primera pista de audio en AAC estéreo si existe. Omite subtítulos y pistas adicionales. Los clips largos pierden más detalle y pueden requerir un recorte previo. Si sobran bytes, se añade un bloque MP4 estándar `free` para alcanzar el tamaño exacto sin cortar el vídeo. Ese relleno no mejora la imagen.

## Ejecutar desde el código

Con Python 3.12 y Tk instalado, ejecuta en un entorno virtual:

```sh
python -m pip install -r requirements.txt
python check.py
python app.py
```

Para generar la aplicación en tu plataforma ejecuta `python build.py`. El resultado queda en `dist/`.

## Componentes

Se distribuye FFmpeg como ejecutable independiente de [imageio-ffmpeg 0.6.0](https://github.com/imageio/imageio-ffmpeg/tree/v0.6.0), con libx264. Consulta las [fuentes y configuración de compilación](https://github.com/imageio/imageio-ffmpeg/tree/v0.6.0/binaries), el [código fuente de FFmpeg](https://ffmpeg.org/releases/) y la [licencia GPL](https://www.gnu.org/licenses/gpl-3.0.html). Puedes consultar la configuración y licencia de cada binario con las opciones `-buildconf` y `-L`.
