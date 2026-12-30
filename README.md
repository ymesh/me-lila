# me-lila

Python tools for Lila.

Unofficial tools for Lila, not affiliated with or endorsed by its author.

| Module | What it does |
|---|---|
| [`separate_by_edges`](source/me_lila/separate_by_edges.py) | Separates a mesh into objects along its selected edges. The original is kept and hidden. |
| [`import_usd_prims`](source/me_lila/import_usd_prims.py) | Imports chosen prims and variants of a USD file as a live stage, in full, as proxies or unloaded. Its window needs PySide6 (see [Requirements](#requirements)). |

## Requirements

- `separate_by_edges` needs NumPy in Lila's Python.
- `import_usd_prims` needs Lila 0.37 or later with its OpenUSD extension. Its window also needs PySide6 and Qt.py in Lila's Python. Lila bundles both on Windows but not on Linux. PySide6 must be the same version as the Qt that Lila uses. Without them, `import_usd_prims.import_prims()` still works from scripts.

## Setup

The `source/me_lila` folder is a Lila extension.

1. Copy the `me_lila` folder into Lila's `extensions` folder. Create that folder if it doesn't exist.

   | System | Folder |
   |---|---|
   | Linux | `~/.config/Lila/extensions/` |
   | Windows | `%APPDATA%\Lila\extensions\` |
   | macOS | `~/Library/Application Support/Lila/extensions/` |

2. Turn it on once, in **Windows > Extension Manager...** or by running this in the Script Editor:

   ```python
   from lila import ops

   ops.loadExtension("me_lila", autoload=True)
   ```

Lila then loads it at every startup. It adds:

- **Mesh > Separate by Edges**, with an option box for its settings
- the `separateByEdges` command, for scripts: `ops.separateByEdges(maxGap=0)`
- the `me.separateByEdges` action, for hotkeys, shelves and marking menus
- **File > Import USD Prims...**, with the `importUsdPrims` command and the `me.importUsdPrims` action

To stop loading it, turn it off in **Windows > Extension Manager...**.

The tools run in Lila's own Python and need NumPy there. They have been tested with Lila 0.35.1 on Linux.

### Loading from the project folder

If you edit the tools, load the extension from your copy of this project instead, so your changes don't have to be copied:

```python
ops.loadExtension("/path/to/me-lila/source/me_lila", autoload=True)
```

Use one or the other: Lila loads only one extension with the same name.

### Without the extension

To only import the tools in your own scripts, add the `source` folder to `sys.path` in `userSetup.py`, which Lila runs at every startup. Lila ignores `PYTHONPATH`. [config/scripts/userSetup.py](config/scripts/userSetup.py) is an example: change the path in it, then copy it to the `scripts` folder of Lila's config folder, or add its lines to the `userSetup.py` you already have.

| System | File |
|---|---|
| Linux | `~/.config/Lila/scripts/userSetup.py` |
| Windows | `%APPDATA%\Lila\scripts\userSetup.py` |
| macOS | `~/Library/Application Support/Lila/scripts/userSetup.py` |

## Running a tool

With the extension loaded, use the menu item. You can also run a tool from Python in any of the ways below. For `separate_by_edges`, select edges on a mesh, then run:

```python
from me_lila import separate_by_edges
separate_by_edges.separate_selected()
```

### Script Editor

Paste the snippet and run it. This is the easiest way to try a tool.

### Shelf button

Right-click a shelf, choose **New Python Button...** and paste the snippet. You can also set a label, tooltip and icon.

### User menu

Use **Windows > Menu Editor...**, or run this once. Lila saves the menu in its preferences.

```python
from lila import ops

ops.setUserMenu(menu={
    "title": "Me Tools",
    "parent": "Mesh",  # "" puts it on the menu bar
    "items": [{
        "id": "separateByEdges",
        "label": "Separate by Edges",
        "action": {"python": "from me_lila import separate_by_edges\n"
                             "separate_by_edges.separate_selected()"},
    }],
})
```

To remove it, run `ops.deleteUserMenu(title="Me Tools")`.

### Hotkey or marking menu

Items in a user menu, and actions added by an extension, can be assigned in **Edit > Hotkey Editor** and **Windows > Marking Menu Editor...**.

### Your own extension

An extension can add commands, actions, menu items and panels, and removes them again when it is unloaded. It is a Python file or package that defines `initialize_extension()`. [source/me_lila/__init__.py](source/me_lila/__init__.py) is a working example.

## Which one to use

| You want to | Use |
|---|---|
| Try a tool | Script Editor |
| Run it with one click | Shelf button |
| Add a few tools to a menu | User menu |
| Add commands with options, or share a set of tools | Extension |

## Version

The version is in [source/me_lila/version.yml](source/me_lila/version.yml). Lila prints it in the Script Output when the extension loads, and scripts can read it:

```python
import me_lila
print(me_lila.__version__)
```

## Editing a tool

After changing a file, reload the extension. This reloads the tools too:

```python
ops.reloadExtension("me_lila")
```

If you use the tools without the extension, call `importlib.reload()` on the module or restart Lila.

## License

[MIT](LICENSE)

This license covers the code in this repository only. Lila itself is not included and has its own [license](https://github.com/lila-3d/Lila/blob/main/LICENSE); get it from its [official repository](https://github.com/lila-3d/Lila).

The tools use Lila's Python API, which is MIT-licensed. Lila's license allows extensions built on it to be distributed under any terms.
