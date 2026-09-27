"""Comprehensive unit tests for the circuit mathematical model (Mutation Testing Killers)."""
import math
import pytest
from circuit_sim.model import (
    NTCModel,
    NE555PwmModel,
    KickstartModel,
    FanControllerSystem,
    CircuitState,
)


def test_ntc_model_defaults():
    ntc = NTCModel()
    assert ntc.r25 == 22000.0
    assert ntc.beta == 3950.0
    assert pytest.approx(ntc.t0_kelvin, rel=1e-5) == 298.15


def test_ntc_model_absolute_zero_and_cryogenic():
    ntc = NTCModel()
    assert ntc.resistance_at(-273.15) == math.inf
    assert ntc.resistance_at(-273.16) == math.inf
    assert ntc.resistance_at(-300.0) == math.inf
    assert ntc.resistance_at(-270.0) == math.inf
    r_cold = ntc.resistance_at(-200.0)
    assert not math.isinf(r_cold)
    assert r_cold > 1e6


def test_ntc_model_nominal_resistance():
    ntc = NTCModel(r25=22000.0, beta=3950.0, t0_celsius=25.0)
    assert pytest.approx(ntc.resistance_at(25.0), rel=1e-3) == 22000.0


def test_ntc_model_temperature_slope():
    ntc = NTCModel(r25=22000.0, beta=3950.0)
    r_cold = ntc.resistance_at(20.0)
    r_room = ntc.resistance_at(25.0)
    r_hot = ntc.resistance_at(50.0)
    
    assert r_cold > r_room > r_hot
    assert 7000.0 < r_hot < 9000.0


def test_ne555_pwm_defaults():
    pwm = NE555PwmModel()
    assert pwm.vcc == 5.0
    assert pwm.c1 == 1.0e-9
    assert pwm.vf == 0.6


def test_ne555_pwm_edge_cases():
    pwm = NE555PwmModel(vcc=5.0, c1=1.0e-9, vf=0.6)
    
    # Zero or negative resistance
    assert pwm.t_on(0.0) == 0.0
    assert pwm.t_on(-5.0) == 0.0
    assert pwm.t_off(0.0) == 0.0
    assert pwm.t_off(-5.0) == 0.0

    # Small positive resistance (e.g. 0.5 ohm) must NOT return 0.0
    assert pwm.t_on(0.5) > 0.0
    assert pwm.t_off(0.5) > 0.0

    # Zero period
    assert pwm.frequency(0.0, 0.0) == 0.0
    assert pwm.duty_cycle(0.0, 0.0) == 0.0


def test_ne555_pwm_ultrasonic_frequency():
    pwm = NE555PwmModel(vcc=5.0, c1=1.0e-9, vf=0.6)
    r_charge = 12000.0
    r_discharge = 30000.0
    freq = pwm.frequency(r_charge=r_charge, r_discharge=r_discharge)
    assert 20000.0 <= freq <= 30000.0


def test_ne555_pwm_duty_cycle_calculation():
    pwm = NE555PwmModel(vcc=5.0, c1=1.0e-9, vf=0.6)
    d_low = pwm.duty_cycle(r_charge=10000.0, r_discharge=40000.0)
    assert 0.15 <= d_low <= 0.30
    
    d_high = pwm.duty_cycle(r_charge=10000.0, r_discharge=5000.0)
    assert d_high > d_low
    assert d_high >= 0.60


def test_kickstart_model_defaults_and_exact_boundary():
    kick = KickstartModel()
    assert kick.c_kick == 10.0e-6
    assert kick.r_kick == 150000.0
    assert pytest.approx(kick.tau, rel=1e-5) == 1.5

    assert kick.is_active(elapsed_sec=0.0) is True
    assert kick.is_active(elapsed_sec=kick.tau) is True
    assert kick.is_active(elapsed_sec=kick.tau + 1e-7) is False


def test_fan_controller_system_defaults_and_custom():
    sys = FanControllerSystem()
    assert sys.ntc.r25 == 22000.0
    assert sys.pwm.vcc == 5.0
    assert pytest.approx(sys.kickstart.tau, rel=1e-5) == 1.5

    custom_ntc = NTCModel(r25=10000.0)
    custom_pwm = NE555PwmModel(vcc=12.0)
    custom_kick = KickstartModel(c_kick=22e-6, r_kick=100e3)
    sys_custom = FanControllerSystem(ntc=custom_ntc, pwm=custom_pwm, kickstart=custom_kick)
    assert sys_custom.ntc.r25 == 10000.0
    assert sys_custom.pwm.vcc == 12.0
    assert sys_custom.kickstart.c_kick == 22e-6


def test_system_kickstart_priority():
    sys = FanControllerSystem()
    status = sys.evaluate(temp_celsius=25.0, elapsed_sec=0.5, trimmer_ratio=0.3, bypass_latched=False)
    assert status.state == CircuitState.KICKSTART
    assert status.duty_cycle == 1.0
    assert status.frequency_hz == 25000.0
    assert status.r_charge_ohms == 10000.0
    assert status.r_discharge_ohms == 30000.0
    assert status.t_off_sec == 0.0
    assert status.t_on_sec == sys.pwm.t_on(10000.0)


def test_system_bypass_latch_priority():
    sys = FanControllerSystem()
    status = sys.evaluate(temp_celsius=25.0, elapsed_sec=3.0, trimmer_ratio=0.3, bypass_latched=True)
    assert status.state == CircuitState.BYPASS_LATCHED
    assert status.duty_cycle == 1.0
    assert status.frequency_hz == 25000.0
    assert status.r_charge_ohms == 10000.0
    assert status.r_discharge_ohms == 30000.0
    assert status.t_off_sec == 0.0
    assert status.t_on_sec == sys.pwm.t_on(10000.0)


def test_system_failsafe_on_sensor_open():
    sys = FanControllerSystem()
    status = sys.evaluate(temp_celsius=25.0, elapsed_sec=3.0, trimmer_ratio=0.3, bypass_latched=False, sensor_open=True)
    assert status.state == CircuitState.FAILSAFE_TRIGGERED
    assert status.duty_cycle == 1.0
    assert status.frequency_hz == 25000.0
    assert status.r_charge_ohms == 10000.0
    assert status.r_discharge_ohms == math.inf
    assert status.t_off_sec == 0.0
    assert status.t_on_sec == sys.pwm.t_on(10000.0)


def test_system_failsafe_exact_resistance_boundary():
    class MockNTC:
        def __init__(self, r_val):
            self.r_val = r_val
        def resistance_at(self, t):
            return self.r_val

    # Exactly 300,000 ohms: NOT failsafe triggered
    sys_300k = FanControllerSystem(ntc=MockNTC(300000.0))
    st_300k = sys_300k.evaluate(temp_celsius=25.0, elapsed_sec=5.0, trimmer_ratio=0.25)
    assert st_300k.state == CircuitState.AUTO_NORMAL

    # 300,000.1 ohms: FAILSFE triggered
    sys_300k1 = FanControllerSystem(ntc=MockNTC(300000.1))
    st_300k1 = sys_300k1.evaluate(temp_celsius=25.0, elapsed_sec=5.0, trimmer_ratio=0.25)
    assert st_300k1.state == CircuitState.FAILSAFE_TRIGGERED


def test_system_auto_temperature_boundaries():
    sys = FanControllerSystem()
    
    # Exactly at 35.0 C (the threshold between idle and accelerated curve)
    st_35 = sys.evaluate(temp_celsius=35.0, elapsed_sec=5.0, trimmer_ratio=0.25)
    assert st_35.state == CircuitState.AUTO_NORMAL
    assert st_35.frequency_hz == sys.pwm.frequency(st_35.r_charge_ohms, st_35.r_discharge_ohms)
    assert st_35.duty_cycle == sys.pwm.duty_cycle(st_35.r_charge_ohms, st_35.r_discharge_ohms)
    assert st_35.t_on_sec == sys.pwm.t_on(st_35.r_charge_ohms)
    assert st_35.t_off_sec == sys.pwm.t_off(st_35.r_discharge_ohms)
    
    # Just above 35.0 C (delta_t = 0.1 kicks in)
    st_35_1 = sys.evaluate(temp_celsius=35.1, elapsed_sec=5.0, trimmer_ratio=0.25)
    assert st_35_1.duty_cycle > st_35.duty_cycle
    r_raw_35_1 = sys.ntc.resistance_at(35.1)
    expected_scale = 1.85 - 0.11 * (35.1 - 35.0)
    expected_r_disch = 1200.0 + r_raw_35_1 * expected_scale
    assert pytest.approx(st_35_1.r_discharge_ohms, abs=1e-4) == expected_r_disch

    # Very hot (over 55°C): scale reaches minimum clamp of 0.12
    st_65 = sys.evaluate(temp_celsius=65.0, elapsed_sec=5.0, trimmer_ratio=0.25)
    assert st_65.duty_cycle >= 0.85
    r_raw_65 = sys.ntc.resistance_at(65.0)
    assert pytest.approx(st_65.r_discharge_ohms, abs=1e-4) == 1200.0 + r_raw_65 * 0.12


def test_system_trimmer_endpoints():
    sys = FanControllerSystem()
    # At ratio 0.0: minimum resistance 1000.0 ohms
    st_min = sys.evaluate(temp_celsius=30.0, elapsed_sec=5.0, trimmer_ratio=0.0)
    assert st_min.r_charge_ohms == 1000.0

    # At ratio 1.0: maximum resistance 41000.0 ohms
    st_max = sys.evaluate(temp_celsius=30.0, elapsed_sec=5.0, trimmer_ratio=1.0)
    assert st_max.r_charge_ohms == 41000.0
