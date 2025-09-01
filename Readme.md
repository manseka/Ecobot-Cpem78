# 🤖 Control de Brazo Robótico con Arduino y Python para CPEM 78

Este proyecto proporciona una solución completa para controlar un brazo robótico de 6 ejes (servomotores) utilizando una placa Arduino para el control de bajo nivel y una interfaz gráfica de usuario (GUI) en Python (Tkinter) para el manejo de alto nivel.

La interfaz permite el control manual de cada servo, así como la capacidad de grabar, reproducir y guardar secuencias de movimientos.



## ✨ Características

* **Control Manual en Tiempo Real:** Mueve cada uno de los 6 servos individualmente usando deslizadores en la GUI.
* **Grabación de Secuencias:** Guarda la posición actual de todos los servos como un "paso" en una secuencia.
* **Reproducción Automatizada:** Ejecuta la secuencia de pasos grabados de forma automática.
* **Configuración Dinámica:** Ajusta la velocidad de movimiento y los límites angulares (mínimo y máximo) para cada servo directamente desde la interfaz.
* **Comunicación Serial Robusta:** Comunicación fluida entre la GUI de Python y el Arduino.
* **Persistencia de Configuración:** Guarda la última configuración de velocidad y límites de los servos en un archivo `config.json`.
* **Panel de Estado:** Muestra mensajes de estado y respuestas del Arduino para facilitar la depuración.

---

## 🔧 Requisitos

### Hardware
* **Placa Arduino:** Compatible con Arduino UNO, Nano, o Mega.
* **6 Servomotores:** Por ejemplo, SG90 o MG90S.
* **Chasis de Brazo Robótico:** Una estructura para montar los 6 servos.
* **Fuente de Alimentación Externa:** Una fuente de 5V (2A o más es recomendado) para alimentar los servos. **¡No alimentes los servos directamente desde el pin 5V del Arduino!**
* **Cables Jumper:** Para realizar las conexiones.
* **Cable USB:** Para conectar el Arduino al PC.

### Software
* **IDE de Arduino:** Para cargar el código en la placa Arduino.
* **Python 3.x:** Para ejecutar la interfaz gráfica.
* **Librerías de Python:** Solo se necesita una librería externa.
    * `pyserial`: Para la comunicación por el puerto serie.

---

## 🛠️ Configuración e Instalación

Sigue estos pasos para poner en marcha el proyecto.

### 1. Montaje y Cableado del Hardware

Es crucial conectar los servos correctamente. La alimentación de los servos debe provenir de una fuente externa para evitar dañar tu Arduino.

1.  **Conecta la fuente de alimentación externa:** Conecta el polo positivo (+) de tu fuente de 5V al riel positivo de una protoboard y el negativo (-) al riel negativo.
2.  **Alimenta los servos:** Conecta el cable de alimentación de **cada servo** (generalmente rojo) al riel positivo de la protoboard y el cable de tierra (generalmente negro o marrón) al riel negativo.
3.  **Conecta la tierra común:** Conecta un cable desde el riel negativo de la protoboard a un pin `GND` del Arduino. Esto es fundamental para que la señal de control funcione.
4.  **Conecta la señal de los servos:** Conecta el cable de señal de cada servo (generalmente amarillo o naranja) a los pines digitales correspondientes en el Arduino, como se muestra en la tabla.

| Servo        | Índice | Pin Arduino | Función        |
|--------------|--------|-------------|----------------|
| Servo 0      | 0      | `~3`        | Base           |
| Servo 1      | 1      | `~5`        | Hombro         |
| Servo 2      | 2      | `~6`        | Codo           |
| Servo 3      | 3      | `~9`        | Muñeca         |
| Servo 4      | 4      | `~10`       | Rotación Pinza |
| Servo 5      | 5      | `7`         | Pinza          |

*(Los pines con `~` son pines PWM, recomendados para servos).*



### 2. Configuración del Arduino

1.  Abre el archivo `.ino` con el **IDE de Arduino**.
2.  Asegúrate de tener la librería `<Servo.h>` (viene instalada por defecto en el IDE).
3.  En el menú `Herramientas` -> `Placa`, selecciona tu modelo de Arduino (ej. "Arduino Uno").
4.  En `Herramientas` -> `Puerto`, selecciona el puerto COM al que está conectado tu Arduino.
5.  Haz clic en el botón **Subir** para cargar el código en la placa.

### 3. Configuración de la Interfaz de Python

1.  Abre una terminal o línea de comandos en tu computadora.
2.  Navega hasta el directorio donde guardaste los archivos del proyecto.
3.  Instala la única dependencia necesaria ejecutando el siguiente comando:
    ```bash
    pip install pyserial
    ```
4.  ¡Listo! Ya puedes ejecutar la interfaz.

---

## ▶️ Cómo Usar la Interfaz

1.  Asegúrate de que el Arduino esté conectado al PC por USB y que el brazo robótico esté alimentado.
2.  Ejecuta el script de Python desde tu terminal:
    ```bash
    python nombre_del_script.py
    ```
3.  Aparecerá la ventana de la interfaz gráfica.



### Pasos de Uso

1.  **Conectar:**
    * Selecciona el puerto COM correcto en el menú desplegable.
    * Haz clic en el botón **Refrescar** si no aparece tu puerto.
    * Presiona **Conectar**. El panel de estado debería confirmar la conexión exitosa mostrando "READY".
2.  **Control Manual:**
    * Usa los **deslizadores** para mover cada servo individualmente a la posición deseada.
    * Puedes establecer **límites Mín/Máx** para cada servo en los campos de texto correspondientes y luego presionar **Aplicar Config** para enviarlos al Arduino.
3.  **Grabar una Secuencia:**
    * Mueve el brazo a la primera posición deseada.
    * Haz clic en **Grabar**. El panel de estado confirmará que se ha guardado el paso 1.
    * Mueve el brazo a la siguiente posición y vuelve a hacer clic en **Grabar**. Repite esto para todos los pasos que necesites.
4.  **Reproducir y Detener:**
    * Haz clic en **Reproducir** para que el brazo ejecute la secuencia guardada.
    * Haz clic en **Detener** en cualquier momento para interrumpir la reproducción.
5.  **Limpiar Memoria:**
    * Haz clic en **Limpiar** para borrar todos los pasos grabados de la memoria del Arduino.

---

## 📡 Protocolo de Comunicación Serial

La comunicación se realiza a través de comandos de un solo carácter seguidos de parámetros, terminados con un salto de línea (`\n`).

| Comando                                           | Descripción                                         | Ejemplo de Envío         | Respuesta del Arduino        |
|---------------------------------------------------|-----------------------------------------------------|--------------------------|------------------------------|
| `M,<servo_idx>,<angulo>`                          | Mueve un solo servo a un ángulo específico.         | `M,1,120`                | `OK M 1 120`                 |
| `R`                                               | Graba (Record) la posición actual de todos los servos. | `R`                      | `OK R 1` (paso 1 guardado)   |
| `E`                                               | Ejecuta (Execute) la secuencia de pasos grabados.   | `E`                      | `OK E`                       |
| `S`                                               | Detiene (Stop) la reproducción de la secuencia.     | `S`                      | `OK S`                       |
| `C`                                               | Limpia (Clear) todos los pasos grabados.            | `C`                      | `OK C`                       |
| `L,<servo_idx>,<min>,<max>`                        | Establece los límites (Limits) de un servo.         | `L,0,10,170`             | `OK L 0 10 170`              |
| `V,<delay>`                                       | Establece la velocidad (Velocity). Menor delay = más rápido. | `V,10`                   | `OK V 10`                    |

---

## 🤔 Solución de Problemas

* **No me puedo conectar al Arduino:**
    * Verifica que el cable USB esté bien conectado.
    * Asegúrate de haber seleccionado el puerto COM correcto en la GUI.
    * Revisa si los drivers de tu placa Arduino están instalados correctamente en tu sistema operativo.
    * Presiona el botón de **Refrescar** en la GUI.

* **Los servos vibran o se mueven erráticamente:**
    * Este es un síntoma clásico de falta de energía. **Asegúrate de estar usando una fuente de alimentación externa** para los servos.
    * Comprueba que la tierra (`GND`) del Arduino esté conectada a la tierra de tu fuente externa.

* **El código de Arduino no compila:**
    * Asegúrate de tener la librería `<Servo.h>` correctamente instalada (viene con el IDE estándar).
    * Verifica que no haya errores de sintaxis si has modificado el código.

* **Modo DEBUG en Arduino:**
    * Si quieres ver información detallada en el Monitor Serie del IDE de Arduino, puedes descomentar la línea `#define DEBUG_MODE` en la parte superior del código `.ino`. Esto enviará mensajes adicionales sobre cada acción que realiza el microcontrolador.
