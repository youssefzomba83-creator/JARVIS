from __future__ import annotations

import ctypes
import uuid
from ctypes import wintypes


class GUID(ctypes.Structure):
    _fields_ = [
        ("data1", wintypes.DWORD),
        ("data2", wintypes.WORD),
        ("data3", wintypes.WORD),
        ("data4", wintypes.BYTE * 8),
    ]


class VTable(ctypes.Structure):
    _fields_ = [("entries", ctypes.c_void_p * 32)]


class ComObject(ctypes.Structure):
    _fields_ = [("lpVtbl", ctypes.POINTER(VTable))]


def guid(value: str) -> GUID:
    raw = uuid.UUID(value).bytes_le
    return GUID(
        int.from_bytes(raw[:4], "little"),
        int.from_bytes(raw[4:6], "little"),
        int.from_bytes(raw[6:8], "little"),
        (ctypes.c_ubyte * 8).from_buffer_copy(raw[8:]),
    )


def set_master_volume(volume: float) -> None:
    if not 0.0 <= volume <= 1.0:
        raise ValueError("Volume must be between 0 and 1")
    ole32 = ctypes.windll.ole32
    ole32.CoInitializeEx(None, 2)
    enumerator = ctypes.POINTER(ComObject)()
    device = ctypes.POINTER(ComObject)()
    endpoint = ctypes.POINTER(ComObject)()
    try:
        result = ole32.CoCreateInstance(
            ctypes.byref(guid("BCDE0395-E52F-467C-8E3D-C4579291692E")),
            None,
            23,
            ctypes.byref(guid("A95664D2-9614-4F2A-A746-63B7A5F6E2D6")),
            ctypes.byref(enumerator),
        )
        if result != 0:
            raise RuntimeError(f"Could not create audio enumerator (HRESULT 0x{result & 0xFFFFFFFF:08X})")
        get_default = ctypes.WINFUNCTYPE(
            wintypes.HRESULT,
            ctypes.POINTER(ComObject),
            wintypes.DWORD,
            wintypes.DWORD,
            ctypes.POINTER(ctypes.POINTER(ComObject)),
        )(enumerator.contents.lpVtbl.contents.entries[4])
        result = get_default(enumerator, 0, 1, ctypes.byref(device))
        if result != 0 or not device:
            raise RuntimeError("No default Windows audio output was found")
        activate = ctypes.WINFUNCTYPE(
            wintypes.HRESULT,
            ctypes.POINTER(ComObject),
            ctypes.POINTER(GUID),
            wintypes.DWORD,
            ctypes.c_void_p,
            ctypes.POINTER(ctypes.POINTER(ComObject)),
        )(device.contents.lpVtbl.contents.entries[3])
        result = activate(device, ctypes.byref(guid("5CDF2C82-841E-4546-9722-0CF74078229A")), 23, None, ctypes.byref(endpoint))
        if result != 0 or not endpoint:
            raise RuntimeError("Could not activate the Windows audio endpoint")
        set_scalar = ctypes.WINFUNCTYPE(
            wintypes.HRESULT,
            ctypes.POINTER(ComObject),
            ctypes.c_float,
            ctypes.c_void_p,
        )(endpoint.contents.lpVtbl.contents.entries[6])
        result = set_scalar(endpoint, volume, None)
        if result != 0:
            raise RuntimeError(f"Windows rejected the volume change (HRESULT 0x{result & 0xFFFFFFFF:08X})")
    finally:
        for reference in (endpoint, device, enumerator):
            if reference:
                release = ctypes.WINFUNCTYPE(wintypes.DWORD, ctypes.POINTER(ComObject))(reference.contents.lpVtbl.contents.entries[2])
                release(reference)
        ole32.CoUninitialize()
