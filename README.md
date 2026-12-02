# Wigglers

A small ecological simulation built from my memory of an old Jason Reinsvold game.  Green algae grows in
clusters, blue herbivores graze on it, and purple worms latch onto herbivores and
feed on them. The window is resizable; the world scales uniformly to fit and stays
centred.

## Running

```bash
uv sync
uv run wigglers
```

Or, without installing the project:

```bash
uv run python -m wigglers
```

A headless run (no window) is useful for checking the model:

```bash
uv run wigglers --headless --steps 1200 --seed 1
```

Useful options: `--width`, `--height`, `--seed`, `--herbivores`, `--algae`,
`--parasites`, and `--speed`.

### CSV population log

Write counts to a CSV file at a fixed interval of simulated time:

```bash
uv run wigglers --csv counts.csv --csv-interval 1.0
uv run wigglers --headless --steps 3600 --csv counts.csv --csv-interval 0.5
```

Each row contains `time_seconds`, `algae`, `herbivores`, `loose_parasites`,
`infected_herbivores`, and `infecting_parasites`. `algae` is the number of algae
patches, `infected_herbivores` counts unique hosts, and `infecting_parasites`
counts attached worms. The first row is written at `t=0`, then once per interval
while the simulation runs. Resetting the world with `R` truncates the CSV and
starts a new log.

## Controls

| Input | Action |
| --- | --- |
| `Space` | Pause / resume |
| `R` | Reset the world |
| `+` / `-` | Change simulation speed |
| `H` | Spawn a herbivore at a random position, facing a random direction |
| `P` | Spawn a parasite at a random position, facing a random direction |
| Left click | Spawn a herbivore at the cursor, facing a random direction |
| Right click | Spawn a parasite at the cursor, facing a random direction |
| `Q` | Quit |

## Behaviour

- **Algae** starts in clusters and regrows over time. Its circle shrinks as it is eaten.
- **Herbivores** steer toward the nearest algae patch with a little randomness.
  Food first repairs health, then increases body size. With no food, health decays.
  A healthy, mature herbivore divides into two half-sized children.
- **Parasites** drift as tiny larvae. On contact they attach to a herbivore, grow by
  draining its health, and periodically launch more larvae when mature.

## Layout

- `src/wigglers/config.py` — all tunable parameters.
- `src/wigglers/model.py` — simulation entities and rules (no GUI code).
- `src/wigglers/csv_log.py` — interval-based CSV population logging.
- `src/wigglers/view.py` — tkinter canvas rendering and input.
- `src/wigglers/app.py` — command line interface.
- `tests/test_simulation.py`, `tests/test_csv_log.py` — model and logging tests.

The project uses only the Python standard library, so there are no runtime dependencies.
