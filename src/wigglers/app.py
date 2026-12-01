"""Command line entry point for Wigglers."""

from __future__ import annotations

import argparse
from dataclasses import replace
from typing import Sequence

from .config import Config
from .model import Simulation


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="wigglers",
        description="A small ecological simulation of algae, herbivores, and parasites.",
    )
    parser.add_argument("--width", type=int, default=None, help="canvas width")
    parser.add_argument("--height", type=int, default=None, help="canvas height")
    parser.add_argument("--seed", type=int, default=None, help="random seed")
    parser.add_argument("--herbivores", type=int, default=None, help="starting herbivores")
    parser.add_argument("--algae", type=int, default=None, help="starting algae patches")
    parser.add_argument("--parasites", type=int, default=None, help="starting parasites")
    parser.add_argument("--speed", type=float, default=1.0, help="initial simulation speed")
    parser.add_argument(
        "--headless",
        action="store_true",
        help="run without a window (useful for quick checks)",
    )
    parser.add_argument(
        "--steps",
        type=int,
        default=None,
        help="number of steps in headless mode (default: 600)",
    )
    return parser


def _config_from_args(args: argparse.Namespace) -> Config:
    changes: dict[str, object] = {}
    if args.width is not None:
        changes["width"] = args.width
    if args.height is not None:
        changes["height"] = args.height
    if args.seed is not None:
        changes["seed"] = args.seed
    if args.herbivores is not None:
        changes["initial_herbivores"] = args.herbivores
    if args.algae is not None:
        changes["initial_algae_patches"] = args.algae
    if args.parasites is not None:
        changes["initial_parasites"] = args.parasites
    return replace(Config(), **changes)  # type: ignore[arg-type]


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    config = _config_from_args(args)
    simulation = Simulation(config)

    if args.headless:
        steps = 600 if args.steps is None else args.steps
        for _ in range(steps):
            simulation.step(config.timestep)
        print(simulation.summary())
        return 0

    # Imported lazily so headless mode does not require a display.
    from .view import TkView

    TkView(simulation, config, speed=args.speed).run()
    return 0
