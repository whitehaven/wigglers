"""Tkinter renderer for the Wigglers simulation.

All drawing lives here; the model knows nothing about pixels or widgets.
"""

from __future__ import annotations

import math
import time
import tkinter as tk

from .config import Config
from .geometry import Vec2, clamp
from .model import Parasite, Simulation

BACKGROUND = "#0b1020"
ALGAE_OUTER = "#173a25"
ALGAE_INNER = "#4caf50"
HERBIVORE_HEALTHY = "#4da6ff"
HERBIVORE_HURT = "#ff5a5f"
HERBIVORE_OUTLINE = "#bfe0ff"
PARASITE_FREE = "#d76cff"
PARASITE_ATTACHED = "#ff9cf5"
TEXT = "#d9e6ff"


def mix_hex(first: str, second: str, fraction: float) -> str:
    """Blend two ``#rrggbb`` colours."""
    fraction = clamp(fraction, 0.0, 1.0)
    starts = [int(first[i : i + 2], 16) for i in (1, 3, 5)]
    ends = [int(second[i : i + 2], 16) for i in (1, 3, 5)]
    channels = [round(a + (b - a) * fraction) for a, b in zip(starts, ends)]
    return "#{:02x}{:02x}{:02x}".format(*channels)


class TkView:
    """A window that advances and draws a :class:`Simulation`."""

    def __init__(self, sim: Simulation, config: Config, speed: float = 1.0) -> None:
        self.sim = sim
        self.config = config
        self.speed = speed
        self.paused = False

        self.root = tk.Tk()
        self.root.title("Wigglers")
        self.root.resizable(False, False)
        self.root.protocol("WM_DELETE_WINDOW", self.root.quit)

        self.canvas = tk.Canvas(
            self.root,
            width=config.width,
            height=config.height,
            bg=BACKGROUND,
            highlightthickness=0,
        )
        self.canvas.pack()

        self.root.bind("<space>", lambda _event: self.toggle_pause())
        self.root.bind("r", lambda _event: self.reset())
        self.root.bind("R", lambda _event: self.reset())
        self.root.bind("q", lambda _event: self.root.quit())
        self.root.bind("plus", lambda _event: self.adjust_speed(1.25))
        self.root.bind("KP_Add", lambda _event: self.adjust_speed(1.25))
        self.root.bind("minus", lambda _event: self.adjust_speed(0.8))
        self.root.bind("KP_Subtract", lambda _event: self.adjust_speed(0.8))
        self.root.bind("h", lambda event: self.spawn_herbivore(event))
        self.root.bind("H", lambda event: self.spawn_herbivore(event))
        self.root.bind("p", lambda event: self.spawn_parasite(event))
        self.root.bind("P", lambda event: self.spawn_parasite(event))
        self.canvas.bind("<Button-1>", self.spawn_herbivore)
        self.canvas.bind("<Button-3>", self.spawn_parasite)

        self._last_frame = time.perf_counter()

    def run(self) -> None:
        self.root.after(0, self._tick)
        self.root.mainloop()

    def toggle_pause(self) -> None:
        self.paused = not self.paused
        self._last_frame = time.perf_counter()

    def adjust_speed(self, factor: float) -> None:
        self.speed = clamp(self.speed * factor, 0.25, 4.0)

    def reset(self) -> None:
        self.sim = Simulation(self.config)
        self._last_frame = time.perf_counter()

    def _spawn_position(self, event: tk.Event[tk.Misc] | None) -> Vec2 | None:
        if event is None or event.widget is not self.canvas:
            return None
        # Mouse event coordinates are already in canvas space.
        return Vec2(float(event.x), float(event.y))

    def spawn_herbivore(self, event: tk.Event[tk.Misc] | None = None) -> str:
        self.sim.spawn_herbivore(self._spawn_position(event))
        return "break"

    def spawn_parasite(self, event: tk.Event[tk.Misc] | None = None) -> str:
        self.sim.spawn_parasite(self._spawn_position(event))
        return "break"

    def _tick(self) -> None:
        now = time.perf_counter()
        dt = min(now - self._last_frame, 0.05)
        self._last_frame = now

        if not self.paused:
            self.sim.step(dt * self.speed)
        self._draw()
        self.root.after(16, self._tick)

    def _draw(self) -> None:
        canvas = self.canvas
        canvas.delete("all")

        for patch in self.sim.algae:
            x, y = patch.pos.x, patch.pos.y
            radius = patch.visual_radius
            canvas.create_oval(
                x - radius, y - radius, x + radius, y + radius,
                fill=ALGAE_OUTER, outline="#2f7d43", width=1,
            )
            inner = radius * max(0.2, patch.fraction**0.5)
            canvas.create_oval(
                x - inner, y - inner, x + inner, y + inner,
                fill=ALGAE_INNER, outline="",
            )

        for herbivore in self.sim.herbivores:
            x, y = herbivore.pos.x, herbivore.pos.y
            radius = herbivore.radius
            health = herbivore.health_fraction
            colour = mix_hex(HERBIVORE_HURT, HERBIVORE_HEALTHY, health)
            canvas.create_oval(
                x - radius, y - radius, x + radius, y + radius,
                fill=colour, outline=HERBIVORE_OUTLINE, width=1,
            )
            nose = herbivore.pos + Vec2.from_angle(herbivore.heading, radius * 1.4)
            canvas.create_line(x, y, nose.x, nose.y, fill=HERBIVORE_OUTLINE, width=1)
            canvas.create_arc(
                x - radius - 3, y - radius - 3, x + radius + 3, y + radius + 3,
                start=90, extent=-360 * health, style="arc",
                outline="#9be7a1", width=1,
            )

        for parasite in self.sim.parasites:
            if parasite.state == "free" or parasite.host is None:
                x, y = parasite.pos.x, parasite.pos.y
                radius = parasite.free_radius
                canvas.create_oval(
                    x - radius, y - radius, x + radius, y + radius,
                    fill=PARASITE_FREE, outline="",
                )
            else:
                self._draw_worm(parasite)

        mode = "PAUSED" if self.paused else f"speed {self.speed:g}x"
        text = (
            f"{self.sim.summary()}   {mode}\n"
            "SPACE pause   R reset   +/- speed   Q quit\n"
            "H/click spawn herbivore   P/right-click spawn parasite"
        )
        canvas.create_text(
            8, 8, anchor="nw", text=text, fill=TEXT, font=("Consolas", 11)
        )

    def _draw_worm(self, parasite: Parasite) -> None:
        host = parasite.host
        assert host is not None
        canvas = self.canvas
        segments = 5
        points: list[float] = []
        for index in range(segments):
            angle = parasite.attach_angle + (index - (segments - 1) / 2) * 0.16
            distance = host.radius + 1.5 + 1.5 * math.sin(parasite.phase + index * 1.1)
            point = host.pos + Vec2.from_angle(angle, distance)
            points.extend((point.x, point.y))

        canvas.create_line(
            *points,
            fill=PARASITE_ATTACHED,
            width=max(1, round(parasite.size * 2)),
            capstyle="round",
        )
        head = Vec2(points[-2], points[-1])
        canvas.create_oval(
            head.x - 2, head.y - 2, head.x + 2, head.y + 2,
            fill="#ffe0ff", outline="",
        )
