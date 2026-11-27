import re
import json
import zipfile
import subprocess
from pathlib import Path

CACHE_FILE = Path(".jar-class-index.json")

PREFERRED_IMPORTS = {
    "List": "java.util.List",
    "Map": "java.util.Map",
    "Set": "java.util.Set",
    "ArrayList": "java.util.ArrayList",
    "HashMap": "java.util.HashMap",
    "Optional": "java.util.Optional",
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
    if CACHE_FILE.exists():
        return json.loads(CACHE_FILE.read_text(encoding="utf-8"))
    cp_file = Path("target/classpath.txt")
    cp_file.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["cmd", "/c", "mvnw.cmd", "dependency:build-classpath", f"-Dmdep.outputFile={cp_file}"],
        capture_output=True, encoding="utf-8", errors="replace"
    )
    index: dict[str, str] = dict(PREFERRED_IMPORTS)
    if cp_file.exists():
        for p in cp_file.read_text(encoding="utf-8").split(";"):
            jar = Path(p.strip())
            if not jar.exists() or jar.suffix != ".jar":
                continue
            try:
                with zipfile.ZipFile(jar, "r") as zf:
                    for entry in zf.namelist():
                        if entry.endswith(".class") and "$" not in entry and not entry.startswith(("META-INF/", "org/postgresql/", "org/testcontainers/shaded/", "sun/", "jdk/", "com/sun/")):
                            fqcn = entry[:-6].replace("/", ".")
                            simple = fqcn.rsplit(".", 1)[-1]
                            if simple not in index:
                                index[simple] = fqcn
            except zipfile.BadZipFile:
                continue
    CACHE_FILE.write_text(json.dumps(index, indent=2), encoding="utf-8")
    return index

def discover_project_types(src_root: str = "src/main/java") -> dict[str, tuple[str, str]]:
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
    for java_file in Path(src_root).rglob("*.java"):
        if "ArchitectureGuardrailTest" in java_file.name:
            continue
        orig = java_file.read_text(encoding="utf-8-sig")
        if "DriverManager" in orig:
            continue
        text = orig.replace(".namedParameter.", ".namedparam.")
        if "Map<String, Object>" in text:
            text = text.replace("Map.of(", "Map.<String, Object>of(")
        text = re.sub(r"import\s+org\.springframework\.retry\.support\.RetrySupport;\s*\r?\n", "", text)
        text = re.sub(r"new\s+(?:org\.springframework\.dao\.)?TransientDataAccessException\s*\(", "new QueryTimeoutException(", text)
        text = re.sub(r"new\s+QueryTimeoutException\s*\(\s*\)", 'new QueryTimeoutException("timeout")', text)
        text = text.replace("org.springframework.test.context.junit.jupiter.MockitoExtension", "org.mockito.junit.jupiter.MockitoExtension")
        text = re.sub(r"new\s+(?:org\.springframework\.dao\.)?DataAccessException\s*\(", "new DataRetrievalFailureException(", text)

        if java_file.name.endswith("Test.java") and any(k in text for k in ("@Mock", "@MockBean", "@InjectMocks")):
            text = text.replace("@MockBean", "@Mock").replace("@Autowired", "@InjectMocks")
            text = re.sub(r"import\s+org\.springframework\.boot\.test\.context\.SpringBootTest;\s*\r?\n", "", text)
            text = re.sub(r"import\s+org\.springframework\.boot\.test\.mock\.mockito\.MockBean;\s*\r?\n", "", text)
            text = re.sub(r"import\s+org\.springframework\.beans\.factory\.annotation\.Autowired;\s*\r?\n", "", text)
            text = re.sub(r"@SpringBootTest(?:\([^)]*\))?\s*\r?\n", "", text)
            if "@ExtendWith" in text:
                text = re.sub(r"MockitoAnnotations\.openMocks\s*\(\s*this\s*\)\s*;\s*\r?\n?", "", text)
            if "@ExtendWith" not in text:
                text = re.sub(r"(public\s+class\s+\w+)", r"@ExtendWith(MockitoExtension.class)\n\1", text, count=1)

        parts = java_file.as_posix().split("/java/", 1)
        if len(parts) == 2 and "/" in parts[1]:
            expected_pkg = parts[1].rsplit("/", 1)[0].replace("/", ".")
            if re.search(r"^package\s+[\w.]+;", text, re.MULTILINE):
                text = re.sub(r"^package\s+[\w.]+;", f"package {expected_pkg};", text, count=1, flags=re.MULTILINE)
            else:
                text = f"package {expected_pkg};\n\n" + text

        if text != orig:
            java_file.write_text(text, encoding="utf-8")

    project_types = discover_project_types()
    for java_file in Path(src_root).rglob("*.java"):
        if "ArchitectureGuardrailTest" in java_file.name:
            continue
        orig = java_file.read_text(encoding="utf-8")
        text = orig
        pkg_m = re.search(r"^package\s+([\w.]+);", text, re.MULTILINE)
        current_pkg = pkg_m.group(1) if pkg_m else ""
        missing = []

        for token, imp in STATIC_IMPORTS.items():
            if re.search(rf"(?<![\w.]){re.escape(token)}", text) and imp not in text:
                missing.append(imp)
        for type_name, (type_pkg, imp) in project_types.items():
            if type_pkg != current_pkg and imp not in text and re.search(rf"(?<![\w.]){re.escape(type_name)}(?![\w])", text):
                missing.append(imp)
        for sym in set(re.findall(r"(?<![\w.])@?([A-Z][A-Za-z0-9_]*)(?![\w])", text)):
            if sym in jar_index and sym not in project_types:
                imp = f"import {jar_index[sym]};"
                if imp not in text and imp not in missing:
                    missing.append(imp)

        if missing:
            text = re.sub(r"(^package\s+[\w.]+;\s*\r?\n)", r"\1\n" + "\n".join(missing) + "\n", text, count=1)
        if text != orig:
            java_file.write_text(text, encoding="utf-8")
            print(f"[IMPORT-FIX] Normalized {java_file}")

if __name__ == "__main__":
    auto_fix_imports()