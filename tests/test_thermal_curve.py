"""
Automated Unit Tests for NAS Fan Controller Thermal Curve and Logic
====================================================================
Validates Steinhart-Hart temperature conversion, linear PWM mapping,
failsafe trip points, and stall detection alert logic.
"""

import math
import pytest

# Constants mirroring firmware configuration
NTC_NOMINAL_R = 10000.0      # 10k at 25°C
NTC_NOMINAL_TEMP = 25.0      # °C
NTC_BETA_COEFF = 3950.0      # Beta
NTC_DIVIDER_R = 10000.0      # 10k fixed divider pull-down
TEMP_MIN = 35.0              # °C
TEMP_MAX = 48.0              # °C
PWM_MIN_PCT = 30             # %
PWM_MAX_PCT = 100            # %

def adc_to_temperature_c(adc_val: float) -> float:
    """Converts 10-bit ADC reading to temperature in Celsius via Steinhart-Hart."""
    if adc_val <= 15.0 or adc_val >= 1010.0:
        return -999.0  # Sensor fail code

    # Circuit: +5V -> NTC -> A0 -> R_DIVIDER -> GND
    r_ntc = NTC_DIVIDER_R * ((1023.0 / adc_val) - 1.0)
    steinhart = r_ntc / NTC_NOMINAL_R
    steinhart = math.log(steinhart)
    steinhart /= NTC_BETA_COEFF
    steinhart += 1.0 / (NTC_NOMINAL_TEMP + 273.15)
    steinhart = 1.0 / steinhart
    return steinhart - 273.15

def calculate_target_pwm(temp_c: float) -> int:
    """Calculates target PWM percentage from temperature."""
    if temp_c <= -900.0:
        return 100  # Failsafe emergency

    if temp_c < TEMP_MIN:
        return PWM_MIN_PCT
    if temp_c >= TEMP_MAX:
        return PWM_MAX_PCT

    slope = (PWM_MAX_PCT - PWM_MIN_PCT) / (TEMP_MAX - TEMP_MIN)
    target = PWM_MIN_PCT + slope * (temp_c - TEMP_MIN)
    return int(round(max(PWM_MIN_PCT, min(PWM_MAX_PCT, target))))

def evaluate_stall(pwm_pct: int, rpm: int, current_stall_counter: int) -> tuple[int, str]:
    """Updates stall counter and returns (new_counter, status)."""
    if pwm_pct >= PWM_MIN_PCT and rpm == 0:
        new_counter = current_stall_counter + 1
    else:
        new_counter = 0

    status = "STALL_ALERT" if new_counter >= 5 else "OK"
    return new_counter, status


class TestTemperatureConversion:
    def test_nominal_temperature(self):
        """At 25°C, NTC resistance is 10k, matching divider. ADC should read ~511.5."""
        # 1023 * 10k / (10k + 10k) = 511.5
        temp = adc_to_temperature_c(511.5)
        assert pytest.approx(temp, abs=0.1) == 25.0

    def test_higher_temperature(self):
        """As temperature rises, NTC resistance drops, raising ADC voltage."""
        # Suppose NTC resistance drops to 5k (~42°C)
        adc_at_5k = 1023.0 * 10000.0 / (5000.0 + 10000.0)  # ~682
        temp = adc_to_temperature_c(adc_at_5k)
        assert 40.0 < temp < 45.0

    def test_sensor_disconnected_failsafe(self):
        """Disconnected NTC: Pin A0 pulled to GND by 10k resistor (ADC ~ 0)."""
        temp = adc_to_temperature_c(0.0)
        assert temp == -999.0
        assert calculate_target_pwm(temp) == 100

    def test_sensor_shorted_failsafe(self):
        """Shorted NTC: Pin A0 tied directly to +5V (ADC ~ 1023)."""
        temp = adc_to_temperature_c(1023.0)
        assert temp == -999.0
        assert calculate_target_pwm(temp) == 100


class TestThermalCurve:
    def test_below_min_temperature_is_minimum_pwm(self):
        assert calculate_target_pwm(20.0) == 30
        assert calculate_target_pwm(34.9) == 30

    def test_above_max_temperature_is_100_percent(self):
        assert calculate_target_pwm(48.0) == 100
        assert calculate_target_pwm(55.0) == 100
        assert calculate_target_pwm(70.0) == 100

    def test_linear_ramp_midpoint(self):
        """Midpoint of 35°C and 48°C is 41.5°C -> PWM should be 65%."""
        mid_temp = (TEMP_MIN + TEMP_MAX) / 2.0
        mid_pwm = calculate_target_pwm(mid_temp)
        assert mid_pwm == 65

    def test_monotonic_increasing_between_limits(self):
        """PWM must strictly increase as temperature rises in the ramp region."""
        pwms = [calculate_target_pwm(t) for t in [35.0, 38.0, 41.0, 44.0, 48.0]]
        assert pwms == sorted(pwms)
        assert pwms[0] == 30
        assert pwms[-1] == 100


class TestStallDetection:
    def test_normal_operation_no_stall(self):
        counter, status = evaluate_stall(pwm_pct=50, rpm=1200, current_stall_counter=0)
        assert counter == 0
        assert status == "OK"

    def test_accumulating_stall_seconds(self):
        counter = 0
        for second in range(1, 5):
            counter, status = evaluate_stall(pwm_pct=40, rpm=0, current_stall_counter=counter)
            assert counter == second
            assert status == "OK"

    def test_stall_alert_triggered_at_5_seconds(self):
        counter, status = evaluate_stall(pwm_pct=40, rpm=0, current_stall_counter=4)
        assert counter == 5
        assert status == "STALL_ALERT"

    def test_stall_resets_immediately_when_fan_spins(self):
        # Was stalled, but now fan spins
        counter, status = evaluate_stall(pwm_pct=50, rpm=800, current_stall_counter=5)
        assert counter == 0
        assert status == "OK"
