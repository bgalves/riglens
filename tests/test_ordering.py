from riglens.core.ordering import CATEGORY_ORDER, category_of, sort_key
from riglens.core.sensor import Node


def _node(label, children=()):
    node = Node(nid=f"x:{label}", label=label, status="info")
    for child in children:
        node.add(Node(nid=f"x:{label}:{child}", label=child, status="info"))
    return node


def test_cpu_and_gpu_come_from_existing_classifier():
    assert category_of(_node("AMD Ryzen 7 3700X 8-Core Processor")) == "cpu"
    assert category_of(_node("NVIDIA GeForce RTX 2060")) == "gpu"


def test_memory_families_group_together():
    for label in ("Memory (Micro-Star International Co., Ltd. MAG B550M MORTAR WIFI)",
                  "Total Memory", "Virtual Memory",
                  "G Skill Intl - F4-3600C16-16GVKC (#0)",
                  "DIMM #2"):
        assert category_of(_node(label)) == "memory", label


def test_disks_group_together():
    for label in ("Discos", "KINGSTON SNV2S1000G", "TOSHIBA HDWD110", "Samsung SSD 980"):
        assert category_of(_node(label)) == "disk", label


def test_battery_and_acpi():
    assert category_of(_node("Battery")) == "battery"
    assert category_of(_node("ACPI")) == "acpi"


def test_sort_puts_memory_then_disks_then_gpus():
    groups = [_node("NVIDIA GeForce RTX 2060"),
              _node("Discos"),
              _node("G Skill Intl - F4-3600C16-8GVKC (#2)"),
              _node("AMD Ryzen 7 3700X 8-Core Processor"),
              _node("Memory (MSI B550M)"),
              _node("Battery")]
    ordered = [node.label for node in sorted(groups, key=sort_key)]
    assert ordered[0].startswith("AMD Ryzen")
    # all memory families adjacent (board group + SPD modules), any order inside
    assert sum(1 for label in ordered[1:3] if "memory" in label.lower()
               or "g skill" in label.lower()) == 2
    assert ordered[3] == "Discos"
    assert ordered[4].startswith("NVIDIA")
    assert ordered[5] == "Battery"


def test_category_order_is_the_documented_one():
    assert CATEGORY_ORDER == ["cpu", "memory", "disk", "gpu", "battery", "acpi", "other"]
