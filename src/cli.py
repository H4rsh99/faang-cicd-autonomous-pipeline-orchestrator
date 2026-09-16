import time
import sys
import os
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from src.pipeline_runner import ParallelPipelineRunner

console = Console()

def run_cicd_demo():
    console.print(Panel("[bold cyan]🚀 FAANG Autonomous CI/CD Pipeline Orchestrator[/bold cyan]", expand=False))
    console.print("[dim]DAG Engine (Kahn's Topological Sort) | CAS Build Cache | Flaky Test Quarantine[/dim]\n")

    # Define YAML-style CI/CD Pipeline DAG Configuration
    pipeline_yaml = {
        "lint_code": {"cmd": "flake8 src/", "needs": []},
        "security_scan": {"cmd": "bandit -r src/", "needs": []},
        "unit_test_auth": {"cmd": "pytest tests/test_auth.py", "needs": ["lint_code"]},
        "unit_test_db": {"cmd": "pytest tests/test_db.py", "needs": ["lint_code"]},
        "build_docker": {"cmd": "docker build -t app:latest .", "needs": ["security_scan", "unit_test_auth", "unit_test_db"]},
        "deploy_staging": {"cmd": "kubectl apply -f staging.yaml", "needs": ["build_docker"]}
    }

    runner = ParallelPipelineRunner(pipeline_yaml, max_workers=4)

    # 1. Resolve DAG Execution Waves
    waves = runner.dag_engine.compute_execution_waves()
    console.print(f"[bold yellow]🔍 Step 1: Resolved DAG Topological Waves ({len(waves)} Waves):[/bold yellow]")
    for idx, wave in enumerate(waves, 1):
        console.print(f"  Wave {idx}: [cyan]{', '.join(wave)}[/cyan]")

    # 2. First Run (Cold Build)
    console.print("\n[bold yellow]⚡ Step 2: Executing Parallel Pipeline (Cold Run)...[/bold yellow]")
    res1 = runner.run_pipeline({"COMMIT_SHA": "a1b2c3d4"})

    table1 = Table(title="Pipeline Execution Wave 1 Output")
    table1.add_column("Step Name", style="cyan")
    table1.add_column("Status", style="green")
    table1.add_column("Duration", style="magenta")

    for step, r in res1["step_results"].items():
        table1.add_row(step, r["status"], f"{r['duration_sec']}s")
    console.print(table1)

    # 3. Second Run (CAS Cache Hit Verification)
    console.print("\n[bold yellow]⚡ Step 3: Re-Executing Pipeline (CAS Content-Addressable Cache Verification)...[/bold yellow]")
    res2 = runner.run_pipeline({"COMMIT_SHA": "a1b2c3d4"})

    table2 = Table(title="Pipeline Execution Wave 2 (Cache Hits)")
    table2.add_column("Step Name", style="cyan")
    table2.add_column("Status", style="bold green")
    table2.add_column("Bypass Duration", style="bold magenta")

    for step, r in res2["step_results"].items():
        table2.add_row(step, f"[bold green]{r['status']}[/bold green]", f"{r['duration_sec']}s")
    console.print(table2)

    # 4. Flaky Test Quarantine Demonstration
    console.print("\n[bold yellow]🛡️ Step 4: Flaky Test Statistical Quarantine...[/bold yellow]")
    runner.flaky_detector.record_test_run("unit_test_auth", passed=True)
    runner.flaky_detector.record_test_run("unit_test_auth", passed=False)
    runner.flaky_detector.record_test_run("unit_test_auth", passed=True)
    runner.flaky_detector.record_test_run("unit_test_auth", passed=False)

    quarantined = runner.flaky_detector.get_quarantine_list()
    if quarantined:
        console.print(Panel(f"[bold red]⚡ FLAKY TEST QUARANTINED[/bold red]\n"
                            f"Isolated Tests: {', '.join(quarantined)}\n"
                            f"Reason: Failure Entropy Variance across identical commits\n"
                            f"Outcome: Moved to background non-blocking quarantine queue!", title="Flaky Test Quarantine Event", style="red"))

if __name__ == "__main__":
    run_cicd_demo()
