Feature: Comportamiento Acústico, Kickstart, Failsafe y Operación Silenciosa del NAS

  Scenario: Kickstart analógico de encendido al conectar alimentación
    Given la fuente del NAS se enciende desde estado apagado
    When se evalúa la tensión inicial en el Gate del MOSFET
    Then el Gate se mantiene en nivel alto garantizando 100% PWM durante al menos 1.0 segundo

  Scenario: Frecuencia en banda ultrasónica para eliminar coil whine
    Given el circuito 555 con alimentación de 5V y capacitor de 1nF
    When se simula en ngspice para temperaturas de 20 a 55 grados
    Then la frecuencia de oscilación se mantiene entre 20 kHz y 30 kHz

  Scenario: Piso ultra-silencioso en reposo
    Given una temperatura ambiente en el chasis de 32 grados
    When el trimmer está ajustado para modo silencioso
    Then el ciclo de trabajo PWM efectivo se sitúa entre 20% y 28%

  Scenario: Aceleración progresiva al superar 40 grados
    Given el NAS operando en reposo a 32 grados
    When la temperatura del sensor térmico sube a 50 grados
    Then el ciclo de trabajo PWM supera el 75%

  Scenario: Failsafe ante rotura o desconexión del termistor NTC
    Given el circuito operando en régimen normal
    When el termistor NTC se desconecta o entra en circuito abierto
    Then la red failsafe polariza el Gate a 5V forzando 100% PWM de emergencia

  Scenario: Bypass biestable manual a 100%
    Given el circuito operando en cualquier punto de la curva térmica automática
    When se envía un pulso de disparo a través de la tecla táctil
    Then el biestable conmuta y fija la salida de Gate en 5V continuo
