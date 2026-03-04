#!/usr/bin/env python3
import subprocess
import time
import csv
import json
from pathlib import Path

OUTPUT_CSV = Path("telemetry_trace.csv")
INTERVAL_SEC = 1.0  # seconds between samples

def sample_once():
    """
    Run tt-smi in JSON snapshot mode and return telemetry values.

    tt-smi -s --snapshot_no_tty -f -  → JSON like the ttsmi_snapshot.txt you showed.
    """
    cmd = ["tt-smi", "-s", "--snapshot_no_tty", "-f", "-"]
    result = subprocess.run(
        cmd,
        text=True,
        capture_output=True,
    )
    if result.returncode != 0:
        print("tt-smi failed:", result.stderr.strip())
        return None

    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError as e:
        print("JSON decode error:", e)
        return None

    # Use timestamp from tt-smi if available, else local time
    ts = data.get("time", time.strftime("%Y-%m-%dT%H:%M:%S"))

    devs = data.get("device_info") or []
    if not devs:
        print("No device_info in tt-smi output")
        return None

    telem = devs[0].get("telemetry") or {}
    # Strings like " 16.0" → strip and float
    def f(key):
        val = telem.get(key)
        if val is None:
            return None
        try:
            return float(str(val).strip())
        except ValueError:
            return None

    voltage = f("voltage")                # Core Voltage (V)
    current = f("current")                # Core Current (A)
    power   = f("power")                  # Core Power (W)
    aiclk   = f("aiclk")                  # AICLK (MHz)
    temp    = f("asic_temperature")       # Core Temp (°C)

    return ts, voltage, current, aiclk, power, temp

def main():
    new_file = not OUTPUT_CSV.exists()
    f = OUTPUT_CSV.open("a", newline="")
    writer = csv.writer(f)

    if new_file:
        writer.writerow([
            "timestamp",
            "core_voltage_v",
            "core_current_a",
            "aiclk_mhz",
            "core_power_w",
            "core_temp_c",
        ])

    print(f"Logging telemetry to {OUTPUT_CSV} every {INTERVAL_SEC}s. Ctrl+C to stop.")

    try:
        while True:
            row = sample_once()
            if row is None:
                ts = time.strftime("%Y-%m-%dT%H:%M:%S")
                writer.writerow([ts, None, None, None, None, None])
            else:
                writer.writerow(row)
            f.flush()
            time.sleep(INTERVAL_SEC)
    except KeyboardInterrupt:
        print("\nStopping telemetry logger.")
    finally:
        f.close()

if __name__ == "__main__":
    main()
