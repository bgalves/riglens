from riglens.core.sensor import Node, SensorKind, format_value


def test_voltage_format_has_sign_and_three_decimals():
    node = Node(nid="v", label="V", kind=SensorKind.VOLTAGE, value=12.05)
    assert format_value(node) == "+12.050 V"


def test_temperature_units():
    node = Node(nid="t", label="T", kind=SensorKind.TEMPERATURE, value=100.0)
    assert format_value(node) == "100.0 °C"
    assert format_value(node, temp_unit=1) == "212.0 °F"


def test_rpm_and_clock_have_no_decimals():
    fan = Node(nid="f", label="F", kind=SensorKind.FAN, value=1234.7)
    clock = Node(nid="c", label="C", kind=SensorKind.CLOCK, value=3600.4)
    assert format_value(fan) == "1235 RPM"
    assert format_value(clock) == "3600 MHz"


def test_missing_value_states():
    assert format_value(Node(nid="x", label="x", kind=SensorKind.TEMPERATURE)) == "N/A"
    admin = Node(nid="y", label="y", kind=SensorKind.TEMPERATURE, status="admin")
    assert format_value(admin) == "N/A (admin)"
