"""AST exports. The offline HTML view works without system Graphviz."""

from html import escape
from graphviz import Digraph
from shared.models import ASTNode

STYLE = """
body {background:#f6f8fc;color:#15304b;font:16px system-ui;margin:32px}
ul {display:flex;justify-content:center;list-style:none;padding:0;margin:0}
body>ul {width:max-content;margin:auto}
li {position:relative;text-align:center;padding:24px 6px 0}
li:before,li:after {content:'';position:absolute;top:0;right:50%;
 width:50%;height:24px;border-top:1px solid #8296aa}
li:after {right:auto;left:50%;border-left:1px solid #8296aa}
li:first-child:before,li:last-child:after {border:none}
li:last-child:before {border-right:1px solid #8296aa}
li:first-child:after,li:last-child:before {border-top:none}
body>ul>li:before {display:none}
span {display:inline-block;padding:9px 15px;border-radius:8px;
 box-shadow:0 1px 3px #15304b22;white-space:pre;font-weight:600}
li>ul:before {content:'';position:absolute;bottom:100%;left:50%;
 height:24px;border-left:1px solid #8296aa}
li>ul {position:relative;margin-top:24px}
"""


def render_tree(root: ASTNode) -> tuple[str, Digraph]:
    graph = Digraph("AST", node_attr={"shape": "box", "style": "rounded,filled"})
    parts = [f'<!doctype html><meta charset="utf-8"><title>Mini-C AST</title>'
             f'<style>{STYLE}</style><ul>']
    stack = [(root, None)]
    index = 0
    while stack:
        node, parent = stack.pop()
        if node is None:
            parts.append("</ul></li>")
            continue
        key = f"n{index}"
        index += 1
        label = node.kind
        if node.value is not None:
            label += f"\n{node.value}"
        color = {"Program": "#bbdafe", "Block": "#bbdafe", "If": "#fed7aa",
                 "While": "#fed7aa", "BinaryOp": "#ddd6fe", "Number": "#fef3c7",
                 "Identifier": "#fef3c7"}.get(node.kind, "#a7f3d0")
        graph.node(key, label, fillcolor=color)
        if parent is not None:
            graph.edge(parent, key)
        parts.append(f'<li><span style="background:{color}">{escape(label)}</span>')
        if node.children:
            parts.append("<ul>")
            stack.append((None, None))
            stack.extend((child, key) for child in reversed(node.children))
        else:
            parts.append("</li>")
    parts.append("</ul>")
    return "".join(parts), graph
