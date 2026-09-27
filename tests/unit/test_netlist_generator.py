"""Comprehensive unit tests for the SPICE netlist generator (Mutation Killers)."""
import pytest
from circuit_sim.netlist_generator import NetlistGenerator, CircuitConfig
from circuit_sim.model import NTCModel


def test_netlist_generator_defaults():
    gen = NetlistGenerator()
    assert gen.ntc_model.r25 == 22000.0

    custom_ntc = NTCModel(r25=10000.0)
    gen_custom = NetlistGenerator(ntc_model=custom_ntc)
    assert gen_custom.ntc_model.r25 == 10000.0


def test_netlist_generator_contains_critical_nodes():
    config = CircuitConfig(
        temp_celsius=32.0,
        trimmer_ratio=0.25,
        kickstart_enabled=True,
        bypass_latched=True,
    )
    generator = NetlistGenerator()
    netlist = generator.generate(config)

    assert "* NAS FAN CONTROLLER - SPICE NETLIST" in netlist
    assert ".tran" in netlist
    assert ".end" in netlist

    # Check key components presence
    assert "X_U1" in netlist
    assert "M_Q3" in netlist
    assert "D_FLYBACK" in netlist
    assert "C_SMOOTH" in netlist
    assert "R_FAN_LOAD" in netlist
    assert "V_12V" in netlist
    assert "V_5V" in netlist
    assert "V_BYPASS BYPASS_IN 0 DC 5.0" in netlist
    assert "C_KICK 5V KICK_NODE 10u IC=5.0" in netlist


def test_netlist_generator_kickstart_and_bypass_disabled():
    config = CircuitConfig(
        temp_celsius=25.0,
        kickstart_enabled=False,
        bypass_latched=False,
    )
    generator = NetlistGenerator()
    netlist = generator.generate(config)

    assert "V_BYPASS BYPASS_IN 0 DC 0.0" in netlist
    assert "C_KICK 5V KICK_NODE 10u IC=0.0" in netlist


def test_netlist_generator_trimmer_clamp_and_full():
    generator = NetlistGenerator()
    # At ratio 0.0: trimmer resistance must be clamped to 100.0 ohms minimum
    config_zero = CircuitConfig(trimmer_ratio=0.0)
    netlist_zero = generator.generate(config_zero)
    assert "R_TRIMMER CHG_TRIM TIMING_CAP 100.0" in netlist_zero

    # At ratio 1.0: trimmer resistance must be exactly 50000.0 ohms
    config_full = CircuitConfig(trimmer_ratio=1.0)
    netlist_full = generator.generate(config_full)
    assert "R_TRIMMER CHG_TRIM TIMING_CAP 50000.0" in netlist_full


def test_netlist_generator_param_temperature_variation():
    generator = NetlistGenerator()
    config_cold = CircuitConfig(temp_celsius=25.0)
    config_hot = CircuitConfig(temp_celsius=50.0)

    netlist_cold = generator.generate(config_cold)
    netlist_hot = generator.generate(config_hot)

    assert netlist_cold != netlist_hot
    r_ntc_cold = generator.get_ntc_resistance(config_cold)
    r_ntc_hot = generator.get_ntc_resistance(config_hot)
    assert r_ntc_cold > r_ntc_hot
    assert 21000.0 <= r_ntc_cold <= 23000.0
    assert 7000.0 <= r_ntc_hot <= 9000.0


def test_netlist_generator_failsafe_condition():
    generator = NetlistGenerator()
    config_failsafe = CircuitConfig(sensor_open=True)
    netlist = generator.generate(config_failsafe)
    
    assert "R_NTC" in netlist
    r_ntc = generator.get_ntc_resistance(config_failsafe)
    assert r_ntc == 1.0e7
