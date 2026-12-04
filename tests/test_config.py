from riglens.config import DEFAULTS, SECTION, Config


def test_defaults_are_materialised(tmp_path):
    path = tmp_path / "riglens.ini"
    cfg = Config(path)
    for key, value in DEFAULTS.items():
        assert cfg.get_str(key) == value
    assert cfg.temp_unit == 0
    assert cfg.dark_theme is True


def test_roundtrip_persists_values(tmp_path):
    path = tmp_path / "riglens.ini"
    cfg = Config(path)
    cfg.set("TEMP_UNIT", 1)
    cfg.set("DARKTHEME", False)
    cfg.set("USE_ACPI", False)
    cfg.save()

    reloaded = Config(path)
    assert reloaded.temp_unit == 1
    assert reloaded.dark_theme is False
    assert reloaded.use_acpi is False


def test_section_name_matches_target(tmp_path):
    path = tmp_path / "riglens.ini"
    cfg = Config(path)
    cfg.save()
    text = path.read_text(encoding="utf-8")
    assert f"[{SECTION}]" in text
