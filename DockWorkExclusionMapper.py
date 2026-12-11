import tkinter as tk


# Preset equipment items with their canvas bounding boxes
EQUIPMENT = [
    {"name": "Crane",          "ex": 80,  "ey": 60,  "ew": 120, "eh": 100, "color": "#3B82F6"},
    {"name": "Forklift",       "ex": 260, "ey": 80,  "ew": 100, "eh": 80,  "color": "#F59E0B"},
    {"name": "Container Stack","ex": 150, "ey": 220, "ew": 140, "eh": 90,  "color": "#8B5CF6"},
]

EXCLUSION_PAD = 30  # pixels of keep-clear margin around each equipment


class DockWorkExclusionMapper(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Dock Work Exclusion Mapper [Python Tkinter]")
        self.geometry("840x520")
        self.configure(bg="#F0F4F8")
        self.resizable(False, False)

        # Which equipment items are active (shown with exclusion zone)
        self.active = {eq["name"]: tk.BooleanVar(value=True) for eq in EQUIPMENT}
        # Worker marker position (None = not placed)
        self.worker_pos = None

        self._build_ui()
        self._redraw_canvas()

    # ── UI Layout ────────────────────────────────────────────────────────────

    def _build_ui(self):
        header = tk.Frame(self, bg="#F0F4F8")
        header.pack(fill=tk.X, padx=24, pady=(20, 10))

        tk.Label(header, text="Dock Work Exclusion Mapper Lab",
                 font=("Segoe UI", 16, "bold"), fg="#1E293B", bg="#F0F4F8").pack(anchor="w")
        tk.Label(header,
                 text="Toggle equipment zones, then click the map to place a worker and check safety.",
                 font=("Segoe UI", 10), fg="#64748B", bg="#F0F4F8").pack(anchor="w")

        workspace = tk.Frame(self, bg="#F0F4F8")
        workspace.pack(fill=tk.BOTH, expand=True, padx=24, pady=(0, 10))

        # ── Canvas container ─────────────────────────────────────────────────
        container = tk.Frame(workspace, bg="white", relief=tk.SOLID, bd=1)
        container.pack(side=tk.LEFT, padx=(0, 16), pady=10)

        self.canvas = tk.Canvas(container, width=440, height=360,
                                bg="#F8FAFC", highlightthickness=0, cursor="crosshair")
        self.canvas.pack(padx=12, pady=12)
        self.canvas.bind("<Button-1>", self._on_canvas_click)

        # ── Right panel ──────────────────────────────────────────────────────
        right_panel = tk.Frame(workspace, bg="white", relief=tk.SOLID, bd=1, width=300)
        right_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, pady=10)
        right_panel.pack_propagate(False)

        tk.Label(right_panel, text="Equipment Zones",
                 font=("Segoe UI", 11, "bold"), fg="#1E293B", bg="white").pack(anchor="w", padx=16, pady=(16, 6))

        # Checkboxes for each equipment
        for eq in EQUIPMENT:
            row = tk.Frame(right_panel, bg="white")
            row.pack(fill=tk.X, padx=16, pady=2)
            dot = tk.Label(row, text="■", fg=eq["color"], bg="white", font=("Segoe UI", 12))
            dot.pack(side=tk.LEFT)
            tk.Checkbutton(
                row, text=f'  {eq["name"]}',
                variable=self.active[eq["name"]],
                command=self._redraw_canvas,
                bg="white", font=("Segoe UI", 9),
                activebackground="white"
            ).pack(side=tk.LEFT)

        tk.Frame(right_panel, bg="#E5E7EB", height=1).pack(fill=tk.X, padx=16, pady=12)

        tk.Label(right_panel, text="Instructions",
                 font=("Segoe UI", 9, "bold"), fg="#475569", bg="white").pack(anchor="w", padx=16)
        tk.Label(right_panel,
                 text="• Check/uncheck equipment to show\n  keep-clear zones\n"
                      "• Click on the map to place a\n  worker (green dot)\n"
                      "• Status shows zone compliance",
                 font=("Segoe UI", 8), fg="#64748B", bg="white",
                 justify="left").pack(anchor="w", padx=16, pady=(4, 12))

        tk.Frame(right_panel, bg="#E5E7EB", height=1).pack(fill=tk.X, padx=16, pady=(0, 8))

        self.status_lbl = tk.Label(
            right_panel, text="Status: Place a worker on the map.",
            font=("Segoe UI", 9, "bold"), fg="#3B82F6", bg="white",
            wraplength=260, justify="left"
        )
        self.status_lbl.pack(anchor="w", padx=16, pady=4)

        tk.Button(right_panel, text="Clear Worker Marker",
                  command=self._clear_worker,
                  bg="#EF4444", fg="white", font=("Segoe UI", 9, "bold"),
                  relief=tk.FLAT, padx=10, pady=5, cursor="hand2").pack(anchor="w", padx=16, pady=(8, 4))

        tk.Button(right_panel, text="Reset All Zones",
                  command=self._reset_all,
                  bg="#64748B", fg="white", font=("Segoe UI", 9, "bold"),
                  relief=tk.FLAT, padx=10, pady=5, cursor="hand2").pack(anchor="w", padx=16, pady=4)

    # ── Interactions ─────────────────────────────────────────────────────────

    def _on_canvas_click(self, event):
        """Place a worker marker and check if it's inside any exclusion zone."""
        self.worker_pos = (event.x, event.y)
        self._redraw_canvas()

    def _clear_worker(self):
        self.worker_pos = None
        self.status_lbl.config(
            text="Status: Worker marker cleared.", fg="#3B82F6")
        self._redraw_canvas()

    def _reset_all(self):
        for var in self.active.values():
            var.set(True)
        self.worker_pos = None
        self.status_lbl.config(
            text="Status: All zones restored. Place a worker on the map.", fg="#3B82F6")
        self._redraw_canvas()

    # ── Canvas Drawing ───────────────────────────────────────────────────────

    def _redraw_canvas(self):
        c = self.canvas
        c.delete("all")

        # Dock floor grid hint
        for x in range(0, 441, 40):
            c.create_line(x, 0, x, 360, fill="#E5E7EB", width=1)
        for y in range(0, 361, 40):
            c.create_line(0, y, 440, y, fill="#E5E7EB", width=1)

        violated_zones = []

        for eq in EQUIPMENT:
            if not self.active[eq["name"]].get():
                continue

            ex, ey, ew, eh = eq["ex"], eq["ey"], eq["ew"], eq["eh"]
            pad = EXCLUSION_PAD

            # Exclusion zone (padded rectangle, dashed red)
            c.create_rectangle(
                ex - pad, ey - pad, ex + ew + pad, ey + eh + pad,
                fill="#FEE2E2", outline="#EF4444", width=2, dash=(6, 4)
            )

            # Equipment block
            c.create_rectangle(ex, ey, ex + ew, ey + eh,
                                fill=eq["color"], outline="", )
            c.create_text(ex + ew // 2, ey + eh // 2,
                          text=eq["name"], font=("Segoe UI", 9, "bold"), fill="white")

            # Check worker violation
            if self.worker_pos:
                wx, wy = self.worker_pos
                if (ex - pad <= wx <= ex + ew + pad and
                        ey - pad <= wy <= ey + eh + pad):
                    violated_zones.append(eq["name"])

        # "Keep-Clear" legend label at bottom of canvas
        c.create_text(220, 345, text="⬛ Equipment   ░ Keep-Clear Exclusion Zone",
                      font=("Segoe UI", 8), fill="#64748B")

        # Draw worker marker
        if self.worker_pos:
            wx, wy = self.worker_pos
            color = "#EF4444" if violated_zones else "#10B981"
            c.create_oval(wx - 10, wy - 10, wx + 10, wy + 10,
                          fill=color, outline="white", width=2)
            c.create_text(wx, wy - 18, text="Worker",
                          font=("Segoe UI", 8, "bold"), fill=color)

            # Update status
            if violated_zones:
                zones_str = ", ".join(violated_zones)
                self.status_lbl.config(
                    text=f"⚠️ VIOLATION! Worker inside exclusion zone of:\n{zones_str}",
                    fg="#EF4444"
                )
            else:
                self.status_lbl.config(
                    text="✅ Worker is outside all exclusion zones.\nArea is safe.",
                    fg="#10B981"
                )
        elif not self.worker_pos:
            # Only reset status text if it still says "Place a worker"
            pass  # Status already set by _clear_worker / _reset_all or initial


if __name__ == "__main__":
    DockWorkExclusionMapper().mainloop()
