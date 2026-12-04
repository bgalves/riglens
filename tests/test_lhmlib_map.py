from riglens.config import Config
from riglens.core.sensor import SensorKind
from riglens.providers.lhmlib import CANDIDATES, TYPE_MAP, LhmLibProvider, rows_to_tree


def test_rows_map_to_target_groups():
    rows = [
        {"hw": "AMD Ryzen 7 3700X", "name": "Core (Tctl/Tdie)", "stype": "Temperature", "value": 61.5},
        {"hw": "AMD Ryzen 7 3700X", "name": "Core #1", "stype": "Temperature", "value": 58.0},
        {"hw": "AMD Ryzen 7 3700X", "name": "CPU Core Voltage", "stype": "Voltage", "value": 1.1},
        {"hw": "AMD Ryzen 7 3700X", "name": "CPU Fan", "stype": "Fan", "value": 1200},
        {"hw": "NVIDIA GeForce RTX 3070", "name": "GPU Core", "stype": "Temperature", "value": 55},
    ]
    groups, nodes = rows_to_tree(rows)

    labels = {group.label for group in groups}
    assert labels == {"AMD Ryzen 7 3700X", "NVIDIA GeForce RTX 3070"}

    cpu = next(group for group in groups if "Ryzen" in group.label)
    assert [child.label for child in cpu.children] == ["Temperatures", "Voltages", "Fans"]

    temps = cpu.children[0]
    assert len(temps.children) == 2
    assert temps.children[0].kind is SensorKind.TEMPERATURE
    assert temps.children[0].unit == "°C"

    gpu = next(group for group in groups if "RTX" in group.label)
    assert gpu.icon_kind == "gpu"
    assert len(nodes) == 5


def test_rows_without_value_are_skipped():
    groups, nodes = rows_to_tree(
        [{"hw": "Board", "name": "Sensor #1", "stype": "Temperature", "value": None}]
    )
    assert groups == [] and nodes == {}


def test_unknown_sensor_types_are_ignored():
    groups, _ = rows_to_tree([{"hw": "X", "name": "Y", "stype": "Energy", "value": 1.0}])
    assert groups == []


def test_probe_without_dll_is_unavailable(tmp_path, monkeypatch):
    cfg = Config(tmp_path / "riglens.ini")
    cfg.set("LHM_DLL", r"C:\nao\existe\LibreHardwareMonitorLib.dll")
    monkeypatch.setattr("riglens.providers.lhmlib.CANDIDATES", [])
    provider = LhmLibProvider(cfg)
    assert provider.probe() is False
    assert "LibreHardwareMonitor" in provider.reason
    assert provider.build() == []


def test_type_map_covers_cpu_categories():
    kinds = {mapping[0] for mapping in TYPE_MAP.values()}
    assert {
        SensorKind.TEMPERATURE,
        SensorKind.VOLTAGE,
        SensorKind.FAN,
        SensorKind.FAN_PWM,
        SensorKind.CLOCK,
        SensorKind.UTILIZATION,
    } <= kinds
    assert CANDIDATES  # caminhos por omissão documentados
