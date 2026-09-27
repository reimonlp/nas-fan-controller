# Lista Exhaustiva de Materiales (Bill of Materials - BOM)
## Proyecto: `nas-fan-controller`
**Revisión**: 1.0 (100% Through-Hole THT, 50x50mm, Stealth Mode)

---

### 1. Circuitos Integrados y Semiconductores Activos

| Ref | Cant | Descripción / Part Number | Encapsulado | Función en el Circuito |
| :--- | :--- | :--- | :--- | :--- |
| **U1** | 1 | **NE555P** (o TLC555P) | DIP-8 (Paso 2.54mm) | Temporizador / Modulador astable PWM ultrasónico (25 kHz) |
| **Q3** | 1 | **IRLZ44N** (o FQP30N06L) | TO-220 | MOSFET canal N Logic-Level ($V_{GS(th)} \le 2.0\,\text{V}$, $R_{DS(on)} = 0.022\,\Omega$) |
| **Q1, Q2** | 2 | **2N3904** (o 2N2222) | TO-92 | Transistores NPN discretos para el Flip-Flop T (Bypass Latch 100%) |
| **D1** | 1 | **1N5819** (o 1N5822) | DO-41 (Axial) | Diodo Schottky de rueda libre (*Flyback*) en bornes del motor |
| **D2, D3** | 2 | **1N4148** | DO-35 (Axial) | Diodos de dirección rápida para ramas de carga y descarga del 555 |
| **D4, D5** | 2 | **1N4148** | DO-35 (Axial) | Diodos de aislamiento para disparo del biestable y red Kickstart |

---

### 2. Sensores y Resistores

| Ref | Cant | Valor / Tolerancia | Encapsulado | Función en el Circuito |
| :--- | :--- | :--- | :--- | :--- |
| **RT1** | 1 | Termistor **NTC $22\,\text{k}\Omega$** ($B \approx 3950\,\text{K}$) | Disco Radial THT | Sensor térmico soldado en el borde frontal (flujo de aire chasis) |
| **RV1** | 1 | Trimmer multivuelta **$50\,\text{k}\Omega$** (3362P o 3296W) | THT 3 pines | Calibración de piso mínimo de silencio ($20\%-25\%$ PWM) |
| **R1** | 1 | $1.0\,\text{k}\Omega$ 1/4W 5% | Axial THT | Resistencia fija mínima de la rama de carga |
| **R2** | 1 | $1.2\,\text{k}\Omega$ 1/4W 5% | Axial THT | Resistencia fija mínima de la rama de descarga |
| **R3** | 1 | $100\,\Omega$ 1/4W 5% | Axial THT | Resistor de amortiguación de Gate (*Gate Resistor*) para el MOSFET |
| **R4** | 1 | $10\,\text{k}\Omega$ 1/4W 5% | Axial THT | Resistor *Pulldown* de seguridad en Gate a GND |
| **R5** | 1 | $150\,\text{k}\Omega$ 1/4W 5% | Axial THT | Resistor de descarga de la red Kickstart RC |
| **R6, R7** | 2 | $10\,\text{k}\Omega$ 1/4W 5% | Axial THT | Resistores de colector para el Flip-Flop T biestable |
| **R8, R9** | 2 | $47\,\text{k}\Omega$ 1/4W 5% | Axial THT | Resistores de acoplamiento cruzado de base del biestable |
| **R10** | 1 | $470\,\text{k}\Omega$ 1/4W 5% | Axial THT | Resistor de polarización de seguridad Failsafe |

---

### 3. Capacitores

| Ref | Cant | Valor / Tensión | Tipo / Encapsulado | Función en el Circuito |
| :--- | :--- | :--- | :--- | :--- |
| **C1** | 1 | **$1.0\,\text{nF}$** ($1000\,\text{pF}$ / 102) | Cerámico Disco / Multicapa (Paso 2.54mm) | Capacitor de sincronismo de temporización (25 kHz) |
| **C2** | 1 | **$10\,\text{nF}$** (103) | Cerámico Disco (Paso 2.54mm) | Desacople de Pin 5 (Control Voltage) del 555 |
| **C3** | 1 | **$100\,\text{nF}$** (104) | Cerámico Disco (Paso 2.54mm) | Desacople de alimentación local en Pin 8 de U1 |
| **C4** | 1 | **$100\,\text{nF}$** (104) | Cerámico Disco (Paso 2.54mm) | Capacitor de pulso de disparo para el pulsador táctil |
| **C_KICK** | 1 | **$10\,\mu\text{F} / 16\,\text{V}$** | Electrolítico Radial (Paso 2.54mm) | Temporizador analógico de arranque Kickstart ($\approx 1.5\,\text{s}$) |
| **C_SMOOTH** | 1 | **$100\,\mu\text{F} / 25\,\text{V}$** | Electrolítico Radial Low-ESR | Alisado antizumbido armónico (*anti-coil-whine*) en ventiladores |

---

### 4. Conectores y Mecánica

| Ref | Cant | Descripción | Encapsulado / Paso | Función en el Circuito |
| :--- | :--- | :--- | :--- | :--- |
| **J1** | 1 | Conector **Molex 4 pines Macho** (ATX periférico) | Paso $5.08\,\text{mm}$ THT | Entrada directa de +12V, +5V y 2x GND desde la fuente del NAS |
| **J2, J3** | 2 | Cabezal **Molex KK 254** (3 pines macho para ventilador) | Paso $2.54\,\text{mm}$ con traba | Conexión para Ventilador 1 y Ventilador 2 en paralelo |
| **SW1** | 1 | Pulsador táctil $6 \times 6\,\text{mm}$ (altura estándar $5\,\text{mm}$) | THT 4 pines | Tecla de bypass analógico para alternar Auto / 100% Latch |
| **H1-H4** | 4 | Orificios de montaje de $\varnothing 3.2\,\text{mm}$ (M3) | Cuadrícula $44 \times 44\,\text{mm}$ | Fijación mecánica con separadores en bahía libre del NAS |

---

### 5. Especificaciones Físicas de la Placa PCB
- **Dimensiones**: $50.0\,\text{mm} \times 50.0\,\text{mm}$ (cuadrada).
- **Capas**: 2 capas (Top / Bottom) FR4 estándar $1.6\,\text{mm}$ con cobre de 1 oz ($35\,\mu\text{m}$).
- **Ancho de Pistas de Potencia (12V y Drain de MOSFET)**: Mínimo $1.5\,\text{mm}$ para soportar hasta $2.5\,\text{A}$ sin calentamiento.
- **Plano de Masa**: Plano continuo de GND en la cara inferior (Bottom Layer) para apantallamiento EMI.
- **Máscara de Soldadura**: Color negro mate o verde estándar, serigrafía blanca con marcas claras de componentes.
