# test pyguitarpro

# Data structure overview:
# Song
#  ├── tracks
#  │    ├── measures
#  │    │    ├── voices
#  │    │    │    ├── beats
#  │    │    │    │    └── notes

import sys
import guitarpro
from graphviz import Digraph

# Fix Unicode encoding for Windows console
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')
from graphviz import Digraph

def plot_attr_tree(
    obj,
    graph=None,
    parent=None,
    depth=0,
    max_depth=4,
    visited=None,
):
    if visited is None:
        visited = set()

    # 防止循環
    obj_id = id(obj)
    if obj_id in visited:
        return graph
    visited.add(obj_id)

    # 深度限制
    if depth > max_depth:
        return graph

    # 沒有 __dict__ 的東西，直接停
    if not hasattr(obj, "__dict__"):
        return graph

    if graph is None:
        graph = Digraph(
            graph_attr={
                "ranksep": "1.5",   # 層與層距離（上下）
                "nodesep": "0.3",   # 同層 node 距離（左右）
            }
        )
        root = obj.__class__.__name__
        graph.node(root, root)
        parent = root

    for k, v in vars(obj).items():
        node_name = f"{parent}.{k}"

        graph.node(node_name, k)
        graph.edge(parent, node_name)

        # ===== spacer：拉開不同 parent 的 sibling =====
        spacer = f"{node_name}.__spacer__"
        graph.node(
            spacer,
            "",
            width="0.6",
            height="0.01",
            style="invis",
        )
        graph.edge(parent, spacer, style="invis")

        # ===== primitive 不深入 =====
        if isinstance(v, (int, float, str, bool, type(None))):
            continue

        # ===== list / tuple =====
        if isinstance(v, (list, tuple)):
            list_node = node_name + "_list"
            graph.node(list_node, f"list[{len(v)}]")
            graph.edge(node_name, list_node)

            # 再補一個 spacer（list 很容易擠）
            list_spacer = list_node + "_spacer"
            graph.node(list_spacer, "", width="0.6", style="invis")
            graph.edge(list_node, list_spacer, style="invis")

            # 只 sample 第一個
            if v:
                plot_attr_tree(
                    v[0],
                    graph,
                    list_node,
                    depth=depth + 1,
                    max_depth=max_depth,
                    visited=visited,
                )

        # ===== 只展開 guitarpro 內部 class =====
        elif hasattr(v, "__dict__") and v.__class__.__module__.startswith("guitarpro"):
            plot_attr_tree(
                v,
                graph,
                node_name,
                depth=depth + 1,
                max_depth=max_depth,
                visited=visited,
            )

    return graph

GUITAR_MIDI_INSTRUMENT = (24, 31) # Acoustic Guitar (nylon) to Distortion Guitar range

song = guitarpro.parse('test_files/Yorushika-Say It. _  言って。-07-31-2025.gp5')
print(song.title)

# all guitar tracks
for track in song.tracks:
    if track.channel.instrument in range(GUITAR_MIDI_INSTRUMENT[0], GUITAR_MIDI_INSTRUMENT[1] + 1):
        print(f"Guitar Track: {track.name}, Instrument: {track.channel.instrument}")
        print(f"Tuning: {[string.value for string in track.strings]}")
        print(f"Number of Measures: {len(track.measures)}")

g = plot_attr_tree(song, max_depth=4)
try:
    g.render("figs/song_tree.png", view=True)
except Exception as e:
    print(f"\nError rendering graph: {e}")
    print("\nTo fix this, you need to install Graphviz:")
    print("  Option 1 (using winget): winget install graphviz")
    print("  Option 2 (using chocolatey): choco install graphviz")
    print("  Option 3: Download from https://graphviz.org/download/")
    print("\nAfter installation, restart your terminal and try again.")
    print("\nSaving graph source to 'figs/song_tree.gv' for manual rendering...")
    g.save("figs/song_tree.gv")
    print("You can render it later with: dot -Tpng figs/song_tree.gv -o figs/song_tree.png")
