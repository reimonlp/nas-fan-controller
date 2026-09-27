"""Unit tests for the ngspice runner."""
import pytest
from circuit_sim.spice_runner import SpiceRunner
from circuit_sim.netlist_generator import NetlistGenerator, CircuitConfig


def test_spice_runner_detects_binary():
    runner = SpiceRunner()
    assert runner.is_available() is True
    assert runner.binary_path == "/usr/bin/ngspice"


def test_spice_runner_execution_and_parsing():
    runner = SpiceRunner()
    generator = NetlistGenerator()
    config = CircuitConfig(temp_celsius=32.0, tran_step="2u", tran_stop="1m")
    netlist = generator.generate(config)

    result = runner.run_simulation(netlist)
    assert result.success is True
    assert result.return_code == 0
    # Average gate voltage must be positive
    assert result.mean_gate_voltage >= 0.5
    # Duty cycle must be non-zero
    assert 0.10 <= result.duty_cycle <= 1.0
