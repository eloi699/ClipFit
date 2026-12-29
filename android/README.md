# ClipFit para Android 0.1.0

Prototipo para Android 10 o superior. Abre un vídeo desde la app o elige Compartir → ClipFit en la galería. Elige un tamaño de 1 a 2000 MB y pulsa Comprimir. Mantén ClipFit en primer plano hasta que termine. Comparte el resultado mediante el selector de Android o guarda una copia en Movies/ClipFit.

El valor inicial es 20 MB. Las preferencias se guardan en el móvil. Si el vídeo ya cabe, se ofrece compartir el original. Si no cabe, se calcula el presupuesto de vídeo según la duración y se usa AndroidX Media3 Transformer con H.264 y AAC. Los codificadores y la velocidad dependen del dispositivo. Si sobran bytes, un bloque MP4 free completa el tamaño exacto. Los vídeos que requieran una tasa de bits demasiado baja pueden necesitar un recorte. El archivo temporal se puede eliminar cuando Android necesite espacio. Para conservarlo, guárdalo.

## Compilación

Con JDK 17 y Android SDK 36, configura ANDROID_HOME y ejecuta ./gradlew :app:assembleDebug o gradlew.bat :app:assembleDebug en Windows. El APK de desarrollo aparece en app/build/outputs/apk/debug. La firma de prueba se crea en el entorno de compilación. No se incluyen claves privadas.

## Prueba de instrumentación

La prueba de app/src/androidTest usa un clip sintético con audio, recibe un intent ACTION_SEND, comprime a 1 MB y guarda una copia en la colección de vídeos del dispositivo virtual. Usa un emulador de pruebas. Compila ambas variantes con ./gradlew :app:assembleDebug :app:assembleDebugAndroidTest. Tras instalar ambos APK en el emulador, ejecuta adb shell am instrument -w io.github.eloi699.clipfit.test/io.github.eloi699.clipfit.Check.

Verificado en emulador Android API 36. No se ha probado en un teléfono físico ni se ha compartido un archivo con terceros. Los archivos de prueba solo se incluyen en el APK de instrumentación.
