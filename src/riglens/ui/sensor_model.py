"""Qt model that exposes the sensor tree with four columns."""

from __future__ import annotations

from dataclasses import replace

from PySide6.QtCore import QAbstractItemModel, QModelIndex, Qt
from PySide6.QtGui import QColor, QIcon, QPixmap

from ..core.i18n import tr
from ..core.sensor import Node, format_value
from ..core.stats import Stats
from .icons import icon_for

COLUMNS = ["Sensor", "Value", "Min", "Max"]  # chaves; traduzidas em runtime


class SensorModel(QAbstractItemModel):
    def __init__(self, root: Node, stats: Stats, temp_unit: int = 0) -> None:
        super().__init__()
        self.root = root
        self.stats = stats
        self.temp_unit = temp_unit
        self._parents: dict[int, Node] = {}
        self._rows: dict[int, int] = {}
        self._icons: dict[str, QIcon] = {}
        self.columns = [tr(name) for name in COLUMNS]
        self._rebuild_index()

    # ------------------------------------------------------------------ index
    def _rebuild_index(self) -> None:
        self._parents.clear()
        self._rows.clear()

        def walk(parent: Node) -> None:
            for row, child in enumerate(parent.children):
                self._parents[id(child)] = parent
                self._rows[id(child)] = row
                walk(child)

        walk(self.root)

    def set_root(self, root: Node, temp_unit: int | None = None) -> None:
        self.beginResetModel()
        self.root = root
        if temp_unit is not None:
            self.temp_unit = temp_unit
        self._rebuild_index()
        self.endResetModel()

    # -------------------------------------------------------------- interface
    def index(self, row: int, column: int, parent: QModelIndex = QModelIndex()) -> QModelIndex:
        parent_node = parent.internalPointer() if parent.isValid() else self.root
        if 0 <= row < len(parent_node.children):
            return self.createIndex(row, column, parent_node.children[row])
        return QModelIndex()

    def parent(self, index: QModelIndex) -> QModelIndex:
        if not index.isValid():
            return QModelIndex()
        node = index.internalPointer()
        parent_node = self._parents.get(id(node))
        if parent_node is None or parent_node is self.root:
            return QModelIndex()
        grand = self._parents.get(id(parent_node), self.root)
        return self.createIndex(self._rows.get(id(parent_node), 0), 0, parent_node)

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        if parent.column() > 0:
            return 0
        node = parent.internalPointer() if parent.isValid() else self.root
        return len(node.children)

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return len(self.columns)

    def data(self, index: QModelIndex, role: int = Qt.DisplayRole):
        if not index.isValid():
            return None
        node: Node = index.internalPointer()
        column = index.column()

        if role == Qt.DisplayRole:
            if column == 0:
                return tr(node.label)
            if node.children:
                return ""
            if column == 1:
                return format_value(node, self.temp_unit)
            pair = self.stats.get(node.nid)
            bound = pair.minimum if column == 2 else pair.maximum if column == 3 else None
            if bound is None:
                return ""
            return format_value(replace(node, value=bound, status="ok"), self.temp_unit)

        if role == Qt.DecorationRole and column == 0:
            glyph = node.icon_kind or (node.kind.value if node.kind is not None else None)
            if glyph:
                return self._icon_for(glyph)

        if role == Qt.ForegroundRole and column == 1 and node.value is None:
            return QColor("#9aa3ad")

        if role == Qt.TextAlignmentRole and column > 0:
            return int(Qt.AlignRight | Qt.AlignVCenter)

        if role == Qt.ToolTipRole and node.note:
            return node.note
        return None

    def headerData(self, section: int, orientation, role: int = Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            return self.columns[section]
        return None

    # ------------------------------------------------------------------ icons
    def _icon_for(self, kind: str) -> QIcon:
        return icon_for(kind)

    # ------------------------------------------------------------- refreshing
    def refresh_all(self) -> None:
        """Notify every populated row, at every depth.

        Emitting a single range for the top-level rows is not enough: leaf rows
        never get dataChanged and the view only repaints them on hover/scroll.
        """
        self._emit_tree(QModelIndex())

    def _emit_tree(self, parent: QModelIndex) -> None:
        rows = self.rowCount(parent)
        if not rows:
            return
        self.dataChanged.emit(
            self.index(0, 0, parent),
            self.index(rows - 1, len(self.columns) - 1, parent),
            [Qt.DisplayRole],
        )
        for row in range(rows):
            self._emit_tree(self.index(row, 0, parent))

    def refresh_children(self, parent: QModelIndex = QModelIndex()) -> None:
        self._emit_tree(parent)
