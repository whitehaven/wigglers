"""Simulation model for algae, herbivores, and parasites.

The model has no dependency on tkinter (or any other renderer). It advances in
small time steps via :meth:`Simulation.step`, which keeps it easy to test or to
drive from a different front end later.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Literal

from .config import Config
from .geometry import Vec2, clamp, normalize_angle, turn_toward

ParasiteState = Literal["free", "attached"]


@dataclass(slots=True)
class AlgaePatch:
    """A cluster of algae that depletes when eaten and slowly regrows."""

    id: int
    pos: Vec2
    radius: float
    capacity: float
    regrow_rate: float
    min_visual_fraction: float
    energy: float = field(default=0.0)

    def __post_init__(self) -> None:
        self.energy = clamp(self.energy, 0.0, self.capacity)

    @property
    def fraction(self) -> float:
        return clamp(self.energy / self.capacity, 0.0, 1.0) if self.capacity else 0.0

    @property
    def visual_radius(self) -> float:
        fraction = math.sqrt(self.fraction)
        return self.radius * (
            self.min_visual_fraction + (1.0 - self.min_visual_fraction) * fraction
        )

    def regrow(self, dt: float) -> None:
        self.energy = min(self.capacity, self.energy + self.regrow_rate * dt)


@dataclass(slots=True)
class Herbivore:
    """A blue cell that grazes, heals, grows, and divides."""

    id: int
    pos: Vec2
    heading: float
    size: float
    health: float
    radius_scale: float
    max_health: float
    cooldown: float = 0.0
    alive: bool = True

    @property
    def radius(self) -> float:
        return self.size * self.radius_scale

    @property
    def health_fraction(self) -> float:
        return clamp(self.health / self.max_health, 0.0, 1.0) if self.max_health else 0.0


@dataclass(slots=True)
class Parasite:
    """A worm that drifts freely until it finds a host, then feeds on it."""

    id: int
    pos: Vec2
    heading: float
    size: float
    free_radius: float
    state: ParasiteState = "free"
    host: Herbivore | None = None
    attach_angle: float = 0.0
    phase: float = 0.0
    age: float = 0.0
    cooldown: float = 0.0
    alive: bool = True

    @property
    def radius(self) -> float:
        return self.free_radius if self.state == "free" else self.free_radius * self.size


@dataclass(frozen=True, slots=True)
class PopulationCounts:
    """Snapshot of the counts that are useful for logging and display."""

    algae: int
    herbivores: int
    loose_parasites: int
    infected_herbivores: int
    infecting_parasites: int


class Simulation:
    """Advances the ecosystem forward in time."""

    def __init__(self, config: Config | None = None) -> None:
        self.config = config if config is not None else Config()
        self.rng = random.Random(self.config.seed)
        self.time = 0.0
        self._next_id = 1
        self.herbivores: list[Herbivore] = []
        self.algae: list[AlgaePatch] = []
        self.parasites: list[Parasite] = []
        self._seed_world()

    # ------------------------------------------------------------------
    # Construction helpers
    # ------------------------------------------------------------------
    def _new_id(self) -> int:
        identifier = self._next_id
        self._next_id += 1
        return identifier

    def _random_position(self, margin: float = 12.0) -> Vec2:
        cfg = self.config
        return Vec2(
            self.rng.uniform(margin, max(margin, cfg.width - margin)),
            self.rng.uniform(margin, max(margin, cfg.height - margin)),
        )

    def _random_heading(self) -> float:
        return normalize_angle(self.rng.random() * 2 * math.pi)

    def _make_herbivore(
        self,
        pos: Vec2 | None = None,
        size: float | None = None,
        health: float | None = None,
        heading: float | None = None,
    ) -> Herbivore:
        cfg = self.config
        return Herbivore(
            id=self._new_id(),
            pos=(pos or self._random_position()).copy(),
            heading=self._random_heading() if heading is None else heading,
            size=cfg.herbivore_initial_size if size is None else size,
            health=cfg.herbivore_max_health if health is None else health,
            radius_scale=cfg.herbivore_radius_scale,
            max_health=cfg.herbivore_max_health,
            cooldown=cfg.herbivore_reproduction_cooldown,
        )

    def _make_free_parasite(
        self,
        pos: Vec2 | None = None,
        heading: float | None = None,
        size: float | None = None,
    ) -> Parasite:
        cfg = self.config
        parasite = Parasite(
            id=self._new_id(),
            pos=(pos or self._random_position()).copy(),
            heading=self._random_heading() if heading is None else heading,
            size=cfg.parasite_initial_size if size is None else size,
            free_radius=cfg.parasite_free_radius,
            phase=self.rng.random() * 2 * math.pi,
        )
        self._bounce(parasite, parasite.radius)
        return parasite

    def _seed_world(self) -> None:
        cfg = self.config
        self.algae = [
            AlgaePatch(
                id=self._new_id(),
                pos=self._random_position(cfg.algae_radius),
                radius=cfg.algae_radius,
                capacity=cfg.algae_capacity,
                regrow_rate=cfg.algae_regrow_rate,
                min_visual_fraction=cfg.algae_min_visual_fraction,
                energy=cfg.algae_capacity * self.rng.uniform(0.4, 1.0),
            )
            for _ in range(cfg.initial_algae_patches)
        ]
        self.herbivores = [
            self._make_herbivore() for _ in range(cfg.initial_herbivores)
        ]
        self.parasites = [
            self._make_free_parasite() for _ in range(cfg.initial_parasites)
        ]

    # ------------------------------------------------------------------
    # Public spawning
    # ------------------------------------------------------------------
    def spawn_herbivore(self, pos: Vec2 | None = None) -> Herbivore | None:
        """Add a herbivore at ``pos`` (or randomly) facing a random direction."""
        if len(self.herbivores) >= self.config.max_herbivores:
            return None
        herbivore = self._make_herbivore(pos=pos, heading=self._random_heading())
        self.herbivores.append(herbivore)
        return herbivore

    def spawn_parasite(self, pos: Vec2 | None = None) -> Parasite | None:
        """Add a free-living parasite at ``pos`` (or randomly) with random heading."""
        if len(self.parasites) >= self.config.max_parasites:
            return None
        parasite = self._make_free_parasite(pos=pos, heading=self._random_heading())
        self.parasites.append(parasite)
        return parasite

    # ------------------------------------------------------------------
    # Simulation loop
    # ------------------------------------------------------------------
    def step(self, dt: float) -> None:
        """Advance the world by ``dt`` seconds."""
        if dt <= 0:
            return

        self.time += dt
        for patch in self.algae:
            patch.regrow(dt)

        newborns: list[Herbivore] = []
        for herbivore in list(self.herbivores):
            if herbivore.alive:
                self._update_herbivore(herbivore, dt, newborns)
        self.herbivores.extend(newborns)
        self.herbivores = [h for h in self.herbivores if h.alive]

        offspring: list[Parasite] = []
        for parasite in list(self.parasites):
            if parasite.alive:
                self._update_parasite(parasite, dt, offspring)
        self.parasites.extend(offspring)
        self.parasites = [p for p in self.parasites if p.alive]
        self.herbivores = [h for h in self.herbivores if h.alive]

    def _update_herbivore(
        self, herbivore: Herbivore, dt: float, newborns: list[Herbivore]
    ) -> None:
        cfg = self.config
        herbivore.cooldown = max(0.0, herbivore.cooldown - dt)

        target = self._nearest_food(herbivore)
        if target is None:
            herbivore.heading += self.rng.uniform(-1, 1) * cfg.herbivore_wander_strength * dt
        else:
            desired = math.atan2(
                target.pos.y - herbivore.pos.y, target.pos.x - herbivore.pos.x
            )
            herbivore.heading = turn_toward(
                herbivore.heading, desired, cfg.herbivore_turn_rate * dt
            )
            herbivore.heading += (
                self.rng.uniform(-1, 1) * cfg.herbivore_wander_strength * dt * 0.3
            )

        speed = cfg.herbivore_base_speed / (
            1.0
            + cfg.herbivore_speed_size_factor
            * (herbivore.size - cfg.herbivore_initial_size)
        )
        herbivore.pos += Vec2.from_angle(herbivore.heading, speed * dt)
        self._bounce(herbivore, herbivore.radius)

        ate = 0.0
        if target is not None and target.energy > 0:
            if herbivore.pos.distance_to(target.pos) <= target.visual_radius + herbivore.radius:
                amount = min(target.energy, cfg.herbivore_eat_rate * dt)
                target.energy -= amount
                ate = amount

                # Food repairs damage first; only surplus energy becomes growth.
                repair = min(cfg.herbivore_max_health - herbivore.health, ate)
                herbivore.health += repair
                surplus = ate - repair
                if surplus > 0:
                    herbivore.size = min(
                        cfg.herbivore_max_size,
                        herbivore.size + surplus * cfg.herbivore_growth_efficiency,
                    )

        if ate <= 0:
            herbivore.health -= cfg.herbivore_starvation_rate * dt
        herbivore.health = clamp(herbivore.health, 0.0, cfg.herbivore_max_health)

        if herbivore.health <= 0:
            herbivore.alive = False
            return

        can_reproduce = (
            herbivore.size >= cfg.herbivore_maturity_size
            and herbivore.health_fraction >= cfg.herbivore_reproduction_health_ratio
            and herbivore.cooldown <= 0
            and len(self.herbivores) + len(newborns) < cfg.max_herbivores
        )
        if can_reproduce:
            self._divide(herbivore, newborns)

    def _nearest_food(self, herbivore: Herbivore) -> AlgaePatch | None:
        best: AlgaePatch | None = None
        best_distance_squared = self.config.herbivore_perception**2
        for patch in self.algae:
            if patch.energy <= 0:
                continue
            distance_squared = (patch.pos - herbivore.pos).length_squared()
            if distance_squared < best_distance_squared:
                best = patch
                best_distance_squared = distance_squared
        return best

    def _divide(self, parent: Herbivore, newborns: list[Herbivore]) -> None:
        """Replace a mature parent with two smaller, equally healthy children."""
        offset = Vec2.from_angle(parent.heading, parent.radius * 0.6)
        child_size = parent.size * 0.5
        for direction in (-1.0, 1.0):
            newborns.append(
                self._make_herbivore(
                    pos=parent.pos + offset * direction,
                    size=child_size,
                    health=parent.health,
                    heading=normalize_angle(parent.heading + direction * 0.7),
                )
            )
        parent.alive = False

    def _update_parasite(
        self, parasite: Parasite, dt: float, offspring: list[Parasite]
    ) -> None:
        cfg = self.config
        parasite.age += dt
        parasite.phase += cfg.parasite_wiggle_speed * dt

        if parasite.state == "free":
            parasite.cooldown = max(0.0, parasite.cooldown - dt)
            parasite.heading += (
                self.rng.uniform(-1, 1) * cfg.parasite_wander_strength * dt
            )
            parasite.pos += Vec2.from_angle(parasite.heading, cfg.parasite_free_speed * dt)
            self._bounce(parasite, parasite.radius)

            if parasite.age >= cfg.parasite_lifetime:
                parasite.alive = False
                return

            for herbivore in self.herbivores:
                if not herbivore.alive:
                    continue
                if parasite.pos.distance_to(herbivore.pos) <= (
                    herbivore.radius + cfg.parasite_attach_radius
                ):
                    self._attach(parasite, herbivore)
                    break
            return

        host = parasite.host
        if host is None or not host.alive:
            parasite.alive = False
            return

        parasite.cooldown = max(0.0, parasite.cooldown - dt)
        host.health -= cfg.parasite_drain_rate * parasite.size * dt
        if host.health <= 0:
            host.health = 0.0
            host.alive = False
            parasite.alive = False
            return

        parasite.size = min(
            cfg.parasite_target_size * 1.2,
            parasite.size + cfg.parasite_growth_rate * dt,
        )
        parasite.attach_angle = normalize_angle(
            parasite.attach_angle + self.rng.uniform(-1, 1) * 0.4 * dt
        )
        parasite.pos = host.pos + Vec2.from_angle(
            parasite.attach_angle, host.radius + parasite.radius * 0.5
        )

        if (
            parasite.size >= cfg.parasite_target_size
            and parasite.cooldown <= 0
            and len(self.parasites) + len(offspring) < cfg.max_parasites
        ):
            self._launch_offspring(parasite, offspring)

    def _attach(self, parasite: Parasite, host: Herbivore) -> None:
        parasite.state = "attached"
        parasite.host = host
        parasite.age = 0.0
        parasite.cooldown = 0.0
        parasite.size = self.config.parasite_initial_size
        parasite.attach_angle = math.atan2(
            parasite.pos.y - host.pos.y, parasite.pos.x - host.pos.x
        )
        parasite.pos = host.pos + Vec2.from_angle(
            parasite.attach_angle, host.radius + parasite.radius * 0.5
        )

    def _launch_offspring(self, parasite: Parasite, offspring: list[Parasite]) -> None:
        cfg = self.config
        for _ in range(cfg.parasite_offspring_count):
            angle = self._random_heading()
            origin = parasite.pos + Vec2.from_angle(angle, cfg.parasite_free_radius * 2)
            larva = self._make_free_parasite(pos=origin, heading=angle)
            offspring.append(larva)
        parasite.size = cfg.parasite_reset_size
        parasite.cooldown = cfg.parasite_spawn_cooldown

    def _bounce(self, entity: Herbivore | Parasite, radius: float) -> None:
        """Keep an entity inside the canvas, reflecting its heading at walls."""
        cfg = self.config
        radius = min(radius, cfg.width / 2, cfg.height / 2)
        if entity.pos.x < radius:
            entity.pos.x = radius
            entity.heading = math.pi - entity.heading
        elif entity.pos.x > cfg.width - radius:
            entity.pos.x = cfg.width - radius
            entity.heading = math.pi - entity.heading
        if entity.pos.y < radius:
            entity.pos.y = radius
            entity.heading = -entity.heading
        elif entity.pos.y > cfg.height - radius:
            entity.pos.y = cfg.height - radius
            entity.heading = -entity.heading
        entity.heading = normalize_angle(entity.heading)

    # ------------------------------------------------------------------
    # Introspection
    # ------------------------------------------------------------------
    def counts(self) -> PopulationCounts:
        """Return the current population counts used for display and logging."""
        attached = [
            parasite
            for parasite in self.parasites
            if parasite.state == "attached"
            and parasite.host is not None
            and parasite.host.alive
        ]
        infected_hosts = {id(parasite.host) for parasite in attached}
        return PopulationCounts(
            algae=len(self.algae),
            herbivores=len(self.herbivores),
            loose_parasites=sum(
                1 for parasite in self.parasites if parasite.state == "free"
            ),
            infected_herbivores=len(infected_hosts),
            infecting_parasites=len(attached),
        )

    def summary(self) -> str:
        counts = self.counts()
        algae_energy = sum(p.energy for p in self.algae)
        return (
            f"t={self.time:6.1f}s  herbivores={counts.herbivores:3d}  "
            f"algae={counts.algae:2d} ({algae_energy:5.0f} energy)  "
            f"loose={counts.loose_parasites:3d}  "
            f"infected={counts.infected_herbivores:3d}  "
            f"worms={counts.infecting_parasites:3d}"
        )
