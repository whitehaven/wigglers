"""CSV logging of population counts."""

from __future__ import annotations

import csv
import math
from pathlib import Path

from .model import Simulation

CSV_FIELDS = (
    "time_seconds",
    "algae",
    "herbivores",
    "loose_parasites",
    "infected_herbivores",
    "infecting_parasites",
)


class CsvLogger:
    """Write one row of population counts per interval of simulated time."""

    def __init__(
        self,
        path: str | Path,
        interval: float = 1.0,
        simulation: Simulation | None = None,
    ) -> None:
        if interval <= 0:
            raise ValueError("CSV interval must be greater than zero")

        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.interval = float(interval)
        self._stream = self.path.open("w", newline="", encoding="utf-8")
        self._writer = csv.DictWriter(self._stream, fieldnames=CSV_FIELDS)
        self._writer.writeheader()
        self._next_time = 0.0
        self._closed = False

        if simulation is not None:
            self.maybe_record(simulation)

    def maybe_record(self, simulation: Simulation) -> None:
        """Record a row when the simulation has crossed the next interval."""
        if self._closed or simulation.time + 1e-9 < self._next_time:
            return
        self.record(simulation)
        # Add a tiny tolerance so floating-point values just below an interval
        # boundary do not schedule the same boundary twice.
        interval_index = math.floor(simulation.time / self.interval + 1e-9)
        self._next_time = (interval_index + 1) * self.interval

    def record(self, simulation: Simulation) -> None:
        """Write one row immediately."""
        if self._closed:
            return
        counts = simulation.counts()
        self._writer.writerow(
            {
                "time_seconds": f"{simulation.time:.3f}",
                "algae": counts.algae,
                "herbivores": counts.herbivores,
                "loose_parasites": counts.loose_parasites,
                "infected_herbivores": counts.infected_herbivores,
                "infecting_parasites": counts.infecting_parasites,
            }
        )
        self._stream.flush()

    def reset(self, simulation: Simulation | None = None) -> None:
        """Truncate the file and start a fresh log, optionally with a row at t=0."""
        if self._closed:
            return
        self._stream.seek(0)
        self._stream.truncate()
        self._writer.writeheader()
        self._next_time = 0.0
        if simulation is not None:
            self.maybe_record(simulation)

    def close(self) -> None:
        if not self._closed:
            self._stream.close()
            self._closed = True

    def __enter__(self) -> CsvLogger:
        return self

    def __exit__(self, *_exc_info: object) -> None:
        self.close()
