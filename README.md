# Autonomous Edge-to-Workstation Java Refactoring with Executable Guardrails

> **Hypothesis:** Production runtime exceptions and architectural debt captured in observability pipelines (OpenTelemetry / Jaeger / Kafka) can be automatically triaged, refactored, and submitted as verified Pull Requests using low-power Edge GPUs (`3B`–`7B`) paired with deterministic verification gates (`ArchUnit 1.3` + `PMD 7`) and workstation escalation (`14B`).

---

## 1. The Core Hypothesis & Experimental Setup
Modern Java teams carry massive amounts of tightly coupled legacy code—services with `@Value` field injection, raw `DriverManager` / `ResultSet` loops, and swallowed `SQLException` blocks. While frontier cloud LLMs can refactor small snippets, sending proprietary enterprise source code and production stack traces to external APIs raises data-governance, latency, and recurring token-cost concerns.

This repository tests a **local-first, tiered AI engineering architecture**:
* **Edge Tier (`15W NVIDIA Jetson Orin Nano 8GB`):** Runs quantized `qwen2.5-coder:3b` (`8K` context) for fast, low-power first-pass code generation and boilerplate scaffolding.
* **Workstation Escalation Tier (`64GB RAM Workstation`):** Runs `qwen2.5-coder:7b` and `qwen2.5-coder:14b` locally via Ollama when smaller models hit compiler, generics, or multi-class wiring limits.
* **Deterministic Control Loop (`run_batch.py` + `fix_imports.py`):** Decomposes refactoring into bottom-up batches, normalizes Java 21 / Spring Boot 3.5 imports and generics deterministically, and unloads models (`keep_alive: 0`) between stages.

---

## 2. Why `ArchUnit 1.3` + `PMD 7` Are Essential (Preventing the "Green Build Illusion")
A critical discovery from our runs is that **`javac` compilation + unit tests alone are insufficient when evaluating LLM-generated code**:
* **The Green Build Illusion:** Left unchecked, `3B` and `7B` models frequently satisfy `mvnw test-compile` by leaving `@Value` field injection intact, leaking `java.sql.*` into `@Service` classes, or returning empty `List.of()` stubs.
* **ArchUnit 1.3 (Executable Architecture Fitness Function):** Enforces non-negotiable structural boundaries inside `ArchitectureGuardrailTest.java`:
  * Zero field-level `@Autowired` or `@Value` injection (`[JAVA-DI-001]`).
  * Zero `java.sql..`, `javax.sql..`, or `org.springframework.jdbc..` dependencies inside `@Service` classes (`[JAVA-DB-002]`).
  * Strict isolation of legacy facades from direct JDBC calls.
* **PMD 7 (Static Hygiene & Complexity Gate):** Blocks swallowed exceptions, `System.out.println` leftovers, unused imports, and high cyclomatic complexity automatically during `mvnw test`.

---

## 3. Empirical Progression: `3B` → `7B` → `14B`
Running identical refactoring tasks across model sizes revealed clear capability boundaries:

| Model Tier | Hardware | Strengths | Observed Failure Modes |
| :--- | :--- | :--- | :--- |
| **`qwen2.5-coder:3b`** | Jetson Orin Nano GPU (`15W`) | Fast (<10s) generation of Java `record` DTOs, custom exceptions, and initial class skeletons. | Hallucinates Spring Data `CrudRepository` instead of `NamedParameterJdbcTemplate`; occasionally writes empty `List.of()` stubs or duplicates `MockitoAnnotations.openMocks(this)` alongside `@ExtendWith(MockitoExtension.class)`. |
| **`qwen2.5-coder:7b`** | Workstation (`64GB RAM`) | Resolves cross-file type mismatches, constructor wiring, and Java 21 stream generics when fed concrete compiler errors. | Struggles with heavyweight Aider diff wrappers; requires clean single-file context and deterministic import normalization. |
| **`qwen2.5-coder:14b`** | Workstation (`64GB RAM`) | Highest single-pass architectural fidelity across multi-class Spring Boot 3.5 + Mockito interactions; ideal for Phase 0 planning. | Slower CPU prompt ingestion (~20 tok/s); best reserved for architectural planning and hard escalations rather than trivial DTOs. |

---

## 4. Key Engineering Conclusion: Models Are Frozen — Your Harness Learns
An open-weight LLM does not "learn" across retries—its weights are frozen. True reliability comes from **encoding operational discoveries into deterministic layers outside the model**:
1. **Promote Ad-Hoc Scripts to Declarative Recipes:** While this prototype captures import/generics normalizations in `fix_imports.py`, enterprise adoption should migrate deterministic fixes into **OpenRewrite (`rewrite.yml`)** recipes (e.g., `@MockBean` → `@MockitoBean`, Java 21 `Map.<String, Object>of(...)` type hints, and constructor-injection migrations).
2. **Externalize Institutional Rules:** Keep architectural rules in versioned **ArchUnit** test suites and **PMD 7** rulesets shared via a central Maven parent POM across all microservices.
3. **Cache Phase 0 Plans:** Generate a structured `.refactor-plan.json` (with exact interface signatures) once per incident so edge models never guess method names.

---

## 5. Branch Guide (Explore the Progression)
* **`main` (Current Branch):** Hypothesis, architecture documentation, harness scripts (`run_batch.py`, `fix_imports.py`, `phased_aider.py`), and `ArchitectureGuardrailTest.java`.
* **`legacy-baseline`:** Untouched `LegacyOrderReportService` with `@Value` field injection, `DriverManager.getConnection(...)`, swallowed `SQLException`, and the exact Spring Boot startup / ArchUnit failure output.
* **`refactored`:** Complete, zero-touch refactored Spring Boot `3.5.16` solution (`OrderSummary` record, `OrderQueryException`, `OrderReportRepository`, `JdbcOrderReportRepository` with `NamedParameterJdbcTemplate`, `@Retryable` `OrderReportService`, and `OrderReportServiceTest`) passing **9/9 JUnit 5, Mockito, ArchUnit 1.3, and PMD 7 gates**.

---

## 6. Scaling to Enterprise Production: Jaeger + Kafka + Autonomous PR Agents
To operationalize this pattern across hundreds of enterprise microservices:

```text
[Production Spring Boot Services]
        │  (OpenTelemetry Traces + Exceptions)
        ▼
[Jaeger / OTel Collector] ──► [Kafka Topic: prod.exceptions.triaged]
                                        │
                        ┌───────────────┴───────────────┐
                        ▼                               ▼
          [Deduplication & Fingerprinter]   [Policy & Risk Classifier]
          (Groups stack traces by root      (Filters transient noise vs.
           cause & service repo URL)         actionable code/DI defects)
                        │
                        ▼
        [Edge / Local Worker Pool (Jetson / On-Prem GPU)]
          1. Clones target repo & creates fix/<trace-id> branch
          2. Phase 0 Planner maps trace frames -> target classes
          3. Tiered LLM (3B -> 7B -> 14B) + OpenRewrite generates fix
          4. Runs `mvn test` (JUnit 5 + Mockito + ArchUnit + PMD 7)
                        │
                        ▼ (Only if 100% of fitness gates pass)
        [GitHub / GitLab API: Automated Pull Request]
          (Includes trace link, diff, ArchUnit/PMD report & test logs)
```

### Enterprise Safeguards for Autonomous PR Agents
* **Blast-Radius & Loop Prevention:** Deduplicate exceptions by stack-trace hash in Kafka/Redis and cap automated PRs per service per day.
* **Zero-Trust Verification Gate:** An agent is strictly prohibited from opening a PR unless `mvn test` (including `ArchUnit` + `PMD 7` + `Testcontainers` integration tests) exits `0`.
* **Human-in-the-Loop Merge Policy:** Agents open draft/reviewable PRs enriched with the Jaeger `traceId`, root-cause summary, and architectural compliance proof—developers review and merge, never auto-deploy to production.