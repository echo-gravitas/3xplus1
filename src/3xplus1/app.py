"""Simple Tkinter UI to visualise the Collatz (3x+1) sequence."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import List


def collatz_sequence(start: int) -> List[int]:
    """Return the Collatz sequence starting at ``start`` until it reaches 1."""
    if start <= 0:
        raise ValueError("start must be a positive integer")

    sequence: List[int] = [start]
    value = start

    while value != 1:
        value = value // 2 if value % 2 == 0 else 3 * value + 1
        sequence.append(value)

    return sequence


class CollatzApp:
    """Tiny GUI wrapper to input a number and draw its Collatz sequence."""

    _MARGIN = 24

    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title("Collatz Visualiser")
        self.root.minsize(720, 480)
        self.root.configure(bg="#0b1224")

        self.sequence: List[int] = []
        self.zoom_x = 1.0
        self.zoom_y = 1.0
        self.pan_x = 0.0
        self.pan_y = 0.0
        self._drag_start: tuple[float, float] | None = None
        self._calc_job: str | None = None
        self.delay_var = tk.DoubleVar(value=250)
        self._build_ui()

    def _build_ui(self) -> None:
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "TFrame",
            background="#0b1224",
        )
        style.configure(
            "TLabel",
            background="#0b1224",
            foreground="#e2e8f0",
            font=("Helvetica", 11),
        )
        style.configure(
            "TEntry",
            fieldbackground="#0f172a",
            foreground="#e2e8f0",
            insertcolor="#7dd3fc",
            font=("Helvetica", 11),
        )
        style.configure(
            "Accent.TButton",
            background="#14b8a6",
            foreground="#0b1224",
            font=("Helvetica", 11, "bold"),
            padding=10,
        )
        style.map(
            "Accent.TButton",
            background=[("active", "#0ea5e9")],
        )
        style.configure(
            "TScale",
            background="#0b1224",
        )

        frame = ttk.Frame(self.root, padding=16)
        frame.pack(fill="x")

        ttk.Label(frame, text="Gib eine Zahl ein:").pack(side="left")

        self.input_var = tk.StringVar(value="11")
        entry = ttk.Entry(frame, textvariable=self.input_var, width=12)
        entry.pack(side="left", padx=(8, 8))
        entry.bind("<Return>", self._on_calculate)

        ttk.Button(
            frame,
            text="Visualisieren",
            style="Accent.TButton",
            command=self._on_calculate,
        ).pack(side="left")

        self.status_var = tk.StringVar(value="Warte auf eine Zahl …")
        ttk.Label(frame, textvariable=self.status_var).pack(side="left", padx=(12, 0))

        speed_frame = ttk.Frame(self.root, padding=(16, 0, 16, 8))
        speed_frame.pack(fill="x")
        ttk.Label(speed_frame, text="Pause zwischen Schritten:").pack(side="left")
        self.delay_label = ttk.Label(speed_frame, text="250 ms")
        self.delay_label.pack(side="right")
        delay_scale = ttk.Scale(
            speed_frame,
            from_=0,
            to=1000,
            variable=self.delay_var,
            command=self._on_delay_change,
        )
        delay_scale.pack(fill="x", padx=(12, 12))

        self.canvas = tk.Canvas(
            self.root,
            bg="#0f172a",
            highlightthickness=0,
        )
        self.canvas.pack(fill="both", expand=True, padx=16, pady=(0, 16))

        self.canvas.bind("<ButtonPress-1>", self._on_drag_start)
        self.canvas.bind("<B1-Motion>", self._on_drag_move)
        self.canvas.bind("<ButtonRelease-1>", self._on_drag_end)
        self.canvas.bind("<MouseWheel>", self._on_zoom)  # Windows/macOS
        self.canvas.bind("<Button-4>", self._on_zoom)  # Linux scroll up
        self.canvas.bind("<Button-5>", self._on_zoom)  # Linux scroll down

        self.root.bind("<Configure>", self._on_resize)
        self._draw_chart()

    def _on_resize(self, event: tk.Event) -> None:
        # Only redraw if the canvas was resized.
        if event.widget is self.canvas and self.sequence:
            self._draw_chart()

    def _on_calculate(self, event: tk.Event | None = None) -> None:
        text = self.input_var.get().strip()
        try:
            start = int(text)
        except ValueError:
            self.status_var.set("Bitte eine gültige ganze Zahl eingeben.")
            return

        if start <= 0:
            self.status_var.set("Die Zahl muss positiv sein.")
            return

        self._cancel_animation()
        self.sequence = [start]
        self.zoom_x = 1.0
        self.zoom_y = 1.0
        self.pan_x = 0.0
        self.pan_y = 0.0
        self._animate_sequence()

    def _on_drag_start(self, event: tk.Event) -> None:
        self._drag_start = (event.x, event.y)

    def _on_drag_move(self, event: tk.Event) -> None:
        if self._drag_start is None:
            return
        dx = event.x - self._drag_start[0]
        dy = event.y - self._drag_start[1]
        self.pan_x += dx
        self.pan_y += dy
        self._drag_start = (event.x, event.y)
        self._draw_chart()

    def _on_drag_end(self, event: tk.Event) -> None:
        self._drag_start = None

    def _on_zoom(self, event: tk.Event) -> None:
        # Normalise scroll direction across platforms.
        delta = 0
        if event.num == 4:
            delta = 120
        elif event.num == 5:
            delta = -120
        else:
            delta = event.delta

        if delta == 0:
            return

        factor = 1.1 if delta > 0 else 1 / 1.1

        zoom_x = self.zoom_x
        zoom_y = self.zoom_y

        # Modifier: Shift => only X, Ctrl => only Y, none => both.
        shift_pressed = bool(event.state & 0x0001)
        ctrl_pressed = bool(event.state & 0x0004)
        if shift_pressed and not ctrl_pressed:
            zoom_x = max(0.3, min(12.0, zoom_x * factor))
        elif ctrl_pressed and not shift_pressed:
            zoom_y = max(0.3, min(12.0, zoom_y * factor))
        else:
            zoom_x = max(0.3, min(12.0, zoom_x * factor))
            zoom_y = max(0.3, min(12.0, zoom_y * factor))

        if abs(zoom_x - self.zoom_x) < 1e-3 and abs(zoom_y - self.zoom_y) < 1e-3:
            return

        # Keep the point under the cursor stable while zooming.
        canvas = self.canvas
        canvas.update_idletasks()
        width = max(canvas.winfo_width(), 200)
        height = max(canvas.winfo_height(), 200)
        margin = self._MARGIN

        mouse_x, mouse_y = event.x, event.y
        base_dx = (mouse_x - margin - self.pan_x) / max(self.zoom_x, 1e-9)
        base_dy = (height - margin - mouse_y + self.pan_y) / max(self.zoom_y, 1e-9)

        self.zoom_x = zoom_x
        self.zoom_y = zoom_y
        self.pan_x = mouse_x - margin - base_dx * self.zoom_x
        self.pan_y = mouse_y - (height - margin) + base_dy * self.zoom_y

        self._draw_chart()

    def _on_delay_change(self, *_: object) -> None:
        self.delay_label.configure(text=f"{int(self.delay_var.get()):d} ms")

    def _cancel_animation(self) -> None:
        if self._calc_job is not None:
            self.root.after_cancel(self._calc_job)
            self._calc_job = None

    def _append_and_continue(self, next_value: int) -> None:
        self.sequence.append(next_value)
        self._animate_sequence()

    def _animate_sequence(self) -> None:
        steps = len(self.sequence) - 1
        peak = max(self.sequence)
        current = self.sequence[-1]
        self.status_var.set(
            f"Schritt: {steps} | Aktuell: {current} | Maximum: {peak} | Länge: {len(self.sequence)}"
        )
        self._draw_chart()

        if current == 1:
            self._calc_job = None
            self.status_var.set(
                f"Fertig. Schritte: {steps} | Maximum: {peak} | Länge: {len(self.sequence)} | Scroll: Zoom | Shift+Scroll: X-Zoom | Ctrl+Scroll: Y-Zoom"
            )
            return

        next_value = current // 2 if current % 2 == 0 else 3 * current + 1
        delay_ms = max(0, int(self.delay_var.get()))
        self._calc_job = self.root.after(
            delay_ms,
            self._append_and_continue,
            next_value,
        )

    def _draw_chart(self) -> None:
        canvas = self.canvas
        canvas.delete("all")

        canvas.update_idletasks()  # Ensure width/height are up to date.
        width = max(canvas.winfo_width(), 200)
        height = max(canvas.winfo_height(), 200)
        margin = self._MARGIN

        if not self.sequence:
            canvas.create_text(
                width / 2,
                height / 2,
                text="Gib eine positive Zahl ein und drücke Enter.",
                fill="#94a3b8",
                font=("Helvetica", 12),
            )
            return

        max_val = max(self.sequence)
        usable_height = max(1, height - 2 * margin)
        y_scale = usable_height / max(max_val, 1)

        # Draw axes.
        canvas.create_line(
            margin,
            height - margin,
            width - margin,
            height - margin,
            fill="#1f2937",
            width=2,
        )
        canvas.create_line(
            margin,
            margin,
            margin,
            height - margin,
            fill="#1f2937",
            width=2,
        )

        # Grid lines for a bit of visual guidance.
        for i in range(5):
            y = margin + i * (usable_height / 4)
            canvas.create_line(
                margin,
                y,
                width - margin,
                y,
                fill="#111827",
                dash=(2, 4),
            )

        num_points = len(self.sequence)
        x_span = max(1, width - 2 * margin)
        x_step = x_span / max(1, num_points - 1)

        points: list[float] = []
        for i, value in enumerate(self.sequence):
            base_x = margin + i * x_step if num_points > 1 else width / 2
            base_y = height - margin - value * y_scale
            x = margin + (base_x - margin) * self.zoom_x + self.pan_x
            y = height - margin - (height - margin - base_y) * self.zoom_y + self.pan_y
            points.extend([x, y])

        if len(points) >= 4:
            canvas.create_line(
                *points,
                fill="#7dd3fc",
                width=3,
                smooth=True,
            )

        # Mark points and show their numeric values.
        for (x, y), value in zip(zip(points[::2], points[1::2]), self.sequence):
            canvas.create_oval(
                x - 3,
                y - 3,
                x + 3,
                y + 3,
                fill="#0ea5e9",
                outline="",
            )
            canvas.create_text(
                x,
                y - 12,
                text=str(value),
                fill="#e2e8f0",
                font=("Helvetica", 9),
            )

        # Highlight start and end.
        if points:
            canvas.create_oval(
                points[0] - 5,
                points[1] - 5,
                points[0] + 5,
                points[1] + 5,
                outline="#0ea5e9",
                width=3,
            )
            canvas.create_oval(
                points[-2] - 5,
                points[-1] - 5,
                points[-2] + 5,
                points[-1] + 5,
                outline="#22c55e",
                width=3,
            )

        canvas.create_text(
            width - margin,
            margin,
            anchor="ne",
            text=f"Max: {max_val}",
            fill="#94a3b8",
            font=("Helvetica", 11, "bold"),
        )

    def run(self) -> None:
        self.root.mainloop()


def main() -> None:
    CollatzApp().run()


if __name__ == "__main__":
    main()
