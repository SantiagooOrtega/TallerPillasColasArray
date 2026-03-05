import tkinter as tk
from tkinter import messagebox
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
import random
import platform


@dataclass
class Flight:
    flight_id: str
    origin: str
    destination: str
    aircraft_type: str
    fuel_level: int
    priority: str
    timestamp: str = field(default_factory=lambda: datetime.now().strftime("%H:%M:%S"))

    def __str__(self):
        return f"{self.flight_id}  {self.origin}→{self.destination}  {self.aircraft_type}  Fuel:{self.fuel_level}%"


@dataclass
class LandingStep:
    step_number: int
    description: str
    completed_at: str = field(default_factory=lambda: datetime.now().strftime("%H:%M:%S"))

    def __str__(self):
        return f"[{self.completed_at}]  Step {self.step_number}: {self.description}"


@dataclass
class IncidentLog:
    severity: str
    message: str
    flight_id: str
    timestamp: str = field(default_factory=lambda: datetime.now().strftime("%H:%M:%S"))

    def __str__(self):
        return f"[{self.severity}]  {self.timestamp}  {self.flight_id}: {self.message}"


class FlightQueue:

    def __init__(self):
        self._data: list[Flight] = []

    def enqueue(self, flight: Flight):
        if flight.priority == "EMERGENCY":
            self._data.insert(0, flight)
        elif flight.priority == "URGENT":
            insert_at = len(self._data)
            for i, f in enumerate(self._data):
                if f.priority == "NORMAL":
                    insert_at = i
                    break
            self._data.insert(insert_at, flight)
        else:
            self._data.append(flight)

    def dequeue(self) -> Optional[Flight]:
        return None if self.is_empty() else self._data.pop(0)

    def peek(self) -> Optional[Flight]:
        return self._data[0] if self._data else None

    def is_empty(self) -> bool:
        return len(self._data) == 0

    def size(self) -> int:
        return len(self._data)

    def all_flights(self) -> list[Flight]:
        return list(self._data)


class LandingProcedureStack:

    STEPS = [
        "Establish radio contact with tower",
        "Reduce altitude to 3,000 ft",
        "Deploy landing gear",
        "Align with runway ILS signal",
        "Reduce speed to approach velocity",
        "Touch down on runway",
        "Apply reverse thrust & brakes",
        "Clear runway — taxi to gate",
    ]

    def __init__(self):
        self._stack: list[LandingStep] = []
        self._index: int = 0

    def push(self) -> Optional[LandingStep]:
        if self._index >= len(self.STEPS):
            return None
        step = LandingStep(self._index + 1, self.STEPS[self._index])
        self._stack.append(step)
        self._index += 1
        return step

    def pop(self) -> Optional[LandingStep]:
        if self.is_empty():
            return None
        step = self._stack.pop()
        self._index -= 1
        return step

    def is_empty(self) -> bool:
        return len(self._stack) == 0

    def is_complete(self) -> bool:
        return self._index >= len(self.STEPS)

    def all_steps(self) -> list[LandingStep]:
        return list(self._stack)

    def reset(self):
        self._stack.clear()
        self._index = 0

    def size(self) -> int:
        return len(self._stack)

    def progress(self) -> float:
        return self._index / len(self.STEPS)

    def next_step_name(self) -> str:
        if self._index >= len(self.STEPS):
            return "Complete"
        return self.STEPS[self._index]


class IncidentArray:

    def __init__(self, capacity: int = 10):
        self._capacity = capacity
        self._data: list[Optional[IncidentLog]] = [None] * capacity
        self._head = 0
        self._count = 0

    def add(self, incident: IncidentLog):
        write_at = (self._head + self._count) % self._capacity
        if self._count < self._capacity:
            self._data[write_at] = incident
            self._count += 1
        else:
            self._data[self._head] = incident
            self._head = (self._head + 1) % self._capacity

    def get(self, index: int) -> Optional[IncidentLog]:
        if index < 0 or index >= self._count:
            raise IndexError(f"Index {index} out of range")
        return self._data[(self._head + index) % self._capacity]

    def all_entries(self) -> list[IncidentLog]:
        return [self.get(i) for i in range(self._count)]

    def is_full(self) -> bool:
        return self._count == self._capacity

    def size(self) -> int:
        return self._count

    def capacity(self) -> int:
        return self._capacity


class AirTrafficController:

    def __init__(self):
        self.queue = FlightQueue()
        self.stack = LandingProcedureStack()
        self.log = IncidentArray(capacity=10)
        self.active_flight: Optional[Flight] = None
        self.runway_busy = False
        self.total_landed = 0
        self.total_aborted = 0
        self.total_emergencies = 0

    def request_landing(self, flight: Flight) -> tuple:
        self.queue.enqueue(flight)
        self.log.add(IncidentLog("INFO", "Landing requested", flight.flight_id))
        return ("INFO", f"Flight {flight.flight_id} queued at position {self.queue.size()}")

    def clear_next_flight(self) -> tuple:
        if self.runway_busy:
            return ("WARN", "Runway occupied — finish current landing first.")
        flight = self.queue.dequeue()
        if flight is None:
            return ("WARN", "Queue is empty.")
        self.active_flight = flight
        self.runway_busy = True
        self.stack.reset()
        self.log.add(IncidentLog("INFO", "Runway clearance granted", flight.flight_id))
        return ("OK", f"Clearance granted to {flight.flight_id}. Begin procedure.")

    def execute_next_step(self) -> tuple:
        if not self.runway_busy or self.active_flight is None:
            return ("WARN", "No active landing in progress.")
        if self.stack.is_complete():
            msg = f"{self.active_flight.flight_id} landed successfully!"
            self.log.add(IncidentLog("INFO", "Landing complete", self.active_flight.flight_id))
            self.active_flight = None
            self.runway_busy = False
            self.total_landed += 1
            return ("OK", msg)
        step = self.stack.push()
        return ("STEP", str(step))

    def rollback_last_step(self) -> tuple:
        if self.stack.is_empty():
            return ("WARN", "No steps to roll back.")
        step = self.stack.pop()
        flight_id = self.active_flight.flight_id if self.active_flight else "N/A"
        self.log.add(IncidentLog("WARNING", f"Rolled back: {step.description}", flight_id))
        return ("WARN", f"Rolled back: {step.description}")

    def declare_emergency(self) -> tuple:
        if not self.active_flight:
            return ("WARN", "No active flight.")
        self.active_flight.priority = "EMERGENCY"
        self.total_emergencies += 1
        self.log.add(IncidentLog("CRITICAL", "EMERGENCY DECLARED", self.active_flight.flight_id))
        return ("CRIT", f"EMERGENCY declared for {self.active_flight.flight_id}!")

    def abort_landing(self) -> tuple:
        if not self.active_flight:
            return ("WARN", "No active landing.")
        flight_id = self.active_flight.flight_id
        steps_undone = 0
        while not self.stack.is_empty():
            self.stack.pop()
            steps_undone += 1
        self.log.add(IncidentLog("CRITICAL", f"Aborted ({steps_undone} steps undone)", flight_id))
        self.active_flight.priority = "URGENT"
        self.queue.enqueue(self.active_flight)
        self.active_flight = None
        self.runway_busy = False
        self.total_aborted += 1
        return ("CRIT", f"Landing aborted for {flight_id}. Re-queued as URGENT.")


ORIGINS      = ["JFK", "LAX", "ORD", "DFW", "ATL", "MIA", "SEA", "BOS", "DEN", "SFO"]
DESTINATIONS = ["MCO", "LGA", "EWR", "PHX", "CLT", "LAS", "IAH", "MSP", "DTW", "PHL"]
TYPES        = ["Boeing 737", "Airbus A320", "Boeing 787", "Embraer E190", "Airbus A380"]

PRIO_COLOR   = {"NORMAL": "#2dc653", "URGENT": "#f4a261", "EMERGENCY": "#e63946"}
SEV_COLOR    = {"INFO": "#00b4d8", "WARNING": "#f4a261", "CRITICAL": "#e63946"}
STATUS_COLOR = {"INFO": "#00b4d8", "OK": "#2dc653", "WARN": "#f4a261", "CRIT": "#e63946", "STEP": "#ffd166"}

BG     = "#1a1a2e"
PANEL  = "#16213e"
CARD   = "#0f3460"
INPUT  = "#0d1b2a"
BORDER = "#1b4965"
TEXT   = "#eaeaea"
DIM    = "#778da9"
GREEN  = "#2dc653"
ORANGE = "#f4a261"
RED    = "#e63946"
ACCENT = "#e94560"
CYAN   = "#00b4d8"
YELLOW = "#ffd166"

F      = ("Courier", 10)
FB     = ("Courier", 10, "bold")
FH     = ("Courier", 15, "bold")
FSM    = ("Courier", 9)
FXS    = ("Courier", 8)
FLG    = ("Courier", 13, "bold")


class App(tk.Tk):

    def __init__(self):
        super().__init__()
        self.ctrl = AirTrafficController()
        self.title("Air Traffic Control System  |  MCO Airport")
        self.configure(bg=BG)
        self.minsize(1100, 760)
        if platform.system() == "Darwin":
            self.tk.call("tk", "scaling", 1.3)
        self._build()
        self._refresh()
        self._tick()

    def _btn(self, parent, text, cmd, color, w=None, h=None):
        kw = {}
        if w:
            kw["width"] = w
        b = tk.Button(parent, text=text, command=cmd, font=FB,
                      bg=color, fg=TEXT, activebackground=color,
                      activeforeground=TEXT, relief="flat", bd=0,
                      padx=12, pady=8, cursor="hand2",
                      highlightthickness=0, **kw)
        b.bind("<Enter>", lambda e: b.config(bg=self._lighten(color)))
        b.bind("<Leave>", lambda e: b.config(bg=color))
        return b

    def _lighten(self, hex_color):
        r = min(255, int(hex_color[1:3], 16) + 25)
        g = min(255, int(hex_color[3:5], 16) + 25)
        b = min(255, int(hex_color[5:7], 16) + 25)
        return f"#{r:02x}{g:02x}{b:02x}"

    def _lbl(self, parent, text, fg=TEXT, font=None, bg=PANEL, **kw):
        return tk.Label(parent, text=text, fg=fg, bg=bg, font=font or F, **kw)

    def _card(self, parent, title):
        outer = tk.Frame(parent, bg=BORDER)
        outer.pack(fill="both", expand=True, pady=5)
        hdr = tk.Frame(outer, bg=CARD, pady=7)
        hdr.pack(fill="x")
        tk.Label(hdr, text=f"  {title}", font=FB, fg=ACCENT, bg=CARD, anchor="w").pack(fill="x")
        inner = tk.Frame(outer, bg=PANEL, padx=12, pady=10)
        inner.pack(fill="both", expand=True)
        return inner

    def _listbox(self, parent, height, font=F, fg=TEXT):
        frame = tk.Frame(parent, bg=INPUT, highlightthickness=1, highlightbackground=BORDER)
        frame.pack(fill="both", expand=True)
        sb = tk.Scrollbar(frame, orient="vertical", bg=PANEL, troughcolor=INPUT, width=10)
        sb.pack(side="right", fill="y")
        lb = tk.Listbox(frame, font=font, bg=INPUT, fg=fg,
                        selectbackground=CARD, selectforeground=TEXT,
                        relief="flat", bd=0, highlightthickness=0,
                        activestyle="none", height=height, yscrollcommand=sb.set)
        lb.pack(side="left", fill="both", expand=True)
        sb.config(command=lb.yview)
        return lb

    def _dropdown(self, parent, var, values, width):
        frame = tk.Frame(parent, bg=INPUT, highlightthickness=1, highlightbackground=BORDER)
        entry = tk.Entry(frame, textvariable=var, font=F, bg=INPUT, fg=TEXT,
                         relief="flat", highlightthickness=0, width=width,
                         state="readonly", readonlybackground=INPUT,
                         insertbackground=CYAN)
        entry.pack(side="left", padx=6, pady=3)
        arrow = tk.Label(frame, text="▾", fg=DIM, bg=INPUT, font=F, cursor="hand2")
        arrow.pack(side="right", padx=4)

        def open_menu(e=None):
            win = tk.Toplevel(self)
            win.overrideredirect(True)
            win.configure(bg=BORDER)
            wx = entry.winfo_rootx()
            wy = entry.winfo_rooty() + entry.winfo_height() + 2
            win.geometry(f"+{wx}+{wy}")
            lb = tk.Listbox(win, font=F, bg=INPUT, fg=TEXT,
                             selectbackground=CARD, selectforeground=TEXT,
                             relief="flat", bd=0, highlightthickness=0,
                             activestyle="none", height=min(len(values), 8),
                             width=width + 2)
            lb.pack(padx=1, pady=1)
            for v in values:
                lb.insert(tk.END, f"  {v}")

            def pick(e=None):
                if lb.curselection():
                    var.set(lb.get(lb.curselection()[0]).strip())
                win.destroy()

            lb.bind("<ButtonRelease-1>", pick)
            win.bind("<FocusOut>", lambda e: win.destroy())
            lb.focus_set()

        entry.bind("<Button-1>", open_menu)
        arrow.bind("<Button-1>", open_menu)
        return frame

    def _progress_bar(self, parent, var):
        canvas = tk.Canvas(parent, height=20, bg=PANEL, highlightthickness=0)
        canvas.pack(fill="x", pady=(0, 4))

        def draw(v=None):
            canvas.delete("all")
            w = canvas.winfo_width() or 400
            canvas.create_rectangle(0, 0, w, 20, fill=INPUT, outline=BORDER)
            val = var.get()
            if val > 0:
                fw = int(w * val / 100)
                color = GREEN if val < 50 else (ORANGE if val < 85 else RED)
                canvas.create_rectangle(1, 1, fw, 19, fill=color, outline="")
            canvas.create_text(w // 2, 10, text=f"{int(val)}%",
                                fill=TEXT, font=FSM)

        var.trace_add("write", lambda *a: draw())
        canvas.bind("<Configure>", lambda e: draw())
        return canvas

    def _build(self):
        self._build_topbar()
        self._build_statsbar()

        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=12, pady=6)

        left = tk.Frame(body, bg=BG)
        left.pack(side="left", fill="both", expand=True, padx=(0, 5))
        right = tk.Frame(body, bg=BG)
        right.pack(side="right", fill="both", expand=True, padx=(5, 0))

        self._build_form(left)
        self._build_queue(left)
        self._build_runway(right)
        self._build_log(right)
        self._build_statusbar()

    def _build_topbar(self):
        bar = tk.Frame(self, bg=PANEL, pady=10)
        bar.pack(fill="x")
        lf = tk.Frame(bar, bg=PANEL)
        lf.pack(side="left", padx=16)
        tk.Label(lf, text="✈  AIR TRAFFIC CONTROL SYSTEM", font=FH, fg=ACCENT, bg=PANEL).pack(anchor="w")
        tk.Label(lf, text="Orlando International Airport  —  MCO Tower", font=FXS, fg=DIM, bg=PANEL).pack(anchor="w")
        rf = tk.Frame(bar, bg=PANEL)
        rf.pack(side="right", padx=16)
        self.clock_lbl = tk.Label(rf, text="", font=FLG, fg=CYAN, bg=PANEL)
        self.clock_lbl.pack(anchor="e")
        tk.Label(rf, text="LOCAL TIME", font=FXS, fg=DIM, bg=PANEL).pack(anchor="e")

    def _build_statsbar(self):
        bar = tk.Frame(self, bg=CARD, pady=6)
        bar.pack(fill="x", padx=12, pady=(4, 0))
        self._stat_refs = {}
        stats = [
            ("IN QUEUE",    lambda: str(self.ctrl.queue.size()),            CYAN),
            ("LANDED",      lambda: str(self.ctrl.total_landed),             GREEN),
            ("ABORTED",     lambda: str(self.ctrl.total_aborted),            ORANGE),
            ("EMERGENCIES", lambda: str(self.ctrl.total_emergencies),        RED),
            ("RUNWAY",      lambda: "BUSY" if self.ctrl.runway_busy else "CLEAR",
             lambda: RED if self.ctrl.runway_busy else GREEN),
        ]
        for i, (key, fn, color) in enumerate(stats):
            if i > 0:
                tk.Frame(bar, bg=BORDER, width=1).pack(side="left", fill="y", pady=2)
            col = tk.Frame(bar, bg=CARD, padx=22)
            col.pack(side="left", expand=True)
            lbl = tk.Label(col, text=fn(), font=FLG,
                           fg=color() if callable(color) else color, bg=CARD)
            lbl.pack()
            tk.Label(col, text=key, font=FXS, fg=DIM, bg=CARD).pack()
            self._stat_refs[key] = (lbl, fn, color)

    def _build_statusbar(self):
        bar = tk.Frame(self, bg=CARD, pady=5)
        bar.pack(fill="x", side="bottom")
        self.status_lbl = tk.Label(bar, text="  System ready.", font=FB,
                                    fg=CYAN, bg=CARD, anchor="w")
        self.status_lbl.pack(side="left", padx=12)
        tk.Label(bar, text="Queue [FIFO]  ·  Stack [LIFO]  ·  Fixed Array  |  OOP Python",
                 font=FXS, fg=DIM, bg=CARD).pack(side="right", padx=12)

    def _build_form(self, parent):
        sec = self._card(parent, "🛫  REQUEST LANDING  [Queue — Enqueue]")

        r1 = tk.Frame(sec, bg=PANEL); r1.pack(fill="x", pady=3)
        self._lbl(r1, "Flight ID:", font=FB, width=10, anchor="w").pack(side="left")
        self.entry_id = tk.Entry(r1, font=F, bg=INPUT, fg=TEXT,
                                  insertbackground=CYAN, relief="flat",
                                  highlightthickness=1, highlightbackground=BORDER,
                                  highlightcolor=CYAN, width=10)
        self.entry_id.pack(side="left", padx=(4, 16), ipady=3)
        self.entry_id.insert(0, "AA101")
        self._lbl(r1, "Origin:", font=FB, width=8, anchor="w").pack(side="left")
        self.origin_var = tk.StringVar(value="JFK")
        self._dropdown(r1, self.origin_var, ORIGINS, 7).pack(side="left", padx=4)
        self._lbl(r1, "→", fg=DIM, width=2).pack(side="left")
        self.dest_var = tk.StringVar(value="MCO")
        self._dropdown(r1, self.dest_var, DESTINATIONS, 7).pack(side="left", padx=4)

        r2 = tk.Frame(sec, bg=PANEL); r2.pack(fill="x", pady=3)
        self._lbl(r2, "Aircraft:", font=FB, width=10, anchor="w").pack(side="left")
        self.aircraft_var = tk.StringVar(value="Boeing 737")
        self._dropdown(r2, self.aircraft_var, TYPES, 15).pack(side="left", padx=(4, 16))
        self._lbl(r2, "Fuel:", font=FB, width=6).pack(side="left")
        self.fuel_var = tk.IntVar(value=75)
        self.fuel_lbl = tk.Label(r2, text="75%", font=FB, fg=GREEN, bg=PANEL, width=4)
        self.fuel_lbl.pack(side="left")
        tk.Scale(r2, from_=5, to=100, orient="horizontal", variable=self.fuel_var,
                 bg=PANEL, fg=TEXT, troughcolor=INPUT, highlightthickness=0,
                 activebackground=CYAN, length=150, showvalue=False,
                 command=self._on_fuel).pack(side="left", padx=4)

        r3 = tk.Frame(sec, bg=PANEL); r3.pack(fill="x", pady=5)
        self._lbl(r3, "Priority:", font=FB, width=10, anchor="w").pack(side="left")
        self.prio_var = tk.StringVar(value="NORMAL")
        for label, color in [("NORMAL", GREEN), ("URGENT", ORANGE), ("EMERGENCY", RED)]:
            tk.Radiobutton(r3, text=label, variable=self.prio_var, value=label,
                           fg=color, bg=PANEL, selectcolor=INPUT,
                           activebackground=PANEL, activeforeground=color,
                           font=FB).pack(side="left", padx=12)

        r4 = tk.Frame(sec, bg=PANEL); r4.pack(fill="x", pady=(10, 2))
        self._btn(r4, "➕  Enqueue Flight", self._on_request, "#0d6e5e").pack(side="left", padx=(0, 10))
        self._btn(r4, "🎲  Random Flight",  self._on_random,  "#1a3a6e").pack(side="left")

    def _build_queue(self, parent):
        sec = self._card(parent, "📋  LANDING QUEUE  [FIFO — First In First Out]")
        info = tk.Frame(sec, bg=PANEL); info.pack(fill="x", pady=(0, 6))
        self.queue_count_lbl = self._lbl(info, "0 flights waiting", fg=DIM, font=FSM)
        self.queue_count_lbl.pack(side="left")
        self.next_lbl = self._lbl(info, "", fg=CYAN, font=FSM)
        self.next_lbl.pack(side="right")
        self.queue_lb = self._listbox(sec, height=6)
        tk.Frame(sec, bg=PANEL, height=6).pack()
        self._btn(sec, "✅  Grant Runway Clearance  (Dequeue)", self._on_clearance, "#0d3d6e").pack(fill="x")

    def _build_runway(self, parent):
        sec = self._card(parent, "🛬  RUNWAY / LANDING PROCEDURE  [Stack — LIFO]")

        top = tk.Frame(sec, bg=PANEL); top.pack(fill="x", pady=(0, 4))
        self.runway_lbl = tk.Label(top, text="⬤  RUNWAY CLEAR", font=FB, fg=GREEN, bg=PANEL)
        self.runway_lbl.pack(side="left")
        self.active_lbl = tk.Label(top, text="", font=FSM, fg=ORANGE, bg=PANEL)
        self.active_lbl.pack(side="left", padx=10)

        prog_row = tk.Frame(sec, bg=PANEL); prog_row.pack(fill="x")
        self._lbl(prog_row, "Landing progress:", fg=DIM, font=FSM).pack(side="left")
        self.step_lbl = tk.Label(prog_row, text="0 / 8 steps", font=FSM, fg=DIM, bg=PANEL)
        self.step_lbl.pack(side="right")

        self.progress_var = tk.DoubleVar(value=0)
        self._progress_bar(sec, self.progress_var)

        next_row = tk.Frame(sec, bg=PANEL); next_row.pack(fill="x", pady=(0, 6))
        self._lbl(next_row, "Next:", fg=DIM, font=FSM).pack(side="left")
        self.next_step_lbl = tk.Label(next_row, text="—", font=FSM, fg=YELLOW, bg=PANEL)
        self.next_step_lbl.pack(side="left", padx=6)

        self.steps_lb = self._listbox(sec, height=7, font=FSM, fg=GREEN)
        tk.Frame(sec, bg=PANEL, height=6).pack()

        r1 = tk.Frame(sec, bg=PANEL); r1.pack(fill="x", pady=(0, 4))
        self._btn(r1, "▶  Next Step (Push)", self._on_next_step, "#1a5c2e").pack(side="left", fill="x", expand=True, padx=(0, 5))
        self._btn(r1, "↩  Rollback (Pop)",   self._on_rollback,  "#6b3a0a").pack(side="left", fill="x", expand=True)

        r2 = tk.Frame(sec, bg=PANEL); r2.pack(fill="x")
        self._btn(r2, "🚨  Declare Emergency", self._on_emergency, "#7a1a1a").pack(side="left", fill="x", expand=True, padx=(0, 5))
        self._btn(r2, "🔴  Abort Landing",     self._on_abort,     "#4a0a5c").pack(side="left", fill="x", expand=True)

    def _build_log(self, parent):
        sec = self._card(parent, "📁  INCIDENT LOG  [Fixed Array — 10 slots]")
        top = tk.Frame(sec, bg=PANEL); top.pack(fill="x", pady=(0, 4))
        self._lbl(top, "Newest first  ·  Overwrites oldest when full", fg=DIM, font=FXS).pack(side="left")
        self.cap_lbl = tk.Label(top, text="", font=FXS, fg=DIM, bg=PANEL)
        self.cap_lbl.pack(side="right")
        self.log_lb = self._listbox(sec, height=9, font=FSM, fg="#aabbcc")

    def _on_fuel(self, val):
        v = int(float(val))
        color = GREEN if v > 50 else (ORANGE if v > 20 else RED)
        self.fuel_lbl.config(text=f"{v}%", fg=color)

    def _set_status(self, level, msg):
        self.status_lbl.config(text=f"  {msg}", fg=STATUS_COLOR.get(level, CYAN))

    def _on_request(self):
        fid = self.entry_id.get().strip().upper()
        if not fid:
            messagebox.showwarning("Input Error", "Flight ID cannot be empty.")
            return
        flight = Flight(fid, self.origin_var.get(), self.dest_var.get(),
                        self.aircraft_var.get(), self.fuel_var.get(), self.prio_var.get())
        self._set_status(*self.ctrl.request_landing(flight))
        self._refresh()

    def _on_random(self):
        flight = Flight(
            flight_id=f"{random.choice(['AA','DL','UA','SW','BA','LH'])}{random.randint(100,999)}",
            origin=random.choice(ORIGINS),
            destination=random.choice(DESTINATIONS),
            aircraft_type=random.choice(TYPES),
            fuel_level=random.randint(10, 100),
            priority=random.choices(["NORMAL","URGENT","EMERGENCY"], weights=[70,20,10])[0],
        )
        self._set_status(*self.ctrl.request_landing(flight))
        self._refresh()

    def _on_clearance(self):
        self._set_status(*self.ctrl.clear_next_flight())
        self._refresh()

    def _on_next_step(self):
        self._set_status(*self.ctrl.execute_next_step())
        self._refresh()

    def _on_rollback(self):
        self._set_status(*self.ctrl.rollback_last_step())
        self._refresh()

    def _on_emergency(self):
        self._set_status(*self.ctrl.declare_emergency())
        self._refresh()

    def _on_abort(self):
        if not messagebox.askyesno("Abort Landing", "Abort current landing and re-queue as URGENT?"):
            return
        self._set_status(*self.ctrl.abort_landing())
        self._refresh()

    def _refresh(self):
        self._refresh_stats()
        self._refresh_queue()
        self._refresh_stack()
        self._refresh_log()

    def _refresh_stats(self):
        for key, (lbl, fn, color) in self._stat_refs.items():
            lbl.config(text=fn(), fg=color() if callable(color) else color)

    def _refresh_queue(self):
        self.queue_lb.delete(0, tk.END)
        flights = self.ctrl.queue.all_flights()
        for i, f in enumerate(flights):
            icon = "●" if f.priority == "EMERGENCY" else ("▲" if f.priority == "URGENT" else " ")
            self.queue_lb.insert(tk.END, f"  {icon} {i+1}.  {f}")
            self.queue_lb.itemconfig(i, fg=PRIO_COLOR.get(f.priority, TEXT))
        n = len(flights)
        self.queue_count_lbl.config(text=f"{n} flight{'s' if n != 1 else ''} waiting")
        nxt = self.ctrl.queue.peek()
        self.next_lbl.config(text=f"Next: {nxt.flight_id}" if nxt else "")

    def _refresh_stack(self):
        af = self.ctrl.active_flight
        if af:
            self.runway_lbl.config(text="⬤  RUNWAY BUSY", fg=RED)
            self.active_lbl.config(text=f"{af.flight_id}  ·  {af.aircraft_type}  ·  [{af.priority}]  ·  Fuel:{af.fuel_level}%")
        else:
            self.runway_lbl.config(text="⬤  RUNWAY CLEAR", fg=GREEN)
            self.active_lbl.config(text="")

        steps = self.ctrl.stack.all_steps()
        done = len(steps)
        total = len(LandingProcedureStack.STEPS)
        self.progress_var.set(self.ctrl.stack.progress() * 100)
        self.step_lbl.config(text=f"{done} / {total} steps")
        self.next_step_lbl.config(text=self.ctrl.stack.next_step_name() if af else "—")

        self.steps_lb.delete(0, tk.END)
        for i, step in enumerate(steps):
            self.steps_lb.insert(tk.END, f"  ✔  {step}")
            self.steps_lb.itemconfig(i, fg=ORANGE if i == len(steps) - 1 else GREEN)

        if self.ctrl.stack.is_complete() and af:
            self.steps_lb.insert(tk.END, "  🛬  All steps complete — confirm landing")
            self.steps_lb.itemconfig(tk.END, fg=CYAN)

    def _refresh_log(self):
        self.log_lb.delete(0, tk.END)
        for entry in reversed(self.ctrl.log.all_entries()):
            self.log_lb.insert(tk.END, f"  {entry}")
            self.log_lb.itemconfig(0, fg=SEV_COLOR.get(entry.severity, DIM))
        arr = self.ctrl.log
        suffix = "  ⚠ FULL" if arr.is_full() else ""
        self.cap_lbl.config(text=f"Slots: {arr.size()} / {arr.capacity()}{suffix}")

    def _tick(self):
        self.clock_lbl.config(text=datetime.now().strftime("%H:%M:%S"))
        self.after(1000, self._tick)


if __name__ == "__main__":
    app = App()
    app.mainloop()
