import re
import json
import zipfile
import subprocess
from pathlib import Path

CACHE_FILE = Path(".jar-class-index.json")

# Disambiguate common simple class names that exist in multiple JDK/library packages
PREFERRED_IMPORTS = {
    "List": "java.util.List",
    "Map": "java.util.Map",
    "Set": "java.util.Set",
    "ArrayList": "java.util.ArrayList",
    "HashMap": "java.util.HashMap",
    "Optional": "java.util.Optional",
    "Connection": "java.sql.Connection",
    "PreparedStatement": "java.sql.PreparedStatement",
    "ResultSet": "java.sql.ResultSet",
    "SQLException": "java.sql.SQLException",
    "DriverManager": "java.sql.DriverManager",
    "Test": "org.junit.jupiter.api.Test",
    "BeforeEach": "org.junit.jupiter.api.BeforeEach",
}

STATIC_IMPORTS = {
    "any(": "import static org.mockito.ArgumentMatchers.any;",
    "anyString(": "import static org.mockito.ArgumentMatchers.anyString;",
    "when(": "import static org.mockito.Mockito.when;",
    "doThrow(": "import static org.mockito.Mockito.doThrow;",
    "verify(": "import static org.mockito.Mockito.verify;",
    "assertEquals(": "import static org.junit.jupiter.api.Assertions.assertEquals;",
    "assertThrows(": "import static org.junit.jupiter.api.Assertions.assertThrows;",
    "assertNotNull(": "import static org.junit.jupiter.api.Assertions.assertNotNull;",
}

def build_jar_class_index() -> dict[str, str]:
    """Scans all Maven dependency JARs once via zipfile and caches SimpleName -> FQCN."""
    if CACHE_FILE.exists():
        return json.loads(CACHE_FILE.read_text(encoding="utf-8"))

    cp_file = Path("target/classpath.txt")
    cp_file.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["cmd", "/c", "mvnw.cmd", "dependency:build-classpath", f"-Dmdep.outputFile={cp_file}"],
        capture_output=True,
        text=True,
    )

    index: dict[str, str] = dict(PREFERRED_IMPORTS)
    if cp_file.exists():
        jars = [Path(p.strip()) for p in cp_file.read_text(encoding="utf-8").split(";") if p.strip().endswith(".jar")]
        for jar in jars:
            if not jar.exists():
                continue
            try:
                with zipfile.ZipFile(jar, "r") as zf:
                    for entry in zf.namelist():
                        if entry.endswith(".class") and "$" not in entry and not entry.startswith("META-INF/"):
                            fqcn = entry[:-6].replace("/", ".")
                            simple = fqcn.rsplit(".", 1)[-1]
                            if simple not in index:
                                index[simple] = fqcn
            except zipfile.BadZipFile:
                continue

    CACHE_FILE.write_text(json.dumps(index, indent=2), encoding="utf-8")
    return index

def discover_project_types(src_root: str = "src/main/java") -> dict[str, tuple[str, str]]:
    """Maps simple type names -> (package_name, full_import_statement) across project sources."""
    types = {}
    for jf in Path(src_root).rglob("*.java"):
        txt = jf.read_text(encoding="utf-8-sig")
        pkg_m = re.search(r"^package\s+([\w.]+);", txt, re.MULTILINE)
        type_m = re.search(r"\bpublic\s+(?:final\s+|abstract\s+)?(?:class|interface|record|enum)\s+(\w+)", txt)
        if pkg_m and type_m:
            pkg, name = pkg_m.group(1), type_m.group(1)
            types[name] = (pkg, f"import {pkg}.{name};")
    return types

def auto_fix_imports(src_root: str = "src"):
    jar_index = build_jar_class_index()
    project_types = discover_project_types()

    for java_file in Path(src_root).rglob("*.java"):
        if "ArchitectureGuardrailTest" in java_file.name or java_file.name.startswith("Legacy"):
            continue
        text = java_file.read_text(encoding="utf-8-sig")
        if java_file.name.endswith("Test.java") and any(k in text for k in ("@Mock", "@MockBean", "@InjectMocks")):
            text = text.replace("@MockBean", "@Mock").replace("@Autowired", "@InjectMocks")
            text = re.sub(r"import\s+org\.springframework\.beans\.factory\.annotation\.Autowired;\s*\r?\n", "", text)
            text = re.sub(r"import\s+org\.springframework\.boot\.test\.mock\.mockito\.MockBean;\s*\r?\n", "", text)
            text = re.sub(r"@SpringBootTest(?:\([^)]*\))?\s*\r?\n", "", text)
            text = re.sub(r"import org\.springframework\.boot\.test\.context\.SpringBootTest;\s*\r?\n", "", text)
            if "@ExtendWith" not in text:
                text = re.sub(r"(public\s+class\s+\w+)", r"@ExtendWith(MockitoExtension.class)\n\1", text, count=1)
        text = re.sub(r"new\s+(?:org\.springframework\.dao\.)?TransientDataAccessException\s*\(", "new QueryTimeoutException(", text)
        text = re.sub(r"new\s+(?:org\.springframework\.dao\.)?DataAccessException\s*\(", "new DataRetrievalFailureException(", text)

        # Heal hallucinated/misspelled non-project imports using the JAR class index
        def repair_import(match: re.Match) -> str:
            fqcn = match.group(1)
            simple = fqcn.rsplit(".", 1)[-1]
            if simple in jar_index and not fqcn.startswith(("java.", "javax.", "com.example.")):
                return f"import {jar_index[simple]};"
            return match.group(0)

        text = re.sub(r"^import\s+([\w.]+);", repair_import, text, flags=re.MULTILINE)

        pkg_m = re.search(r"^package\s+([\w.]+);", text, re.MULTILINE)
        current_pkg = pkg_m.group(1) if pkg_m else ""
        missing = []

        # 1. Static Mockito / JUnit assertions
        for token, imp in STATIC_IMPORTS.items():
            if re.search(rf"(?<![\w.]){re.escape(token)}", text) and imp not in text:
                missing.append(imp)

        # 2. Project-local cross-package types
        for type_name, (type_pkg, imp) in project_types.items():
            if type_pkg != current_pkg and imp not in text:
                if re.search(rf"(?<![\w.]){re.escape(type_name)}(?![\w])", text):
                    missing.append(imp)

        # 3. External JAR types referenced by @Annotation or UpperCamelCase identifier
        referenced_types = set(re.findall(r"(?<![\w.])@?([A-Z][A-Za-z0-9_]*)(?![\w])", text))
        for sym in referenced_types:
            if sym in jar_index and sym not in project_types:
                imp = f"import {jar_index[sym]};"
                if imp not in text and imp not in missing:
                    missing.append(imp)

        if not pkg_m:
            parts = java_file.as_posix().split("/java/", 1)
            if len(parts) == 2 and "/" in parts[1]:
                inferred_pkg = parts[1].rsplit("/", 1)[0].replace("/", ".")
                text = f"package {inferred_pkg};\n\n" + text
                pkg_m = re.search(r"^package\s+([\w.]+);", text, re.MULTILINE)

        if missing:
            if pkg_m:
                text = re.sub(
                    r"(^package\s+[\w.]+;\s*\r?\n)",
                    r"\1\n" + "\n".join(missing) + "\n",
                    text,
                    count=1,
                )
            else:
                text = "\n".join(missing) + "\n\n" + text
            java_file.write_text(text, encoding="utf-8")
            print(f"[IMPORT-FIX] Added {len(missing)} import(s) to {java_file}")

if __name__ == "__main__":
    auto_fix_imports()
