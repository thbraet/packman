#!/usr/bin/env python3
"""Terminal Packman game controlled with arrow keys.

Run with:
    python3 packman.py
"""

from __future__ import annotations

import curses
import random
import time
from dataclasses import dataclass


WALL = "#"
PELLET = "."
POWER = "o"
EMPTY = " "
PLAYER_ICON = "C"
GHOST_ICON = "G"

LEVEL_MAP = [
    "############################",
    "#............##............#",
    "#.####.#####.##.#####.####.#",
    "#o####.#####.##.#####.####o#",
    "#..........................#",
    "#.####.##.########.##.####.#",
    "#......##....##....##......#",
    "######.##### ## #####.######",
    "     #.#          #.#       ",
    "######.# ###--### #.######  ",
    "      .  #GGGGGG#  .        ",
    "######.# ######## #.######  ",
    "     #.#          #.#       ",
    "######.# ######## #.######  ",
    "#............##............#",
    "#.####.#####.##.#####.####.#",
    "#o..##.......C.......##..o#",
    "###.##.##.########.##.##.###",
    "#......##....##....##......#",
    "#.##########.##.##########.#",
    "#..........................#",
    "############################",
]


@dataclass
class Actor:
    y: int
    x: int
    dy: int = 0
    dx: int = 0


class PackmanGame:
    def __init__(self) -> None:
        self.board = [list(row) for row in LEVEL_MAP]
        self.height = len(self.board)
        self.width = max(len(r) for r in self.board)
        for row in self.board:
            if len(row) < self.width:
                row.extend([" "] * (self.width - len(row)))

        self.player = self._find_player()
        self.ghosts = self._find_ghosts()
        self.score = 0
        self.lives = 3
        self.power_timer = 0
        self.next_direction: tuple[int, int] | None = None
        self.level_pellets = sum(row.count(PELLET) + row.count(POWER) for row in self.board)
        self.tick = 0.0

    def _find_player(self) -> Actor:
        for y, row in enumerate(self.board):
            for x, cell in enumerate(row):
                if cell == "C":
                    self.board[y][x] = EMPTY
                    return Actor(y, x)
        raise RuntimeError("No player spawn 'C' in map")

    def _find_ghosts(self) -> list[Actor]:
        ghosts: list[Actor] = []
        for y, row in enumerate(self.board):
            for x, cell in enumerate(row):
                if cell == "G":
                    ghosts.append(Actor(y, x))
                    self.board[y][x] = EMPTY
        if not ghosts:
            ghosts.append(Actor(self.height // 2, self.width // 2))
        return ghosts

    def draw(self, stdscr: curses.window) -> None:
        stdscr.erase()
        header = f" Score: {self.score}   Lives: {self.lives}   Power: {max(0, self.power_timer // 2)} "
        stdscr.addstr(0, 0, header)

        for y in range(self.height):
            for x in range(self.width):
                ch = self.board[y][x]
                color = 0
                if ch == WALL:
                    color = curses.color_pair(1)
                elif ch == PELLET:
                    color = curses.color_pair(2)
                elif ch == POWER:
                    color = curses.color_pair(3)
                stdscr.addstr(y + 1, x, ch, color)

        for ghost in self.ghosts:
            glyph = "g" if self.power_timer > 0 else GHOST_ICON
            color = curses.color_pair(6 if self.power_timer > 0 else 4)
            stdscr.addstr(ghost.y + 1, ghost.x, glyph, color)

        stdscr.addstr(self.player.y + 1, self.player.x, PLAYER_ICON, curses.color_pair(5))
        stdscr.refresh()

    def is_wall(self, y: int, x: int) -> bool:
        return self.board[y][x] == WALL

    def move_actor(self, actor: Actor, dy: int, dx: int) -> None:
        if dy == 0 and dx == 0:
            return

        ny = actor.y + dy
        nx = actor.x + dx

        if ny < 0:
            ny = self.height - 1
        elif ny >= self.height:
            ny = 0

        if nx < 0:
            nx = self.width - 1
        elif nx >= self.width:
            nx = 0

        if not self.is_wall(ny, nx):
            actor.y = ny
            actor.x = nx

    def can_move(self, actor: Actor, dy: int, dx: int) -> bool:
        if dy == 0 and dx == 0:
            return False

        ny = actor.y + dy
        nx = actor.x + dx

        if ny < 0:
            ny = self.height - 1
        elif ny >= self.height:
            ny = 0

        if nx < 0:
            nx = self.width - 1
        elif nx >= self.width:
            nx = 0

        return not self.is_wall(ny, nx)

    def handle_input(self, key: int) -> None:
        if key == curses.KEY_UP:
            self.next_direction = (-1, 0)
        elif key == curses.KEY_DOWN:
            self.next_direction = (1, 0)
        elif key == curses.KEY_LEFT:
            self.next_direction = (0, -1)
        elif key == curses.KEY_RIGHT:
            self.next_direction = (0, 1)

    def apply_player_direction(self) -> None:
        if self.next_direction and self.can_move(self.player, *self.next_direction):
            self.player.dy, self.player.dx = self.next_direction
            self.next_direction = None

        if not self.can_move(self.player, self.player.dy, self.player.dx):
            self.player.dy, self.player.dx = 0, 0

    def update_player(self) -> None:
        self.apply_player_direction()
        self.move_actor(self.player, self.player.dy, self.player.dx)
        cell = self.board[self.player.y][self.player.x]
        if cell == PELLET:
            self.score += 10
            self.level_pellets -= 1
            self.board[self.player.y][self.player.x] = EMPTY
        elif cell == POWER:
            self.score += 50
            self.level_pellets -= 1
            self.power_timer = 60
            self.board[self.player.y][self.player.x] = EMPTY

    def update_ghosts(self) -> None:
        for ghost in self.ghosts:
            candidates = [(-1, 0), (1, 0), (0, -1), (0, 1)]
            random.shuffle(candidates)

            def valid(move: tuple[int, int]) -> bool:
                dy, dx = move
                ny, nx = ghost.y + dy, ghost.x + dx
                if ny < 0 or ny >= self.height or nx < 0 or nx >= self.width:
                    return False
                return not self.is_wall(ny, nx)

            if self.power_timer == 0:
                candidates.sort(
                    key=lambda m: abs((ghost.y + m[0]) - self.player.y) + abs((ghost.x + m[1]) - self.player.x)
                )
            else:
                candidates.sort(
                    key=lambda m: -(abs((ghost.y + m[0]) - self.player.y) + abs((ghost.x + m[1]) - self.player.x))
                )

            for dy, dx in candidates:
                if valid((dy, dx)):
                    self.move_actor(ghost, dy, dx)
                    break

    def resolve_collisions(self) -> None:
        for ghost in self.ghosts:
            if ghost.y == self.player.y and ghost.x == self.player.x:
                if self.power_timer > 0:
                    self.score += 200
                    ghost.y, ghost.x = self.height // 2, self.width // 2
                else:
                    self.lives -= 1
                    self.player.y, self.player.x = self._find_spawn()
                    self.player.dy, self.player.dx = 0, 0
                    self.next_direction = None
                    time.sleep(0.3)
                    return

    def _find_spawn(self) -> tuple[int, int]:
        for y, row in enumerate(LEVEL_MAP):
            if "C" in row:
                return y, row.index("C")
        return self.height // 2, 1

    def run(self, stdscr: curses.window) -> None:
        curses.curs_set(0)
        curses.start_color()
        curses.use_default_colors()
        curses.init_pair(1, curses.COLOR_BLUE, -1)
        curses.init_pair(2, curses.COLOR_WHITE, -1)
        curses.init_pair(3, curses.COLOR_MAGENTA, -1)
        curses.init_pair(4, curses.COLOR_RED, -1)
        curses.init_pair(5, curses.COLOR_YELLOW, -1)
        curses.init_pair(6, curses.COLOR_CYAN, -1)

        stdscr.nodelay(True)
        stdscr.timeout(100)

        while self.lives > 0 and self.level_pellets > 0:
            while True:
                key = stdscr.getch()
                if key == -1:
                    break
                if key in (ord("q"), ord("Q")):
                    return
                self.handle_input(key)

            self.update_player()
            self.update_ghosts()
            self.resolve_collisions()
            if self.power_timer > 0:
                self.power_timer -= 1
            self.draw(stdscr)

        stdscr.nodelay(False)
        stdscr.timeout(-1)
        stdscr.addstr(self.height + 2, 0, "YOU WIN!" if self.level_pellets == 0 else "GAME OVER")
        stdscr.addstr(self.height + 3, 0, f"Final score: {self.score}")
        stdscr.addstr(self.height + 4, 0, "Press any key to exit")
        stdscr.getch()


def main() -> None:
    game = PackmanGame()
    curses.wrapper(game.run)


if __name__ == "__main__":
    main()
