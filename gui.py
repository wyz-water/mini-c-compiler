"""Offline Mini-C desktop editor. Run with python gui.py."""

from dataclasses import astuple
from pathlib import Path
import re
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import webbrowser

from main import compile_source, diagnostic
from visualizer.ir import format_tac

BASE = Path(__file__).resolve().parent
NAVY, BLUE, LIGHT = "#162740", "#235dd6", "#eef3fa"
FONT = ("Microsoft YaHei UI", 10)
CODE = ("Consolas", 12)


def table(parent, labels, widths):
    view = ttk.Treeview(parent, columns=labels, show="headings")
    for key, width in zip(labels, widths):
        view.heading(key, text=key)
        view.column(key, width=width, minwidth=50, anchor="center")
    view.tag_configure("even", background="#f3f7fc")
    return view


def scrollable(frame, widget):
    frame.columnconfigure(0, weight=1)
    frame.rowconfigure(0, weight=1)
    widget.grid(row=0, column=0, sticky="nsew")
    for axis, row, col, sticky in [("y", 0, 1, "ns"), ("x", 1, 0, "ew")]:
        bar = ttk.Scrollbar(frame, orient="vertical" if axis == "y" else "horizontal",
                            command=getattr(widget, axis + "view"))
        bar.grid(row=row, column=col, sticky=sticky)
        widget.configure(**{axis + "scrollcommand": bar.set})


def draw_ast(canvas, root):
    """Position leaves in source order and center parents over their children."""
    stack = [(root, 0, False)]
    positions = {}
    leaf = 0
    while stack:
        node, depth, visited = stack.pop()
        if node.children and not visited:
            stack.append((node, depth, True))
            stack.extend((child, depth + 1, False) for child in reversed(node.children))
            continue
        x = 80 + depth * 155
        children = [positions[id(child)] for child in node.children]
        if children:
            y = (children[0][1] + children[-1][1]) / 2
        else:
            y = 38 + 58 * leaf
            leaf += 1
        positions[id(node)] = x, y
        for cx, cy in children:
            canvas.create_line(x+62, y, x+77, y, x+77, cy, cx-62, cy,
                               fill="#93aaca", width=2)
        color = {"If": "#ffe1bc", "While": "#ffe1bc", "BinaryOp": "#e5dcff",
                 "Number": "#c6f1e4", "Identifier": "#c6f1e4"}.get(node.kind, "#dceaff")
        canvas.create_rectangle(x-62, y-22, x+62, y+22, fill=color, outline="")
        value = "" if node.value is None else str(node.value)
        canvas.create_text(x, y-8 if value else y, text=node.kind, fill=NAVY,
                           font=("Consolas", 10, "bold"))
        if value:
            canvas.create_text(x, y+9, text=value if len(value)<14 else value[:12]+"…",
                               font=("Consolas", 10), fill=BLUE)
    canvas.configure(scrollregion=(0, 0, canvas.bbox("all")[2]+20, leaf*58+20))
    canvas.xview_moveto(0)
    canvas.yview_moveto(0)


class Editor:
    def __init__(self, root, output=BASE / "output"):
        self.root, self.output = root, output
        self.folder = None
        root.title("Mini-C  ·  编译工作台")
        root.geometry("1180x740")
        root.minsize(880, 540)
        root.configure(bg=LIGHT)
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure(".", font=FONT)
        style.configure("Treeview", rowheight=29, background="white", foreground=NAVY)
        style.configure("Treeview.Heading", background=LIGHT, padding=6)
        style.configure("TNotebook.Tab", padding=(12, 9))
        style.map("TNotebook.Tab", foreground=[("selected", BLUE)],
                  background=[("selected", "white")])
        top = tk.Frame(root, bg=NAVY, padx=18, pady=14)
        top.pack(fill="x")
        tk.Label(top, text="Mini-C   /   编译工作台", bg=NAVY, fg="white",
                 font=(FONT[0], 14, "bold")).pack(side="left")

        def button(text, command, color="#304665"):
            item = tk.Button(top, text=text, command=command, bg=color, fg="white",
                             font=FONT, relief="flat", padx=14, pady=5, cursor="hand2")
            item.pack(side="right", padx=4)
            return item

        button("▶  编译   F5", self.run, BLUE)
        self.open_output = button("结果目录", lambda: webbrowser.open(self.folder.as_uri()))
        self.open_output.config(state="disabled")
        button("另存为", self.save)
        button("打开", self.choose)
        self.status = tk.Label(root, bg=LIGHT, fg=NAVY, font=FONT, anchor="w",
                               padx=18, pady=10, text="就绪")
        self.status.pack(side="bottom", fill="x")
        panes = tk.PanedWindow(root, orient="horizontal", bg=LIGHT, sashwidth=10, bd=0)
        panes.pack(fill="both", expand=True, padx=16, pady=(14, 0))
        left = tk.Frame(panes, bg="white")
        panes.add(left, minsize=270, width=400)
        self.tabs = ttk.Notebook(panes)
        panes.add(self.tabs, minsize=450)
        bar = tk.Frame(left, bg="white", padx=8, pady=8)
        bar.pack(fill="x")
        tk.Label(bar, text="源码", bg="white", fg=NAVY, font=FONT).pack(side="left")
        samples = sorted((BASE / "examples").rglob("*.mc"))
        self.sample = ttk.Combobox(bar, state="readonly", width=24,
                                   values=[str(p.relative_to(BASE / "examples")) for p in samples])
        self.sample.pack(side="right")
        self.sample.bind("<<ComboboxSelected>>", lambda e: self.load(samples[self.sample.current()]))
        area = tk.Frame(left)
        area.pack(fill="both", expand=True)
        self.code = tk.Text(area, font=CODE, undo=True, wrap="none", padx=14, pady=12,
                            spacing3=5, relief="flat", fg=NAVY, insertbackground=BLUE)
        scrollable(area, self.code)
        self.code.tag_configure("keyword", foreground=BLUE)
        self.code.tag_configure("number", foreground="#00866c")
        self.code.tag_configure("error", background="#ffd6d6")
        self.code.bind("<<Modified>>", self.changed)
        self.views = []
        for name, labels, widths in [
            ("AST 树图", None, None),
            ("Token", ("行", "列", "类型", "原文"), (55, 55, 130, 180)),
            ("四元式", ("#", "op", "arg1", "arg2", "result"), (50, 90, 100, 100, 100)),
            ("三地址代码", ("序号", "指令"), (70, 320)),
        ]:
            frame = ttk.Frame(self.tabs)
            self.tabs.add(frame, text=name)
            view = table(frame, labels, widths) if labels else tk.Canvas(
                frame, bg="white", highlightthickness=0)
            scrollable(frame, view)
            self.views.append(view)
        self.tree, self.tokens, self.quads, self.tac = self.views
        self.zoom = 1.0
        self.tree.bind("<MouseWheel>", self.resize_tree)
        self.tree.bind("<Button-1>", lambda e: self.tree.scan_mark(e.x, e.y))
        self.tree.bind("<B1-Motion>", lambda e: self.tree.scan_dragto(e.x, e.y, gain=1))
        self.tokens.bind("<Double-1>", self.locate)
        root.bind("<F5>", lambda e: self.run())
        root.bind("<Control-o>", lambda e: self.choose())
        root.bind("<Control-s>", lambda e: self.save())
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.path = BASE / "examples/sum.mc"
        self.original = ""
        self.load(self.path)

    def resize_tree(self, event):
        if not self.tree.find_all():
            return
        scale = min(2.0, max(0.5, self.zoom * (1.12 if event.delta > 0 else 1 / 1.12)))
        factor = scale / self.zoom
        self.zoom = scale
        x, y = self.tree.canvasx(event.x), self.tree.canvasy(event.y)
        self.tree.scale("all", 0, 0, factor, factor)
        for item in self.tree.find_all():
            if self.tree.type(item) == "text":
                weight = "bold" if self.tree.itemcget(item, "fill") == NAVY else "normal"
                self.tree.itemconfigure(item, font=("Consolas", round(10 * scale), weight))
        width, height = self.tree.bbox("all")[2:]
        self.tree.configure(scrollregion=(0, 0, width+20, height+20))
        self.tree.xview_moveto((x*factor-event.x)/(width+20))
        self.tree.yview_moveto((y*factor-event.y)/(height+20))

    def source(self):
        return self.code.get("1.0", "end-1c")

    def discard(self):
        return self.source() == self.original or messagebox.askyesno("未保存修改", "放弃当前修改？")

    def close(self):
        if self.discard():
            self.root.destroy()

    def choose(self):
        path = filedialog.askopenfilename(filetypes=[("Mini-C", "*.mc"), ("全部", "*")])
        if path:
            self.load(Path(path))

    def load(self, path):
        self.sample.set(self.path.name)
        if not self.discard():
            return
        try:
            source = path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeError) as error:
            messagebox.showerror("打开失败", str(error))
            return
        self.path, self.original = path, source
        self.sample.set(path.name)
        self.code.delete("1.0", "end")
        self.code.insert("1.0", source)
        self.code.edit_reset()
        self.changed()
        self.run()

    def save(self):
        name = filedialog.asksaveasfilename(initialfile=self.path.name, defaultextension=".mc")
        if name:
            try:
                Path(name).write_text(self.source(), encoding="utf-8")
            except OSError as error:
                messagebox.showerror("保存失败", str(error))
                return
            self.original, self.path = self.source(), Path(name)
            self.sample.set(self.path.name)

    def clear(self):
        self.tree.delete("all")
        for view in self.views[1:]:
            view.delete(*view.get_children())
        self.code.tag_remove("error", "1.0", "end")
        self.open_output.config(state="disabled")

    def changed(self, event=None):
        if not self.code.edit_modified():
            return
        self.code.edit_modified(False)
        self.clear()
        self.status.config(text="源码已更改，按 F5 重新编译", fg=NAVY)
        for tag, pattern in [("keyword", r"\b(int|if|else|read|write|while)\b"),
                             ("number", r"\b[0-9]+\b")]:
            self.code.tag_remove(tag, "1.0", "end")
            for match in re.finditer(pattern, self.source()):
                self.code.tag_add(tag, f"1.0+{match.start()}c", f"1.0+{match.end()}c")

    def locate(self, event):
        item = self.tokens.identify_row(event.y)
        if item:
            line, col = self.tokens.item(item, "values")[:2]
            self.jump(int(line), int(col))

    def jump(self, line, col):
        pos = f"{line}.{col-1}"
        self.code.mark_set("insert", pos)
        self.code.see(pos)
        self.code.focus_set()

    def run(self):
        self.clear()
        source = self.source()
        try:
            result = compile_source(source, self.path, self.output)
        except (OSError, ValueError, RecursionError) as error:
            self.status.config(text=str(error), fg="#b42318")
            return
        self.folder = result.folder.resolve()
        self.open_output.config(state="normal")
        for i, token in enumerate(result.tokens):
            self.tokens.insert("", "end", values=(token.line, token.column, token.kind,
                               token.lexeme), tags=("even" if i % 2 else "odd",))
        if result.error:
            error = result.error
            self.jump(error.line, error.column)
            self.code.tag_add("error", "insert linestart", "insert lineend+1c")
            self.status.config(text=diagnostic(self.path.name, source, error).splitlines()[0],
                               fg="#b42318", wraplength=max(800, self.root.winfo_width()-60))
            self.tabs.select(1)
            return
        self.zoom = 1.0
        draw_ast(self.tree, result.ast)
        for i, q in enumerate(result.rows, 1):
            tags = ("even" if i % 2 == 0 else "odd",)
            values = tuple("—" if v is None else v for v in astuple(q))
            self.quads.insert("", "end", values=(i, *values), tags=tags)
            self.tac.insert("", "end", values=(i, format_tac(q)), tags=tags)
        self.status.config(fg="#06745e", text=(
            f"编译成功    ·    {len(result.tokens)} Token    ·    {len(result.rows)} 条指令"
            f"    ·    树图可滚轮缩放、拖动    ·    双击 Token 定位源码    {result.warning}"))


if __name__ == "__main__":
    window = tk.Tk()
    Editor(window)
    window.mainloop()
