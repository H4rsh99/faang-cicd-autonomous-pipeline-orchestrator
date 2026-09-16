import sys
import os
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from src.dag_engine import PipelineDAGEngine, CyclicDependencyError
from src.cas_cache import ContentAddressableCache
from src.flaky_detector import FlakyTestDetector
from src.pipeline_runner import ParallelPipelineRunner

def test_dag_topological_waves():
    steps = {
        "A": {"cmd": "echo A", "needs": []},
        "B": {"cmd": "echo B", "needs": ["A"]},
        "C": {"cmd": "echo C", "needs": ["A"]},
        "D": {"cmd": "echo D", "needs": ["B", "C"]}
    }
    dag = PipelineDAGEngine(steps)
    waves = dag.compute_execution_waves()

    assert len(waves) == 3
    assert waves[0] == ["A"]
    assert set(waves[1]) == {"B", "C"}
    assert waves[2] == ["D"]

def test_cyclic_dependency_detection():
    steps = {
        "A": {"cmd": "echo A", "needs": ["B"]},
        "B": {"cmd": "echo B", "needs": ["A"]}
    }
    dag = PipelineDAGEngine(steps)
    with pytest.raises(CyclicDependencyError):
        dag.compute_execution_waves()

def test_cas_build_cache():
    cache = ContentAddressableCache()
    step_hash = cache.compute_step_hash("build", "docker build .", {"ENV": "prod"})
    
    assert cache.get_cached_result(step_hash) is None

    cache.store_cached_result(step_hash, "Success")
    cached = cache.get_cached_result(step_hash)
    assert cached is not None
    assert cached["output"] == "Success"
    assert cached["cached"] is True

def test_flaky_test_quarantine():
    detector = FlakyTestDetector(min_runs=4)
    detector.record_test_run("test_pay", True)
    detector.record_test_run("test_pay", False)
    detector.record_test_run("test_pay", True)
    detector.record_test_run("test_pay", False)

    assert detector.is_flaky("test_pay") is True
    assert "test_pay" in detector.get_quarantine_list()

def test_parallel_pipeline_runner():
    pipeline = {
        "lint": {"cmd": "flake8", "needs": []},
        "test": {"cmd": "pytest", "needs": ["lint"]}
    }
    runner = ParallelPipelineRunner(pipeline, max_workers=2)
    res = runner.run_pipeline()

    assert res["status"] == "PIPELINE_SUCCESS"
    assert len(res["step_results"]) == 2
    assert res["step_results"]["lint"]["status"] == "SUCCESS"
