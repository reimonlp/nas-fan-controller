"""Mathematical model for the NE555 analog fan controller circuit."""
from dataclasses import dataclass
from enum import Enum
import math


class CircuitState(str, Enum):
    KICKSTART = "KICKSTART"
    BYPASS_LATCHED = "BYPASS_LATCHED"
    FAILSAFE_TRIGGERED = "FAILSAFE_TRIGGERED"
    AUTO_NORMAL = "AUTO_NORMAL"


@dataclass(frozen=True)
class CircuitStatus:
    state: CircuitState
    duty_cycle: float
    frequency_hz: float
    r_charge_ohms: float
    r_discharge_ohms: float
    t_on_sec: float
    t_off_sec: float


class NTCModel:
    """NTC Thermistor Steinhart-Hart / Beta equation model."""

    def __init__(self, r25: float = 22000.0, beta: float = 3950.0, t0_celsius: float = 25.0):
        self.r25 = r25
        self.beta = beta
        self.t0_kelvin = t0_celsius + 273.15

    def resistance_at(self, temp_celsius: float) -> float:
        """Calculate resistance at given temperature in Celsius."""
        t_kelvin = max(1e-12, temp_celsius + 273.15)
        try:
            return self.r25 * math.exp(self.beta * ((1.0 / t_kelvin) - (1.0 / self.t0_kelvin)))
        except OverflowError:
            return math.inf


class NE555PwmModel:
    """NE555 Astable oscillator model with steering diodes."""

    def __init__(self, vcc: float = 5.0, c1: float = 1.0e-9, vf: float = 0.6):
        self.vcc = vcc
        self.c1 = c1
        self.vf = vf
        
        # Diode compensated voltage limits
        v_high_target = vcc - vf
        v_low_target = vf
        v_th = (2.0 / 3.0) * vcc
        v_tr = (1.0 / 3.0) * vcc
        
        # Logarithmic charge/discharge factors
        self.k_charge = math.log((v_high_target - v_tr) / (v_high_target - v_th))
        self.k_discharge = math.log((v_th - v_low_target) / (v_tr - v_low_target))

    def t_on(self, r_charge: float) -> float:
        """Calculate HIGH time (charging phase)."""
        return max(0.0, r_charge) * self.c1 * self.k_charge

    def t_off(self, r_discharge: float) -> float:
        """Calculate LOW time (discharging phase)."""
        return max(0.0, r_discharge) * self.c1 * self.k_discharge

    def frequency(self, r_charge: float, r_discharge: float) -> float:
        """Calculate oscillator frequency in Hertz."""
        t_period = self.t_on(r_charge) + self.t_off(r_discharge)
        if t_period <= 0.0:
            return 0.0
        return 1.0 / t_period

    def duty_cycle(self, r_charge: float, r_discharge: float) -> float:
        """Calculate PWM duty cycle [0.0, 1.0]."""
        t_high = self.t_on(r_charge)
        t_low = self.t_off(r_discharge)
        t_period = t_high + t_low
        if t_period <= 0.0:
            return 0.0
        return t_high / t_period


class KickstartModel:
    """Model of the analog power-on kickstart circuit (~1.5s)."""

    def __init__(self, c_kick: float = 10.0e-6, r_kick: float = 150000.0):
        self.c_kick = c_kick
        self.r_kick = r_kick
        self.tau = c_kick * r_kick

    def is_active(self, elapsed_sec: float) -> bool:
        """Check if kickstart pulse is holding gate high."""
        return elapsed_sec <= self.tau


class FanControllerSystem:
    """Complete analog controller system domain model."""

    def __init__(
        self,
        ntc: NTCModel | None = None,
        pwm: NE555PwmModel | None = None,
        kickstart: KickstartModel | None = None,
    ):
        self.ntc = ntc if ntc is not None else NTCModel()
        self.pwm = pwm if pwm is not None else NE555PwmModel()
        self.kickstart = kickstart if kickstart is not None else KickstartModel()

    def evaluate(
        self,
        temp_celsius: float,
        elapsed_sec: float,
        trimmer_ratio: float,
        bypass_latched: bool = False,
        sensor_open: bool = False,
    ) -> CircuitStatus:
        """Evaluate circuit status under specified conditions."""
        # 1. Kickstart priority
        if self.kickstart.is_active(elapsed_sec):
            return CircuitStatus(
                state=CircuitState.KICKSTART,
                duty_cycle=1.0,
                frequency_hz=25000.0,
                r_charge_ohms=10000.0,
                r_discharge_ohms=30000.0,
                t_on_sec=self.pwm.t_on(10000.0),
                t_off_sec=0.0,
            )

        # 2. Bypass latch priority (tactile button)
        if bypass_latched:
            return CircuitStatus(
                state=CircuitState.BYPASS_LATCHED,
                duty_cycle=1.0,
                frequency_hz=25000.0,
                r_charge_ohms=10000.0,
                r_discharge_ohms=30000.0,
                t_on_sec=self.pwm.t_on(10000.0),
                t_off_sec=0.0,
            )

        # 3. Failsafe priority (sensor open-circuit or broken)
        r_raw_ntc = math.inf if sensor_open else self.ntc.resistance_at(temp_celsius)
        if r_raw_ntc > 300000.0:
            return CircuitStatus(
                state=CircuitState.FAILSAFE_TRIGGERED,
                duty_cycle=1.0,
                frequency_hz=25000.0,
                r_charge_ohms=10000.0,
                r_discharge_ohms=math.inf,
                t_on_sec=self.pwm.t_on(10000.0),
                t_off_sec=0.0,
            )

        # 4. Normal Automatic Thermo-regulation
        r_charge = 1000.0 + 40000.0 * trimmer_ratio
        r_fixed_discharge = 1200.0
        
        delta_t = max(0.0, temp_celsius - 35.0)
        scale = max(0.12, 1.85 - 0.11 * delta_t)
        effective_ntc = r_raw_ntc * scale

        r_discharge = r_fixed_discharge + effective_ntc
        
        t_high = self.pwm.t_on(r_charge)
        t_low = self.pwm.t_off(r_discharge)
        freq = self.pwm.frequency(r_charge, r_discharge)
        d_cycle = self.pwm.duty_cycle(r_charge, r_discharge)
        
        return CircuitStatus(
            state=CircuitState.AUTO_NORMAL,
            duty_cycle=d_cycle,
            frequency_hz=freq,
            r_charge_ohms=r_charge,
            r_discharge_ohms=r_discharge,
            t_on_sec=t_high,
            t_off_sec=t_low,
        )
