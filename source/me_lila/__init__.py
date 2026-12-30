"""
File    : __init__.py
Project : me-lila
Author  : Yuri Meshalkin (yuri.meshalkin@gmail.com)

Created : Friday, 25th December 2026 11:15:36 pm
Modified: Saturday, 26th December 2026 12:30:00 am

(c) Copyright 2019 - 2026 Yuri Meshalkin, MeshStudio

Description:
    Tools for Lila. This package is also a Lila extension that adds the tools
    as commands, actions and menu items.

    Load it once, and at every startup from then on:

        ops.loadExtension("/path/to/me-lila/source/me_lila", autoload=True)

"""

from pathlib import Path

import lila
from lila import extension, ui


def _read_version():
    """Version from version.yml, read as text: Lila's Python has no PyYAML."""
    text = (Path(__file__).parent / "version.yml").read_text(encoding="utf-8")
    for line in text.splitlines():
        key, _, value = line.partition(":")
        if key.strip() == "version":
            return value.strip()
    raise RuntimeError("version not found in version.yml")


__version__ = _read_version()


def _separate_by_edges(maxGap=3, hideOriginal=True):
    from . import separate_by_edges as tool

    return tool.separate_selected(maxGap, hideOriginal)


def _import_usd_prims(path=""):
    from . import import_usd_prims as tool

    tool.show(path)


def initialize_extension():
    """Called by Lila when the extension loads."""
    extension.register_command(
        "separateByEdges",
        _separate_by_edges,
        "Separate meshes along their selected edges.",
        flags=[
            ("maxGap", int, 3, "Longest gap to close, in edges. 0 closes none."),
            ("hideOriginal", bool, True, "Hide the source meshes."),
        ],
    )
    ui.add_action(
        "me.separateByEdges",
        command="separateByEdges",
        label="Separate by Edges",
        category="Me Tools",
        doc="Separates meshes into objects along their selected edges.",
        icon="layers-subtract",
    )
    ui.add_menu_item("Mesh", "me.separateByEdges", after="Mesh/mesh.separate")

    extension.register_command(
        "importUsdPrims",
        _import_usd_prims,
        "Open a window to choose which prims and variants of a USD file to import "
        "as a live stage. Asks for the file when none is given.",
        positional="[path]",
        undoable=False,
    )
    ui.add_action(
        "me.importUsdPrims",
        command="importUsdPrims",
        label="Import USD Prims...",
        category="Me Tools",
        doc="Shows what is in a USD file, to choose which prims and variants to import.",
        icon="list-tree",
    )
    ui.add_menu_item("File", "me.importUsdPrims", after="File/file.import")

    lila.info(f"me_lila {__version__}")
