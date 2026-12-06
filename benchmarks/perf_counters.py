"""Small Linux perf_event_open reader for batch-bracketed task counters."""

from __future__ import annotations

import contextlib
import ctypes
import os
import platform
import struct

EVENTS = {
    "instructions": (0, 1),
    "cycles": (0, 0),
    "ref-cycles": (0, 9),
    "cache-misses": (0, 3),
    "context-switches": (1, 3),
    "cpu-migrations": (1, 4),
}
SYSCALLS = {"x86_64": 298, "amd64": 298, "aarch64": 241, "arm64": 241}
IOC_ENABLE = 0x2400
IOC_DISABLE = 0x2401


def _open_event(name: str) -> int:
    machine = platform.machine().lower()
    try:
        syscall_number = SYSCALLS[machine]
    except KeyError as error:
        raise RuntimeError(f"perf_event_open unsupported on {machine}") from error
    event_type, config = EVENTS[name]
    attr = bytearray(128)
    struct.pack_into("=IIQ", attr, 0, event_type, len(attr), config)
    # read_format: total_time_enabled | total_time_running
    struct.pack_into("=Q", attr, 32, 1 | 2)
    # exclude_kernel and exclude_hypervisor; count this task's user execution.
    struct.pack_into("=Q", attr, 40, 1 | (1 << 5) | (1 << 6))
    buffer = ctypes.create_string_buffer(bytes(attr))
    libc = ctypes.CDLL(None, use_errno=True)
    libc.syscall.restype = ctypes.c_long
    descriptor = libc.syscall(
        syscall_number, ctypes.byref(buffer), 0, -1, -1, 0
    )
    if descriptor < 0:
        code = ctypes.get_errno()
        raise OSError(code, os.strerror(code), f"perf_event_open:{name}")
    return int(descriptor)


class CounterSet:
    """Open requested events once and return raw plus scaled batch counts."""

    def __init__(self, events: tuple[str, ...] | None = None):
        self.events = events or tuple(EVENTS)
        self.descriptors = {}
        try:
            for name in self.events:
                if name not in EVENTS:
                    raise ValueError(f"unknown perf event: {name}")
                self.descriptors[name] = _open_event(name)
        except BaseException:
            self.close()
            raise

    def start(self) -> None:
        enabled = []
        try:
            for descriptor in self.descriptors.values():
                fcntl_ioctl(descriptor, IOC_ENABLE)
                enabled.append(descriptor)
        except BaseException:
            for descriptor in enabled:
                with contextlib.suppress(OSError):
                    fcntl_ioctl(descriptor, IOC_DISABLE)
            raise

    def stop(self) -> dict:
        result = {}
        errors = []
        for name, descriptor in self.descriptors.items():
            try:
                fcntl_ioctl(descriptor, IOC_DISABLE)
            except OSError as error:
                errors.append(error)
                continue
            raw = os.read(descriptor, 24)
            if len(raw) != 24:
                result[name] = {"unavailable": "short perf counter read"}
                continue
            count, enabled, running = struct.unpack("=QQQ", raw)
            result[name] = {
                "count": count,
                "time_enabled_ns": enabled,
                "time_running_ns": running,
                "scaled_count": count * enabled / running if running else None,
                "running_fraction": running / enabled if enabled else None,
            }
        if errors:
            raise RuntimeError(
                f"failed to disable {len(errors)} perf event(s)"
            ) from errors[0]
        return result

    def close(self) -> None:
        for descriptor in self.descriptors.values():
            with contextlib.suppress(OSError):
                os.close(descriptor)
        self.descriptors.clear()

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        self.close()


def fcntl_ioctl(descriptor: int, request: int) -> None:
    import fcntl

    fcntl.ioctl(descriptor, request, 0)
