import os
import json
import shutil
import subprocess
import urllib.request
from pathlib import Path
from fix_imports import auto_fix_imports

OLLAMA_HOST = os.environ["OLLAMA_API_BASE"].rstrip("/")
OLLAMA_URL = f"{OLLAMA_HOST}/api/generate"
PLANNER_MODEL = "qwen2.5-coder3b-8k:latest"
AIDER_MODEL = "ollama/qwen2.5-coder3b-8k"

def sanitize():
    stray = Path("path/to")
    if stray.exists():
        for f in stray.rglob("*.java"):
            dest = Path(".") / f.relative_to(stray)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, dest)
        shutil.rmtree("path", ignore_errors=True)

def run_maven(goal: str) -> tuple[bool, str]:
    sanitize()
    auto_fix_imports("src")
    res = subprocess.run(["cmd", "/c", "mvnw.cmd", goal], capture_output=True, text=True)
    if res.returncode == 0:
        return True, res.stdout
    errors = [
        line for line in (res.stdout + "\n" + res.stderr).splitlines()
        if line.startswith("[ERROR]") or "cannot find symbol" in line or "AssertionFailedError" in line or "violated" in line
    ]
    return False, "\n".join(errors[:25])

def generate_dynamic_plan() -> list[dict]:
    conventions = Path(".aider.conventions.md", ".aider-blueprint.md").read_text(encoding="utf-8")
    log_text = Path("captured-runtime.log").read_text(encoding="utf-8", errors="ignore")[-1500:]
    sources = "\n\n".join(
        f"// {p.as_posix()}\n" + p.read_text(encoding="utf-8")
        for p in Path("src/main/java").rglob("*.java")
        if p.name != "DemoApplication.java"
    )

    prompt = (
        "Decompose this Spring Boot refactoring into 4 sequential bottom-up phases under package `com.example.demo.report`:\n"
        "Phase 1: Create `src/main/java/com/example/demo/report/OrderSummary.java` (as `public record OrderSummary(long id, String customerName, double totalAmount) {}`) and `src/main/java/com/example/demo/report/OrderQueryException.java`.\n"
        "Phase 2: Create `src/main/java/com/example/demo/report/OrderReportRepository.java` (interface) and `src/main/java/com/example/demo/report/JdbcOrderReportRepository.java` (`@Repository` injecting `NamedParameterJdbcTemplate` via constructor, querying with `:region` and `Map.of(\"region\", region)` — NO `DriverManagerDataSource`, NO `DataSource`, NO inner classes, do NOT touch `LegacyOrderReportService.java` yet).\n"
        "Phase 3: Create `src/main/java/com/example/demo/report/OrderReportService.java` (`@Service` with constructor-injected `OrderReportRepository`, `@Retryable`, and `OrderQueryException`) AND update `src/main/java/com/example/demo/legacy/LegacyOrderReportService.java` to delegate to `OrderReportService` via constructor injection with zero `java.sql` or `@Value`.\n"
        "Phase 4: Create `src/test/java/com/example/demo/report/OrderReportServiceTest.java` (pure Mockito JUnit 5 test mocking `OrderReportRepository`).\n\n"
        f"Conventions:\n{conventions}\n\nLog:\n{log_text}\n\nSource:\n{sources}\n\n"
        "Return ONLY a JSON object with key `phases` containing an array of objects, each with keys: "
        "`phase` (string), `files` (list of forward-slash Maven paths), and `instructions` (string)."
    )

    print(f"[PHASE 0] Sending planning request to {OLLAMA_URL} ({PLANNER_MODEL})...")
    req = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps({
            "model": PLANNER_MODEL,
            "prompt": prompt,
            "format": "json",
            "stream": False,
            "options": {"temperature": 0.1, "num_ctx": 8192, "num_predict": 800},
        }).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(json.loads(resp.read().decode("utf-8"))["response"])
    return data.get("phases", [])

def execute_phased_refactoring():
    phases = generate_dynamic_plan()
    if not phases:
        print("[ERROR] Planner returned empty phases.")
        return

    print(f"[PLAN READY] {len(phases)} phases planned.")
    completed_files = set()

    for idx, step in enumerate(phases, start=1):
        is_last = idx == len(phases)
        mvn_goal = "test" if is_last else "test-compile"

        raw_files = [f.replace("\\", "/").strip() for f in step.get("files", []) if f.endswith(".java")]
        target_files = [
            f if f.startswith(("src/main/java/", "src/test/java/"))
            else (f"src/test/java/{f}" if f.endswith("Test.java") else f"src/main/java/{f}")
            for f in raw_files
        ]

        print(f"\n==========================================")
        print(f"[PHASE {idx}/{len(phases)}] {step.get('phase')} -> {target_files}")

        for rel in target_files:
            p = Path(rel)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.touch(exist_ok=True)

        prompt = (
            f"Execute ONLY this phase: {step.get('phase')}\n"
            f"Requirements:\n{step.get('instructions')}\n"
            "Obey `.aider.conventions.md`. Never use `@Value`, `@Autowired`, `DriverManager`, or `path/to/`.\n\n"
            "CRITICAL OUTPUT FORMAT: For every file below, print its exact filepath on the line immediately before ```java:\n"
            + "\n".join(target_files)
        )

        for attempt in range(1, 4):
            # On final-phase retry (ArchUnit / PMD / JUnit failure), unlock all earlier files so Aider can fix them
            editable_files = sorted(completed_files | set(target_files)) if (is_last and attempt > 1) else target_files
            read_context = [f for f in completed_files if Path(f).exists() and f not in editable_files]
            read_flags = [item for r in [".aider.conventions.md", ".aider-blueprint.md", *read_context] for item in ("--read", r)]

            subprocess.run([
                "aider",
                "--model", AIDER_MODEL,
                "--edit-format", "whole",
                "--map-tokens", "0",
                "--no-suggest-shell-commands",
                "--no-detect-urls",
                *read_flags,
                "--message", prompt,
                "--yes",
                "--no-auto-commits",
                *editable_files,
            ])

            passed, errors = run_maven(mvn_goal)
            if passed:
                print(f"[PASS] Phase {idx} verified via `mvnw.cmd {mvn_goal}`!")
                completed_files.update(target_files)
                break

            print(f"[RETRY] Phase {idx} attempt {attempt} failed:\n{errors}\n")
            prompt = (
                f"{step.get('instructions')}\n\nFix these exact Maven / ArchUnit / PMD errors:\n{errors}\n\n"
                "CRITICAL OUTPUT FORMAT: Print the exact filepath on the line immediately before ```java:\n"
                + "\n".join(editable_files)
            )
        else:
            print(f"[STOPPED] Phase {idx} failed after 3 attempts.")
            return

    print("\n[ALL PHASES GREEN] Dynamic phased Aider refactoring passed JUnit, ArchUnit, and PMD 7!")

if __name__ == "__main__":
    execute_phased_refactoring()