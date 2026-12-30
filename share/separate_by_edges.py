r"""
Separate by Edges - a Lila extension

Separates a mesh into objects along its selected edges. The original mesh is
kept and hidden, no point moves, and small gaps in the selected loops are closed.

Install:
    1. Put this file in Lila's extensions folder (create it if needed):
         Linux    ~/.config/Lila/extensions/
         Windows  %APPDATA%\Lila\extensions\
         macOS    ~/Library/Application Support/Lila/extensions/
    2. Run once in the Script Editor:
         ops.loadExtension("separate_by_edges", autoload=True)

Use:
    Select edges, then Mesh > Separate by Edges, or ops.separateByEdges().

Copyright (c) 2026 Yuri Meshalkin, MIT License
"""

from collections import deque

import numpy as np

import lila
from lila import extension, ops, ui

__version__ = "0.0.1"


def separate_selected(max_gap=3, hide_original=True):
    """Separates every mesh that has selected edges.

    :param max_gap: longest gap to close in a loop, in edges. 0 closes none.
    :param hide_original: hide the source meshes.
    :returns: {mesh: [pieces, largest first]}
    """
    if ops.selectMode() != "edge":
        raise RuntimeError("Select edges first (edge mode)")
    selection = {
        mesh: kinds["edges"]
        for mesh, kinds in ops.componentSelection().items()
        if kinds.get("edges")
    }
    if not selection:
        raise RuntimeError("No edges selected")

    with lila.undo_chunk("Separate by Edges"):
        result = {
            mesh: separate(mesh, edges, max_gap, hide_original)
            for mesh, edges in selection.items()
        }
        ops.select(*[piece for pieces in result.values() for piece in pieces])
    return result


def separate(mesh, edges, max_gap=3, hide_original=True):
    """Separates one mesh along the given edge ids.

    Parts of the mesh that were already disconnected and that the edges don't
    cut stay with the largest piece.

    :returns: names of the pieces, largest first
    """
    if ops.meshInfo(mesh).get("modifiers"):
        raise RuntimeError(f"{mesh}: has modifiers, freeze them first")

    name = mesh.split("|")[-1]
    made = []
    before = set(ops.ls())
    with lila.undo_chunk("Separate by Edges"):
        try:
            copy = _first(ops.duplicate(mesh, name=f"{name}_piece1"))
            made.append(copy)
            children = [child.path for child in lila.node(copy).children]
            if children:
                ops.delete(*children)

            regions = _find_regions(copy, edges, max_gap, mesh)
            # Extracting compacts what is left in order, so rows are ids from then on.
            ids = _component_ids(copy, "face", len(regions))
            for number in range(1, regions.max() + 1):
                taken = regions == number
                ops.select(copy)
                ops.selectMode("face")
                ops.selectComponents(copy, faces=ids[taken].tolist())
                piece = _first(ops.polyExtract())
                made.append(piece)
                made[-1] = ops.rename(piece, f"{name}_piece{number + 1}")
                regions = regions[~taken]
                ids = np.arange(len(regions))
            ops.selectMode("object")
        except Exception:
            # Not just the pieces: a copied primitive brings its generator node.
            leftovers = [node for node in ops.ls() if node not in before]
            if leftovers:
                ops.delete(*leftovers)
            ops.select(mesh)
            ops.selectMode("edge")
            ops.selectComponents(mesh, edges=[int(e) for e in edges])
            raise
        if hide_original:
            ops.hide(mesh)
        ops.select(*made)
    lila.info(f"{mesh}: separated into {', '.join(made)}")
    return made


def _first(result):
    return result[0] if isinstance(result, (list, tuple)) else result


def _component_ids(mesh, kind, count):
    """Component ids in the order of the numpy arrays, which skip deleted ones."""
    ops.selectMode("object")
    ops.select(mesh)
    ops.convertSelection(kind)
    key = {"edge": "edges", "face": "faces"}[kind]
    ids = np.array(_first(list(ops.componentSelection().values()))[key], dtype=np.int64)
    if len(ids) != count:
        raise RuntimeError(f"{mesh}: some {key} are hidden, leave isolation first")
    return ids


def _find_regions(mesh, edges, max_gap, label):
    """Piece number of every face row: 0 is the largest piece."""
    node = lila.node(mesh)
    edge_points = node.edge_arrays(base=True).astype(np.int64)
    counts, corners = (a.astype(np.int64) for a in node.face_arrays(base=True))
    point_count = len(node.points_array(base=True))

    edge_ids = _component_ids(mesh, "edge", len(edge_points))
    cut = np.flatnonzero(np.isin(edge_ids, edges))
    if not len(cut):
        raise RuntimeError(f"{label}: none of the edges exist")

    # Edge row on every face side, by looking up its pair of points.
    face_of = np.repeat(np.arange(len(counts)), counts)
    starts = np.cumsum(counts) - counts
    following = np.arange(1, len(corners) + 1)
    following[starts + counts - 1] = starts
    keys = _pair_keys(edge_points[:, 0], edge_points[:, 1], point_count)
    order = np.argsort(keys)
    side_keys = _pair_keys(corners, corners[following], point_count)
    side_edge = order[np.searchsorted(keys, side_keys, sorter=order)]

    border = np.bincount(side_edge, minlength=len(edge_points)) < 2
    bridges, loose = _close_gaps(edge_points, cut, border, point_count, max_gap)
    if bridges:
        ids = edge_ids[bridges].tolist()
        more = " ..." if len(ids) > 10 else ""
        lila.warning(
            f"{label}: closed gaps in the selection with {len(ids)} more edges: "
            f"{ids[:10]}{more}"
        )
        cut = np.append(cut, bridges)

    # Pairs of faces sharing an edge (a non-manifold edge gives several).
    order = np.argsort(side_edge, kind="stable")
    shared = np.flatnonzero(side_edge[order][1:] == side_edge[order][:-1])
    left, right = face_of[order[shared]], face_of[order[shared + 1]]
    is_cut = np.isin(side_edge[order[shared]], cut)
    parts = _connected(len(counts), left[~is_cut], right[~is_cut])

    across = parts[left[is_cut]] != parts[right[is_cut]]
    pieces = np.unique(
        np.concatenate([parts[left[is_cut][across]], parts[right[is_cut][across]]])
    )
    if not len(pieces):
        hint = f" Open ends at vertex rows {loose[:10]}." if loose else ""
        raise RuntimeError(f"{label}: the edges don't enclose anything.{hint}")
    if loose:
        lila.warning(f"{label}: {len(loose)} open ends don't cut anything")

    sizes = np.bincount(parts, minlength=len(counts))
    regions = np.zeros(len(counts), dtype=np.int64)
    for number, part in enumerate(pieces[np.argsort(-sizes[pieces], kind="stable")]):
        if number:
            regions[parts == part] = number
    return regions


def _pair_keys(a, b, count):
    return np.minimum(a, b) * count + np.maximum(a, b)


def _connected(count, a, b):
    """Lowest connected index for each of count items, joined by pairs a-b."""
    labels = np.arange(count)
    while True:
        low, high = np.minimum(labels[a], labels[b]), np.maximum(labels[a], labels[b])
        joins = low != high
        if not joins.any():
            return labels
        np.minimum.at(labels, high[joins], low[joins])
        while True:
            jumped = labels[labels]
            if np.array_equal(jumped, labels):
                break
            labels = jumped


def _close_gaps(edge_points, cut, border, point_count, max_gap):
    """Shortest edge paths joining nearby open ends of the cut.

    :returns: (edge rows to add, point rows of the ends still open)
    """
    points = edge_points[cut]
    valence = np.bincount(points.ravel(), minlength=point_count)
    # A cut may end on the mesh's own border.
    on_border = np.zeros(point_count, dtype=bool)
    on_border[edge_points[border]] = True
    ends = np.flatnonzero((valence == 1) & ~on_border).tolist()
    if not ends or max_gap < 1:
        return [], ends

    chains = _connected(point_count, points[:, 0], points[:, 1])
    chain_edges = np.bincount(chains[points[:, 0]], minlength=point_count)
    both = np.concatenate([edge_points[:, 0], edge_points[:, 1]])
    other = np.concatenate([edge_points[:, 1], edge_points[:, 0]])
    order = np.argsort(both, kind="stable")
    offsets = np.searchsorted(both[order], np.arange(point_count + 1))

    found = []
    for start in ends:
        paths = {start: []}
        queue = deque([start])
        while queue:
            point = queue.popleft()
            path = paths[point]
            if len(path) == max_gap:
                continue
            for side in order[offsets[point] : offsets[point + 1]].tolist():
                target = int(other[side])
                if target in paths:
                    continue
                paths[target] = path + [side % len(edge_points)]
                if not valence[target]:
                    queue.append(target)
                elif target in ends and target > start:
                    # Don't close a short run of edges into a loop around a face.
                    same = chains[start] == chains[target]
                    if not same or chain_edges[chains[start]] > 4 * len(paths[target]):
                        found.append((len(paths[target]), start, target, paths[target]))

    bridges, open_ends = [], set(ends)
    for _, start, target, path in sorted(found):
        if start in open_ends and target in open_ends:
            open_ends -= {start, target}
            bridges += path
    return bridges, sorted(open_ends)


def _command(maxGap=3, hideOriginal=True):
    return separate_selected(maxGap, hideOriginal)


def initialize_extension():
    """Called by Lila when the extension loads."""
    extension.register_command(
        "separateByEdges",
        _command,
        "Separate meshes along their selected edges.",
        flags=[
            ("maxGap", int, 3, "Longest gap to close, in edges. 0 closes none."),
            ("hideOriginal", bool, True, "Hide the source meshes."),
        ],
    )
    ui.add_action(
        "separateByEdges.run",
        command="separateByEdges",
        label="Separate by Edges",
        category="Mesh",
        doc="Separates meshes into objects along their selected edges.",
        icon="layers-subtract",
    )
    ui.add_menu_item("Mesh", "separateByEdges.run", after="Mesh/mesh.separate")
