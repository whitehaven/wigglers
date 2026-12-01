"""Tunable parameters for the Wigglers ecosystem.

Everything that influences behaviour lives here so the simulation can be
experimented with without touching the model or rendering code.
"""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Config:
    """World size, starting populations, and biological rates."""

    # World
    width: int = 900
    height: int = 600
    seed: int | None = None
    timestep: float = 1.0 / 60.0

    # Starting populations
    initial_herbivores: int = 30
    initial_algae_patches: int = 24
    initial_parasites: int = 8

    # Algae
    algae_radius: float = 30.0
    algae_min_visual_fraction: float = 0.25
    algae_capacity: float = 70.0
    algae_regrow_rate: float = 5.0  # energy per second

    # Herbivores
    herbivore_initial_size: float = 0.6
    herbivore_max_size: float = 1.8
    herbivore_maturity_size: float = 1.2
    herbivore_radius_scale: float = 9.0
    herbivore_base_speed: float = 55.0  # pixels per second
    herbivore_speed_size_factor: float = 0.35
    herbivore_perception: float = 150.0
    herbivore_turn_rate: float = 3.2  # radians per second
    herbivore_wander_strength: float = 1.8  # radians per second of noise
    herbivore_eat_rate: float = 22.0  # energy per second
    herbivore_max_health: float = 100.0
    herbivore_starvation_rate: float = 2.5  # health per second without food
    herbivore_growth_efficiency: float = 0.012  # body size per spare energy
    herbivore_reproduction_health_ratio: float = 0.75
    herbivore_reproduction_cooldown: float = 4.0

    # Parasites
    parasite_free_radius: float = 3.0
    parasite_free_speed: float = 45.0
    parasite_lifetime: float = 10.0  # seconds as a free-living larva
    parasite_wander_strength: float = 3.0
    parasite_attach_radius: float = 4.0
    parasite_initial_size: float = 0.25
    parasite_reset_size: float = 0.3
    parasite_target_size: float = 1.0
    parasite_growth_rate: float = 0.1  # size per second while attached
    parasite_drain_rate: float = 8.0  # health per second at size 1
    parasite_offspring_count: int = 4
    parasite_spawn_cooldown: float = 4.0
    parasite_wiggle_speed: float = 8.0

    # Population ceilings (keep the simulation responsive)
    max_herbivores: int = 250
    max_parasites: int = 350
