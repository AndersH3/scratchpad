import tkinter as tk
from tkinter.scrolledtext import ScrolledText

root = tk.Tk()
root.title("Minimal Editor")

toolbar = tk.Frame(root)
toolbar.pack(side="top", fill="x")

text = ScrolledText(root, undo=True, autoseparators=True)
text.pack(side="top", fill="both", expand=True)


def sel_ranges():
    return [str(r) for r in text.tag_ranges("sel")]


def copy():
    ranges = sel_ranges()
    if not ranges:
        return
    data = "".join(
        text.get(ranges[i], ranges[i + 1]) for i in range(0, len(ranges), 2)
    )
    root.clipboard_clear()
    root.clipboard_append(data)
    text.focus_set()


def cut():
    ranges = sel_ranges()
    if not ranges:
        return
    copy()
    text.edit_separator()
    # Delete in reverse so earlier indices do not shift
    for i in range(len(ranges) - 2, -1, -2):
        text.delete(ranges[i], ranges[i + 1])
    text.edit_separator()
    text.focus_set()


def paste():
    try:
        data = root.clipboard_get()
    except tk.TclError:
        return
    ranges = sel_ranges()
    text.configure(autoseparators=False)
    text.edit_separator()
    if ranges:
        insert_at = ranges[0]
        for i in range(len(ranges) - 2, -1, -2):
            text.delete(ranges[i], ranges[i + 1])
        text.mark_set("insert", insert_at)
    text.insert("insert", data)
    text.edit_separator()
    text.configure(autoseparators=True)
    text.focus_set()


def select_all():
    text.tag_remove("sel", "1.0", "end")
    text.tag_add("sel", "1.0", "end-1c")  # omit Tk's trailing phantom newline
    text.focus_set()


def invert_selection():
    end = text.index("end-1c")
    ranges = sel_ranges()
    new_ranges = []
    cursor = "1.0"
    for i in range(0, len(ranges), 2):
        s, e = ranges[i], ranges[i + 1]
        if text.compare(cursor, "<", s):
            new_ranges.append((cursor, s))
        cursor = e
    if text.compare(cursor, "<", end):
        new_ranges.append((cursor, end))
    text.tag_remove("sel", "1.0", "end")
    for s, e in new_ranges:
        text.tag_add("sel", s, e)
    text.focus_set()


for label, cmd in [
    ("Cut", cut),
    ("Copy", copy),
    ("Paste", paste),
    ("Select All", select_all),
    ("Invert Selection", invert_selection),
]:
    tk.Button(toolbar, text=label, command=cmd, takefocus=False).pack(side="left")

root.mainloop()
