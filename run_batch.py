import argparse
import json
import os
import re
import subprocess
import urllib.request
from pathlib import Path
from fix_imports import auto_fix_imports

LOCAL_OLLAMA = "http://localhost:11434"
JETSON_OLLAMA = "http://192.168.1.171:11434"

PLANNER_MODEL = "qwen2.5-coder:14b"
EDGE_MODEL = "qwen2.5-coder3b-8k"
HEAVY_MODEL = "qwen2.5-coder:7b"

def call_ollama(host: str, model: str, prompt: str, keep_alive: str | int = "5m") -> str:
    payload = json.dumps({
        "model": model,
        "prompt": prompt,
        "stream": False,
        "keep_alive": keep_alive,
        "options": {"temperature": 0.1, "num_ctx": 4096}
    }).encode("utf-8")
    req = urllib.request.Request(f"{host}/api/generate", data=payload, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as resp:
        return json.loads(resp.read().decode("utf-8")).get("response", "")

def unload_model(host: str, model: str):
    try:
        call_ollama(host, model, "", keep_alive=0)
        print(f"[UNLOAD] Unloaded {model} from {host}")
    except Exception:
        pass

def extract_java(response: str) -> str:
    m = re.search(r"```[a-zA-Z]*\s+([\s\(\S\)]*?)```", response)
    if m:
        return m.group(1).strip() + "\n"
    if "package " in response:
        return response[response.index("package "):].strip() + "\n"
    return ""

def run_maven(goal: str, expected_files: list[str] = ()) -> tuple[bool, str]:
    auto_fix_imports("src")
    missing_targets = [f for f in expected_files if not Path(f).exists()]
    if missing_targets:
        return False, "Model did not generate expected files: " + ", ".join(missing_targets)
    empty_files = [
        p.as_posix() for p in Path("src/main/java").rglob("*.java")
        if not re.search(r"\bpublic\s+(?:final\s+|abstract\s+)?(?:class|interface|record|enum)\s+\w+", p.read_text(encoding="utf-8-sig"))
    ]
    if empty_files:
        return False, "Missing public class/interface/record in: " + ", ".join(empty_files)
    for p in Path("src/main/java").rglob("*.java"):
        src = p.read_text(encoding="utf-8-sig")
        if "@Service" in src:
            for field_name in re.findall(r"private\s+final\s+\w+\s+(\w+)\s*;", src):
                if f"{field_name}." not in src:
                    return False, f"Stubbed @Service in {p.as_posix()}: injected field '{field_name}' is never invoked!"
    res = subprocess.run(["cmd", "/c", "mvnw.cmd", goal], capture_output=True, encoding="utf-8", errors="replace")
    if res.returncode == 0:
        return True, ""
    errs = [ln for ln in (res.stdout + "\n" + res.stderr).splitlines() if "[ERROR]" in ln or "Violation" in ln or "ERROR" in ln]
    return False, "\n".join(errs[:25])

def generate_file(target_file: str, read_files: list[str], task_instructions: str, host: str, model: str):
    p = Path(target_file)
    p.parent.mkdir(parents=True, exist_ok=True)
    pkg = p.parent.as_posix().split("/java/", 1)[1].replace("/", ".")
    ctx_blocks = []
    for rf in read_files:
        if Path(rf).exists():
            ctx_blocks.append(f"--- {rf} ---\n{Path(rf).read_text(encoding='utf-8-sig')}")
    current_code = p.read_text(encoding="utf-8-sig") if p.exists() else ""
    prompt = (
        f"You are a senior Java 21 / Spring Boot 3.5 architect.\n"
        f"Target file: {target_file} (package {pkg})\n\n"
        f"Context files:\n" + "\n\n".join(ctx_blocks) + "\n\n"
        f"Current content of {target_file}:\n{current_code}\n\n"
        f"Task:\n{task_instructions}\n\n"
        f"CRITICAL: Output ONLY a single fenced ```java code block containing the complete, compilable Java file for {target_file}. No explanations."
    )
    raw = call_ollama(host, model, prompt)
    code = extract_java(raw)
    if code:
        p.write_text(code, encoding="utf-8")
        print(f"[WROTE] {target_file} ({len(code.splitlines())} lines) via {model}")
    else:
        print(f"[WARN] No ```java block returned for {target_file}")

def run_stage_refactor():
    steps = [
        ("Domain DTO & Exception", [
            ("src/main/java/com/example/demo/OrderSummary.java", "Create public record OrderSummary(Long id, String customerName, double totalAmount) in package com.example.demo."),
            ("src/main/java/com/example/demo/OrderQueryException.java", "Create public class OrderQueryException extends RuntimeException with constructors (String message) and (String message, Throwable cause) in package com.example.demo.")
        ]),
        ("Repository Interface & JDBC Adapter", [
            ("src/main/java/com/example/demo/OrderReportRepository.java", "Create public interface OrderReportRepository with method List<OrderSummary> query(String region); in package com.example.demo."),
            ("src/main/java/com/example/demo/JdbcOrderReportRepository.java", "Create @Repository public class JdbcOrderReportRepository implements OrderReportRepository with constructor-injected private final NamedParameterJdbcTemplate jdbcTemplate. Implement query(String region) executing SELECT id, customer_name, total_amount FROM orders WHERE region = :region using MapSqlParameterSource and mapping rows to OrderSummary.")
        ]),
        ("Service & Legacy Facade", [
            ("src/main/java/com/example/demo/OrderReportService.java", "Create @Service public class OrderReportService with constructor-injected private final OrderReportRepository repository. Annotate public List<OrderSummary> getOrdersByRegion(String region) with @Retryable(retryFor = TransientDataAccessException.class, maxAttempts = 3, backoff = @Backoff(delay = 200)). Inside, call repository.query(region), rethrow TransientDataAccessException directly, and catch non-transient DataAccessException to throw new OrderQueryException(\"Failed to query orders for region: \" + region, e)."),
            ("src/main/java/com/example/demo/legacy/LegacyOrderReportService.java", "Refactor LegacyOrderReportService in package com.example.demo.legacy. Remove all @Value fields, executeRawQuery, and java.sql imports. Annotate with @Service, inject private final OrderReportService orderReportService via constructor, and delegate getOrdersByRegion(String region) to orderReportService.getOrdersByRegion(region).")
        ])
    ]
    for title, targets in steps:
        print(f"\n=== BATCH 1: {title} ===")
        for attempt in range(1, 4):
            host = JETSON_OLLAMA if attempt == 1 else LOCAL_OLLAMA
            model = EDGE_MODEL if attempt == 1 else HEAVY_MODEL
            all_main = [x.as_posix() for x in Path("src/main/java").rglob("*.java") if x.name != "DemoApplication.java"]
            for tf, instr in targets:
                ctx = [".aider.conventions.md"] + [m for m in all_main if m != tf]
                generate_file(tf, ctx, instr, host, model)
            ok, errs = run_maven("test-compile", [t[0] for t in targets])
            if ok:
                print(f"[PASS] {title} compiled cleanly on attempt {attempt}!")
                break
            print(f"[RETRY] Attempt {attempt} failed:\n{errs}")
            for i in range(len(targets)):
                targets[i] = (targets[i][0], targets[i][1] + f"\nFix compiler error:\n{errs}")
        else:
            print(f"[STOPPED] {title} failed after 3 attempts.")
            break
    unload_model(JETSON_OLLAMA, EDGE_MODEL)
    unload_model(JETSON_OLLAMA, EDGE_MODEL)

def run_stage_test():
    print("\n=== BATCH 2: Mockito Unit Tests + ArchUnit + PMD 7 ===")
    tf = "src/test/java/com/example/demo/OrderReportServiceTest.java"
    instr = (
        "Write a pure JUnit 5 + Mockito unit test class OrderReportServiceTest in package com.example.demo annotated with @ExtendWith(MockitoExtension.class). "
        "Declare @Mock private OrderReportRepository repository; and @InjectMocks private OrderReportService orderReportService;. "
        "Do NOT use @SpringBootTest, @MockBean, @Autowired, ResultSet, or inner exception classes. Import org.springframework.dao.QueryTimeoutException. "
        "Include 3 @Test methods: "
        "1) normal delegation stubbing when(repository.query(\"North\")).thenReturn(List.of(new OrderSummary(1L, \"Alice\", 150.0))); "
        "2) transient QueryTimeoutException propagating directly via assertThrows(QueryTimeoutException.class, () -> orderReportService.getOrdersByRegion(\"South\")); "
        "3) non-transient DataRetrievalFailureException wrapped into OrderQueryException via assertThrows(OrderQueryException.class, () -> orderReportService.getOrdersByRegion(\"East\"))."
    )
    for attempt in range(1, 4):
        all_main = [x.as_posix() for x in Path("src/main/java").rglob("*.java") if x.name != "DemoApplication.java"]
        generate_file(tf, [".aider.conventions.md"] + all_main, instr, JETSON_OLLAMA, EDGE_MODEL)
        ok, errs = run_maven("test", [tf])
        if ok:
            print(f"[ALL GATES GREEN] Batch 2 passed JUnit 5, Mockito, ArchUnit, and PMD 7 on attempt {attempt}!")
            break
        print(f"[RETRY] Batch 2 attempt {attempt} failed:\n{errs}")
        instr += f"\nFix failure:\n{errs}"
    unload_model(JETSON_OLLAMA, EDGE_MODEL)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices=["refactor", "test", "all"], default="all")
    args = parser.parse_args()
    if args.stage in ("refactor", "all"):
        run_stage_refactor()
    if args.stage in ("test", "all"):
        run_stage_test()