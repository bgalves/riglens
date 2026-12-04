from riglens.config import Config
from riglens.core.sensor import SensorKind
from riglens.providers.lhm import TYPE_MAP, LhmProvider


def test_all_target_categories_are_mapped():
    kinds = {mapping[0] for mapping in TYPE_MAP.values()}
    for expected in (
        SensorKind.TEMPERATURE,
        SensorKind.VOLTAGE,
        SensorKind.FAN,
        SensorKind.FAN_PWM,
        SensorKind.CURRENT,
        SensorKind.POWER,
        SensorKind.CLOCK,
        SensorKind.UTILIZATION,
    ):
        assert expected in kinds


def test_group_labels_match_target(tmp_path):
    labels = {mapping[1] for mapping in TYPE_MAP.values()}
    assert {"Temperatures", "Voltages", "Fans", "Fans PWM", "Clocks"} <= labels


def test_unavailable_provider_has_reason(tmp_path):
    cfg = Config(tmp_path / "riglens.ini")
    provider = LhmProvider(cfg)
    provider.available = False
    provider.reason = "sem namespace"
    assert provider.build() == []
    assert provider.read() == {}


def test_group_icon_heuristics():
    assert LhmProvider._icon_for_group("NVIDIA GeForce RTX 3070") == "gpu"
    assert LhmProvider._icon_for_group("Samsung SSD 970") == "disk"
    assert LhmProvider._icon_for_group("Battery") == "battery"
    assert LhmProvider._icon_for_group("AMD Ryzen 7 3700X") == "chip"
