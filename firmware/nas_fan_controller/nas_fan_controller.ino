/**
 * NAS Fan Controller Firmware for Arduino Nano (ATmega328P)
 * --------------------------------------------------------
 * Architecture:
 * - Hardware PWM @ 25.000 Hz on Pin 9 (Timer1) for quiet PC fan drive
 * - 16x ADC oversampling on Pin A0 with Steinhart-Hart equation
 * - External interrupt tachometer on Pin D2 (protected via 1N4007 diode)
 * - Automatic Stall Detection (fan locked/jammed alert)
 * - Heartbeat / Alarm strobe on on-board LED (Pin 13)
 * - Periodic compact JSON telemetry over USB Serial (115200 baud)
 * - 100% Autonomous Fail-safe operation
 */

#include <Arduino.h>
#include <avr/io.h>
#include <avr/interrupt.h>

// ============================================================================
// CONFIGURACIÓN DEL SENSOR TÉRMICO (NTC)
// ============================================================================
// Ajustar según la medición con multímetro a ~25°C si tu NTC es distinto:
// 10k: 10000 | 22k: 22000 | 100k (impresora 3D): 100000
#define NTC_NOMINAL_R       10000.0   // Resistencia nominal a 25°C (Ohms)
#define NTC_NOMINAL_TEMP    25.0      // Temperatura nominal (°C)
#define NTC_BETA_COEFF      3950.0    // Coeficiente Beta del NTC
#define NTC_DIVIDER_R       10000.0   // Resistencia pull-down del divisor (Ohms)
#define ADC_OVERSAMPLES     16        // Cantidad de lecturas para promediar

// ============================================================================
// ASIGNACIÓN DE PINES
// ============================================================================
const uint8_t PIN_NTC_ADC    = A0;    // Entrada analógica divisor NTC
const uint8_t PIN_PWM_GATE   = 9;     // Salida Timer1 OC1A a Gate del MOSFET
const uint8_t PIN_TACH_INT   = 2;     // Entrada tacómetro (INT0)
const uint8_t PIN_HEARTBEAT  = 13;    // LED de estado on-board

// ============================================================================
// PARÁMETROS DE LA CURVA TÉRMICA NAS
// ============================================================================
const float TEMP_MIN         = 35.0;  // Por debajo de esta temp: velocidad mínima
const float TEMP_MAX         = 48.0;  // Por encima de esta temp: 100% de potencia
const uint8_t PWM_MIN_PCT    = 30;    // Velocidad mínima silenciosa (30%)
const uint8_t PWM_MAX_PCT    = 100;   // Velocidad máxima (100%)
const uint16_t TIMER1_TOP    = 320;   // 16MHz / (2 * 1 * 25000Hz) = 320

// ============================================================================
// VARIABLES GLOBALES Y CONTROL
// ============================================================================
volatile uint32_t tach_pulse_count = 0;
uint32_t last_tach_sample_time     = 0;
uint16_t current_rpm               = 0;
uint8_t current_pwm_pct            = 100;
float current_temp_c               = 25.0;
const char* current_status         = "BOOT";

uint8_t stall_counter              = 0; // Segundos consecutivos con PWM y 0 RPM
uint32_t last_telemetry_time       = 0;
uint32_t last_heartbeat_toggle     = 0;
bool heartbeat_state               = false;

// Rutina de interrupción para contar pulsos del tacómetro del ventilador
void tachISR() {
    tach_pulse_count++;
}

// Configura el Timer1 para generar 25.000 Hz en Pin 9 (OC1A)
void setupTimer1_25kHz() {
    pinMode(PIN_PWM_GATE, OUTPUT);
    digitalWrite(PIN_PWM_GATE, LOW);

    // Detener Timer1 durante la configuración
    TCCR1A = 0;
    TCCR1B = 0;
    TCNT1  = 0;

    // Modo Phase and Frequency Correct PWM con ICR1 como TOP (Modo 8)
    // Clear OC1A on Compare Match when upcounting, set when downcounting
    TCCR1A = _BV(COM1A1);
    TCCR1B = _BV(WGM13) | _BV(CS10); // CS10 = Prescaler /1

    ICR1 = TIMER1_TOP; // 320 -> 25 kHz exactos
    OCR1A = 0;         // 0% PWM inicial
}

// Establece el porcentaje de PWM (0 a 100%)
void setPWMPercent(uint8_t percent) {
    if (percent > 100) percent = 100;
    current_pwm_pct = percent;
    // Escalar 0..100% a 0..320 en OCR1A
    uint16_t ocr_val = (uint32_t)percent * TIMER1_TOP / 100;
    OCR1A = ocr_val;
}

// Lee el ADC con sobremuestreo y calcula la temperatura con Steinhart-Hart
float readNTCTemperatureC(float* out_r_ntc) {
    uint32_t adc_sum = 0;
    for (uint8_t i = 0; i < ADC_OVERSAMPLES; i++) {
        adc_sum += analogRead(PIN_NTC_ADC);
        delayMicroseconds(200);
    }
    float avg_adc = (float)adc_sum / ADC_OVERSAMPLES;

    // Failsafe de desconexión o cortocircuito
    if (avg_adc <= 15.0 || avg_adc >= 1010.0) {
        if (out_r_ntc) *out_r_ntc = (avg_adc <= 15.0) ? 0.0 : 999999.0;
        return -999.0; // Código de error de sensor
    }

    // Circuito: +5V -> NTC -> A0 -> R_DIVIDER (10k) -> GND
    // V_A0 = VCC * R_DIV / (R_NTC + R_DIV)
    // R_NTC = R_DIV * (1023.0 / ADC - 1.0)
    float r_ntc = NTC_DIVIDER_R * ((1023.0 / avg_adc) - 1.0);
    if (out_r_ntc) *out_r_ntc = r_ntc;

    // Ecuación Beta simplificada de Steinhart-Hart:
    // 1/T = 1/T0 + (1/Beta) * ln(R / R0)
    float steinhart = r_ntc / NTC_NOMINAL_R;
    steinhart = log(steinhart);
    steinhart /= NTC_BETA_COEFF;
    steinhart += 1.0 / (NTC_NOMINAL_TEMP + 273.15);
    steinhart = 1.0 / steinhart;
    float temp_c = steinhart - 273.15;

    return temp_c;
}

// Calcula el PWM objetivo según la curva NAS Silenciosa
uint8_t calculateTargetPWM(float temp_c) {
    if (temp_c <= -900.0) {
        // Failsafe de sensor dañado o desconectado: 100% de emergencia
        return 100;
    }
    if (temp_c < TEMP_MIN) {
        return PWM_MIN_PCT;
    }
    if (temp_c >= TEMP_MAX) {
        return PWM_MAX_PCT;
    }
    // Rampa lineal suave entre TEMP_MIN y TEMP_MAX
    float slope = (float)(PWM_MAX_PCT - PWM_MIN_PCT) / (TEMP_MAX - TEMP_MIN);
    float target = PWM_MIN_PCT + slope * (temp_c - TEMP_MIN);
    return (uint8_t)constrain(round(target), PWM_MIN_PCT, PWM_MAX_PCT);
}

void setup() {
    Serial.begin(115200);
    pinMode(PIN_HEARTBEAT, OUTPUT);
    digitalWrite(PIN_HEARTBEAT, HIGH);

    // Configurar tacómetro en Pin D2 con resistencia pull-up interna
    pinMode(PIN_TACH_INT, INPUT_PULLUP);
    attachInterrupt(digitalPinToInterrupt(PIN_TACH_INT), tachISR, FALLING);

    // Inicializar PWM ultrasónico a 25 kHz
    setupTimer1_25kHz();

    // Auto-diagnóstico y reporte de calibración NTC al inicio
    float initial_r_ntc = 0;
    float initial_temp = readNTCTemperatureC(&initial_r_ntc);

    Serial.println();
    Serial.println(F("=================================================="));
    Serial.println(F("  NAS Fan Controller - Arduino Nano Daughterboard "));
    Serial.println(F("  PWM Ultrasónico: 25.000 Hz | Curva: 35C - 48C    "));
    Serial.println(F("=================================================="));
    Serial.print(F("[BOOT] Lectura inicial NTC: "));
    Serial.print(initial_r_ntc, 1);
    Serial.print(F(" Ohms -> "));
    Serial.print(initial_temp, 1);
    Serial.println(F(" °C"));

    // Kickstart de 2.0 segundos al 100% para vencer inercia estática de fans
    Serial.println(F("[BOOT] Kickstart activado (100% PWM durante 2s)..."));
    setPWMPercent(100);
    current_status = "KICKSTART";
    delay(2000);

    last_tach_sample_time = millis();
    last_telemetry_time   = millis();
    last_heartbeat_toggle = millis();
    Serial.println(F("[BOOT] Sistema listo. Iniciando lazo de control autonomo."));
}

void loop() {
    uint32_t now = millis();

    // 1. Muestreo de RPM cada 1000 ms
    if (now - last_tach_sample_time >= 1000) {
        uint32_t elapsed_ms = now - last_tach_sample_time;
        last_tach_sample_time = now;

        // Desactivar interrupciones atómicamente para leer el contador
        noInterrupts();
        uint32_t pulses = tach_pulse_count;
        tach_pulse_count = 0;
        interrupts();

        // 2 pulsos por revolución en fans estándar de PC:
        // RPM = (pulsos / 2) * (60000 / elapsed_ms)
        current_rpm = (pulses * 30000UL) / elapsed_ms;

        // 2. Detección de ventilador trabado (Stall Detection)
        if (current_pwm_pct >= PWM_MIN_PCT && current_rpm == 0) {
            if (stall_counter < 255) stall_counter++;
        } else {
            stall_counter = 0;
        }
    }

    // 3. Lazo de control térmico cada 500 ms
    static uint32_t last_thermal_loop = 0;
    if (now - last_thermal_loop >= 500) {
        last_thermal_loop = now;
        float r_ntc = 0;
        current_temp_c = readNTCTemperatureC(&r_ntc);

        if (current_temp_c <= -900.0) {
            current_status = "SENSOR_FAIL";
            setPWMPercent(100); // 100% de emergencia
        } else if (stall_counter >= 5) {
            current_status = "STALL_ALERT";
            setPWMPercent(100); // Intentar destrabar a máxima potencia
        } else {
            current_status = "OK";
            uint8_t target_pwm = calculateTargetPWM(current_temp_c);
            setPWMPercent(target_pwm);
        }
    }

    // 4. Emisión de telemetría JSON cada 1000 ms
    if (now - last_telemetry_time >= 1000) {
        last_telemetry_time = now;
        Serial.print(F("{\"temp\":"));
        if (current_temp_c <= -900.0) {
            Serial.print(F("null"));
        } else {
            Serial.print(current_temp_c, 1);
        }
        Serial.print(F(",\"rpm\":"));
        Serial.print(current_rpm);
        Serial.print(F(",\"pwm\":"));
        Serial.print(current_pwm_pct);
        Serial.print(F(",\"status\":\""));
        Serial.print(current_status);
        Serial.println(F("\"}"));
    }

    // 5. Manejo del LED Heartbeat / Alarma
    uint16_t blink_interval = (strcmp(current_status, "OK") == 0) ? 500 : 80;
    if (now - last_heartbeat_toggle >= blink_interval) {
        last_heartbeat_toggle = now;
        heartbeat_state = !heartbeat_state;
        digitalWrite(PIN_HEARTBEAT, heartbeat_state ? HIGH : LOW);
    }
}
