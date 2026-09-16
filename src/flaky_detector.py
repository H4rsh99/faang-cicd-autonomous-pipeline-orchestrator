from typing import Dict, List, Any

class FlakyTestDetector:
    """Statistical Flaky Test Detector calculating entropy across git commit runs."""

    def __init__(self, min_runs: int = 5, flaky_threshold: float = 0.20):
        self.min_runs = min_runs
        self.flaky_threshold = flaky_threshold
        # test_name -> list of pass(True)/fail(False) boolean outcomes
        self.test_history: Dict[str, List[bool]] = {}

    def record_test_run(self, test_name: str, passed: bool):
        if test_name not in self.test_history:
            self.test_history[test_name] = []
        self.test_history[test_name].append(passed)

    def is_flaky(self, test_name: str) -> bool:
        """Determines if a test is flaky based on failure variance across runs."""
        history = self.test_history.get(test_name, [])
        if len(history) < self.min_runs:
            return False

        fails = sum(1 for passed in history if not passed)
        fail_rate = fails / len(history)

        # Flaky if test fails sometimes (e.g. 5% - 95%) instead of consistently passing (0%) or failing (100%)
        return 0.05 <= fail_rate <= 0.95

    def get_quarantine_list(self) -> List[str]:
        """Returns list of tests flagged for quarantine."""
        return [t for t in self.test_history if self.is_flaky(t)]
