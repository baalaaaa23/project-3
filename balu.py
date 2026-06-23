"""
============================================================
  Brute Force Login Simulator
  Educational Cybersecurity Tool
  For learning purposes ONLY — does not attack real systems.
============================================================
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import threading
import time
import logging
from datetime import datetime

# ── Logging setup ─────────────────────────────────────────
LOG_FILE = "attack_log.txt"
logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

# ── Colour palette (dark mode) ────────────────────────────
BG        = "#1e1e2e"
BG2       = "#2a2a3d"
BG3       = "#313145"
ACCENT    = "#7c6af7"
SUCCESS   = "#50fa7b"
DANGER    = "#ff5555"
WARNING   = "#ffb86c"
FG        = "#cdd6f4"
FG2       = "#a6adc8"
FONT_MAIN = ("Segoe UI", 10)
FONT_HEAD = ("Segoe UI", 11, "bold")
FONT_MONO = ("Consolas", 9)


class BruteForceSimulator:
    """
    Main application class.
    Encapsulates the GUI, the simulated login system,
    the brute-force engine, and all helper utilities.
    """

    # ── Dummy credentials ─────────────────────────────────
    # FIX: updated to correct credentials (balu / 12345678)
    VALID_USERNAME = "balu"
    VALID_PASSWORD = "12345678"
    MAX_ATTEMPTS   = 5          # lockout threshold

    # ── Internal wordlist ─────────────────────────────────
    # FIX: added "12345678" so the simulation can actually crack the target password
    WORDLIST = [
        "password", "123456", "admin", "welcome",
        "qwerty", "letmein", "admin123", "123456789",
        "password1", "iloveyou", "sunshine", "monkey",
        "dragon", "master", "abc123", "passw0rd",
        "login", "hello", "12345678", "test",
    ]

    def __init__(self, root: tk.Tk):
        """Initialise window, state variables, and build the UI."""
        self.root = root
        self.root.title("Brute Force Login Simulator")
        self.root.geometry("950x780")
        self.root.minsize(900, 720)
        self.root.configure(bg=BG)

        # ── State ──────────────────────────────────────────
        self.running        = False   # simulation active?
        self.locked         = False   # account locked?
        self.fail_count     = 0       # consecutive failures
        self.total_attempts = 0
        self.success_count  = 0
        self.fail_total     = 0
        self.start_time     = None
        self._sim_thread    = None
        # FIX: structured log records used by the dashboard log table
        self._login_records: list = []

        # ── Build UI sections ──────────────────────────────
        self._build_header()
        self._build_main_area()
        self._build_status_bar()

        # ── ttk dark style ─────────────────────────────────
        self._apply_style()

    # ═══════════════════════════════════════════════════════
    #  UI BUILDERS
    # ═══════════════════════════════════════════════════════

    def _apply_style(self):
        """Configure ttk widgets to match the dark theme."""
        s = ttk.Style()
        s.theme_use("clam")
        s.configure("TFrame",       background=BG)
        s.configure("Card.TFrame",  background=BG2)
        s.configure("TLabel",       background=BG,  foreground=FG,  font=FONT_MAIN)
        s.configure("Head.TLabel",  background=BG2, foreground=FG,  font=FONT_HEAD)
        s.configure("Accent.TLabel",background=BG,  foreground=ACCENT, font=FONT_HEAD)
        s.configure("TEntry",       fieldbackground=BG3, foreground=FG,
                    insertcolor=FG, borderwidth=0)
        s.configure("TButton",      background=ACCENT, foreground="#ffffff",
                    font=FONT_HEAD, borderwidth=0, padding=6)
        s.map("TButton",
              background=[("active", "#9d8fff"), ("disabled", BG3)],
              foreground=[("disabled", FG2)])
        s.configure("Danger.TButton",  background=DANGER,  foreground="#ffffff", font=FONT_HEAD, padding=6)
        s.configure("Success.TButton", background=SUCCESS, foreground="#1e1e2e", font=FONT_HEAD, padding=6)
        s.configure("Warn.TButton",    background=WARNING, foreground="#1e1e2e", font=FONT_HEAD, padding=6)
        s.configure("TProgressbar",    troughcolor=BG3, background=ACCENT, thickness=14)

    def _build_header(self):
        """Top banner with title and educational subtitle."""
        hdr = tk.Frame(self.root, bg=BG2, height=64)
        hdr.pack(fill="x")
        tk.Label(hdr, text="🔐  Brute Force Login Simulator",
                 bg=BG2, fg=ACCENT, font=("Segoe UI", 16, "bold")).pack(side="left", padx=20, pady=12)
        tk.Label(hdr, text="Educational Cybersecurity Tool — For Learning Purposes Only",
                 bg=BG2, fg=FG2, font=("Segoe UI", 9, "italic")).pack(side="left", padx=4)

    def _build_main_area(self):
        """Two-column layout: left = controls, right = log."""
        container = ttk.Frame(self.root)
        container.pack(fill="both", expand=True, padx=12, pady=8)
        container.columnconfigure(0, weight=1)
        container.columnconfigure(1, weight=2)
        container.rowconfigure(0, weight=1)

        self._build_left_panel(container)
        self._build_right_panel(container)

    # ── LEFT PANEL ────────────────────────────────────────
    def _build_left_panel(self, parent):
        left = ttk.Frame(parent, style="Card.TFrame")
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 6))

        self._build_login_card(left)
        self._build_sim_controls(left)
        self._build_stats_panel(left)
        self._build_education_panel(left)

    def _build_login_card(self, parent):
        """Manual login form (username / password / Login button)."""
        card = tk.LabelFrame(parent, text="  🔑  Manual Login Test  ",
                             bg=BG2, fg=ACCENT, font=FONT_HEAD,
                             bd=1, relief="flat", labelanchor="n")
        card.pack(fill="x", padx=10, pady=(10, 6))

        # Username
        tk.Label(card, text="Username", bg=BG2, fg=FG2, font=FONT_MAIN).grid(
            row=0, column=0, sticky="w", padx=10, pady=(8, 2))
        self.entry_user = ttk.Entry(card, width=22)
        # FIX: removed hardcoded "admin" placeholder — field starts empty
        self.entry_user.grid(row=0, column=1, padx=10, pady=(8, 2), sticky="ew")

        # Password
        tk.Label(card, text="Password", bg=BG2, fg=FG2, font=FONT_MAIN).grid(
            row=1, column=0, sticky="w", padx=10, pady=2)
        self.entry_pass = ttk.Entry(card, width=22, show="*")
        self.entry_pass.grid(row=1, column=1, padx=10, pady=2, sticky="ew")

        # Login button
        ttk.Button(card, text="Login", command=self._manual_login).grid(
            row=2, column=0, columnspan=2, pady=10, ipadx=10)

        card.columnconfigure(1, weight=1)

    def _build_sim_controls(self, parent):
        """Simulation control buttons and progress widgets."""
        card = tk.LabelFrame(parent, text="  ⚙️  Simulation Controls  ",
                             bg=BG2, fg=ACCENT, font=FONT_HEAD,
                             bd=1, relief="flat", labelanchor="n")
        card.pack(fill="x", padx=10, pady=6)

        # Buttons row
        btn_frame = tk.Frame(card, bg=BG2)
        btn_frame.pack(fill="x", padx=8, pady=(8, 4))

        self.btn_start = ttk.Button(btn_frame, text="▶  Start", style="Success.TButton",
                                    command=self._start_simulation)
        self.btn_start.pack(side="left", expand=True, fill="x", padx=3)

        self.btn_stop = ttk.Button(btn_frame, text="■  Stop", style="Danger.TButton",
                                   command=self._stop_simulation, state="disabled")
        self.btn_stop.pack(side="left", expand=True, fill="x", padx=3)

        self.btn_reset = ttk.Button(btn_frame, text="↺  Reset", style="Warn.TButton",
                                    command=self._reset)
        self.btn_reset.pack(side="left", expand=True, fill="x", padx=3)

        # Progress bar
        self.progress_var = tk.DoubleVar(value=0)
        self.progress = ttk.Progressbar(card, variable=self.progress_var,
                                        maximum=len(self.WORDLIST), length=220)
        self.progress.pack(fill="x", padx=10, pady=4)

        # Info labels
        info = tk.Frame(card, bg=BG2)
        info.pack(fill="x", padx=10, pady=(2, 8))

        tk.Label(info, text="Attempts:", bg=BG2, fg=FG2, font=FONT_MAIN).grid(row=0, column=0, sticky="w")
        self.lbl_attempts = tk.Label(info, text="0", bg=BG2, fg=FG, font=FONT_MAIN)
        self.lbl_attempts.grid(row=0, column=1, sticky="w", padx=6)

        tk.Label(info, text="Elapsed:", bg=BG2, fg=FG2, font=FONT_MAIN).grid(row=0, column=2, sticky="w", padx=(12, 0))
        self.lbl_elapsed = tk.Label(info, text="0.00 s", bg=BG2, fg=FG, font=FONT_MAIN)
        self.lbl_elapsed.grid(row=0, column=3, sticky="w", padx=6)

        self.lbl_status = tk.Label(card, text="Status: Idle", bg=BG2, fg=WARNING, font=FONT_HEAD)
        self.lbl_status.pack(pady=(0, 8))

    def _build_stats_panel(self, parent):
        """Statistics panel: total / success / failed / time."""
        card = tk.LabelFrame(parent, text="  📊  Statistics  ",
                             bg=BG2, fg=ACCENT, font=FONT_HEAD,
                             bd=1, relief="flat", labelanchor="n")
        card.pack(fill="x", padx=10, pady=6)

        stats_grid = tk.Frame(card, bg=BG2)
        stats_grid.pack(fill="x", padx=10, pady=8)

        labels = ["Total Attempts", "Successful", "Failed", "Time Taken"]
        self.stat_vars = {}
        defaults = ["0", "0", "0", "—"]

        for i, (lbl, val) in enumerate(zip(labels, defaults)):
            col = (i % 2) * 2
            row = i // 2
            tk.Label(stats_grid, text=lbl + ":", bg=BG2, fg=FG2, font=FONT_MAIN).grid(
                row=row, column=col, sticky="w", padx=4, pady=3)
            var = tk.StringVar(value=val)
            self.stat_vars[lbl] = var
            tk.Label(stats_grid, textvariable=var, bg=BG2, fg=ACCENT, font=FONT_HEAD).grid(
                row=row, column=col + 1, sticky="w", padx=(2, 16), pady=3)

    def _build_education_panel(self, parent):
        """Educational tips about brute force and defence."""
        card = tk.LabelFrame(parent, text="  📚  Security Education  ",
                             bg=BG2, fg=ACCENT, font=FONT_HEAD,
                             bd=1, relief="flat", labelanchor="n")
        card.pack(fill="both", expand=True, padx=10, pady=(6, 10))

        tips = (
            "⚠  Brute force attacks try every possible\n"
            "    password until one succeeds.\n\n"
            "🔴  Weak passwords (e.g. 'admin123') are\n"
            "    cracked in seconds.\n\n"
            "🟢  Strong passwords use 12+ chars, upper &\n"
            "    lowercase, numbers, and symbols.\n\n"
            "🔒  Account lockout stops attacks by blocking\n"
            "    the account after N failed attempts.\n\n"
            "🛡  Always enable MFA (Multi-Factor Auth)\n"
            "    as an additional defence layer."
        )
        tk.Label(card, text=tips, bg=BG2, fg=FG2, font=("Segoe UI", 9),
                 justify="left", wraplength=260).pack(padx=10, pady=8, anchor="w")

    # ── RIGHT PANEL ───────────────────────────────────────
    def _build_right_panel(self, parent):
        right = ttk.Frame(parent, style="Card.TFrame")
        right.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        right.rowconfigure(1, weight=1)
        right.columnconfigure(0, weight=1)

        # Title row
        title_row = tk.Frame(right, bg=BG2)
        title_row.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 4))
        tk.Label(title_row, text="📋  Activity Log", bg=BG2, fg=ACCENT, font=FONT_HEAD).pack(side="left")

        # Action buttons
        btn_row = tk.Frame(title_row, bg=BG2)
        btn_row.pack(side="right")
        ttk.Button(btn_row, text="Clear Log",  command=self._clear_log).pack(side="left", padx=3)
        ttk.Button(btn_row, text="Export Log", command=self._export_log).pack(side="left", padx=3)

        # Scrollable text area
        self.log_box = scrolledtext.ScrolledText(
            right, bg=BG3, fg=FG, insertbackground=FG,
            font=FONT_MONO, wrap="word", state="disabled",
            relief="flat", borderwidth=0,
        )
        self.log_box.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))

        # Colour tags
        self.log_box.tag_config("success", foreground=SUCCESS)
        self.log_box.tag_config("fail",    foreground=DANGER)
        self.log_box.tag_config("warn",    foreground=WARNING)
        self.log_box.tag_config("info",    foreground=ACCENT)
        self.log_box.tag_config("dim",     foreground=FG2)

    def _build_status_bar(self):
        """Bottom status bar."""
        bar = tk.Frame(self.root, bg=BG3, height=24)
        bar.pack(fill="x", side="bottom")
        self.lbl_lockout = tk.Label(bar, text="🔓 Account: Active",
                                    bg=BG3, fg=SUCCESS, font=("Segoe UI", 9))
        self.lbl_lockout.pack(side="left", padx=12, pady=2)
        tk.Label(bar, text="Educational use only — does not attack real systems",
                 bg=BG3, fg=FG2, font=("Segoe UI", 9, "italic")).pack(side="right", padx=12)

    # ═══════════════════════════════════════════════════════
    #  LOG HELPERS
    # ═══════════════════════════════════════════════════════

    def _log(self, message: str, tag: str = "dim"):
        """Append a timestamped line to the GUI log and the log file."""
        ts = datetime.now().strftime("%H:%M:%S")
        line = f"[{ts}]  {message}\n"

        self.log_box.config(state="normal")
        self.log_box.insert("end", line, tag)
        self.log_box.see("end")
        self.log_box.config(state="disabled")

        # Write to file (strip colour tags)
        logging.info(message)

    def _clear_log(self):
        """Clear the GUI log box."""
        self.log_box.config(state="normal")
        self.log_box.delete("1.0", "end")
        self.log_box.config(state="disabled")
        self._log("Log cleared.", "info")

    def _export_log(self):
        """Save current log box content to a user-chosen file."""
        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            initialfile="exported_log.txt",
            title="Export Log As",
        )
        if not path:
            return
        try:
            content = self.log_box.get("1.0", "end")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(content)
            messagebox.showinfo("Export", f"Log exported to:\n{path}")
        except Exception as exc:
            messagebox.showerror("Export Error", str(exc))

    # ═══════════════════════════════════════════════════════
    #  SIMULATED LOGIN SYSTEM
    # ═══════════════════════════════════════════════════════

    def _attempt_login(self, username: str, password: str) -> str:
        """
        Simulate a login check.
        Returns:
            'locked'  — account is locked out
            'success' — credentials correct
            'fail'    — wrong credentials
        """
        if self.locked:
            return "locked"

        if username == self.VALID_USERNAME and password == self.VALID_PASSWORD:
            self.fail_count = 0
            return "success"

        self.fail_count += 1
        if self.fail_count >= self.MAX_ATTEMPTS:
            self.locked = True
        return "fail"

    # ═══════════════════════════════════════════════════════
    #  MANUAL LOGIN
    # ═══════════════════════════════════════════════════════

    def _manual_login(self):
        """
        Handle the manual login button click.
        FIX: credentials updated to balu/12345678.
        FIX: success now opens the dashboard window instead of a plain messagebox.
        FIX: every attempt is recorded in self._login_records for the log table.
        FIX: .strip() is applied to both fields before comparison.
        """
        # FIX: strip() prevents hidden whitespace from causing false failures
        username = self.entry_user.get().strip()
        password = self.entry_pass.get().strip()

        if not username or not password:
            messagebox.showwarning("Input Error", "Please enter both username and password.")
            return

        result = self._attempt_login(username, password)
        self.total_attempts += 1
        ts = datetime.now()

        if result == "locked":
            self._set_status("Account Locked!", DANGER)
            self._log(f"Manual login blocked — account locked. User: {username}", "warn")
            self._update_lockout_label(locked=True)
            self._save_record(username, "LOCKED", ts)
            messagebox.showerror("Locked", "Account is locked after too many failed attempts.")

        elif result == "success":
            self.success_count += 1
            self._set_status("Login Successful!", SUCCESS)
            self._log(f"Manual login SUCCESS — User: {username}", "success")
            self._save_record(username, "SUCCESS", ts)
            # FIX: open dashboard on successful login
            self.root.after(400, self._open_dashboard)

        else:
            self.fail_total += 1
            remaining = self.MAX_ATTEMPTS - self.fail_count
            self._set_status(f"Login Failed  ({remaining} attempts left)", DANGER)
            self._log(
                f"Manual login FAILED — User: {username} | "
                f"Fails: {self.fail_count}/{self.MAX_ATTEMPTS}", "fail"
            )
            self._save_record(username, "FAILED", ts)
            if self.locked:
                self._update_lockout_label(locked=True)
                messagebox.showerror("Locked", "Account locked after too many failures!")

        self._refresh_stats()

    def _save_record(self, username: str, status: str, ts: datetime):
        """
        Save a structured login record to self._login_records list and log file.
        Used by both manual login and simulation engine.
        """
        record = {
            "username": username,
            "status":   status,
            "date":     ts.strftime("%Y-%m-%d"),
            "time":     ts.strftime("%H:%M:%S"),
        }
        self._login_records.append(record)
        logging.info(f"User='{username}' | Status={status}")

    # ═══════════════════════════════════════════════════════
    #  SIMULATION ENGINE
    # ═══════════════════════════════════════════════════════

    def _start_simulation(self):
        """Validate state and launch the brute-force thread."""
        if self.running:
            return

        username = self.entry_user.get().strip()
        if not username:
            messagebox.showwarning("Input Error", "Please enter a username to simulate against.")
            return

        if self.locked:
            messagebox.showerror("Locked", "Account is locked. Reset first before simulating.")
            return

        self.running = True
        self.start_time = time.time()
        self.btn_start.config(state="disabled")
        self.btn_stop.config(state="normal")
        self._set_status("Simulating brute force…", WARNING)
        self._log(f"=== Simulation started — targeting username: '{username}' ===", "info")
        self._log(f"Wordlist size: {len(self.WORDLIST)} passwords", "dim")

        # Run in background thread to keep GUI responsive
        self._sim_thread = threading.Thread(
            target=self._run_simulation,
            args=(username,),
            daemon=True,
        )
        self._sim_thread.start()
        self._tick_timer()   # start elapsed-time updater

    def _run_simulation(self, username: str):
        """
        Core brute-force loop (runs in worker thread).
        Iterates the wordlist, attempts each password,
        updates GUI via root.after() (thread-safe).
        """
        total = len(self.WORDLIST)

        for index, password in enumerate(self.WORDLIST):
            if not self.running:
                self.root.after(0, self._log, "⏹  Simulation stopped by user.", "warn")
                break

            # Simulate network/processing delay
            time.sleep(0.35)

            result = self._attempt_login(username, password)
            self.total_attempts += 1
            attempt_num = index + 1
            ts = datetime.now()

            # Save every simulation attempt to the structured log
            self.root.after(
                0, self._save_record, username,
                "SUCCESS" if result == "success" else
                "LOCKED"  if result == "locked"  else "FAILED",
                ts,
            )

            # Schedule GUI updates on the main thread
            self.root.after(0, self._update_attempt_ui,
                            attempt_num, total, password, result)

            if result == "success":
                elapsed = time.time() - self.start_time
                self.success_count += 1
                self.root.after(0, self._on_success, password, elapsed)
                self.running = False
                return

            if result == "locked":
                self.root.after(0, self._on_lockout)
                self.running = False
                return

            self.fail_total += 1

        # Exhausted wordlist without success
        if self.running:
            self.running = False
            self.root.after(0, self._on_exhausted)

    def _update_attempt_ui(self, attempt_num: int, total: int,
                           password: str, result: str):
        """Update progress bar, counters, and log for each attempt."""
        self.progress_var.set(attempt_num)
        self.lbl_attempts.config(text=str(self.total_attempts))

        if result == "success":
            tag = "success"
            icon = "✅"
        elif result == "locked":
            tag = "warn"
            icon = "🔒"
        else:
            tag = "fail"
            icon = "❌"

        self._log(
            f"Attempt {attempt_num:>3}/{total}  |  password: '{password:<15}'  {icon}  {result.upper()}",
            tag,
        )
        self._refresh_stats()
        self._update_lockout_label(locked=self.locked)

    def _tick_timer(self):
        """Refresh the elapsed-time label every 200 ms while running."""
        if self.running and self.start_time:
            elapsed = time.time() - self.start_time
            self.lbl_elapsed.config(text=f"{elapsed:.2f} s")
            self.root.after(200, self._tick_timer)

    # ── Outcome handlers ──────────────────────────────────

    def _on_success(self, password: str, elapsed: float):
        """Called when the correct password is found."""
        self._set_status(f"✅  Password FOUND: '{password}'", SUCCESS)
        self._log(f"{'='*50}", "success")
        self._log(f"  SUCCESS — Password cracked: '{password}'", "success")
        self._log(f"  Total attempts: {self.total_attempts} | Time: {elapsed:.2f}s", "success")
        self._log(f"{'='*50}", "success")
        self.stat_vars["Time Taken"].set(f"{elapsed:.2f}s")
        self._finish_simulation()
        messagebox.showinfo(
            "Password Found!",
            f"Password cracked: '{password}'\n"
            f"Attempts: {self.total_attempts}\n"
            f"Time: {elapsed:.2f} seconds\n\n"
            "⚠  This shows why weak passwords are dangerous!\n"
            "✅  Use strong, unique passwords + MFA.",
        )

    def _on_lockout(self):
        """Called when the account becomes locked during simulation."""
        self._set_status("🔒  Account Locked — simulation halted", DANGER)
        self._log("Account locked after too many failures. Simulation stopped.", "warn")
        self._log("This demonstrates how account lockout protects against brute force.", "info")
        self._update_lockout_label(locked=True)
        self._finish_simulation()
        messagebox.showwarning(
            "Account Locked",
            f"Account locked after {self.MAX_ATTEMPTS} failed attempts.\n\n"
            "🛡  Account lockout is an effective defence against brute force attacks!",
        )

    def _on_exhausted(self):
        """Called when the entire wordlist is tried without success."""
        elapsed = time.time() - self.start_time if self.start_time else 0
        self._set_status("Wordlist exhausted — password not found", FG2)
        self._log("Wordlist exhausted. Password not in wordlist.", "warn")
        self.stat_vars["Time Taken"].set(f"{elapsed:.2f}s")
        self._finish_simulation()

    def _finish_simulation(self):
        """Restore button states after simulation ends."""
        self.running = False
        self.btn_start.config(state="normal")
        self.btn_stop.config(state="disabled")
        self._refresh_stats()

    def _stop_simulation(self):
        """Signal the worker thread to stop after the current attempt."""
        if self.running:
            self.running = False
            self._set_status("Stopping…", WARNING)
            self.btn_stop.config(state="disabled")

    def _reset(self):
        """Reset all state back to initial values."""
        # Stop any running simulation first
        self.running = False

        self.locked         = False
        self.fail_count     = 0
        self.total_attempts = 0
        self.success_count  = 0
        self.fail_total     = 0
        self.start_time     = None
        # FIX: clear structured log records on reset
        self._login_records.clear()

        self.progress_var.set(0)
        self.lbl_attempts.config(text="0")
        self.lbl_elapsed.config(text="0.00 s")
        self._set_status("Status: Idle", WARNING)
        self._update_lockout_label(locked=False)
        self.btn_start.config(state="normal")
        self.btn_stop.config(state="disabled")
        self._refresh_stats(reset=True)
        self._log("─── System reset ───────────────────────────────", "info")

    # ═══════════════════════════════════════════════════════
    #  UI UPDATE HELPERS
    # ═══════════════════════════════════════════════════════

    def _set_status(self, text: str, colour: str = FG):
        """Update the status label text and colour."""
        self.lbl_status.config(text=f"Status: {text}", fg=colour)

    def _update_lockout_label(self, locked: bool):
        """Update the bottom-bar lockout indicator."""
        if locked:
            self.lbl_lockout.config(text="🔒 Account: LOCKED", fg=DANGER)
        else:
            self.lbl_lockout.config(text="🔓 Account: Active", fg=SUCCESS)

    def _refresh_stats(self, reset: bool = False):
        """Sync the statistics panel with current counters."""
        if reset:
            self.stat_vars["Total Attempts"].set("0")
            self.stat_vars["Successful"].set("0")
            self.stat_vars["Failed"].set("0")
            self.stat_vars["Time Taken"].set("—")
        else:
            self.stat_vars["Total Attempts"].set(str(self.total_attempts))
            self.stat_vars["Successful"].set(str(self.success_count))
            self.stat_vars["Failed"].set(str(self.fail_total))
            if self.start_time:
                elapsed = time.time() - self.start_time
                self.stat_vars["Time Taken"].set(f"{elapsed:.2f}s")

    # ═══════════════════════════════════════════════════════
    #  DASHBOARD  (opened on successful manual login)
    # ═══════════════════════════════════════════════════════

    def _open_dashboard(self):
        """
        Hide the main simulator window and open a professional
        dashboard showing login statistics and the activity log.
        FIX: dashboard is built fresh each time so stat labels and
             the treeview always exist before data is populated.
        """
        self.root.withdraw()

        self.dash = tk.Toplevel(self.root)
        self.dash.title("Dashboard — Brute Force Login Simulator")
        self.dash.geometry("1050x660")
        self.dash.minsize(900, 580)
        self.dash.configure(bg=BG)
        self.dash.protocol("WM_DELETE_WINDOW", self._dash_logout)

        # ── centre on screen ──────────────────────────────
        self.dash.update_idletasks()
        sw = self.dash.winfo_screenwidth()
        sh = self.dash.winfo_screenheight()
        x  = (sw - 1050) // 2
        y  = (sh - 660)  // 2
        self.dash.geometry(f"1050x660+{x}+{y}")

        self.dash.columnconfigure(1, weight=1)
        self.dash.rowconfigure(0, weight=1)

        self._build_dash_sidebar()
        self._build_dash_content()

    def _build_dash_sidebar(self):
        """Left sidebar with logo and nav links."""
        sb = tk.Frame(self.dash, bg=BG2, width=190)
        sb.grid(row=0, column=0, sticky="ns")
        sb.grid_propagate(False)

        tk.Label(sb, text="🔐", font=("Segoe UI Emoji", 38),
                 bg=BG2, fg=ACCENT).pack(pady=(26, 2))
        tk.Label(sb, text="BRUTE FORCE", font=("Segoe UI", 10, "bold"),
                 bg=BG2, fg=FG).pack()
        tk.Label(sb, text="SIMULATOR", font=("Segoe UI", 8),
                 bg=BG2, fg=FG2).pack(pady=(0, 22))

        tk.Frame(sb, bg=BG3, height=1).pack(fill="x", padx=14)

        nav = [("🏠", "Dashboard"), ("📊", "Statistics"),
               ("📋", "Activity Log"), ("📚", "Education")]
        for icon, label in nav:
            f = tk.Frame(sb,
                         bg=ACCENT if label == "Dashboard" else BG2,
                         cursor="hand2")
            f.pack(fill="x", pady=1)
            tk.Label(f, text=f"  {icon}  {label}", font=FONT_MAIN,
                     bg=f["bg"], fg=FG, anchor="w").pack(
                fill="x", padx=8, pady=9)

        tk.Frame(sb, bg=BG2).pack(fill="both", expand=True)
        tk.Frame(sb, bg=BG3, height=1).pack(fill="x", padx=14)

        u = tk.Frame(sb, bg=BG2)
        u.pack(fill="x", padx=10, pady=12)
        tk.Label(u, text="👤", font=("Segoe UI Emoji", 18),
                 bg=BG2, fg=ACCENT).pack(side="left")
        tk.Label(u, text=f"  Balu\n  Administrator",
                 font=("Segoe UI", 9), bg=BG2, fg=FG2,
                 justify="left").pack(side="left")

    def _build_dash_content(self):
        """Right-hand content area: header, stat cards, log table."""
        content = tk.Frame(self.dash, bg=BG)
        content.grid(row=0, column=1, sticky="nsew")
        content.columnconfigure(0, weight=1)
        content.rowconfigure(2, weight=1)

        # ── Header ────────────────────────────────────────
        hdr = tk.Frame(content, bg=BG3, height=66)
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.grid_propagate(False)

        tk.Label(hdr, text="Welcome, Balu  👋",
                 font=("Segoe UI", 15, "bold"),
                 bg=BG3, fg=FG).pack(side="left", padx=20, pady=16)

        tk.Button(
            hdr, text="⏻  Logout", font=FONT_HEAD,
            bg=DANGER, fg="#fff", relief="flat",
            activebackground="#cc3344", cursor="hand2", padx=14,
            command=self._dash_logout,
        ).pack(side="right", padx=16, pady=14)

        self._dash_clock = tk.Label(hdr, text="", font=FONT_MAIN,
                                    bg=BG3, fg=FG2)
        self._dash_clock.pack(side="right", padx=10)
        self._tick_dash_clock()

        # ── Stat cards ────────────────────────────────────
        cards_row = tk.Frame(content, bg=BG)
        cards_row.grid(row=1, column=0, sticky="ew", padx=18, pady=14)
        cards_row.columnconfigure((0, 1, 2), weight=1)

        # FIX: store label references BEFORE populating data
        self._dash_stat = {}
        card_defs = [
            ("🔢", "Total Attempts",    BG2,           "#1a73e8", "total"),
            ("✅", "Successful Logins", "#0d2137",     SUCCESS,   "success"),
            ("❌", "Failed Logins",     "#2d0f1f",     DANGER,    "fail"),
        ]
        for col, (icon, title, bg, colour, key) in enumerate(card_defs):
            c = tk.Frame(cards_row, bg=bg,
                         highlightbackground=colour, highlightthickness=1)
            c.grid(row=0, column=col, sticky="ew", padx=7, pady=2)
            tk.Label(c, text=icon, font=("Segoe UI Emoji", 26),
                     bg=bg, fg=colour).pack(pady=(14, 2))
            tk.Label(c, text=title, font=("Segoe UI", 9, "bold"),
                     bg=bg, fg=FG2).pack()
            lbl = tk.Label(c, text="0", font=("Segoe UI", 30, "bold"),
                           bg=bg, fg=colour)
            lbl.pack(pady=(2, 14))
            self._dash_stat[key] = lbl

        # ── Activity log panel ────────────────────────────
        log_panel = tk.Frame(content, bg=BG)
        log_panel.grid(row=2, column=0, sticky="nsew", padx=18, pady=(0, 14))
        log_panel.columnconfigure(0, weight=1)
        log_panel.rowconfigure(1, weight=1)

        log_hdr = tk.Frame(log_panel, bg=BG2,
                           highlightbackground=BG3, highlightthickness=1)
        log_hdr.grid(row=0, column=0, sticky="ew")
        tk.Label(log_hdr, text="📋  Activity Log",
                 font=FONT_HEAD, bg=BG2, fg=FG).pack(
            side="left", padx=12, pady=9)
        tk.Label(log_hdr, text="All login attempts — username · status · date · time",
                 font=("Segoe UI", 9), bg=BG2, fg=FG2).pack(
            side="left", padx=4)

        tree_wrap = tk.Frame(log_panel, bg=BG3)
        tree_wrap.grid(row=1, column=0, sticky="nsew")
        tree_wrap.columnconfigure(0, weight=1)
        tree_wrap.rowconfigure(0, weight=1)

        s = ttk.Style()
        s.configure("Dash.Treeview",
                    background=BG3, foreground=FG,
                    fieldbackground=BG3, rowheight=24,
                    font=FONT_MONO, borderwidth=0)
        s.configure("Dash.Treeview.Heading",
                    background=BG2, foreground=FG2,
                    font=("Segoe UI", 9, "bold"), relief="flat")
        s.map("Dash.Treeview",
              background=[("selected", "#533483")])

        cols = ("#", "Username", "Status", "Date", "Time")
        self._dash_tree = ttk.Treeview(
            tree_wrap, columns=cols, show="headings",
            selectmode="browse", style="Dash.Treeview",
        )
        widths  = [38, 150, 120, 118, 108]
        anchors = ["center", "w", "center", "center", "center"]
        for col, w, a in zip(cols, widths, anchors):
            self._dash_tree.heading(col, text=col)
            self._dash_tree.column(col, width=w, anchor=a, minwidth=w)

        self._dash_tree.tag_configure("s_row", foreground=SUCCESS)
        self._dash_tree.tag_configure("f_row", foreground=DANGER)
        self._dash_tree.tag_configure("even",  background=BG2)
        self._dash_tree.tag_configure("odd",   background=BG3)

        vsb = ttk.Scrollbar(tree_wrap, orient="vertical",
                            command=self._dash_tree.yview)
        self._dash_tree.configure(yscrollcommand=vsb.set)
        self._dash_tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")

        # FIX: populate AFTER both stat labels and tree exist
        self._dash_refresh()

    def _dash_refresh(self):
        """Push current counters and log records into the dashboard widgets."""
        # Stat cards
        self._dash_stat["total"].config(text=str(self.total_attempts))
        self._dash_stat["success"].config(text=str(self.success_count))
        self._dash_stat["fail"].config(text=str(self.fail_total))

        # Log table — rebuild from records list
        for row in self._dash_tree.get_children():
            self._dash_tree.delete(row)

        for i, rec in enumerate(self._login_records, start=1):
            tag_s = "s_row" if rec["status"] == "SUCCESS" else "f_row"
            tag_p = "even"  if i % 2 == 0               else "odd"
            icon  = "✅" if rec["status"] == "SUCCESS"   else (
                    "🔒" if rec["status"] == "LOCKED"    else "❌")
            self._dash_tree.insert(
                "", "end",
                values=(i, rec["username"],
                        f"{icon}  {rec['status']}",
                        rec["date"], rec["time"]),
                tags=(tag_s, tag_p),
            )
        kids = self._dash_tree.get_children()
        if kids:
            self._dash_tree.see(kids[-1])

    def _tick_dash_clock(self):
        """Live clock on the dashboard header, updated every second."""
        if self.dash.winfo_exists():
            now = datetime.now().strftime("📅  %d %b %Y   🕐  %H:%M:%S")
            self._dash_clock.config(text=now)
            self.dash.after(1000, self._tick_dash_clock)

    def _dash_logout(self):
        """Return to the simulator window from the dashboard."""
        if messagebox.askyesno("Logout", "Return to the simulator?",
                               parent=self.dash):
            self.dash.destroy()
            self.root.deiconify()


# ═══════════════════════════════════════════════════════════
#  ENTRY POINT
# ═══════════════════════════════════════════════════════════

def main():
    root = tk.Tk()
    app = BruteForceSimulator(root)  # noqa: F841
    root.mainloop()


if __name__ == "__main__":
    main()
