from riglens.core.dedupe import classify, dedupe
from riglens.core.sensor import Node, SensorKind


def _group(nid, label, provider=None):
    return Node(nid=nid, label=label, status="info")


def _with_temp(group, value_node_id="t1", name="Core (Tctl/Tdie)"):
    temps = group.add(Node(nid=f"{group.nid}.temps", label="Temperatures", status="info"))
    temps.add(Node(nid=value_node_id, label=name, kind=SensorKind.TEMPERATURE, unit="°C"))
    return group


def _with_util(group, util_id="u1"):
    util = group.add(Node(nid=f"{group.nid}.util", label="Utilization", status="info"))
    util.add(Node(nid=util_id, label="CPU Core #1", kind=SensorKind.UTILIZATION, unit="%"))
    return group


def test_classify_cpu_variants_share_identity():
    a = classify("AMD Ryzen 7 3700X 8-Core Processor")
    b = classify("AMD Ryzen 7 3700X")
    assert a is not None and a == b
    assert a[0] == "cpu"


def test_classify_gpu():
    assert classify("NVIDIA GeForce RTX 2060")[0] == "gpu"
    assert classify("NVIDIA GeForce RTX 2060 SUPER") != classify("NVIDIA GeForce RTX 2060")


def test_two_cpu_groups_become_one_and_keep_both_payloads():
    psutil = _with_util(_group("cpu0", "AMD Ryzen 7 3700X 8-Core Processor"))
    lhm = _with_temp(_group("lhm:amd", "AMD Ryzen 7 3700X"))

    merged = dedupe([("cpu", psutil), ("lhmlib", lhm)])

    assert len(merged) == 1
    labels = {child.label for child in merged[0].children}
    assert labels == {"Utilization", "Temperatures"}


def test_cpu_provider_keeps_ownership_when_it_has_live_data():
    psutil = _with_util(_group("cpu0", "AMD Ryzen 7 3700X 8-Core Processor"))
    lhm = _with_temp(_group("lhm:amd", "AMD Ryzen 7 3700X"))
    merged = dedupe([("lhmlib", lhm), ("cpu", psutil)])
    assert merged[0].nid == "cpu0"


def test_duplicate_gpu_labels_are_merged_once():
    nvml = _group("gpu0", "NVIDIA GeForce RTX 2060")
    lhm = _group("lhm:gpu", "NVIDIA GeForce RTX 2060")
    merged = dedupe([("gpu", nvml), ("lhmlib", lhm)])
    assert len(merged) == 1


def test_distinct_gpus_are_kept():
    a = _group("gpu0", "NVIDIA GeForce RTX 2060")
    b = _group("gpu1", "NVIDIA GeForce RTX 2060 SUPER")
    assert len(dedupe([("gpu", a), ("gpu", b)])) == 2


def test_buckets_are_kept_and_not_cross_merged():
    mem = _group("mem", "Memory")
    disks = _group("disks", "Discos")
    assert len(dedupe([("memory", mem), ("disks", disks)])) == 2


def test_bucket_labels_from_different_providers_merge():
    a = _group("a", "Memory")
    a.add(Node(nid="a1", label="DIMM 1", kind=SensorKind.CAPACITY, value=8.0))
    b = _group("b", "Memory")
    b.add(Node(nid="b1", label="DIMM 2", kind=SensorKind.CAPACITY, value=8.0))
    merged = dedupe([("memory", a), ("lhmlib", b)])
    assert len(merged) == 1
    assert {child.label for child in merged[0].children} == {"DIMM 1", "DIMM 2"}


def test_identical_labels_from_same_provider_are_kept():
    """Two identical RAM kits must both appear (they are two physical modules)."""
    first = _group("ram0", "G Skill Intl - F4-3600C16-16GVKC (#0)")
    second = _group("ram1", "G Skill Intl - F4-3600C16-16GVKC (#0)")
    merged = dedupe([("memory", first), ("memory", second)])
    assert len(merged) == 2
    assert {node.nid for node in merged} == {"ram0", "ram1"}


def test_identical_labels_across_providers_still_merge():
    a = _group("lhm:ram0", "G Skill Intl - F4-3600C16-16GVKC (#0)")
    b = _group("cpu:ram0", "G Skill Intl - F4-3600C16-16GVKC (#0)")
    assert len(dedupe([("lhmlib", a), ("cpu", b)])) == 1


def test_all_storage_groups_collapse_into_one_section():
    disks = _group("disks", "Discos")
    disks.add(Node(nid="d0", label="Disco #0: TOSHIBA HDWD110 (932 GB)",
                   kind=SensorKind.CAPACITY, value=931.5))
    kingston = _group("lhm:k", "KINGSTON SNV2S1000G")
    kingston.add(Node(nid="k1", label="Temperature", kind=SensorKind.TEMPERATURE, value=30))
    toshiba = _group("lhm:t", "TOSHIBA HDWD110")
    toshiba.add(Node(nid="t1", label="Temperature", kind=SensorKind.TEMPERATURE, value=31))

    merged = dedupe([("lhmlib", kingston), ("disks", disks), ("lhmlib", toshiba)])

    assert len(merged) == 1
    assert merged[0].nid == "disks"          # our enumerator owns the section
    labels = [child.label for child in merged[0].children]
    assert "Disco #0: TOSHIBA HDWD110 (932 GB)" in labels
    assert len(merged) == 1                   # one storage section, no top-level twins


def test_ambiguous_storage_model_leaves_both_twins_untouched():
    """Two identical disks: no sensor may be copied onto just one of them."""
    disk = _group("disks", "Discos")
    disk.add(Node(nid="d0", label="Disco #0: TOSHIBA HDWD110 (932 GB)",
                  kind=SensorKind.CAPACITY, value=931.5))
    disk.add(Node(nid="d1", label="Disco #1: TOSHIBA HDWD110 (932 GB)",
                  kind=SensorKind.CAPACITY, value=931.5))

    twin = _group("lhm:t", "TOSHIBA HDWD110")
    temps = twin.add(Node(nid="lhm:t:temps", label="Temperatures", status="info"))
    temps.add(Node(nid="lhm:t:temp", label="Temperature",
                   kind=SensorKind.TEMPERATURE, value=31))

    merged = dedupe([("disks", disk), ("lhmlib", twin)])[0]
    twins = [c for c in merged.children if c.label.startswith("Disco #")]
    assert len(twins) == 2
    assert len({len(c.children) for c in twins}) == 1  # identical layout on both
    assert not any("temperature" in c.label.lower()
                   for twin in twins for c in twin.children)


def test_unique_storage_model_copies_only_the_temperature():
    disk = _group("disks", "Discos")
    d2 = disk.add(Node(nid="d2", label="Disco #2: KINGSTON SNV2S1000G (932 GB)",
                       kind=SensorKind.CAPACITY, value=931.5))
    temps = d2.add(Node(nid="d2.temps", label="Temperatures", status="info"))
    temps.add(Node(nid="d2.temp", label="Temperatura", kind=SensorKind.TEMPERATURE))

    king = _group("lhm:k", "KINGSTON SNV2S1000G")
    src = king.add(Node(nid="lhm:k:temps", label="Temperatures", status="info"))
    src.add(Node(nid="lhm:k:temp", label="Temperature",
                 kind=SensorKind.TEMPERATURE, value=30))

    merged = dedupe([("disks", disk), ("lhmlib", king)])[0]
    target = [c for c in merged.children if c.label.startswith("Disco #2")][0]
    group = [c for c in target.children if c.label == "Temperatures"][0]
    assert [g.label for g in group.children] == ["Temperature"]
    # Levels/Capacities/Utilization/Bandwidth of the provider are NOT pasted in
    assert not any(c.label in ("Levels", "Bandwidth") for c in target.children)
