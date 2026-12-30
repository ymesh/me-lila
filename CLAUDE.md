# me-lila

Python tools that run inside Lila, a Maya-style 3D app. Lila's source is at `/data/code/me/Lila`. User-facing setup and usage are in `README.md`.

## Layout

- `source/me_lila/`: the package, one module per tool. It is also the Lila extension: `__init__.py` registers the tools as commands, actions and menu items.
- `source/me_lila/version.yml`: the only place the version is set; `__init__.py` reads it into `__version__`. Change it only when asked.
- `share/separate_by_edges.py`: standalone single-file extension for sharing. Its tool code is a copy of `source/me_lila/separate_by_edges.py`; when you change one, update the other.
- `config/scripts/userSetup.py`: reference file for users who import the tools without the extension. Lila does not load it from here. The live copy is `~/.config/Lila/scripts/userSetup.py`; ask before overwriting it.

## Environment

- Code runs in Lila's embedded Python 3.14 with its bundled NumPy, not in the workspace venvs. `lila` can't be imported outside Lila.
- Lila ignores `PYTHONPATH`. `me_lila` is importable once the extension is loaded, or through `userSetup.py`.

## Lila API

Check names and flags in Lila's source instead of assuming they match Maya:

- `python/lila/ops.pyi`: commands (`lila.ops`)
- `python/lila/nodes.py`: node objects and mesh arrays (`lila.node`)
- `python/lila/extension.py`, `python/lila/ui.py`: commands, actions, menus and panels
- `extensions/examples/hello_py.py`: a minimal Python extension

## Conventions

- A tool module has a function that works on the selection and one that takes explicit arguments, like `separate_selected()` and `separate()` in `separate_by_edges.py`.
- Wrap scene edits in `lila.undo_chunk("<Tool Name>")`. If a tool fails, remove what it created and restore the selection.
- Raise `RuntimeError` with a message the user can act on. Report through `lila.info` and `lila.warning`.
- Leave the user's source meshes unchanged; work on a copy.
- Command and flag names are camelCase (`separateByEdges`, `maxGap`); action ids start with `me.`.
- In `__init__.py`, import tool modules inside functions (`from . import ...`), so the extension loads even if a tool is broken.
- Give every `ui.add_action` a `doc`; Lila warns without one.

## Adding a tool

1. Add the module to `source/me_lila/`.
2. Register it in `source/me_lila/__init__.py`.
3. Add it to the tool table in `README.md`.

## Testing

There are no automated tests. Run the tool on a new test mesh, not the user's objects, and check that undo restores the scene.

- Without a window: `/data/code/me/Lila/build-clang/bin/Release/lilabatch --extensions none -b <script.py>`. Set `LILA_CONFIG_DIR` to a scratch folder so the user's preferences are not changed. The warning that there is no `Mesh` menu is expected there.
- In the app: the Script Editor, or the `lila-mcp` server if it is connected.

After editing, run `ops.reloadExtension("me_lila")`; it reloads the tool modules too.
