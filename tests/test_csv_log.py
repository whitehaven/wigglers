"""Tests for interval-based CSV population logging."""

from __future__ import annotations

import csv
import tempfile
import unittest
from pathlib import Path

from wigglers.config import Config
from wigglers.csv_log import CSV_FIELDS, CsvLogger
from wigglers.geometry import Vec2
from wigglers.model import Simulation


class CsvLoggerTests(unittest.TestCase):
    def test_records_at_interval(self) -> None:
        config = Config(
            width=200,
            height=200,
            seed=11,
            initial_herbivores=2,
            initial_algae_patches=3,
            initial_parasites=0,
        )
        simulation = Simulation(config)
        simulation.spawn_parasite(Vec2(10.0, 10.0))

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "counts.csv"
            logger = CsvLogger(path, interval=1.0, simulation=simulation)
            simulation.time = 0.5
            logger.maybe_record(simulation)
            simulation.time = 1.0
            logger.maybe_record(simulation)
            logger.close()

            with path.open(newline="", encoding="utf-8") as stream:
                reader = csv.DictReader(stream)
                rows = list(reader)
                self.assertEqual(tuple(reader.fieldnames or ()), CSV_FIELDS)

        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["time_seconds"], "0.000")
        self.assertEqual(rows[1]["time_seconds"], "1.000")
        for row in rows:
            self.assertEqual(row["algae"], "3")
            self.assertEqual(row["herbivores"], "2")
            self.assertEqual(row["loose_parasites"], "1")
            self.assertEqual(row["infected_herbivores"], "0")
            self.assertEqual(row["infecting_parasites"], "0")

    def test_float_boundaries_do_not_duplicate_rows(self) -> None:
        config = Config(
            seed=5,
            initial_herbivores=0,
            initial_algae_patches=0,
            initial_parasites=0,
        )
        simulation = Simulation(config)

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "counts.csv"
            logger = CsvLogger(path, interval=0.5, simulation=simulation)
            for _ in range(60):
                simulation.step(config.timestep)
                logger.maybe_record(simulation)
            logger.close()

            with path.open(newline="", encoding="utf-8") as stream:
                rows = list(csv.DictReader(stream))

        times = [float(row["time_seconds"]) for row in rows]
        self.assertEqual(len(times), len(set(times)))
        self.assertAlmostEqual(times[0], 0.0, places=3)
        self.assertAlmostEqual(times[1], 0.5, places=3)
        self.assertAlmostEqual(times[2], 1.0, places=3)

    def test_reset_truncates_and_writes_initial_row(self) -> None:
        config = Config(seed=3, initial_herbivores=1, initial_parasites=0)
        simulation = Simulation(config)

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "counts.csv"
            logger = CsvLogger(path, interval=2.0, simulation=simulation)
            simulation.time = 5.0
            logger.record(simulation)
            simulation.time = 0.0
            logger.reset(simulation)
            logger.close()

            with path.open(newline="", encoding="utf-8") as stream:
                rows = list(csv.DictReader(stream))

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["time_seconds"], "0.000")
        self.assertEqual(rows[0]["herbivores"], "1")


if __name__ == "__main__":
    unittest.main()
