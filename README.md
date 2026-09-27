# `nas-fan-controller`
> **Controlador Analógico Silencioso para Ventiladores de 12V del NAS**
> Diseñado bajo arquitectura limpia, simulación circuital SPICE (`ngspice-47`), BDD (Given-When-Then), TDD y Mutation Testing (`mutmut`).

---

## 🏛️ Características del Hardware

- **Modulación PWM Ultrasónica ($\approx 25\,\text{kHz}$)**: Generada mediante un temporizador **NE555** en cápsula **DIP-8** alimentado por la línea de **5V** de la fuente interna, erradicando por completo el zumbido armónico de bobinas (*coil whine* / *motor ticking*).
- **Arranque Kickstart Analógico ($\approx 1.5\,\text{s}$)**: Red RC temporizada que satura el MOSFET al 100% durante $\approx 1.5$ segundos al encender la fuente en frío para vencer la inercia estática de los bujes y expulsar polvo acumulado.
- **Seguridad Crítica Failsafe**: Polarización analógica que detecta rotura física o desconexión del termistor NTC (circuito abierto $R \to \infty$). Ante cualquier falla del sensor, conmuta inmediatamente los ventiladores al 100% continuo de emergencia para proteger los discos rígidos.
- **Curva Térmica Ultra-Silenciosa ($35^\circ\text{C}$ a $55^\circ\text{C}$)**:
  - $< 35^\circ\text{C}$: Piso inaudible de reposo ($20\%-25\%$ PWM) calibrado con trimmer multivuelta de $50\,\text{k}\Omega$.
  - $35^\circ\text{C} - 50^\circ\text{C}$: Aceleración suave con pendiente acotada.
  - $> 50^\circ\text{C} - 55^\circ\text{C}$: Aceleración a potencia plena ($> 85\% - 100\%$).
- **Sensado Directo en Borde de PCB**: Termistor NTC de **$22\,\text{k}\Omega$** soldado en el borde frontal para medir el flujo de aire interno sin cables sueltos.
- **Bypass Biestable Analógico (Flip-Flop T con 2x NPN)**: Pulsador táctil que conmuta entre modo automático térmico y 100% continuo enclavado (ideal para reconstrucciones de arreglos RAID o purgas térmicas).
- **Etapa de Potencia Low-Side**: MOSFET de canal N de nivel lógico **IRLZ44N** en cápsula **TO-220** ($V_{GS} = 5\,\text{V}$, $R_{DS(on)} = 0.022\,\Omega$), diodo Schottky **1N5819** y capacitor electrolítico Low-ESR de $100\,\mu\text{F}$.
- **Factor de Forma Compacto (Stealth)**:
  - Dimensiones: $50\,\text{mm} \times 50\,\text{mm}$ cuadrada con 4 orificios M3 ($44 \times 44\,\text{mm}$ entre centros).
  - Alimentación: Conector Molex macho de 4 pines (12V y 5V directos de fuente ATX).
  - Ventiladores: 2x cabezales Molex KK 254 (3 pines).
  - Modo Sigiloso: Sin LEDs indicadores para evitar luces parásitas dentro del gabinete.

---

## 🔬 Arnés de Simulación & Verificación Formal

```text
nas-fan-controller/
├── circuit_sim/               # Modelado matemático analítico y simulación SPICE
│   ├── model.py               # Ecuaciones de oscilación 555, kickstart, failsafe y NTC
│   ├── netlist_generator.py   # Generador determinístico de netlists para ngspice
│   └── spice_runner.py        # Ejecutor y parser de ngspice en modo batch
├── tests/
│   ├── features/              # Suite BDD (comportamiento acústico y seguridad)
│   │   ├── acoustic_behavior.feature
│   │   └── test_acoustic_steps.py
│   └── unit/                  # Arnés TDD (cálculo de componentes y netlists)
│       ├── test_circuit_model.py
│       ├── test_netlist_generator.py
│       └── test_spice_runner.py
├── hardware/                  # Archivos de diseño electrónico KiCad y BOM
│   ├── nas_fan_controller.kicad_sch
│   ├── nas_fan_controller.kicad_pcb
│   ├── nas_fan_controller.kicad_pro
│   └── BOM.md                 # Lista exhaustiva de materiales THT
├── pyproject.toml
└── README.md
```

---

## ⚡ Comandos de Verificación

```bash
# Activar entorno virtual
source .venv/bin/activate

# 1. Ejecutar tests unitarios (TDD)
pytest tests/unit/ -v

# 2. Ejecutar escenarios de aceptación (BDD con ngspice)
pytest tests/features/ -v

# 3. Ejecutar suite completa (30 tests)
pytest tests/ -v

# 4. Pruebas de mutación completas (mutmut)
mutmut run
mutmut results

# 5. Reglas eléctricas del esquemático KiCad (ERC)
kicad-cli sch erc hardware/nas_fan_controller.kicad_sch
```
