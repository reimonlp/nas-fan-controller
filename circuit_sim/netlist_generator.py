"""SPICE Netlist generator for nas-fan-controller circuit."""
from dataclasses import dataclass
from circuit_sim.model import NTCModel


@dataclass
class CircuitConfig:
    temp_celsius: float = 25.0
    trimmer_ratio: float = 0.25
    kickstart_enabled: bool = False
    bypass_latched: bool = False
    sensor_open: bool = False
    tran_step: str = "2u"
    tran_stop: str = "200u"


class NetlistGenerator:
    """Generates ngspice-compatible netlists for transient simulation."""

    def __init__(self, ntc_model: NTCModel | None = None):
        self.ntc_model = ntc_model if ntc_model is not None else NTCModel()

    def get_ntc_resistance(self, config: CircuitConfig) -> float:
        """Calculate the NTC resistance for given configuration."""
        if config.sensor_open:
            return 1.0e7  # 10 Megohms for open circuit
        return self.ntc_model.resistance_at(config.temp_celsius)

    def generate(self, config: CircuitConfig) -> str:
        """Generate SPICE netlist string."""
        r_ntc = self.get_ntc_resistance(config)
        r_trimmer = max(100.0, 50000.0 * config.trimmer_ratio)

        # Kickstart initial condition: 5V when enabled, 0V otherwise
        v_kick_init = "5.0" if config.kickstart_enabled else "0.0"

        # Bypass switch condition
        v_bypass_val = "5.0" if config.bypass_latched else "0.0"

        netlist = f"""* NAS FAN CONTROLLER - SPICE NETLIST
* 100% Analog 25kHz Ultrasonic PWM Controller with Kickstart and Failsafe

* ================= POWER SUPPLIES =================
V_12V 12V 0 DC 12.0
V_5V  5V  0 DC 5.0

* Bypass latch voltage source
V_BYPASS BYPASS_IN 0 DC {v_bypass_val}
D_BYPASS BYPASS_IN GATE D1N4148

* ================= KICKSTART CIRCUIT (~1.5s) =================
* Initial voltage across capacitor generates starting pulse
C_KICK 5V KICK_NODE 10u IC={v_kick_init}
R_KICK KICK_NODE 0 150k
D_KICK KICK_NODE GATE D1N4148

* ================= NE555 PWM MODULATOR (~25kHz) =================
* Pin connections: 1:GND, 2:TRIG, 3:OUT, 4:RESET, 5:CV, 6:THRESH, 7:DISCH, 8:VCC
X_U1 0 TIMING_CAP OUT_555 5V PIN5 TIMING_CAP DISCH 5V NE555_TIMER

* Timing capacitor (1nF) and Control Voltage decoupling (10nF)
C_TIMING TIMING_CAP 0 1n IC=1.66
C_CV PIN5 0 10n

* Charging Branch (Sets Ton): Diode D1 + Fixed 1k + Trimmer
D_CHG DISCH CHG_NODE D1N4148
R_CHG_FIXED CHG_NODE CHG_TRIM 1k
R_TRIMMER CHG_TRIM TIMING_CAP {r_trimmer:.1f}

* Discharging Branch (Sets Toff): Diode D2 + Fixed 1.2k + NTC
D_DISCH TIMING_CAP DISCH_NODE D1N4148
R_DISCH_FIXED DISCH_NODE DISCH_SENS 1.2k
R_NTC DISCH_SENS DISCH {r_ntc:.1f}

* ================= GATE DRIVE & MOSFET =================
R_GATE OUT_555 GATE 100
R_PULLDOWN GATE 0 10k

* Power MOSFET IRLZ44N (TO-220 Low-Side Switch)
M_Q3 DRAIN GATE 0 0 IRLZ44N_MODEL

* ================= LOAD & FLYBACK STAGE =================
* 2x 12V 3-pin fans in parallel: R_fan_equiv = 20 ohms, L_fan = 1mH
R_FAN_LOAD 12V FAN_MID 20.0
L_FAN_LOAD FAN_MID DRAIN 1m

* Flyback Schottky diode 1N5819 across motor terminals
D_FLYBACK DRAIN 12V D1N5819

* Smoothing capacitor 100uF Low-ESR in parallel with fans
C_SMOOTH 12V DRAIN 100u IC=12.0

* ================= DEVICE MODELS =================
.model D1N4148 D (IS=2.52n RS=0.568 N=1.752 CJO=4p TT=6n BV=100)
.model D1N5819 D (IS=31.7u RS=0.051 N=1.05 CJO=110p BV=40)
.model MYSW SW (VT=2.5 VH=0.5 RON=10 ROFF=10MEG)
.model IRLZ44N_MODEL NMOS (LEVEL=3 VTO=2.1 KP=45 RS=0.022 RD=0.015)

* Standard Behavioral NE555 Timer Subcircuit
.subckt NE555_TIMER GND TRIG OUT RESET CV THRESH DISCH VCC
R1 VCC CV 5k
R2 CV VTR 5k
R3 VTR GND 5k
E_COMP1 COMP1 0 VALUE = {{ 0.5 * (1 + tanh(50 * (V(THRESH) - V(CV)))) }}
E_COMP2 COMP2 0 VALUE = {{ 0.5 * (1 + tanh(50 * (V(VTR) - V(TRIG)))) }}
C_STATE STATE 0 100p IC=0
R_STATE STATE 0 1Meg
E_LATCH LATCH 0 VALUE = {{ (V(COMP1) > 0.5) ? 0.0 : ((V(COMP2) > 0.5) ? 5.0 : V(STATE)) }}
R_DELAY LATCH STATE 1k
E_OUT OUT 0 VALUE = {{ (V(RESET) < 0.8) ? 0.0 : V(STATE) }}
S_DISCH DISCH GND STATE 0 MYSW
.ends NE555_TIMER

* ================= SIMULATION DIRECTIVES =================
.tran {config.tran_step} {config.tran_stop} uic
.print tran v(GATE) v(DRAIN) v(OUT_555)

.end
"""
        return netlist
