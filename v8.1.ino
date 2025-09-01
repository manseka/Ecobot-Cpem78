#include <Servo.h>

// --- MODO DEBUG ---
#define DEBUG_MODE

#ifdef DEBUG_MODE
  #define DEBUG_PRINT(x) Serial.print(x)
  #define DEBUG_PRINTLN(x) Serial.println(x)
#else
  #define DEBUG_PRINT(x)
  #define DEBUG_PRINTLN(x)
#endif

// --- CONSTANTES Y OBJETOS ---

// numero de servos
const int NUM_SERVOS = 6;

// cantidad de pasos que se pueden almacenar
const int MAX_STEPS = 50;


// velocidad de movimiento de los servos
int movementDelay = 15;

// Cambiar el pin del servo 7 si hay problemas (11 o 12)
Servo servos[NUM_SERVOS];
int servoPins[NUM_SERVOS] = {3, 5, 6, 9, 10, 7}; // Cambiado pin 7 a 11 o 12

// Almacena las posiciones actuales de los servos para que no se trabe (se usan par una posicion inicial)
//                                    Base, Hombro, Codo, Muñeca, Pinza, Rotación
int currentPositions[NUM_SERVOS] = {  90,   120,    80,    100,    45,      90};


// Almacena los límites mínimos y máximos para cada servo
int minAngles[NUM_SERVOS] = {0, 110, 70, 70, 30, 27};
int maxAngles[NUM_SERVOS] = {180, 155, 120, 120, 60, 131};


// stepcount inicializa la variable para llevar los numeros de pasos almacenados
int recordedSteps[MAX_STEPS][NUM_SERVOS];
int stepCount = 0;

char programState = 'M';
String serialBuffer = "";

void setup() {

  // baudios del puerto serial
  Serial.begin(9600);
  serialBuffer.reserve(100);

// inicializa los servos
  for (int i = 0; i < NUM_SERVOS; i++) {
    servos[i].attach(servoPins[i]);
    servos[i].write(currentPositions[i]);
    delay(200); // Delay más largo para inicialización
  }
  // muestra ready si todo esta bien
  Serial.println("READY");
  DEBUG_PRINTLN("Modo DEBUG activado.");
}

void loop() {
  if (programState == 'P') {
    runPlayback();
  }
  readSerial();
}
// lee el puerto serial y procesa el comando enviado
void readSerial() {
  while (Serial.available() > 0) {
    char receivedChar = Serial.read();
    if (receivedChar == '\n') {
      DEBUG_PRINT("Comando recibido: ");
      DEBUG_PRINTLN(serialBuffer);
      processCommand(serialBuffer);
      serialBuffer = "";
    } else {
      serialBuffer += receivedChar;
    }
  }
}

// funcion para procesar los commandos
void processCommand(String cmd) {
  cmd.trim();
  if (cmd.length() == 0) return;

  char commandChar = cmd.charAt(0);
  String args = cmd.substring(1);
  if (args.length() > 0 && args.charAt(0) == ',') {
    args = args.substring(1);
  }

  DEBUG_PRINT("Procesando: ");
  DEBUG_PRINT(commandChar);
  DEBUG_PRINT(" Args: ");
  DEBUG_PRINTLN(args);

  switch (commandChar) {
    // mueve solo un servo
    case 'M': moveSingleServo(args); break;
    // guarda un paso
    case 'R': recordStep(); break;
    // iniia una reproduccion guardada
    case 'E': startPlayback(); break;
    // para
    case 'S': stopPlayback(); break;
    //limpia los pasos
    case 'C': clearSteps(); break;
    // setea los limites de los servos
    case 'L': setServoLimits(args); break;
    // setea la velocidad 
    case 'V': setSpeed(args); break;
    // obtiene la secuencia
    case 'G': getSequence(); break;
    // programa los pasos
    case 'P': programStep(args); break;
    default: 
      Serial.print("ERROR: Comando desconocido: ");
      Serial.println(commandChar);
      break;
  }
}

// mueve un servvo
void moveSingleServo(String args) {
  int commaIndex = args.indexOf(',');
  if (commaIndex == -1) {
    Serial.println("ERROR: Formato M incorrecto"); // formato correcto M,0,90
    return;
  }
  
  int servoIndex = args.substring(0, commaIndex).toInt();
  int angle = args.substring(commaIndex + 1).toInt();
  
  if (servoIndex >= 0 && servoIndex < NUM_SERVOS) {
    DEBUG_PRINT("Moviendo servo ");
    DEBUG_PRINT(servoIndex);
    DEBUG_PRINT(" a ");
    DEBUG_PRINTLN(angle);
    
    moveServoSmoothly(servoIndex, angle);
    Serial.print("OK M ");
    Serial.print(servoIndex);
    Serial.print(" ");
    Serial.println(angle);
  } else {
    Serial.println("ERROR: Servo inválido");
  }
}

void setServoLimits(String args) {
  int comma1 = args.indexOf(',');
  int comma2 = args.indexOf(',', comma1 + 1);
  
  if (comma1 == -1 || comma2 == -1) {
    Serial.println("ERROR: Formato L incorrecto");
    return;
  }
  
  int servoIndex = args.substring(0, comma1).toInt();
  int minAngle = args.substring(comma1 + 1, comma2).toInt();
  int maxAngle = args.substring(comma2 + 1).toInt();

  if (servoIndex >= 0 && servoIndex < NUM_SERVOS) {
    minAngles[servoIndex] = minAngle;
    maxAngles[servoIndex] = maxAngle;
    Serial.print("OK L ");
    Serial.print(servoIndex);
    Serial.print(" ");
    Serial.print(minAngle);
    Serial.print(" ");
    Serial.println(maxAngle);
  } else {
    Serial.println("ERROR: Servo inválido");
  }
}
// setea la velocidad
void setSpeed(String args) {
  int newDelay = args.toInt();
  if (newDelay > 0) {
    movementDelay = newDelay;
    Serial.print("OK V ");
    Serial.println(movementDelay);
  } else {
    Serial.println("ERROR: Velocidad inválida");
  }
}
// graba un paso 
void recordStep() {
  if (stepCount < MAX_STEPS) {
    for (int i = 0; i < NUM_SERVOS; i++) {
      recordedSteps[stepCount][i] = currentPositions[i];
    }
    stepCount++;
    Serial.print("OK R ");
    Serial.println(stepCount);
  } else {
    Serial.println("ERROR: Memoria llena");
  }
}


// limpia
void clearSteps() {
  stepCount = 0;
  Serial.println("OK C");
}

// inicia la reproduccion guardada
void startPlayback() {
  if (stepCount > 0) {
    programState = 'P';
    Serial.println("OK E");
  } else {
    Serial.println("ERROR: No hay pasos");
  }
}

// para
void stopPlayback() {
  programState = 'M';
  Serial.println("OK S");
}

// obtiene la secuencia de pasos almacenada
void getSequence() {
  for (int s = 0; s < stepCount; s++) {
    for (int i = 0; i < NUM_SERVOS; i++) {
      Serial.print(recordedSteps[s][i]);
      if (i < NUM_SERVOS - 1) Serial.print(",");
    }
    Serial.println();
  }
  Serial.println("END");
}

void programStep(String args) {
  if (stepCount >= MAX_STEPS) {
    Serial.println("ERROR: Memoria llena");
    return;
  }

  int values[6] = {0};
  int index = 0;
  int lastIndex = 0;
  
  for (int i = 0; i <= args.length(); i++) {
    if (i == args.length() || args.charAt(i) == ',') {
      String numStr = args.substring(lastIndex, i);
      values[index] = numStr.toInt();
      index++;
      lastIndex = i + 1;
      if (index >= 6) break;
    }
  }
  
  for (int i = 0; i < 6; i++) {
    recordedSteps[stepCount][i] = values[i];
  }
  stepCount++;
  
  Serial.print("OK P ");
  Serial.println(stepCount);
}

// velocidad para mover el servo, evita movimientos bruscos del brazo
void moveServoSmoothly(int servoIndex, int targetAngle) {
  targetAngle = constrain(targetAngle, minAngles[servoIndex], maxAngles[servoIndex]);
  int currentAngle = currentPositions[servoIndex];
  
  if (targetAngle == currentAngle) return;

  DEBUG_PRINT("Movimiento servo ");
  DEBUG_PRINT(servoIndex);
  DEBUG_PRINT(": ");
  DEBUG_PRINT(currentAngle);
  DEBUG_PRINT(" -> ");
  DEBUG_PRINTLN(targetAngle);

  if (targetAngle > currentAngle) {
    for (int pos = currentAngle; pos <= targetAngle; pos++) {
      servos[servoIndex].write(pos);
      delay(movementDelay);
    }
  } else {
    for (int pos = currentAngle; pos >= targetAngle; pos--) {
      servos[servoIndex].write(pos);
      delay(movementDelay);
    }
  }
  currentPositions[servoIndex] = targetAngle;
}


// corre los pasos almacenados
void runPlayback() {
  for (int s = 0; s < stepCount && programState == 'P'; s++) {
    DEBUG_PRINT("Ejecutando paso ");
    DEBUG_PRINTLN(s + 1);
    
    for (int i = 0; i < NUM_SERVOS; i++) {
      moveServoSmoothly(i, recordedSteps[s][i]);
    }
    
    readSerial();
    if (programState != 'P') break;
    delay(1000);
  }
 // si se quiere que se repita comentar este bloque 
  if (programState == 'P') {
    programState = 'M';
    Serial.println("FIN Playback");
  }
}