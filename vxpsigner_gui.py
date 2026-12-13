#!/usr/bin/env python3
"""VXP Signer GUI — sign MediaTek MRE .vxp files for Nokia Series 30+."""
import os
import struct
import tkinter as tk
from tkinter import filedialog, messagebox

try:
    from tkinterdnd2 import TkinterDnD, DND_FILES
    HAS_DND = True
except ImportError:
    HAS_DND = False


# ---------- core signing logic (from vxpsign.py) ----------
TAG_APPID = 0x02
TAG_IMSI = 0x12


def tags(data):
    i = struct.unpack_from("<I", data, len(data) - 12)[0]
    while i + 8 <= len(data):
        tag, length = struct.unpack_from("<II", data, i)
        if tag == 0:
            return
        yield i + 8, tag, length
        i += 8 + length


def sign(data, imsi):
    imsi = imsi.strip()
    if not imsi.isdigit() or not 14 <= len(imsi) <= 15:
        raise ValueError("IMSI should be 14-15 digits, e.g. 214011234567890")
    value = ("9" + imsi).encode("ascii")
    out = bytearray(data)
    seen_imsi = False
    edits = []
    for off, tag, length in tags(data):
        if tag == TAG_APPID and length >= 4:
            edits.append((off, off + 4, b"\xff\xff\xff\xff", None))
        elif tag == TAG_IMSI:
            edits.append((off, off + length, value, off - 4))
            seen_imsi = True
    if not seen_imsi:
        raise ValueError("no IMSI tag (0x12) found - not an S30+-style vxp?")
    for start, end, new, len_off in sorted(edits, reverse=True):
        out[start:end] = new
        if len_off is not None:
            struct.pack_into("<I", out, len_off, len(new))
    return bytes(out)


# ---------- theme ----------
BG      = "#0b1020"
CARD    = "#151b2e"
CARD_HI = "#1f2a44"
INPUT   = "#0a0f1c"
FG      = "#e2e8f0"
MUTED   = "#8b9bb8"
ACCENT  = "#6366f1"
ACCENT2 = "#818cf8"
BORDER  = "#2a3550"
GREEN   = "#22c55e"
RED     = "#ef4444"

FONT_TITLE = ("Segoe UI", 20, "bold")
FONT_LABEL = ("Segoe UI", 8, "bold")
FONT_SMALL = ("Segoe UI", 9)
FONT_MONO  = ("Consolas", 10)


class VXPSignerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("VXP Signer")
        self.root.configure(bg=BG)
        self.root.geometry("660x520")
        self.root.resizable(False, False)

        self.vxp_path  = tk.StringVar()
        self.imsi      = tk.StringVar()
        self.out_path  = tk.StringVar()
        self.status_var = tk.StringVar(value="Ready.")

        self._build_ui()
        self._center()
        self._setup_dnd()
        self.imsi.trace_add("write", lambda *_: self._validate_imsi())

    # ---------------- layout ----------------
    def _center(self):
        self.root.update_idletasks()
        w, h = self.root.winfo_width(), self.root.winfo_height()
        x = (self.root.winfo_screenwidth()  // 2) - (w // 2)
        y = (self.root.winfo_screenheight() // 2) - (h // 2)
        self.root.geometry(f"{w}x{h}+{x}+{y}")

    def _build_ui(self):
        # Header
        header = tk.Frame(self.root, bg=BG)
        header.pack(fill="x", padx=28, pady=(22, 0))
        tk.Label(header, text="VXP Signer", bg=BG, fg=FG,
                 font=FONT_TITLE).pack(anchor="w")
        tk.Label(header,
                 text="Sign MediaTek MRE .vxp files for Nokia Series 30+",
                 bg=BG, fg=MUTED, font=FONT_SMALL).pack(anchor="w", pady=(2, 0))

        tk.Frame(self.root, bg=ACCENT, height=2).pack(
            fill="x", padx=28, pady=(12, 16))

        body = tk.Frame(self.root, bg=BG)
        body.pack(fill="both", expand=True, padx=28)

        # Input card
        app_card = self._card(body, "APPLICATION  (.VXP)")
        row = tk.Frame(app_card, bg=CARD)
        row.pack(fill="x", padx=14, pady=(0, 4))
        self.app_entry = tk.Entry(
            row, textvariable=self.vxp_path, bg=INPUT, fg=FG,
            insertbackground=FG, relief="flat", highlightthickness=1,
            highlightbackground=BORDER, highlightcolor=ACCENT, font=FONT_MONO)
        self.app_entry.pack(side="left", fill="x", expand=True, ipady=6, ipadx=6)
        self._small_btn(row, "Browse…", self._browse_app).pack(
            side="left", padx=(8, 0))

        if HAS_DND:
            tk.Label(app_card, text="Drag & drop a .vxp file anywhere in this window",
                     bg=CARD, fg=MUTED, font=("Segoe UI", 8)).pack(
                anchor="w", padx=14, pady=(0, 10))

        # IMSI card
        imsi_card = self._card(body, "IMSI  (14 – 15 digits)")
        irow = tk.Frame(imsi_card, bg=CARD)
        irow.pack(fill="x", padx=14, pady=(0, 12))
        self.imsi_entry = tk.Entry(
            irow, textvariable=self.imsi, bg=INPUT, fg=FG,
            insertbackground=FG, relief="flat", highlightthickness=1,
            highlightbackground=BORDER, highlightcolor=ACCENT, font=FONT_MONO)
        self.imsi_entry.pack(fill="x", ipady=6, ipadx=6)

        # Output card
        out_card = self._card(body, "SAVE SIGNED APP AS")
        orow = tk.Frame(out_card, bg=CARD)
        orow.pack(fill="x", padx=14, pady=(0, 12))
        self.out_entry = tk.Entry(
            orow, textvariable=self.out_path, bg=INPUT, fg=FG,
            insertbackground=FG, relief="flat", highlightthickness=1,
            highlightbackground=BORDER, highlightcolor=ACCENT, font=FONT_MONO)
        self.out_entry.pack(side="left", fill="x", expand=True, ipady=6, ipadx=6)
        self._small_btn(orow, "Browse…", self._browse_out).pack(
            side="left", padx=(8, 0))

        # Sign button
        self.sign_btn = tk.Button(
            body, text="SIGN  &  SAVE", command=self._do_sign,
            bg=ACCENT, fg="white", activebackground=ACCENT2,
            activeforeground="white", relief="flat", bd=0,
            highlightthickness=0, overrelief="flat", cursor="hand2",
            font=("Segoe UI", 11, "bold"), pady=10)
        self.sign_btn.pack(fill="x", pady=(18, 0))

        # Status bar
        srow = tk.Frame(self.root, bg=BG)
        srow.pack(fill="x", padx=28, pady=(8, 14))
        self.status_dot = tk.Label(srow, text="●", bg=BG, fg=MUTED,
                                    font=("Segoe UI", 9))
        self.status_dot.pack(side="left")
        self.status_lbl = tk.Label(srow, textvariable=self.status_var, bg=BG,
                                    fg=MUTED, font=FONT_SMALL, anchor="w")
        self.status_lbl.pack(side="left", padx=(6, 0), fill="x", expand=True)

    def _card(self, parent, title):
        wrap = tk.Frame(parent, bg=CARD, highlightbackground=BORDER,
                        highlightthickness=1)
        wrap.pack(fill="x", pady=6)
        tk.Label(wrap, text=title, bg=CARD, fg=MUTED,
                 font=FONT_LABEL).pack(anchor="w", padx=14, pady=(10, 4))
        return wrap

    def _small_btn(self, parent, text, cmd):
        return tk.Button(
            parent, text=text, command=cmd, bg=CARD_HI, fg=FG,
            activebackground=BORDER, activeforeground=FG,
            relief="flat", bd=0, highlightthickness=0, overrelief="flat",
            cursor="hand2", font=("Segoe UI", 9, "bold"),
            padx=10, pady=4)

    # ---------------- drag & drop ----------------
    def _setup_dnd(self):
        if not HAS_DND:
            return
        self._register_recursive(self.root)

    def _register_recursive(self, widget):
        try:
            widget.drop_target_register(DND_FILES)
            widget.dnd_bind("<<Drop>>", self._on_drop)
        except Exception:
            pass
        for child in widget.winfo_children():
            self._register_recursive(child)

    def _on_drop(self, event):
        try:
            files = self.root.tk.splitlist(event.data)
        except Exception:
            files = [event.data]
        if not files:
            return
        path = files[0].strip("{}")
        if not path.lower().endswith(".vxp"):
            self._set_status("Dropped file is not a .vxp.", RED)
            return
        self.vxp_path.set(path)
        self._auto_output(path)
        self._set_status("File loaded. Enter IMSI and press Sign & Save.", MUTED)

    # ---------------- actions ----------------
    def _browse_app(self):
        path = filedialog.askopenfilename(
            title="Select a .vxp file",
            filetypes=[("VXP applications", "*.vxp"), ("All files", "*.*")])
        if path:
            self.vxp_path.set(path)
            self._auto_output(path)
            self._set_status("File loaded.", MUTED)

    def _auto_output(self, path):
        base, ext = os.path.splitext(path)
        self.out_path.set(f"{base}_signed{ext or '.vxp'}")

    def _browse_out(self):
        current = self.out_path.get().strip()
        initial_dir  = os.path.dirname(current) if current else None
        initial_file = os.path.basename(current) if current else "signed.vxp"
        path = filedialog.asksaveasfilename(
            title="Save signed app as",
            defaultextension=".vxp",
            filetypes=[("VXP applications", "*.vxp"), ("All files", "*.*")],
            initialdir=initial_dir, initialfile=initial_file)
        if path:
            self.out_path.set(path)

    def _validate_imsi(self):
        val = self.imsi.get().strip()
        if not val:
            color = BORDER
        elif val.isdigit() and 14 <= len(val) <= 15:
            color = GREEN
        else:
            color = RED
        self.imsi_entry.configure(highlightbackground=color, highlightcolor=color)

    def _do_sign(self):
        vxp  = self.vxp_path.get().strip()
        imsi = self.imsi.get().strip()
        out  = self.out_path.get().strip()

        if not vxp:
            return self._set_status("Please choose an input .vxp file.", RED)
        if not os.path.isfile(vxp):
            return self._set_status("Input file does not exist.", RED)
        if not (imsi.isdigit() and 14 <= len(imsi) <= 15):
            return self._set_status("IMSI must be 14–15 digits.", RED)
        if not out:
            return self._set_status("Please choose an output path.", RED)
        if os.path.abspath(out) == os.path.abspath(vxp):
            if not messagebox.askyesno(
                "Overwrite input?",
                "Output path is the same as the input file.\nOverwrite the original?"):
                return

        self.sign_btn.configure(state="disabled", text="Signing…")
        self.root.update_idletasks()
        try:
            data = open(vxp, "rb").read()
            signed = sign(data, imsi)
            with open(out, "wb") as f:
                f.write(signed)
        except Exception as e:
            self._set_status(f"Error: {e}", RED)
            messagebox.showerror("Signing failed", str(e))
            return
        finally:
            self.sign_btn.configure(state="normal", text="SIGN  &  SAVE")

        self._set_status(f"Signed → {out}", GREEN)
        messagebox.showinfo("Success", f"Signed app saved to:\n\n{out}")

    def _set_status(self, msg, color):
        self.status_var.set(msg)
        self.status_dot.configure(fg=color)
        self.status_lbl.configure(fg=color)


def main():
    root = TkinterDnD.Tk() if HAS_DND else tk.Tk()
    VXPSignerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()