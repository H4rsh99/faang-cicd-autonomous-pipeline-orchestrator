# FAANG Autonomous CI/CD Pipeline Orchestrator 🚀

> A production-grade CI/CD pipeline engine featuring **DAG Topological Wave Scheduling (Kahn's Algorithm)**, **Content-Addressable Storage (CAS) SHA-256 Build Caching**, **Multithreaded Parallel Step Execution**, and **Statistical Flaky Test Quarantine Filtering** (similar to GitHub Actions Engine / Tekton Pipelines / CircleCI / Dagger).

---

## 🏗️ Architecture Overview

```
                          ┌─────────────────────────────────┐
                          │   YAML Pipeline Definition      │
                          └────────────────┬────────────────┘
                                           │ Parse DAG Steps & Needs
                                           ▼
┌────────────────────────────────────────────────────────────────────────────────┐
│             DAG Topological Scheduler Engine (dag_engine.py)                   │
│ - Kahn's Algorithm Topological Sort                                            │
│ - Resolves parallel execution waves: [[Wave 1], [Wave 2], [Wave 3]]            │
│ - Circular Dependency Deadlock Detection                                       │
└──────────────────────────────────┬─────────────────────────────────────────────┘
                                   │ Execution Waves
                                   ▼
┌────────────────────────────────────────────────────────────────────────────────┐
│         Content-Addressable Storage (CAS) Build Cache (cas_cache.py)           │
│ - Hash = SHA256(step_name + command + env_vars + input_files)                  │
│ - Cache Hit ──► Restores pre-computed artifact in 0.001s                       │
└──────────────────────────────────┬─────────────────────────────────────────────┘
                                   │ Cache Miss
                                   ▼
┌────────────────────────────────────────────────────────────────────────────────┐
│      Statistical Flaky Test Quarantine Classifier (flaky_detector.py)          │
│ - Failure Rate Entropy: P(fail | commit) in (0.05, 0.95)                       │
│ - Isolates flaky tests into non-blocking background queue                      │
└──────────────────────────────────┬─────────────────────────────────────────────┘
                                   │ Verified Steps
                                   ▼
┌────────────────────────────────────────────────────────────────────────────────┐
│            Parallel Execution Coordinator (pipeline_runner.py)                │
│ - ThreadPoolExecutor multithreaded step execution                              │
│ - Real-time Status: [SUCCESS | CACHE_HIT | QUARANTINED | FAILED]               │
└────────────────────────────────────────────────────────────────────────────────┘
```

---

## 🧮 Kahn's Topological Sorting Algorithm & Flaky Test Entropy

### 1. Kahn's Algorithm (Topological Sort)
For a set of pipeline steps $V$ and dependency directed edges $E$:
1. Compute in-degree $in(v)$ for all $v \in V$.
2. Push all nodes with $in(v) = 0$ into **Wave 1**.
3. For each executed node $u \in \text{Wave}_k$, decrement in-degree $in(w)$ for neighbors $(u, w) \in E$.
4. Collect new nodes with $in(w) = 0$ into **Wave $k+1$**.

### 2. Flaky Test Entropy Classification
If a test $T$ exhibits failure variance across identical git commits:

$$\text{Fail Rate} P(\text{fail} \mid \text{commit}) = \frac{\sum \text{Failures}}{\sum \text{Commit Runs}}$$

$$\text{Classification} = \begin{cases} \text{FLAKY\_QUARANTINE}, & 0.05 \le P(\text{fail} \mid \text{commit}) \le 0.95 \\ \text{STABLE\_PASS}, & P(\text{fail}) < 0.05 \\ \text{CONSISTENT\_FAIL}, & P(\text{fail}) > 0.95 \end{cases}$$

---

## 🚀 Step-by-Step Setup Guide

### 1. Prerequisites
- Python 3.9+ installed.

### 2. Install Dependencies
Navigate into the project directory and install requirements:

```bash
cd faang-cicd-autonomous-pipeline-orchestrator
pip install -r requirements.txt
```

---

## 💻 Usage & Execution

Run the interactive CI/CD pipeline orchestrator CLI demo:

```bash
python src/cli.py
```

### Programmatic Integration Example

```python
from src.pipeline_runner import ParallelPipelineRunner

pipeline_yaml = {
    "lint": {"cmd": "flake8 src/", "needs": []},
    "test": {"cmd": "pytest tests/", "needs": ["lint"]},
    "build": {"cmd": "docker build .", "needs": ["test"]}
}

runner = ParallelPipelineRunner(pipeline_yaml, max_workers=4)
results = runner.run_pipeline({"COMMIT_SHA": "a1b2c3d4"})

for step, r in results["step_results"].items():
    print(f"Step: {step} | Status: {r['status']} | Duration: {r['duration_sec']}s")
```

---

## 🧪 Running Unit Tests

Execute the full pytest suite:

```bash
python -m pytest tests/
```

---

## 💡 Key Engineering Takeaways

1. **Topological Wave Execution**: Uses Kahn's algorithm to compute independent execution waves, accelerating build speed by running non-dependent stages concurrently.
2. **CAS Build Caching**: Computes SHA-256 hashes of command inputs and environment variables to bypass execution on cache hits ($0.001\text{s}$).
3. **Flaky Test Quarantine**: Prevents developer friction by automatically isolating erratic tests into a non-blocking queue.
