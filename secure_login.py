"""
╔══════════════════════════════════════════════════════════════╗
║           Secure Login System — Professional Desktop App     ║
║           Built with Python 3 + Tkinter                      ║
║           Credentials → username: balu | password: 12345678  ║
╚══════════════════════════════════════════════════════════════╝
"""

import tkinter as tk
from tkinter import ttk, messagebox
import logging
from datetime import datetime
import threading
import time
import os

# ── File-based log ─────────────────────────────────────────────
LOG_FILE = os.path.join(os.path.dirname(__file__), "login_logs.txt")
logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

# ══════════════════════════════════════════════════════════════
#  COLOUR PALETTE
# ══════════════════════════════════════════════════════════════
C = {
    "bg":        "#0f0f1a",
    "bg2":       "#1a1a2e",
    "bg3":       "#16213e",
    "bg4":       "#0f3460",
    "accent":    "#e94560",
    "accent2":   "#533483",
    "blue":      "#1a73e8",
    "success":   "#00d4aa",
    "warning":   "#ffa500",
    "danger":    "#e94560",
    "fg":        "#eaeaea",
    "fg2":       "#a0a0b8",
    "fg3":       "#606080",
    "border":    "#2a2a4a",
    "card_ok":   "#0d2137",
    "card_fail": "#2d0f1f",
    "card_tot":  "#1a1a2e",
}

FONT  = ("Segoe UI", 10)
FONTH = ("Segoe UI", 11, "bold")
FONTL = ("Segoe UI", 22, "bold")
FONTM = ("Segoe UI", 13, "bold")
FONTS = ("Segoe UI", 9)
MONO  = ("Consolas", 9)


# ══════════════════════════════════════════════════════════════
#  MAIN APPLICATION CLASS
# ══════════════════════════════════════════════════════════════

class SecureLoginSystem:
    """
    Single-class application that manages:
      • The login window (with lockout logic)
      • The dashboard window (stats, activity log, clock)
      • All shared state (attempt counters, log records)
    """

    # ── Valid credentials ──────────────────────────────────
    VALID_USER = "balu"
    VALID_PASS = "12345678"

    # ── Security settings ──────────────────────────────────
    MAX_FAILS      = 5    # attempts before lockout
    LOCKOUT_SECS   = 30   # lockout duration in seconds

    def __init__(self):
        # ── Counters ──────────────────────────────────────
        self.total_attempts   = 0
        self.success_attempts = 0
        self.fail_attempts    = 0

        # ── Lockout state ─────────────────────────────────
        self.consecutive_fails = 0
        self.locked_until      = 0        # epoch time when lock expires
        self._lock_timer_id    = None

        # ── Log records: list of dicts ─────────────────────
        self.log_records = []

        # ── Build UI ──────────────────────────────────────
        self._build_login_window()

    # ══════════════════════════════════════════════════════
    #  LOGIN WINDOW
    # ══════════════════════════════════════════════════════

    def _build_login_window(self):
        """Create and configure the main login window."""
        self.root = tk.Tk()
        self.root.title("Secure Login System")
        self.root.geometry("480x620")
        self.root.resizable(False, False)
        self.root.configure(bg=C["bg"])
        self._center_window(self.root, 480, 620)

        # ttk style
        self._apply_style()

        # ── Background gradient effect (stacked frames) ───
        top_bar = tk.Frame(self.root, bg=C["bg4"], height=6)
        top_bar.pack(fill="x")

        # ── Logo area ─────────────────────────────────────
        logo_frame = tk.Frame(self.root, bg=C["bg"])
        logo_frame.pack(pady=(40, 0))

        # Shield emoji as logo
        tk.Label(logo_frame, text="🛡", font=("Segoe UI Emoji", 52),
                 bg=C["bg"], fg=C["accent"]).pack()
        tk.Label(logo_frame, text="SECURE LOGIN", font=("Segoe UI", 14, "bold"),
                 bg=C["bg"], fg=C["fg"]).pack(pady=(4, 0))
        tk.Label(logo_frame, text="Professional Access Control System",
                 font=FONTS, bg=C["bg"], fg=C["fg3"]).pack()

        # ── Login card ────────────────────────────────────
        card = tk.Frame(self.root, bg=C["bg2"], bd=0,
                        highlightbackground=C["border"], highlightthickness=1)
        card.pack(padx=50, pady=28, fill="x")

        tk.Label(card, text="Sign In", font=FONTM,
                 bg=C["bg2"], fg=C["fg"]).pack(pady=(22, 4))
        tk.Label(card, text="Enter your credentials to continue",
                 font=FONTS, bg=C["bg2"], fg=C["fg3"]).pack(pady=(0, 18))

        # ── Username field ────────────────────────────────
        self._field_label(card, "👤  USERNAME")
        self.entry_user = self._styled_entry(card)
        self.entry_user.pack(padx=28, pady=(0, 14), fill="x")

        # ── Password field ────────────────────────────────
        self._field_label(card, "🔒  PASSWORD")
        pass_wrap = tk.Frame(card, bg=C["bg2"])
        pass_wrap.pack(padx=28, pady=(0, 6), fill="x")

        self.entry_pass = self._styled_entry(pass_wrap, show="●")
        self.entry_pass.pack(side="left", fill="x", expand=True)

        # Show/hide toggle
        self._pass_visible = False
        self.btn_eye = tk.Button(
            pass_wrap, text="👁", font=("Segoe UI Emoji", 11),
            bg=C["bg3"], fg=C["fg2"], bd=0, cursor="hand2",
            activebackground=C["bg3"], activeforeground=C["accent"],
            command=self._toggle_password, width=3,
        )
        self.btn_eye.pack(side="right", padx=(4, 0))

        # ── Status / lockout message ──────────────────────
        self.lbl_msg = tk.Label(card, text="", font=FONTS,
                                bg=C["bg2"], fg=C["danger"], wraplength=340)
        self.lbl_msg.pack(pady=(2, 10))

        # ── Buttons ───────────────────────────────────────
        btn_frame = tk.Frame(card, bg=C["bg2"])
        btn_frame.pack(padx=28, pady=(0, 24), fill="x")

        self.btn_login = tk.Button(
            btn_frame, text="LOGIN", font=FONTH,
            bg=C["accent"], fg="#ffffff", relief="flat",
            activebackground="#c73652", activeforeground="#fff",
            cursor="hand2", height=2,
            command=self._attempt_login,
        )
        self.btn_login.pack(side="left", fill="x", expand=True, padx=(0, 6))

        btn_clear = tk.Button(
            btn_frame, text="CLEAR", font=FONTH,
            bg=C["bg3"], fg=C["fg2"], relief="flat",
            activebackground=C["border"], activeforeground=C["fg"],
            cursor="hand2", height=2,
            command=self._clear_fields,
        )
        btn_clear.pack(side="left", fill="x", expand=True, padx=(6, 0))

        # ── Footer hint ───────────────────────────────────
        tk.Label(self.root,
                 text="🔐  All login activity is monitored and recorded",
                 font=FONTS, bg=C["bg"], fg=C["fg3"]).pack(pady=(0, 10))

        # ── Bind Enter key ────────────────────────────────
        self.root.bind("<Return>", lambda e: self._attempt_login())

        self.root.mainloop()

    # ══════════════════════════════════════════════════════
    #  LOGIN WINDOW — HELPERS
    # ══════════════════════════════════════════════════════

    def _apply_style(self):
        """Configure ttk styles used across both windows."""
        s = ttk.Style()
        s.theme_use("clam")
        s.configure("TFrame",       background=C["bg2"])
        s.configure("Treeview",
                    background=C["bg3"], foreground=C["fg"],
                    fieldbackground=C["bg3"], rowheight=26,
                    font=MONO, borderwidth=0)
        s.configure("Treeview.Heading",
                    background=C["bg4"], foreground=C["fg"],
                    font=("Segoe UI", 9, "bold"), relief="flat")
        s.map("Treeview", background=[("selected", C["accent2"])])
        s.configure("Vertical.TScrollbar",
                    background=C["bg3"], troughcolor=C["bg2"],
                    arrowcolor=C["fg2"], borderwidth=0)

    def _field_label(self, parent, text: str):
        """Small uppercase label above an input field."""
        tk.Label(parent, text=text, font=("Segoe UI", 8, "bold"),
                 bg=C["bg2"], fg=C["fg3"]).pack(
            anchor="w", padx=28, pady=(0, 4))

    def _styled_entry(self, parent, show: str = "") -> tk.Entry:
        """Return a styled dark-theme entry widget."""
        e = tk.Entry(
            parent, font=("Segoe UI", 11),
            bg=C["bg3"], fg=C["fg"], insertbackground=C["fg"],
            relief="flat", bd=0, show=show,
            highlightthickness=1,
            highlightbackground=C["border"],
            highlightcolor=C["accent"],
        )
        e.config({"width": 1})   # let pack/grid control width
        return e

    def _toggle_password(self):
        """Toggle password field visibility."""
        self._pass_visible = not self._pass_visible
        self.entry_pass.config(show="" if self._pass_visible else "●")
        self.btn_eye.config(fg=C["accent"] if self._pass_visible else C["fg2"])

    def _clear_fields(self):
        """Clear username and password fields and reset message."""
        self.entry_user.delete(0, "end")
        self.entry_pass.delete(0, "end")
        self.lbl_msg.config(text="")
        self.entry_user.focus_set()

    def _set_msg(self, text: str, colour: str = C["danger"]):
        """Update the status/message label under the password field."""
        self.lbl_msg.config(text=text, fg=colour)

    def _center_window(self, win,   # tk.Tk or tk.Toplevel
                       w: int, h: int):
        """Centre a window on the screen."""
        sw = win.winfo_screenwidth()
        sh = win.winfo_screenheight()
        x  = (sw - w) // 2
        y  = (sh - h) // 2
        win.geometry(f"{w}x{h}+{x}+{y}")

    # ══════════════════════════════════════════════════════
    #  LOGIN LOGIC
    # ══════════════════════════════════════════════════════

    def _attempt_login(self):
        """Validate credentials and handle lockout / success / failure."""
        # ── Check lockout ─────────────────────────────────
        now = time.time()
        if now < self.locked_until:
            remaining = int(self.locked_until - now)
            self._set_msg(f"🔒  Account locked — try again in {remaining}s", C["warning"])
            return

        username = self.entry_user.get().strip()
        password = self.entry_pass.get().strip()

        # ── Empty field guard ─────────────────────────────
        if not username:
            self._set_msg("⚠  Username cannot be empty.")
            self.entry_user.focus_set()
            return
        if not password:
            self._set_msg("⚠  Password cannot be empty.")
            self.entry_pass.focus_set()
            return

        self.total_attempts += 1
        ts = datetime.now()

        # ── Credential check ──────────────────────────────
        if username == self.VALID_USER and password == self.VALID_PASS:
            self.success_attempts    += 1
            self.consecutive_fails    = 0
            self._record(username, "SUCCESS", ts)
            self._set_msg("✅  Login successful!", C["success"])
            # Small delay for visual feedback, then open dashboard
            self.root.after(600, self._open_dashboard)

        else:
            self.fail_attempts     += 1
            self.consecutive_fails += 1
            self._record(username, "FAILED", ts)

            if self.consecutive_fails >= self.MAX_FAILS:
                self.locked_until      = time.time() + self.LOCKOUT_SECS
                self.consecutive_fails = 0
                self._set_msg(
                    f"🔒  Too many failures — locked for {self.LOCKOUT_SECS}s",
                    C["warning"],
                )
                self._start_lockout_countdown()
            else:
                remaining = self.MAX_FAILS - self.consecutive_fails
                self._set_msg(
                    f"❌  Invalid Username or Password  "
                    f"({remaining} attempt{'s' if remaining != 1 else ''} left)",
                )
            self.entry_pass.delete(0, "end")
            self.entry_pass.focus_set()

    def _start_lockout_countdown(self):
        """Update the lockout message every second until lock expires."""
        def _tick():
            remaining = int(self.locked_until - time.time())
            if remaining > 0:
                self._set_msg(
                    f"🔒  Account locked — try again in {remaining}s",
                    C["warning"],
                )
                self._lock_timer_id = self.root.after(1000, _tick)
            else:
                self._set_msg("🔓  Account unlocked — you may try again.", C["success"])
                self.btn_login.config(state="normal")
        _tick()

    def _record(self, username: str, status: str, ts: datetime):
        """Save a login attempt to the in-memory list and the log file."""
        record = {
            "username": username,
            "status":   status,
            "date":     ts.strftime("%Y-%m-%d"),
            "time":     ts.strftime("%H:%M:%S"),
        }
        self.log_records.append(record)
        logging.info(f"User='{username}' | Status={status}")

    # ══════════════════════════════════════════════════════
    #  DASHBOARD WINDOW
    # ══════════════════════════════════════════════════════

    def _open_dashboard(self):
        """
        Hide the login window and open the full dashboard.
        FIX: _refresh_stats() and _refresh_log_table() are called AFTER
             the dashboard widgets are fully built, so no AttributeError.
        """
        self.root.withdraw()

        self.dash = tk.Toplevel(self.root)
        self.dash.title("Dashboard — Secure Login System")
        self.dash.geometry("1100x680")
        self.dash.minsize(960, 600)
        self.dash.configure(bg=C["bg"])
        self._center_window(self.dash, 1100, 680)
        self.dash.protocol("WM_DELETE_WINDOW", self._on_dash_close)

        self._build_dashboard_ui()

        # FIX: populate data AFTER all widgets exist
        self._refresh_stats()
        self._refresh_log_table()

    def _build_dashboard_ui(self):
        """Assemble sidebar + main content area."""
        # ── Root layout: sidebar | content ────────────────
        self.dash.columnconfigure(1, weight=1)
        self.dash.rowconfigure(0, weight=1)

        self._build_sidebar()
        self._build_content_area()

    # ── SIDEBAR ───────────────────────────────────────────
    def _build_sidebar(self):
        """Left navigation sidebar."""
        sb = tk.Frame(self.dash, bg=C["bg3"], width=200)
        sb.grid(row=0, column=0, sticky="ns")
        sb.grid_propagate(False)

        # Logo
        tk.Label(sb, text="🛡", font=("Segoe UI Emoji", 36),
                 bg=C["bg3"], fg=C["accent"]).pack(pady=(28, 4))
        tk.Label(sb, text="SECURE", font=("Segoe UI", 11, "bold"),
                 bg=C["bg3"], fg=C["fg"]).pack()
        tk.Label(sb, text="LOGIN SYSTEM", font=("Segoe UI", 8),
                 bg=C["bg3"], fg=C["fg3"]).pack(pady=(0, 30))

        # Separator
        tk.Frame(sb, bg=C["border"], height=1).pack(fill="x", padx=16)

        # Nav items (purely visual labels)
        nav_items = [
            ("🏠", "Dashboard"),
            ("📊", "Statistics"),
            ("📋", "Activity Log"),
            ("🔐", "Security"),
        ]
        for icon, label in nav_items:
            row = tk.Frame(sb, bg=C["accent2"] if label == "Dashboard" else C["bg3"],
                           cursor="hand2")
            row.pack(fill="x", pady=1)
            tk.Label(row, text=f"  {icon}  {label}",
                     font=("Segoe UI", 10), bg=row["bg"],
                     fg=C["fg"], anchor="w").pack(
                fill="x", padx=8, pady=10)

        # Spacer
        tk.Frame(sb, bg=C["bg3"]).pack(fill="both", expand=True)

        # Logged-in user badge
        tk.Frame(sb, bg=C["border"], height=1).pack(fill="x", padx=16)
        user_row = tk.Frame(sb, bg=C["bg3"])
        user_row.pack(fill="x", padx=12, pady=14)
        tk.Label(user_row, text="👤", font=("Segoe UI Emoji", 20),
                 bg=C["bg3"], fg=C["accent"]).pack(side="left")
        tk.Label(user_row, text=f"  {self.VALID_USER.capitalize()}\n  Administrator",
                 font=("Segoe UI", 9), bg=C["bg3"],
                 fg=C["fg2"], justify="left").pack(side="left")

    # ── MAIN CONTENT ──────────────────────────────────────
    def _build_content_area(self):
        """Right-hand content: header, stat cards, log table."""
        content = tk.Frame(self.dash, bg=C["bg"])
        content.grid(row=0, column=1, sticky="nsew")
        content.columnconfigure(0, weight=1)
        content.rowconfigure(2, weight=1)

        self._build_dash_header(content)
        self._build_stat_cards(content)
        self._build_log_panel(content)

    def _build_dash_header(self, parent):
        """Top bar with welcome text, live clock, and logout button."""
        hdr = tk.Frame(parent, bg=C["bg4"], height=70)
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.grid_propagate(False)

        # Welcome
        tk.Label(hdr, text="Welcome, Balu  👋",
                 font=("Segoe UI", 16, "bold"),
                 bg=C["bg4"], fg=C["fg"]).pack(side="left", padx=22, pady=18)

        # Logout
        tk.Button(
            hdr, text="⏻  Logout", font=FONTH,
            bg=C["accent"], fg="#fff", relief="flat",
            activebackground="#c73652", activeforeground="#fff",
            cursor="hand2", padx=16,
            command=self._logout,
        ).pack(side="right", padx=18, pady=16)

        # Live clock
        self.lbl_clock = tk.Label(hdr, text="", font=("Segoe UI", 10),
                                  bg=C["bg4"], fg=C["fg2"])
        self.lbl_clock.pack(side="right", padx=10)
        self._update_clock()

    def _build_stat_cards(self, parent):
        """Row of three statistic cards."""
        row = tk.Frame(parent, bg=C["bg"])
        row.grid(row=1, column=0, sticky="ew", padx=20, pady=16)
        row.columnconfigure((0, 1, 2), weight=1)

        cards = [
            ("🔢", "Total Attempts",    str(self.total_attempts),   C["card_tot"],  C["blue"],    "total"),
            ("✅", "Successful Logins", str(self.success_attempts), C["card_ok"],   C["success"], "success"),
            ("❌", "Failed Logins",     str(self.fail_attempts),     C["card_fail"], C["danger"],  "fail"),
        ]
        self._stat_labels = {}

        for col, (icon, title, value, bg, colour, key) in enumerate(cards):
            card = tk.Frame(row, bg=bg,
                            highlightbackground=colour,
                            highlightthickness=1)
            card.grid(row=0, column=col, sticky="ew", padx=8, pady=4)

            tk.Label(card, text=icon, font=("Segoe UI Emoji", 28),
                     bg=bg, fg=colour).pack(pady=(16, 4))
            tk.Label(card, text=title, font=("Segoe UI", 9, "bold"),
                     bg=bg, fg=C["fg2"]).pack()

            val_lbl = tk.Label(card, text=value,
                               font=("Segoe UI", 32, "bold"),
                               bg=bg, fg=colour)
            val_lbl.pack(pady=(4, 16))
            self._stat_labels[key] = val_lbl

    def _build_log_panel(self, parent):
        """Scrollable activity log table."""
        panel = tk.Frame(parent, bg=C["bg"])
        panel.grid(row=2, column=0, sticky="nsew", padx=20, pady=(0, 16))
        panel.columnconfigure(0, weight=1)
        panel.rowconfigure(1, weight=1)

        # Section header
        hdr = tk.Frame(panel, bg=C["bg2"],
                       highlightbackground=C["border"], highlightthickness=1)
        hdr.grid(row=0, column=0, sticky="ew")
        tk.Label(hdr, text="📋  Activity Log",
                 font=FONTH, bg=C["bg2"], fg=C["fg"]).pack(
            side="left", padx=14, pady=10)
        tk.Label(hdr, text="All login attempts are recorded below",
                 font=FONTS, bg=C["bg2"], fg=C["fg3"]).pack(
            side="left", padx=4)

        # Treeview table
        tree_frame = tk.Frame(panel, bg=C["bg3"])
        tree_frame.grid(row=1, column=0, sticky="nsew")
        tree_frame.columnconfigure(0, weight=1)
        tree_frame.rowconfigure(0, weight=1)

        cols = ("#", "Username", "Status", "Date", "Time")
        self.tree = ttk.Treeview(tree_frame, columns=cols,
                                 show="headings", selectmode="browse")

        # Column config
        widths = [40, 160, 110, 120, 110]
        anchors = ["center", "w", "center", "center", "center"]
        for col, w, a in zip(cols, widths, anchors):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=w, anchor=a, minwidth=w)

        # Alternating row colours
        self.tree.tag_configure("success", foreground=C["success"])
        self.tree.tag_configure("fail",    foreground=C["danger"])
        self.tree.tag_configure("even",    background=C["bg2"])
        self.tree.tag_configure("odd",     background=C["bg3"])

        # Scrollbar
        vsb = ttk.Scrollbar(tree_frame, orient="vertical",
                            command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")

        # Populate from existing records
        self._refresh_log_table()

    # ══════════════════════════════════════════════════════
    #  DASHBOARD — HELPERS
    # ══════════════════════════════════════════════════════

    def _update_clock(self):
        """Refresh the live clock label every second."""
        now = datetime.now().strftime("📅  %A, %d %B %Y     🕐  %H:%M:%S")
        self.lbl_clock.config(text=now)
        self.dash.after(1000, self._update_clock)

    def _refresh_log_table(self):
        """Rebuild the Treeview from self.log_records."""
        # Clear existing rows
        for row in self.tree.get_children():
            self.tree.delete(row)

        for i, rec in enumerate(self.log_records, start=1):
            status_tag = "success" if rec["status"] == "SUCCESS" else "fail"
            parity_tag = "even" if i % 2 == 0 else "odd"
            icon = "✅" if rec["status"] == "SUCCESS" else "❌"
            self.tree.insert(
                "", "end",
                values=(i, rec["username"], f"{icon}  {rec['status']}",
                        rec["date"], rec["time"]),
                tags=(status_tag, parity_tag),
            )
        # Scroll to last entry
        children = self.tree.get_children()
        if children:
            self.tree.see(children[-1])

    def _refresh_stats(self):
        """Update stat card numbers on the dashboard."""
        self._stat_labels["total"].config(text=str(self.total_attempts))
        self._stat_labels["success"].config(text=str(self.success_attempts))
        self._stat_labels["fail"].config(text=str(self.fail_attempts))

    # ══════════════════════════════════════════════════════
    #  LOGOUT / CLOSE
    # ══════════════════════════════════════════════════════

    def _logout(self):
        """Close the dashboard and return to the login screen."""
        if messagebox.askyesno("Logout", "Are you sure you want to logout?",
                               parent=self.dash):
            self.dash.destroy()
            self._clear_fields()
            self._set_msg("")
            self.root.deiconify()   # show login window again

    def _on_dash_close(self):
        """Handle the X button on the dashboard."""
        self._logout()


# ══════════════════════════════════════════════════════════════
#  ENTRY POINT
# ══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    app = SecureLoginSystem()
