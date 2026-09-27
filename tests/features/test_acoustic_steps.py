"""Step definitions for acoustic_behavior.feature using pytest-bdd."""
import pytest
from pytest_bdd import scenarios, given, when, then
from circuit_sim.model import FanControllerSystem, CircuitState, KickstartModel
from circuit_sim.netlist_generator import NetlistGenerator, CircuitConfig
from circuit_sim.spice_runner import SpiceRunner

scenarios("acoustic_behavior.feature")


@pytest.fixture
def context():
    return {
        "system": FanControllerSystem(),
        "generator": NetlistGenerator(),
        "runner": SpiceRunner(),
    }


# ================= GIVEN STEPS =================

@given("la fuente del NAS se enciende desde estado apagado")
def step_nas_powered_on(context):
    context["kickstart"] = KickstartModel(c_kick=10e-6, r_kick=150e3)
    context["elapsed_time"] = 0.5


@given("el circuito 555 con alimentación de 5V y capacitor de 1nF")
def step_circuit_555_setup(context):
    context["config"] = CircuitConfig(temp_celsius=30.0, tran_step="2u", tran_stop="200u")


@given("una temperatura ambiente en el chasis de 32 grados")
def step_ambient_32_degrees(context):
    context["temp_celsius"] = 32.0


@given("el NAS operando en reposo a 32 grados")
def step_nas_idle_32_degrees(context):
    context["temp_celsius"] = 32.0
    context["trimmer_ratio"] = 0.25


@given("el circuito operando en régimen normal")
def step_circuit_normal_regime(context):
    context["temp_celsius"] = 35.0
    context["trimmer_ratio"] = 0.25


@given("el circuito operando en cualquier punto de la curva térmica automática")
def step_circuit_any_point(context):
    context["temp_celsius"] = 30.0
    context["trimmer_ratio"] = 0.25


# ================= WHEN STEPS =================

@when("se evalúa la tensión inicial en el Gate del MOSFET")
def step_evaluate_initial_gate(context):
    kick = context["kickstart"]
    context["kick_active_at_1s"] = kick.is_active(1.0)
    context["kick_duration"] = kick.tau


@when("se simula en ngspice para temperaturas de 20 a 55 grados")
def step_simulate_ngspice_frequencies(context):
    gen: NetlistGenerator = context["generator"]
    runner: SpiceRunner = context["runner"]
    frequencies = []
    
    # Check at 25°C, 35°C, 50°C
    for temp in [25.0, 35.0, 50.0]:
        cfg = CircuitConfig(temp_celsius=temp, tran_step="2u", tran_stop="100u")
        netlist = gen.generate(cfg)
        sim = runner.run_simulation(netlist)
        assert sim.success is True
        frequencies.append(sim.frequency_hz)
    
    context["frequencies"] = frequencies


@when("el trimmer está ajustado para modo silencioso")
def step_trimmer_silent_mode(context):
    sys: FanControllerSystem = context["system"]
    status = sys.evaluate(temp_celsius=context["temp_celsius"], elapsed_sec=5.0, trimmer_ratio=0.25)
    context["duty_cycle"] = status.duty_cycle
    context["status"] = status


@when("la temperatura del sensor térmico sube a 50 grados")
def step_temp_rises_to_50(context):
    sys: FanControllerSystem = context["system"]
    status = sys.evaluate(temp_celsius=50.0, elapsed_sec=5.0, trimmer_ratio=0.25)
    context["duty_cycle_hot"] = status.duty_cycle


@when("el termistor NTC se desconecta o entra en circuito abierto")
def step_sensor_disconnected(context):
    sys: FanControllerSystem = context["system"]
    status = sys.evaluate(temp_celsius=35.0, elapsed_sec=5.0, trimmer_ratio=0.25, sensor_open=True)
    context["status_failsafe"] = status


@when("se envía un pulso de disparo a través de la tecla táctil")
def step_trigger_bypass(context):
    sys: FanControllerSystem = context["system"]
    status = sys.evaluate(temp_celsius=30.0, elapsed_sec=5.0, trimmer_ratio=0.25, bypass_latched=True)
    context["status_bypass"] = status


# ================= THEN STEPS =================

@then("el Gate se mantiene en nivel alto garantizando 100% PWM durante al menos 1.0 segundo")
def step_gate_high_kickstart(context):
    assert context["kick_active_at_1s"] is True
    assert context["kick_duration"] >= 1.0


@then("la frecuencia de oscilación se mantiene entre 20 kHz y 30 kHz")
def step_check_ultrasonic_frequencies(context):
    for f in context["frequencies"]:
        assert 20000.0 <= f <= 30000.0


@then("el ciclo de trabajo PWM efectivo se sitúa entre 20% y 28%")
def step_duty_cycle_silent_floor(context):
    d = context["duty_cycle"]
    assert 0.20 <= d <= 0.28


@then("el ciclo de trabajo PWM supera el 75%")
def step_duty_cycle_accelerated(context):
    d = context["duty_cycle_hot"]
    assert d >= 0.75


@then("la red failsafe polariza el Gate a 5V forzando 100% PWM de emergencia")
def step_failsafe_gate_5v(context):
    status = context["status_failsafe"]
    assert status.state == CircuitState.FAILSAFE_TRIGGERED
    assert status.duty_cycle == 1.0


@then("el biestable conmuta y fija la salida de Gate en 5V continuo")
def step_bypass_latched_gate(context):
    status = context["status_bypass"]
    assert status.state == CircuitState.BYPASS_LATCHED
    assert status.duty_cycle == 1.0
