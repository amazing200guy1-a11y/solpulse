"""ctypes bridge to compiled C++17 move_math shared library with Python fallback."""

from __future__ import annotations

import ctypes
import math
import os
import time
from pathlib import Path
from typing import Any

CPP_DIR = Path(__file__).resolve().parent.parent / "cpp_forensics"
LIB_NAME = "move_math.dll" if os.name == "nt" else "libmove_math.so"
LIB_PATH = CPP_DIR / LIB_NAME

CLASS_LABELS = {
    0: "SOL_BETA_DRIVEN",
    1: "ORGANIC_ALPHA_SURGE",
    2: "THIN_LIQ_SPIKE",
}


class ForensicInputC(ctypes.Structure):
    _fields_ = [
        ("token_returns", ctypes.c_double * 24),
        ("token_volumes", ctypes.c_double * 24),
        ("sol_returns", ctypes.c_double * 24),
        ("len", ctypes.c_int32),
        ("buys_24h", ctypes.c_double),
        ("sells_24h", ctypes.c_double),
    ]


class ForensicResultC(ctypes.Structure):
    _fields_ = [
        ("beta_to_sol", ctypes.c_double),
        ("alpha_24h_pct", ctypes.c_double),
        ("return_z_score", ctypes.c_double),
        ("volume_z_score", ctypes.c_double),
        ("amihud_illiq", ctypes.c_double),
        ("buy_pressure_pct", ctypes.c_double),
        ("catalyst_class", ctypes.c_int32),
    ]


def _load_lib():
    if LIB_PATH.exists():
        lib = ctypes.CDLL(str(LIB_PATH))
        lib.analyze_moves_batch.argtypes = [
            ctypes.POINTER(ForensicInputC),
            ctypes.POINTER(ForensicResultC),
            ctypes.c_int32,
        ]
        lib.analyze_moves_batch.restype = ctypes.c_double
        return lib
    return None


_CPP_LIB = _load_lib()


def _python_forensic(item: dict[str, Any]) -> dict[str, Any]:
    tr = list(item.get("token_returns", []))[:24]
    tv = list(item.get("token_volumes", []))[:24]
    sr = list(item.get("sol_returns", []))[:24]
    n = max(2, min(len(tr), len(tv), len(sr)))
    tr, tv, sr = tr[:n], tv[:n], sr[:n]

    mean_r = sum(tr) / n
    mean_s = sum(sr) / n
    mean_v = sum(tv) / n

    cov_rs = sum((tr[k] - mean_r) * (sr[k] - mean_s) for k in range(n))
    var_s = sum((sr[k] - mean_s) ** 2 for k in range(n))
    var_r = sum((tr[k] - mean_r) ** 2 for k in range(n))
    var_v = sum((tv[k] - mean_v) ** 2 for k in range(n))

    beta = max(-5.0, min(5.0, (cov_rs / var_s) if var_s > 1e-12 else 1.0))
    std_r = math.sqrt(max(1e-12, var_r / n))
    std_v = math.sqrt(max(1e-12, var_v / n))

    r_z = (tr[-1] - mean_r) / std_r
    v_z = (tv[-1] - mean_v) / std_v
    total_r = mean_r * n
    total_s = mean_s * n
    alpha_pct = (total_r - beta * total_s) * 100.0
    amihud = sum(abs(tr[k]) / max(1.0, tv[k] / 1e6) for k in range(n)) / n

    buys = max(0.0, float(item.get("buys_24h", 0.0)))
    sells = max(0.0, float(item.get("sells_24h", 0.0)))
    buy_pct = (buys / (buys + sells) * 100.0) if (buys + sells) > 0 else 50.0

    cls = 0
    if amihud > 0.8 and abs(r_z) > 1.5 and v_z < 1.0:
        cls = 2
    elif abs(alpha_pct) > abs(beta * total_s * 100.0):
        cls = 1

    return {
        "beta_to_sol": round(beta, 3),
        "alpha_24h_pct": round(alpha_pct, 2),
        "return_z_score": round(r_z, 2),
        "volume_z_score": round(v_z, 2),
        "amihud_illiq": round(amihud, 4),
        "buy_pressure_pct": round(buy_pct, 1),
        "catalyst_class": CLASS_LABELS[cls],
    }


def analyze_moves_fast(items: list[dict[str, Any]]) -> dict[str, Any]:
    """Run C++17 forensic move attribution (or Python fallback)."""
    n = len(items)
    if _CPP_LIB is not None and n > 0:
        in_arr = (ForensicInputC * n)()
        out_arr = (ForensicResultC * n)()
        for i, item in enumerate(items):
            tr = list(item.get("token_returns", []))[:24]
            tv = list(item.get("token_volumes", []))[:24]
            sr = list(item.get("sol_returns", []))[:24]
            k_len = max(2, min(24, len(tr), len(tv), len(sr)))
            in_arr[i].len = k_len
            in_arr[i].buys_24h = float(item.get("buys_24h", 0.0))
            in_arr[i].sells_24h = float(item.get("sells_24h", 0.0))
            for k in range(k_len):
                in_arr[i].token_returns[k] = float(tr[k])
                in_arr[i].token_volumes[k] = float(tv[k])
                in_arr[i].sol_returns[k] = float(sr[k])
        elapsed_us = float(_CPP_LIB.analyze_moves_batch(in_arr, out_arr, n))
        results = [
            {
                "beta_to_sol": float(out_arr[i].beta_to_sol),
                "alpha_24h_pct": float(out_arr[i].alpha_24h_pct),
                "return_z_score": float(out_arr[i].return_z_score),
                "volume_z_score": float(out_arr[i].volume_z_score),
                "amihud_illiq": float(out_arr[i].amihud_illiq),
                "buy_pressure_pct": float(out_arr[i].buy_pressure_pct),
                "catalyst_class": CLASS_LABELS.get(int(out_arr[i].catalyst_class), "SOL_BETA_DRIVEN"),
            }
            for i in range(n)
        ]
        engine = "cpp17_native"
    else:
        t0 = time.perf_counter()
        results = [_python_forensic(item) for item in items]
        elapsed_us = (time.perf_counter() - t0) * 1_000_000.0
        engine = "python_fallback"

    return {
        "engine": engine,
        "count": n,
        "elapsed_ms": round(elapsed_us / 1000.0, 4),
        "elapsed_us": round(elapsed_us, 2),
        "results": results,
    }
