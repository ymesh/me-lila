"""
File    : import_usd_prims.py
Project : me-lila
Author  : Yuri Meshalkin (yuri.meshalkin@gmail.com)

Created : Tuesday, 29th December 2026 9:35:00 pm
Modified: Tuesday, 29th December 2026 9:35:00 pm

(c) Copyright 2019 - 2026 Yuri Meshalkin, MeshStudio

Description:
    Imports chosen prims and variants of a USD file as a live stage.

    A Python version of the File > Import USD Prims window of Lila 0.37, which
    Lila 0.38 removed. The commands it was built on are still in Lila.

    To choose in a window:

        from me_lila import import_usd_prims
        import_usd_prims.show("/path/to/kitchen.usd")

    or, without a window:

        import_usd_prims.import_prims(
            "/path/to/kitchen.usd",
            prims=["/World/Chair"],
            variants={"/World/Chair": {"color": "red"}},
        )

    The window needs PySide6 and Qt.py in Lila's Python (see README.md).

"""

from pathlib import Path

from lila import ops, prefs, ui

try:
    from Qt import QtCore, QtWidgets
except ImportError as error:
    QtCore = QtWidgets = None
    _QT_ERROR = error

FILE_FILTER = "USD (*.usd *.usda *.usdc *.usdz)"
WINDOW_NAME = "meUsdPrimPicker"
FOLDER_PREF = "/importUsdPrims/folder"
LOAD_PREF = "/importUsdPrims/load"
# Files with more prims than this open with only the top levels expanded.
EXPAND_ALL = 300

NAME, TYPE, VARIANTS = range(3)

# How much of the assets to load, as in Lila's own USD import.
LOAD_STATES = (
    ("Automatic", "auto", "Small files in full, large ones as proxies"),
    ("Full", "full", "Real objects"),
    ("Proxy", "proxy", "Proxy geometry, for display only"),
    ("Unloaded", "unloaded", "Bounding boxes"),
)


def import_prims(path, prims=None, variants=None, state="full"):
    """Opens a USD file as a live stage with only the given prims.

    :param path: the USD file.
    :param prims: prim paths to import with everything below them. None
        imports the whole file.
    :param variants: {prim path: {variant set: variant}}
    :param state: how much of the assets to load: "auto", "full", "proxy" or
        "unloaded". All but "full" need Lila 0.38 or later.
    :returns: the stage node
    """
    if prims is not None and not prims:
        raise RuntimeError("Choose at least one prim to import")
    flags = {}
    if prims is not None:
        flags["prims"] = list(prims)
    if variants:
        flags["variants"] = variants
    if state != "full":  # the default, and Lila 0.37 has no such flag
        flags["state"] = state
    return ops.usdStageOpen(str(path), **flags)


def show(path=""):
    """Opens the window for a USD file, asking for the file if none is given."""
    if QtWidgets is None:
        raise RuntimeError(
            "Import USD Prims needs PySide6 and Qt.py in Lila's Python; "
            f"see the me-lila README ({_QT_ERROR})"
        )
    if not isinstance(QtWidgets.QApplication.instance(), QtWidgets.QApplication):
        raise RuntimeError("Import USD Prims needs Lila's window")
    if not hasattr(ops, "usdFilePrims"):
        raise RuntimeError(
            "Import USD Prims needs Lila 0.37 or later with the OpenUSD extension"
        )

    parent = ui.main_window()
    path = str(path or _ask_file(parent))
    if not path:
        return
    for widget in QtWidgets.QApplication.topLevelWidgets():
        if widget.objectName() == WINDOW_NAME:
            widget.close()
    picker = _build_picker(path, parent)
    picker.setWindowModality(QtCore.Qt.WindowModal)
    picker.show()


def _ask_file(parent):
    folder = prefs.get("me_lila", FOLDER_PREF, "")
    path = QtWidgets.QFileDialog.getOpenFileName(
        parent, "Import USD Prims", folder, FILE_FILTER
    )[0]
    if path:
        prefs.set("me_lila", FOLDER_PREF, str(Path(path).parent))
    return path


def _build_picker(path, parent):
    """Reads the file before there is a window, so a bad file only raises."""
    listed = ops.usdFilePrims(path)
    return PrimPicker(path, listed, parent)


class PrimPicker(QtWidgets.QDialog if QtWidgets else object):
    """A file's prims as a checkable tree, with a box per variant set."""

    def __init__(self, path, listed, parent=None):
        super().__init__(parent)
        self.path = path
        self.variants = {}  # picked here: {prim path: {set: variant}}
        self.total = 0

        self.setObjectName(WINDOW_NAME)
        self.setWindowTitle(f"Import USD Prims: {Path(path).name}")
        self.setAttribute(QtCore.Qt.WA_DeleteOnClose)
        self.resize(760, 560)

        self.filter_edit = QtWidgets.QLineEdit()
        self.filter_edit.setPlaceholderText("Filter")
        self.filter_edit.setClearButtonEnabled(True)

        self.tree = QtWidgets.QTreeWidget()
        self.tree.setHeaderLabels(["Prim", "Type", "Variants"])
        self.tree.header().setStretchLastSection(True)

        self.error_label = QtWidgets.QLabel()
        self.error_label.setWordWrap(True)
        self.error_label.hide()

        self.load_box = QtWidgets.QComboBox()
        for label, state, tip in LOAD_STATES:
            self.load_box.addItem(label, state)
            self.load_box.setItemData(
                self.load_box.count() - 1, tip, QtCore.Qt.ToolTipRole
            )
        self.load_box.setToolTip("How much of the assets to load")
        load_label = QtWidgets.QLabel("Load")
        if hasattr(ops, "usdLoadState"):
            last = self.load_box.findData(prefs.get("me_lila", LOAD_PREF, "auto"))
            self.load_box.setCurrentIndex(max(last, 0))
        else:  # Lila 0.37 always loads in full
            self.load_box.setCurrentIndex(self.load_box.findData("full"))
            self.load_box.hide()
            load_label.hide()

        self.count_label = QtWidgets.QLabel()
        buttons = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Cancel)
        # Made here, not by addButton("Import", ...): PySide drops its hold on a
        # button Qt made once show() lets go of Lila's main window.
        self.import_button = QtWidgets.QPushButton("Import")
        buttons.addButton(self.import_button, QtWidgets.QDialogButtonBox.AcceptRole)

        footer = QtWidgets.QHBoxLayout()
        footer.addWidget(self.count_label, 1)
        footer.addWidget(load_label)
        footer.addWidget(self.load_box)
        footer.addSpacing(12)
        footer.addWidget(buttons)
        layout = QtWidgets.QVBoxLayout(self)
        layout.addWidget(self.filter_edit)
        layout.addWidget(self.tree, 1)
        layout.addWidget(self.error_label)
        layout.addLayout(footer)
        # Only takes effect once the button is in the window.
        self.import_button.setDefault(True)

        # Checking a prim changes every prim below it, one signal each.
        self.recount_timer = QtCore.QTimer(self)
        self.recount_timer.setSingleShot(True)
        self.recount_timer.setInterval(0)
        self.recount_timer.timeout.connect(self._recount)

        self.filter_edit.textChanged.connect(self._filter)
        self.tree.itemChanged.connect(self._item_changed)
        buttons.accepted.connect(self._import)
        buttons.rejected.connect(self.reject)

        self._fill(listed)
        self.tree.setColumnWidth(NAME, 360)
        self.tree.setColumnWidth(TYPE, 110)

    def checked_prims(self):
        """The topmost fully checked prims, or None when all are checked."""
        chosen = []

        def collect(item):
            state = item.checkState(NAME)
            if state == QtCore.Qt.Checked:
                chosen.append(_path_of(item))
            elif state == QtCore.Qt.PartiallyChecked:
                for i in range(item.childCount()):
                    collect(item.child(i))

        roots = self._roots()
        for root in roots:
            collect(root)
        if all(root.checkState(NAME) == QtCore.Qt.Checked for root in roots):
            return None
        return chosen

    def _roots(self):
        return [
            self.tree.topLevelItem(i) for i in range(self.tree.topLevelItemCount())
        ]

    def _items(self):
        """Every item, parents before their children."""
        pending = self._roots()[::-1]
        while pending:
            item = pending.pop()
            yield item
            pending.extend(
                item.child(i) for i in reversed(range(item.childCount()))
            )

    def _fill(self, listed):
        """Fills the tree. Prims listed before keep their check and whether
        they are open."""
        checks = {}
        closed = set()
        for item in self._items():
            checks[_path_of(item)] = item.checkState(NAME) != QtCore.Qt.Unchecked
            if item.childCount() and not item.isExpanded():
                closed.add(_path_of(item))

        self.tree.blockSignals(True)
        try:
            self.tree.clear()
            self.total = 0
            still_there = set()
            for prim in listed["prims"]:
                self._add_prim(
                    self.tree.invisibleRootItem(),
                    prim,
                    True,
                    checks,
                    listed["defaultPrim"],
                    still_there,
                )
            # Picks on prims another variant took away would warn at import.
            self.variants = {
                path: sets
                for path, sets in self.variants.items()
                if path in still_there
            }
            if not checks and self.total > EXPAND_ALL:
                self.tree.expandToDepth(1)
            else:
                for item in self._items():
                    item.setExpanded(_path_of(item) not in closed)
        finally:
            self.tree.blockSignals(False)
        self._filter()
        self._recount()

    def _add_prim(self, parent, prim, checked, checks, default_prim, still_there):
        path = prim["path"]
        children = prim.get("children", ())
        checked = checks.get(path, checked)
        item = QtWidgets.QTreeWidgetItem(parent)
        item.setText(NAME, prim["name"])
        item.setText(TYPE, prim["type"])
        item.setData(NAME, QtCore.Qt.UserRole, path)
        item.setToolTip(NAME, path)
        if path == default_prim:
            item.setToolTip(NAME, f"{path}\nThe file's default prim")
            font = item.font(NAME)
            font.setBold(True)
            item.setFont(NAME, font)
        item.setFlags(
            QtCore.Qt.ItemIsEnabled
            | QtCore.Qt.ItemIsSelectable
            | QtCore.Qt.ItemIsUserCheckable
            | QtCore.Qt.ItemIsAutoTristate
        )
        # A prim with children takes its check from them.
        if not children:
            item.setCheckState(
                NAME, QtCore.Qt.Checked if checked else QtCore.Qt.Unchecked
            )
        self.total += 1
        if prim.get("variants"):
            still_there.add(path)
            self.tree.setItemWidget(
                item, VARIANTS, self._variant_row(path, prim["variants"])
            )
        for child in children:
            self._add_prim(item, child, checked, checks, default_prim, still_there)

    def _variant_row(self, path, sets):
        row = QtWidgets.QWidget()
        layout = QtWidgets.QHBoxLayout(row)
        layout.setContentsMargins(0, 1, 4, 1)
        layout.setSpacing(4)
        for entry in sets:
            box = QtWidgets.QComboBox()
            box.setObjectName(entry["set"])
            if not entry["selection"]:
                box.addItem("None")
            for variant in entry["variants"]:
                box.addItem(variant, variant)
            if entry["selection"]:
                box.setCurrentText(entry["selection"])
            box.activated.connect(
                lambda index, box=box, name=entry["set"]: self._pick_variant(
                    path, name, box.itemData(index)
                )
            )
            layout.addWidget(QtWidgets.QLabel(entry["set"]))
            layout.addWidget(box)
        layout.addStretch(1)
        return row

    def _pick_variant(self, path, name, variant):
        if variant is None:
            return
        self.variants.setdefault(path, {})[name] = variant
        # Filling the tree deletes the box, which is still handling its signal.
        QtCore.QTimer.singleShot(0, self._relist)

    def _relist(self):
        try:
            self._fill(ops.usdFilePrims(self.path, variants=self.variants))
            self.error_label.hide()
        except Exception as error:  # shown in the window
            self._show_error(error)

    def _item_changed(self, _item, column):
        if column == NAME:
            self.recount_timer.start()

    def _filter(self, *_):
        """Shows the prims whose name or type has the text, and their parents."""
        text = self.filter_edit.text().strip().lower()

        def update(item):
            shown = (
                text in item.text(NAME).lower() or text in item.text(TYPE).lower()
            )
            for i in range(item.childCount()):
                shown = update(item.child(i)) or shown
            item.setHidden(not shown)
            return shown

        for root in self._roots():
            update(root)

    def _recount(self):
        checked = sum(
            item.checkState(NAME) != QtCore.Qt.Unchecked for item in self._items()
        )
        self.count_label.setText(f"{checked} of {self.total} prims")
        self.import_button.setEnabled(checked > 0)

    def _import(self):
        try:
            import_prims(
                self.path,
                self.checked_prims(),
                self.variants,
                self.load_box.currentData(),
            )
        except Exception as error:  # shown in the window, which stays open
            self._show_error(error)
            return
        if not self.load_box.isHidden():
            prefs.set("me_lila", LOAD_PREF, self.load_box.currentData())
        self.accept()

    def _show_error(self, error):
        self.error_label.setText(str(error))
        self.error_label.show()


def _path_of(item):
    return item.data(NAME, QtCore.Qt.UserRole)
