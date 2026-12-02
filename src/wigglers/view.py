"""Tkinter renderer for the Wigglers simulation.

All drawing lives here; the model knows nothing about pixels or widgets.
"""

from __future__ import annotations

import math
import time
import tkinter as tk

from .config import Config
from .csv_log import CsvLogger
from .geometry import Vec2, clamp, fit_view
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

    def __init__(
        self,
        sim: Simulation,
        config: Config,
        speed: float = 1.0,
        logger: CsvLogger | None = None,
    ) -> None:
        self.sim = sim
        self.config = config
        self.speed = speed
        self.paused = False
        self.logger = logger

        self.root = tk.Tk()
        self.root.title("Wigglers")
        self.root.resizable(True, True)
        self.root.minsize(320, 240)
        self.root.geometry(f"{config.width}x{config.height}")
        self.root.protocol("WM_DELETE_WINDOW", self.root.quit)

        self.canvas = tk.Canvas(
            self.root,
            width=config.width,
            height=config.height,
            bg=BACKGROUND,
            highlightthickness=0,
        )
        self.canvas.pack(fill="both", expand=True)

        # Updated on every draw; maps simulation coordinates to canvas pixels.
        self._scale = 1.0
        self._offset_x = 0.0
        self._offset_y = 0.0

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
        if self.logger is not None:
            self.logger.reset(self.sim)
        self._last_frame = time.perf_counter()

    def _spawn_position(self, event: tk.Event[tk.Misc] | None) -> Vec2 | None:
        if event is None or event.widget is not self.canvas:
            return None
        # Convert canvas pixels back into simulation coordinates. Clicks in the
        # letterboxed margins are ignored.
        x = (float(event.x) - self._offset_x) / self._scale
        y = (float(event.y) - self._offset_y) / self._scale
        if not (0 <= x <= self.config.width and 0 <= y <= self.config.height):
            return None
        return Vec2(x, y)

    def _screen(self, point: Vec2) -> tuple[float, float]:
        return self._offset_x + point.x * self._scale, self._offset_y + point.y * self._scale

    def _oval(self, centre: Vec2, radius: float, **options: object) -> None:
        x, y = self._screen(centre)
        scaled_radius = max(0.5, radius * self._scale)
        self.canvas.create_oval(
            x - scaled_radius, y - scaled_radius,
            x + scaled_radius, y + scaled_radius,
            **options,
        )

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
            if self.logger is not None:
                self.logger.maybe_record(self.sim)
        self._draw()
        self.root.after(16, self._tick)

    def _draw(self) -> None:
        canvas = self.canvas
        canvas.delete("all")

        view_width = canvas.winfo_width()
        view_height = canvas.winfo_height()
        if view_width <= 1 or view_height <= 1:
            view_width, view_height = self.config.width, self.config.height
        self._scale, self._offset_x, self._offset_y = fit_view(
            view_width, view_height, self.config.width, self.config.height
        )

        for patch in self.sim.algae:
            self._oval(
                patch.pos, patch.visual_radius,
                fill=ALGAE_OUTER, outline="#2f7d43", width=1,
            )
            inner = patch.visual_radius * max(0.2, patch.fraction**0.5)
            self._oval(patch.pos, inner, fill=ALGAE_INNER, outline="")

        for herbivore in self.sim.herbivores:
            health = herbivore.health_fraction
            colour = mix_hex(HERBIVORE_HURT, HERBIVORE_HEALTHY, health)
            self._oval(
                herbivore.pos, herbivore.radius,
                fill=colour, outline=HERBIVORE_OUTLINE, width=1,
            )
            nose = herbivore.pos + Vec2.from_angle(
                herbivore.heading, herbivore.radius * 1.4
            )
            x, y = self._screen(herbivore.pos)
            nose_x, nose_y = self._screen(nose)
            canvas.create_line(
                x, y, nose_x, nose_y, fill=HERBIVORE_OUTLINE, width=1
            )
            ring = (herbivore.radius + 3) * self._scale
            canvas.create_arc(
                x - ring, y - ring, x + ring, y + ring,
                start=90, extent=-360 * health, style="arc",
                outline="#9be7a1", width=1,
            )

        for parasite in self.sim.parasites:
            if parasite.state == "free" or parasite.host is None:
                self._oval(parasite.pos, parasite.free_radius, fill=PARASITE_FREE, outline="")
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
            points.extend(self._screen(point))

        canvas.create_line(
            *points,
            fill=PARASITE_ATTACHED,
            width=max(1, round(parasite.size * 2 * self._scale)),
            capstyle="round",
        )
        head = Vec2(points[-2], points[-1])
        head_radius = max(1.5, 2.0 * self._scale)
        canvas.create_oval(
            head.x - head_radius, head.y - head_radius,
            head.x + head_radius, head.y + head_radius,
            fill="#ffe0ff", outline="",
        )
