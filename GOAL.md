# Architectural Refactoring Goal

Inspect the repository's `pom.xml`, `CONVENTIONS.md`, ArchUnit tests, and existing source code to identify any legacy service classes that couple business logic with low-level persistence (`java.sql.*`, `DataSource`, `DriverManager`) or hardcoded `@Value` database properties. Refactor every identified legacy service into a clean, layered Spring Boot architecture while preserving backward compatibility for callers.

## General Refactoring Pattern
1. **Domain Model & Errors:** Extract immutable DTOs (`record`) matching the legacy query projections and define custom unchecked domain exceptions (`RuntimeException` subclasses) for non-transient persistence failures.
2. **Persistence Boundary:** Define a clean repository interface in the domain/service package and implement a Spring JDBC adapter (`@Repository`) using `NamedParameterJdbcTemplate` to execute the parameterized SQL queries extracted from the legacy class.
3. **Service & Resilience:** Create a dedicated `@Service` class that depends on the repository interface via constructor injection. Configure Spring `@Retryable` for `TransientDataAccessException`, rethrowing transient failures and translating non-transient `DataAccessException` failures into the custom domain exception.
4. **Legacy Facade:** Refactor the original legacy service into a thin `@Service` facade that removes all `java.sql.*` imports and `@Value` database fields, injecting and delegating all calls to the new service class.
5. **Verification:** Add fast, isolated JUnit 5 + Mockito unit tests (`@ExtendWith(MockitoExtension.class)`) for the new service covering normal delegation, transient exception propagation, and non-transient exception translation—complying with all ArchUnit and PMD rules in this repository.
