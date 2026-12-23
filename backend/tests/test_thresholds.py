import sys
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from routes.groq_routes import build_safety_prompt, label_reading
from utils.thresholds import THRESHOLDS, get_overall_status

BASE_SAFE = {
    "methane_ppm": 1500.0,
    "co_ppm": 120.0,
    "temperature_c": 28.0,
    "humidity_percent": 62.0,
    "smoke_ppm": 1000.0,
    "fire_detected": False,
}


def eval_status(data):
    return get_overall_status(
        data["methane_ppm"],
        data["co_ppm"],
        data["temperature_c"],
        data["humidity_percent"],
        data["smoke_ppm"],
        data["fire_detected"],
    )


def test_all_safe_returns_safe():
    assert eval_status(BASE_SAFE) == "SAFE"


def test_fire_detected_always_returns_danger():
    data = {**BASE_SAFE, "fire_detected": True}
    assert eval_status(data) == "DANGER"


@pytest.mark.parametrize("sensor_key", list(THRESHOLDS.keys()))
def test_exact_boundaries_for_every_sensor(sensor_key):
    warn = THRESHOLDS[sensor_key]["warning"]
    danger = THRESHOLDS[sensor_key]["danger"]

    assert eval_status({**BASE_SAFE, sensor_key: warn - 0.1}) == "SAFE"
    assert eval_status({**BASE_SAFE, sensor_key: warn}) == "WARNING"
    assert eval_status({**BASE_SAFE, sensor_key: danger - 0.1}) == "WARNING"
    assert eval_status({**BASE_SAFE, sensor_key: danger}) == "DANGER"

    assert label_reading(sensor_key, warn - 0.1) == "SAFE"
    assert label_reading(sensor_key, warn) == "WARNING (above safe limit)"
    assert label_reading(sensor_key, danger - 0.1) == "WARNING (above safe limit)"
    assert label_reading(sensor_key, danger) == "DANGER"


def test_danger_overrides_warning():
    data = {
        **BASE_SAFE,
        "methane_ppm": THRESHOLDS["methane_ppm"]["warning"],
        "co_ppm": THRESHOLDS["co_ppm"]["danger"],
    }
    assert eval_status(data) == "DANGER"


def test_none_sensor_values_are_safely_ignored():
    data = {**BASE_SAFE, "methane_ppm": None, "smoke_ppm": None}
    assert eval_status(data) == "SAFE"


def test_prompt_grounds_katras_warning_reading():
    prompt = build_safety_prompt(
        {
            "mine_name": "Katras Colliery",
            "location": "Katras, Jharkhand",
            "methane_ppm": 3894.5,
            "co_ppm": 295.0,
            "temperature_c": 31.6,
            "humidity_percent": 69.5,
            "smoke_ppm": 1640.2,
            "status": "WARNING",
            "active_workers": 52,
        }
    )
    assert "Methane (CH4): 3894.5 PPM -> WARNING (above safe limit)" in prompt
    assert "Carbon Monoxide (CO): 295.0 PPM -> SAFE" in prompt
    assert "Overall Status: WARNING" in prompt


def test_prompt_preserves_explicit_danger_status_without_fire_flag():
    prompt = build_safety_prompt(
        {
            **BASE_SAFE,
            "mine_name": "Test Mine",
            "location": "Dhanbad",
            "status": "DANGER",
            "active_workers": 40,
        }
    )
    assert "Overall Status: DANGER" in prompt


def test_prompt_computes_overall_status_when_missing():
    prompt = build_safety_prompt(
        {
            **BASE_SAFE,
            "mine_name": "Test Mine",
            "location": "Dhanbad",
            "methane_ppm": 4500.0,
            "active_workers": 40,
        }
    )
    assert "Methane (CH4): 4500.0 PPM -> DANGER" in prompt
    assert "Overall Status: DANGER" in prompt
