# Wigglers
This program is an ecological simulation.

## Herbivores
There are herbivore, let's say blue cells, that move around the canvas.
- They eat green algea that grows in clusters on the canvas. The cells move toward food with some randomness.
- They have a body size and health points. Food energy goes to healing health points before growing body size.
- If they run out of food, their health points decrease while they search.
- They reproduce when they reach a certain maturity as long as their health is not significantly damaged.
  - they divide when this happens to create two half-organisms with the same health but 0.5 body size.

## Parasites
These are worm-like shapes that stick to herbivores on contact.
- They grow by damaging the host herbivore's health.
- When they get to a target size, they launch tiny offspring randomly - if they hit herbivores, they start growing on them. 

