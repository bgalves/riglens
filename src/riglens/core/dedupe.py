"""De-duplication of overlapping hardware groups.

Several providers describe the same physical part: `psutil`/CIM sees the CPU,
LibreHardwareMonitor sees the same CPU with temperatures and voltages, NVML and
LHM both see the same GPU. Without merging, the tree shows two CPUs and four
GPUs, with half the rows empty.

Strategy: pick one **owner** per identity (preferring the provider that actually
delivers live data for that part), then merge the other providers' children into
it, so nothing is lost and nothing is duplicated.
"""

from __future__ import annotations

import re

from .sensor import Node

_CORE_SUFFIX = re.compile(r"\b\d+[- ]core\b|\bprocessor\b|\(r\)|\(tm\)|\bcpu\b", re.IGNORECASE)
_SPACES = re.compile(r"\s+")

CPU_HINTS = ("ryzen", "intel", "athlon", "threadripper", "xeon", "pentium", "celeron", "epyc")
GPU_HINTS = ("nvidia", "geforce", "radeon", "graphics", "arc ", "gpu")

# Who owns an identity: lower wins.
OWNER_RANK = {
    "cpu": {"cpu": 0, "acpi": 1, "lhmlib": 2, "lhm": 3, "hwinfo": 4, "demo": 9},
    "gpu": {"gpu": 0, "lhmlib": 1, "lhm": 2, "hwinfo": 3, "demo": 9},
}
DEFAULT_RANK = {"lhmlib": 1, "lhm": 2, "hwinfo": 3, "acpi": 4, "cpu": 5, "memory": 6,
                "disks": 7, "battery": 8, "gpu": 0, "demo": 9}


def _normalise(text: str) -> str:
    text = _CORE_SUFFIX.sub(" ", text.lower())
    return _SPACES.sub(" ", text).strip(" -")


def classify(label: str) -> tuple[str, str] | None:
    """Return (kind, identity) for a hardware group, or None if it is unique."""
    lowered = label.lower()
    if any(hint in lowered for hint in CPU_HINTS):
        return "cpu", _normalise(label)
    if any(hint in lowered for hint in GPU_HINTS):
        return "gpu", _normalise(label)
    return None


# Categories that mean the same thing under different labels.
ALIAS = {
    "clocks": "clock",
    "temperatures": "temperature",
    "voltages": "voltage",
    "fans": "fan",
    "currents": "current",
    "powers": "power",
    "capacities": "capacity",
    "levels": "level",
    "counters": "counter",
}


def _signature(node: Node) -> str:
    """Category of a node: identical sensors → their kind; else label alias."""
    kinds = {child.kind for child in node.children if child.kind is not None}
    if len(kinds) == 1:
        return kinds.pop().value
    normalised = _normalise(node.label)
    return ALIAS.get(normalised, normalised)


def _merge_into(dst: Node, src: Node) -> None:
    """Merge src's children into dst by category; the owner keeps its own rows."""
    for child in src.children:
        existing = next((node for node in dst.children if _signature(node) == _signature(child)), None)
        if existing is None:
            if child.nid in {node.nid for node in dst.walk()}:
                # same nid already attached elsewhere: clone the subtree shape
                clone = Node(nid=f"{child.nid}#{id(dst)}", label=child.label,
                             kind=child.kind, unit=child.unit, decimals=child.decimals,
                             status=child.status, note=child.note, icon_kind=child.icon_kind)
                _merge_into(clone, child)
                dst.add(clone)
            else:
                dst.add(child)
            continue
        # Same category already covered by the owner: keep the owner's rows and
        # drop the duplicate branch (prevents "Core #1" twice, one live/one zeroed).
        continue


def prune(node: Node) -> None:
    """Drop empty placeholder groups left behind by a merge."""
    node.children = [child for child in node.children
                     if child.children or child.kind is not None]
    for child in node.children:
        prune(child)



def _attach_storage(owner: Node, src: Node) -> None:
    """Fold a storage provider group into our own per-disk layout.

    Every disk must show the same groups (Temperatures, Levels, Capacities,
    Utilization, Bandwidth), so provider groups are never pasted in whole: only
    the temperature reading is copied onto the one disk it unambiguously belongs
    to. A model shared by two physical disks is left as N/A — guessing would put
    one disk's heat on the other.
    """
    import re

    letters = set(re.findall(r"[A-Z]:", src.label))
    model = src.label.strip().lower()
    candidates = [c for c in owner.children if c.label.startswith("Disco #")]
    if letters:
        candidates = [c for c in candidates
                      if any(letter in child.label for child in c.children
                             for letter in letters)]
    if not letters:
        candidates = [c for c in candidates if model and model in c.label.lower()]

    if len(candidates) != 1:
        return  # ambiguous or unmatched: keep the honest N/A placeholder

    disk = candidates[0]
    temps = next((c for c in disk.children if c.label == "Temperatures"), None)
    if temps is None:
        temps = disk.add(Node(nid=f"{disk.nid}.temps", label="Temperatures",
                              status="info", icon_kind="disk"))
    source = next((c for c in src.children if "temperature" in c.label.lower()), None)
    if source is None:
        return
    for leaf in list(temps.children):
        temps.children.remove(leaf)
    # keep the provider's nids: its read() updates these exact nodes every tick
    for leaf in source.children:
        temps.add(leaf)


def dedupe(groups: list[tuple[str, Node]]) -> list[Node]:
    """Merge overlapping groups; ``groups`` is [(provider_name, Node), …].

    Two identical labels from the **same** provider are distinct physical parts
    (two identical HDD models, two identical RAM kits) and must both survive:
    only cross-provider duplicates are merged.
    """
    kept: dict[tuple[str, str], Node] = {}
    owner: dict[tuple[str, str], tuple[int, str]] = {}
    ordered: list[Node] = []
    occurrences: dict[tuple[str, str], int] = {}

    # Sort by owner preference so the first edition of an identity wins.
    def rank(provider: str, identity: tuple[str, str]) -> int:
        if identity[0] == "bucket":
            # the storage bucket is owned by our own enumerator (all physical disks)
            return 0 if provider == "disks" else DEFAULT_RANK.get(provider, 50)
        table = OWNER_RANK.get(identity[0], {})
        return table.get(provider, DEFAULT_RANK.get(provider, 50))

    def family(node) -> str:
        # local import: ordering imports this module's classify()
        from .ordering import category_of

        return category_of(node)

    def identity_of(node) -> tuple[str, str]:
        identity = (family(node), _normalise(node.label))
        if identity[0] == "disk":
            # One storage section for the whole machine: physical disks (ours),
            # volumes and SMART (LHM/smartctl) live side by side, never duplicated.
            return ("bucket", "discos")
        if identity[0] == "other":
            # Non-hardware bucket (Restantes, board…): keep once by label.
            return ("bucket", identity[1])
        return identity

    for provider, group in sorted(groups, key=lambda item: rank(item[0], identity_of(item[1]))):
        identity = identity_of(group)

        if identity in kept and identity[0] != "bucket" and provider == owner[identity][1]:
            # same provider, same label -> a second physical part, not a duplicate
            occurrences[identity] = occurrences.get(identity, 1) + 1
            identity = (identity[0], f"{identity[1]}#{occurrences[identity]}")

        if identity in kept:
            if rank(provider, identity) < owner[identity][0]:
                # richer provider becomes the owner; merge the old one into it
                old = kept[identity]
                if identity == ("bucket", "discos"):
                    if old.nid != "disks":
                        _attach_storage(group, old)
                else:
                    _merge_into(group, old)
                kept[identity] = group
                owner[identity] = (rank(provider, identity), provider)
                ordered[ordered.index(old)] = group
            else:
                if identity == ("bucket", "discos"):
                    _attach_storage(kept[identity], group)
                else:
                    _merge_into(kept[identity], group)
            continue

        kept[identity] = group
        owner[identity] = (rank(provider, identity), provider)
        ordered.append(group)

    for group in ordered:
        prune(group)
    return ordered
