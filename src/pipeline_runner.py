import time
import sys
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List, Any, Optional

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from src.dag_engine import PipelineDAGEngine
from src.cas_cache import ContentAddressableCache
from src.flaky_detector import FlakyTestDetector

class ParallelPipelineRunner:
    """Multithreaded DAG Pipeline Coordinator with CAS Caching & Flaky Test Filtering."""

    def __init__(self, pipeline_config: Dict[str, Dict[str, Any]], max_workers: int = 4):
        self.pipeline_config = pipeline_config
        self.max_workers = max_workers
        self.dag_engine = PipelineDAGEngine(pipeline_config)
        self.cache = ContentAddressableCache()
        self.flaky_detector = FlakyTestDetector(min_runs=3)
        self.execution_results: Dict[str, Dict[str, Any]] = {}

    def _execute_step(self, step_name: str, config: Dict[str, Any], env_vars: Dict[str, str]) -> Dict[str, Any]:
        cmd = config.get("cmd", "")
        step_hash = self.cache.compute_step_hash(step_name, cmd, env_vars)

        # Check CAS Build Cache Hit
        cached = self.cache.get_cached_result(step_hash)
        if cached:
            return {
                "step_name": step_name,
                "status": "CACHE_HIT",
                "duration_sec": 0.001,
                "output": f"CACHE_HIT: Restored artifact for {step_name}",
                "cached": True
            }

        start_time = time.time()
        # Check if step is a flaky test and needs quarantine
        if self.flaky_detector.is_flaky(step_name):
            return {
                "step_name": step_name,
                "status": "QUARANTINED",
                "duration_sec": 0.01,
                "output": f"QUARANTINED: Flaky test {step_name} isolated to non-blocking queue",
                "cached": False
            }

        # Simulate execution
        time.sleep(0.1)  # Simulated execution delay
        duration = round(time.time() - start_time, 3)

        output = f"SUCCESS: Executed '{cmd}'"
        self.cache.store_cached_result(step_hash, output)

        return {
            "step_name": step_name,
            "status": "SUCCESS",
            "duration_sec": duration,
            "output": output,
            "cached": False
        }

    def run_pipeline(self, env_vars: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
        env_vars = env_vars or {}
        waves = self.dag_engine.compute_execution_waves()
        pipeline_start = time.time()
        
        for wave_idx, wave in enumerate(waves):
            # Execute steps in current wave in parallel using ThreadPoolExecutor
            with ThreadPoolExecutor(max_workers=min(self.max_workers, len(wave))) as executor:
                future_to_step = {
                    executor.submit(self._execute_step, step_name, self.pipeline_config[step_name], env_vars): step_name
                    for step_name in wave
                }
                for future in as_completed(future_to_step):
                    res = future.result()
                    self.execution_results[res["step_name"]] = res

        total_duration = round(time.time() - pipeline_start, 3)
        return {
            "status": "PIPELINE_SUCCESS",
            "waves_count": len(waves),
            "total_duration_sec": total_duration,
            "step_results": self.execution_results
        }
