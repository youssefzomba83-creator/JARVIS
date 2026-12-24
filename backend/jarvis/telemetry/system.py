from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import psutil


class SystemTelemetry:
    def __init__(self) -> None:
        self.started_at = time.time()
        self._last_cpu_call = 0.0

    def snapshot(self) -> dict[str, Any]:
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage(str(Path.home().anchor or "/"))
        try:
            battery = psutil.sensors_battery()
        except (AttributeError, OSError):
            battery = None
        try:
            networks = psutil.net_io_counters()
        except OSError:
            networks = None
        try:
            temperature = psutil.sensors_temperatures()
            cpu_temperature = next(
                (entry.current for entries in temperature.values() for entry in entries if entry.current),
                None,
            )
        except (AttributeError, OSError):
            cpu_temperature = None
        return {
            "cpu_percent": round(psutil.cpu_percent(interval=None), 1),
            "memory_percent": round(memory.percent, 1),
            "memory_used_gib": round(memory.used / (1024**3), 2),
            "memory_total_gib": round(memory.total / (1024**3), 2),
            "disk_percent": round(disk.percent, 1),
            "disk_free_gib": round(disk.free / (1024**3), 2),
            "battery_percent": round(battery.percent, 1) if battery else None,
            "charging": battery.power_plugged if battery else None,
            "cpu_temperature_c": round(cpu_temperature, 1) if cpu_temperature else None,
            "uptime_seconds": round(time.time() - psutil.boot_time(), 1),
            "network_sent_mib": round(networks.bytes_sent / (1024**2), 2) if networks else None,
            "network_received_mib": round(networks.bytes_recv / (1024**2), 2) if networks else None,
            "process_count": len(psutil.pids()),
            "timestamp": time.time(),
        }
