from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Callable

from core.grid import Grid
from core.path import Path

import heapq


@dataclass(slots=True)
class Agent:
    name: str

    def find_path(
        self, grid: Grid, start: tuple[int, int], goal: tuple[int, int]
    ) -> Path:
        raise NotImplementedError


class ExampleAgent(Agent):
    def __init__(self):
        super().__init__("Example")

    def find_path(
        self, grid: Grid, start: tuple[int, int], goal: tuple[int, int]
    ) -> Path:
        nodes = [start]
        while nodes[-1] != goal:
            r, c = nodes[-1]
            neighbors = grid.neighbors4(r, c)

            min_dist = min(grid.manhattan(t.pos, goal) for t in neighbors)
            best_tiles = [
                tile for tile in neighbors if grid.manhattan(tile.pos, goal) == min_dist
            ]
            best_tile = best_tiles[random.randint(0, len(best_tiles) - 1)]

            nodes.append(best_tile.pos)

        return Path(nodes)


class DFSAgent(Agent):
    def __init__(self):
        super().__init__("DFS")

    def find_path(
        self, grid: Grid, start: tuple[int, int], goal: tuple[int, int]
    ) -> Path:
        visited = set()
        path = []

        def dfs(current):
            visited.add(current)
            path.append(current)

            if current == goal:
                return True

            r, c = current
            neighbors = []

            # E, S, W, N
            for dr, dc in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
                nr, nc = r + dr, c + dc
                pos = (nr, nc)

                if grid.in_bounds(nr, nc) and pos not in visited:
                    cost = grid.get(nr, nc).cost
                    neighbors.append((cost, pos))

            # pohlepno sortiranje
            neighbors.sort(key=lambda x: x[0])  # po ceni, E-S-W-N ostaje redosled

            for _, next_pos in neighbors:
                if dfs(next_pos):
                    return True

            # backtracking
            path.pop()
            return False

        dfs(start)
        return Path(path)

    # def find_path_iter(
    #     self, grid: Grid, start: tuple[int, int], goal: tuple[int, int]
    # ) -> Path:
    #     stack = [(start, [start])]
    #     visited = set()

    #     while stack:
    #         current, path = stack.pop()

    #         if current in visited:
    #             continue

    #         visited.add(current)

    #         if current == goal:
    #             return Path(path)

    #         r, c = current
    #         neighbors = []

    #         # E, S, W, N
    #         for dr, dc in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
    #             nr, nc = r + dr, c + dc
    #             pos = (nr, nc)

    #             if grid.in_bounds(nr, nc) and pos not in visited:
    #                 cost = grid.get(nr, nc).cost
    #                 neighbors.append((cost, pos))

    #         # sort by cost, then direction
    #         neighbors.sort(key=lambda x: x[0])

    #         # push in reverse order (stack = LIFO)
    #         for _, next_pos in reversed(neighbors):
    #             stack.append((next_pos, path + [next_pos]))

    #     return Path([])  # no path found


class BranchAndBoundAgent(Agent):
    def __init__(self):
        super().__init__("BranchAndBound")

    def find_path(
        self, grid: Grid, start: tuple[int, int], goal: tuple[int, int]
    ) -> Path:
        frontier = []
        parents = {}
        least_cost = {}
        heapq.heappush(frontier, (0, 1, start))
        while frontier:
            cost, length, current = heapq.heappop(frontier)
            if current == goal:
                path = []
                temp = goal
                while temp != start:
                    path.append(temp)
                    temp = parents[temp]
                path.append(start)
                path.reverse()
                return Path(path)

            r, c = current
            for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                nr, nc = r + dr, c + dc
                new_tup = (nr, nc)
                if 0 <= nr < grid.rows and 0 <= nc < grid.cols:
                    new_cost = cost + grid.tiles[nr][nc].cost
                    if new_tup not in least_cost or least_cost[new_tup] > new_cost:
                        least_cost[new_tup] = new_cost
                        heapq.heappush(frontier, (new_cost, length + 1, new_tup))
                        parents[new_tup] = current
        return Path([])

class AStar(Agent):
    def __init__(self):
        super().__init__("AStar")

    def manhattan(self, start: tuple[int, int], goal: tuple[int, int]) -> int:
        return abs(start[0] - goal[0]) + abs(start[1] - goal[1])

    def find_path(
        self, grid: Grid, start: tuple[int, int], goal: tuple[int, int]
    ) -> Path:
        frontier = []
        parents = {}
        least_cost = {}
        least_cost[start] = (0, 1)
        heapq.heappush(
            frontier, (0 + self.manhattan(start, goal), 0, 1, random.random(), start)
        )
        while frontier:
            _, cost, length, _, current = heapq.heappop(frontier)
            if current == goal:
                path = []
                temp = goal
                while temp != start:
                    path.append(temp)
                    temp = parents[temp]
                path.append(start)
                path.reverse()
                return Path(path)

            r, c = current
            for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                nr, nc = r + dr, c + dc
                nxt = (nr, nc)

                if 0 <= nr < grid.rows and 0 <= nc < grid.cols:
                    new_cost = cost + grid.tiles[nr][nc].cost
                    new_len = length + 1

                    if (
                        nxt not in least_cost
                        or new_cost < least_cost[nxt][0]
                        or (
                            new_cost == least_cost[nxt][0]
                            and new_len < least_cost[nxt][1]
                        )
                    ):
                        least_cost[nxt] = (new_cost, new_len)
                        parents[nxt] = current
                        heapq.heappush(
                            frontier,
                            (
                                new_cost + self.manhattan(nxt, goal),
                                new_cost,
                                new_len,
                                random.random(),
                                nxt,
                            ),
                        )
        return Path([])


AGENTS: dict[str, Callable[[], Agent]] = {
    "Example": ExampleAgent,
    "DFS": DFSAgent,
    "BranchAndBound": BranchAndBoundAgent,
    "AStar": AStar,
}


def create_agent(name: str) -> Agent:
    if name not in AGENTS:
        raise ValueError(
            f"Unknown agent '{name}'. Available: {', '.join(AGENTS.keys())}"
        )
    return AGENTS[name]()
