# Terminal Packman

A simple terminal Packman game you can play with your arrow keys.

## Requirements

- Python 3.10+
- A terminal that supports `curses`

## Run

```bash
python3 packman.py
```

## Controls

- Arrow keys: move Packman
- `q`: quit the game

Direction inputs are buffered, so you can press your next turn slightly early and Packman
will take it as soon as the path opens.

## Rules

- Eat `.` pellets to gain points.
- Eat `o` power pellets to temporarily turn ghosts vulnerable.
- Touch ghosts while powered up to eat them.
- If a ghost touches you while not powered up, you lose a life.
- Clear all pellets to win.
