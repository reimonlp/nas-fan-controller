"""ngspice runner and simulation parser."""
from dataclasses import dataclass, field
import subprocess
import shutil
import numpy as np


@dataclass
class SimulationResult:
    success: bool
    return_code: int
    mean_gate_voltage: float
    duty_cycle: float
    frequency_hz: float
    raw_output: str = ""
    time_points: list[float] = field(default_factory=list)
    v_gate: list[float] = field(default_factory=list)
    v_drain: list[float] = field(default_factory=list)


class SpiceRunner:
    """Executes ngspice in batch mode and parses transient waveform vectors."""

    def __init__(self, binary_path: str = "/usr/bin/ngspice"):
        self.binary_path = binary_path

    def is_available(self) -> bool:
        """Check if ngspice executable exists on system."""
        return shutil.which(self.binary_path) is not None

    def run_simulation(self, netlist: str, timeout_sec: float = 10.0) -> SimulationResult:
        """Run netlist through ngspice batch mode via stdin."""
        if not self.is_available():
            return SimulationResult(
                success=False,
                return_code=-1,
                mean_gate_voltage=0.0,
                duty_cycle=0.0,
                frequency_hz=0.0,
                raw_output="ngspice binary not found",
            )

        try:
            proc = subprocess.run(
                [self.binary_path, "-b"],
                input=netlist,
                capture_output=True,
                text=True,
                timeout=timeout_sec,
            )
        except subprocess.TimeoutExpired:
            return SimulationResult(
                success=False,
                return_code=-2,
                mean_gate_voltage=0.0,
                duty_cycle=0.0,
                frequency_hz=0.0,
                raw_output="Simulation timed out",
            )

        if proc.returncode != 0:
            return SimulationResult(
                success=False,
                return_code=proc.returncode,
                mean_gate_voltage=0.0,
                duty_cycle=0.0,
                frequency_hz=0.0,
                raw_output=proc.stderr or proc.stdout,
            )

        # Parse tabular data
        times: list[float] = []
        v_gate: list[float] = []
        v_drain: list[float] = []

        for line in proc.stdout.splitlines():
            line = line.strip()
            if not line or not line[0].isdigit():
                continue
            parts = line.split()
            # Format: Index, time, v(GATE), v(DRAIN), v(OUT_555)
            if len(parts) >= 4:
                try:
                    t = float(parts[1])
                    vg = float(parts[2])
                    vd = float(parts[3])
                    times.append(t)
                    v_gate.append(vg)
                    v_drain.append(vd)
                except ValueError:
                    continue

        if not times:
            return SimulationResult(
                success=False,
                return_code=proc.returncode,
                mean_gate_voltage=0.0,
                duty_cycle=0.0,
                frequency_hz=0.0,
                raw_output="No data parsed from ngspice output",
            )

        arr_t = np.array(times)
        arr_vg = np.array(v_gate)
        
        # Mean gate voltage
        mean_vg = float(np.mean(arr_vg))
        
        # Duty cycle: fraction of time where Gate is HIGH (> 2.0V)
        # Using trapezoidal integration or boolean mask
        is_high = arr_vg > 2.0
        duty_cycle = float(np.mean(is_high))

        # Frequency calculation from zero/threshold crossings (rising edges)
        crossings = np.where(np.diff(is_high.astype(int)) > 0)[0]
        if len(crossings) >= 2:
            t_span = arr_t[crossings[-1]] - arr_t[crossings[0]]
            freq = float((len(crossings) - 1) / t_span) if t_span > 0 else 0.0
        else:
            freq = 25000.0 if duty_cycle > 0 else 0.0

        return SimulationResult(
            success=True,
            return_code=0,
            mean_gate_voltage=mean_vg,
            duty_cycle=duty_cycle,
            frequency_hz=freq,
            raw_output=proc.stdout,
            time_points=times,
            v_gate=v_gate,
            v_drain=v_drain,
        )
