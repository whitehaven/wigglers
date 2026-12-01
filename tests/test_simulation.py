"""Basic behaviour checks for the model."""

from __future__ import annotations

import unittest
from dataclasses import replace

from wigglers.config import Config
from wigglers.model import Simulation


def small_config(**changes: object) -> Config:
    base = Config(
        width=300,
        height=200,
        seed=7,
        initial_herbivores=0,
        initial_algae_patches=0,
        initial_parasites=0,
    )
    return replace(base, **changes)  # type: ignore[arg-type]


class SimulationTests(unittest.TestCase):
    def test_world_runs_and_stays_in_bounds(self) -> None:
        config = small_config(
            initial_herbivores=12,
            initial_algae_patches=6,
            initial_parasites=4,
        )
        simulation = Simulation(config)
        for _ in range(300):
            simulation.step(config.timestep)

        for herbivore in simulation.herbivores:
            self.assertTrue(0 <= herbivore.pos.x <= config.width)
            self.assertTrue(0 <= herbivore.pos.y <= config.height)
        for parasite in simulation.parasites:
            self.assertTrue(-1 <= parasite.pos.x <= config.width + 1)
            self.assertTrue(-1 <= parasite.pos.y <= config.height + 1)

    def test_algae_regrows_after_being_eaten(self) -> None:
        config = small_config(
            initial_algae_patches=1,
            algae_capacity=50.0,
            algae_regrow_rate=5.0,
        )
        simulation = Simulation(config)
        patch = simulation.algae[0]
        patch.energy = 0.0
        simulation.step(1.0)
        self.assertAlmostEqual(patch.energy, 5.0)

    def test_mature_herbivore_divides(self) -> None:
        config = small_config(initial_herbivores=1)
        simulation = Simulation(config)
        parent = simulation.herbivores[0]
        parent.size = config.herbivore_maturity_size
        parent.health = config.herbivore_max_health
        parent.cooldown = 0.0

        simulation.step(config.timestep)

        self.assertEqual(len(simulation.herbivores), 2)
        for child in simulation.herbivores:
            self.assertAlmostEqual(child.size, config.herbivore_maturity_size / 2, places=5)
            # Children inherit the parent's health; one starvation tick has already
            # been applied because this test world intentionally has no algae.
            self.assertAlmostEqual(
                child.health,
                config.herbivore_max_health
                - config.herbivore_starvation_rate * config.timestep,
                places=5,
            )

    def test_free_parasite_attaches_on_contact(self) -> None:
        config = small_config(
            initial_herbivores=1, parasite_free_speed=0.0
        )
        simulation = Simulation(config)
        herbivore = simulation.herbivores[0]
        parasite = simulation._make_free_parasite(pos=herbivore.pos.copy())
        simulation.parasites.append(parasite)

        simulation.step(config.timestep)

        self.assertEqual(parasite.state, "attached")
        self.assertIs(parasite.host, herbivore)


if __name__ == "__main__":
    unittest.main()
