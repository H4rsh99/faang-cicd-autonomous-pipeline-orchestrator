from collections import defaultdict, deque
from typing import Dict, List, Set, Any

class CyclicDependencyError(Exception):
    """Raised when pipeline steps contain circular dependency deadlocks."""
    pass

class PipelineDAGEngine:
    """FAANG-Scale Pipeline DAG Scheduler using Kahn's Topological Sort Algorithm."""

    def __init__(self, steps: Dict[str, Dict[str, Any]]):
        self.steps = steps  # step_name -> {"cmd": str, "needs": List[str]}
        self.in_degree: Dict[str, int] = {s: 0 for s in steps}
        self.adj_list: Dict[str, List[str]] = defaultdict(list)
        self._build_graph()

    def _build_graph(self):
        for step_name, config in self.steps.items():
            dependencies = config.get("needs", [])
            for dep in dependencies:
                if dep not in self.steps:
                    raise KeyError(f"Step '{step_name}' depends on non-existent step '{dep}'")
                self.adj_list[dep].append(step_name)
                self.in_degree[step_name] += 1

    def compute_execution_waves(self) -> List[List[str]]:
        """Resolves parallel execution waves using Kahn's Algorithm.
        
        Returns a list of waves: [[wave1_steps], [wave2_steps], ...]
        Steps within each wave have 0 unresolved dependencies and can execute in parallel.
        """
        in_deg = dict(self.in_degree)
        queue = deque([s for s, deg in in_deg.items() if deg == 0])
        waves: List[List[str]] = []
        processed_count = 0

        while queue:
            current_wave = list(queue)
            waves.append(current_wave)
            processed_count += len(current_wave)

            # Prepare next wave
            next_queue = deque()
            for node in current_wave:
                for neighbor in self.adj_list[node]:
                    in_deg[neighbor] -= 1
                    if in_deg[neighbor] == 0:
                        next_queue.append(neighbor)
            queue = next_queue

        if processed_count != len(self.steps):
            raise CyclicDependencyError("Circular dependency deadlock detected in CI/CD pipeline steps!")

        return waves
