"""Completar cotas e busca LC-FIFO. A infraestrutura xa está resolta."""
from __future__ import annotations
import heapq
import random
from .Problem import Problem

Result = tuple[int, tuple[str, ...], int]


class Solver:
    def __init__(self, problem: Problem, centers: tuple[str, ...]):
        if not centers or len(set(centers)) != len(centers):
            raise ValueError("Expected distinct centers")
        if any(center not in problem.names for center in centers):
            raise ValueError("Unknown center")
        self.problem = problem
        self.centers = tuple(sorted(centers))
        self.points = tuple(name for name in problem.names if name not in self.centers)
        self.capacity = (len(self.points) + len(self.centers) - 1) // len(self.centers)
        self.costs = tuple(tuple(problem.costs[problem.index(point)][problem.index(center)]
                                for center in self.centers) for point in self.points)

    def partial_cost(self, allocation: tuple[int, ...]) -> int:
        """allocation[i] é o índice do centro asignado a points[i]."""
        return sum(self.costs[i][center] for i, center in enumerate(allocation))

    def _occupancy(self, allocation: tuple[int, ...]) -> list[int]:
        """Número de apoios asignados a cada centro nun prefixo."""
        occupancy = [0] * len(self.centers)
        for center in allocation:
            occupancy[center] += 1
        return occupancy

    def lower_bound(self, allocation: tuple[int, ...], mode: str) -> int:
        """Cota inferior TRIVIAL ou PRECISE dun prefixo válido, incluído o baleiro."""
        g = self.partial_cost(allocation)
        if mode.upper() == "TRIVIAL":
            return g
        # PRECISE: relaxación de capacidades (centro máis próximo para cada pendente).
        return g + sum(min(self.costs[i]) for i in range(len(allocation), len(self.points)))

    def upper_bound(self, allocation: tuple[int, ...], mode: str) -> int:
        """Cota superior TRIVIAL ou PRECISE (completado aleatorio válido).

        Nunha folla é o custo exacto."""
        g = self.partial_cost(allocation)
        pending = range(len(allocation), len(self.points))
        if not pending:
            return g
        if mode.upper() == "TRIVIAL":
            worst = max(self.costs[i][j] for i in pending for j in range(len(self.centers)))
            return g + len(pending) * worst
        # PRECISE: completado aleatorio válido, sen modificar o estado orixinal.
        occupancy = self._occupancy(allocation)
        total = g
        for i in pending:
            free = [j for j, used in enumerate(occupancy) if used < self.capacity]
            j = random.choice(free)
            occupancy[j] += 1
            total += self.costs[i][j]
        return total

    def solve(self, mode: str) -> Result:
        """Devolve (custo, tupla de nomes dos centros, nodos expandidos).

        A posición i da tupla corresponde a self.points[i]. Aplicar LC-FIFO
        e contar os estados que se expanden.
        Reiniciar a cola, cotas globais e contadores en cada chamada.
        """
        mode = mode.upper()
        n = len(self.points)
        if n == 0:
            return 0, (), 0

        # Os centros están ordenados, polo que comparar tuplas de índices
        # equivale a comparar lexicograficamente as tuplas de nomes.
        best_cost = self.upper_bound((), mode)  # cota global (custo alcanzable)
        best_allocation: tuple[int, ...] | None = None  # mellor folla atopada
        leaf_cost = 0  # custo de best_allocation
        expanded = 0
        counter = 0  # orde de inserción para o desempate FIFO

        root = ()
        lb = self.lower_bound(root, mode)
        ub = self.upper_bound(root, mode)
        # Prioridade (lb + ub) / 2; compárase lb + ub para evitar flotantes.
        queue: list[tuple[int, int, tuple[int, ...], int]] = [(lb + ub, counter, root, lb)]

        while queue:
            _, _, allocation, lb = heapq.heappop(queue)
            # Poda: só se descarta se non pode igualar nin mellorar a mellor solución.
            if lb > best_cost:
                continue
            expanded += 1
            occupancy = self._occupancy(allocation)
            for j in range(len(self.centers)):
                if occupancy[j] >= self.capacity:
                    continue
                child = allocation + (j,)
                if len(child) == n:
                    # Folla: custo exacto.
                    cost = self.partial_cost(child)
                    if (best_allocation is None or cost < leaf_cost
                            or cost == leaf_cost and child < best_allocation):
                        leaf_cost, best_allocation = cost, child
                        best_cost = min(best_cost, cost)
                    continue
                child_lb = self.lower_bound(child, mode)
                if child_lb > best_cost:
                    continue
                child_ub = self.upper_bound(child, mode)
                if child_ub < best_cost:
                    best_cost = child_ub
                counter += 1
                heapq.heappush(queue, (child_lb + child_ub, counter, child, child_lb))

        assert best_allocation is not None
        return best_cost, tuple(self.centers[j] for j in best_allocation), expanded
