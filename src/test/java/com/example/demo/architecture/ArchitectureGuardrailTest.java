package com.example.demo.architecture;

import com.tngtech.archunit.core.importer.ImportOption;
import com.tngtech.archunit.junit.AnalyzeClasses;
import com.tngtech.archunit.junit.ArchTest;
import com.tngtech.archunit.lang.ArchRule;
import com.tngtech.archunit.library.GeneralCodingRules;
import net.sourceforge.pmd.PMDConfiguration;
import net.sourceforge.pmd.PmdAnalysis;
import net.sourceforge.pmd.reporting.Report;
import org.junit.jupiter.api.Test;
import org.springframework.stereotype.Repository;
import org.springframework.stereotype.Service;

import java.nio.file.Path;
import java.util.List;
import java.util.stream.Collectors;

import static com.tngtech.archunit.lang.syntax.ArchRuleDefinition.*;
import static org.junit.jupiter.api.Assertions.assertTrue;

@AnalyzeClasses(packages = "com.example.demo", importOptions = ImportOption.DoNotIncludeTests.class)
public class ArchitectureGuardrailTest {

    @ArchTest
    static final ArchRule no_field_injection =
            GeneralCodingRules.NO_CLASSES_SHOULD_USE_FIELD_INJECTION
                    .because("[JAVA-DI-001] Use constructor injection so collaborators can be mocked");

    @ArchTest
    static final ArchRule services_must_not_access_jdbc_or_sql =
            noClasses().that().areAnnotatedWith(Service.class)
                    .should().dependOnClassesThat()
                    .resideInAnyPackage("java.sql..", "javax.sql..", "org.springframework.jdbc..")
                    .because("[JAVA-DB-002] Extract JDBC into a constructor-injected @Repository collaborator");

    @ArchTest
    static final ArchRule services_must_declare_constructor_dependencies =
            constructors().that().areDeclaredInClassesThat().areAnnotatedWith(Service.class)
                    .should().notHaveRawParameterTypes(new Class<?>[0])
                    .because("[JAVA-DI-001] @Service classes must receive collaborator interfaces via constructor");

    @ArchTest
    static final ArchRule no_standard_streams =
            GeneralCodingRules.NO_CLASSES_SHOULD_ACCESS_STANDARD_STREAMS
                    .because("[JAVA-RES-003] Use SLF4J Logger instead of System.out or e.printStackTrace()");

    @ArchTest
    static final ArchRule repository_layer_must_exist =
            classes().that().areAnnotatedWith(Repository.class)
                    .should().haveSimpleNameEndingWith("Repository")
                    .because("[JAVA-DB-002] Persistence logic must reside in a dedicated @Repository class");

    @Test
    void pmdStaticComplexityAndExceptionHygiene() {
        PMDConfiguration config = new PMDConfiguration();
        config.addInputPath(Path.of("src/main/java"));
        config.addRuleSet("category/java/design.xml/CyclomaticComplexity");
        config.addRuleSet("category/java/errorprone.xml/EmptyCatchBlock");
        config.addRuleSet("category/java/bestpractices.xml/UnusedPrivateMethod");

        try (PmdAnalysis pmd = PmdAnalysis.create(config)) {
            Report report = pmd.performAnalysisAndCollectReport();
            List<String> issues = report.getViolations().stream()
                    .map(v -> String.format("[%s] %s:%d - %s",
                            v.getRule().getName(), v.getFileId().getFileName(), v.getBeginLine(), v.getDescription()))
                    .collect(Collectors.toList());
            assertTrue(issues.isEmpty(),
                    "PMD static analysis violations found:\n" + String.join("\n", issues));
        }
    }
}