import re
from pathlib import Path

SYMBOL_IMPORTS = {
    "List": "import java.util.List;",
    "Map": "import java.util.Map;",
    "ArrayList": "import java.util.ArrayList;",
    "@Repository": "import org.springframework.stereotype.Repository;",
    "@Service": "import org.springframework.stereotype.Service;",
    "@Transactional": "import org.springframework.transaction.annotation.Transactional;",
    "@Retryable": "import org.springframework.retry.annotation.Retryable;",
    "@Backoff": "import org.springframework.retry.annotation.Backoff;",
    "DataAccessException": "import org.springframework.dao.DataAccessException;",
    "TransientDataAccessException": "import org.springframework.dao.TransientDataAccessException;",
    "DataRetrievalFailureException": "import org.springframework.dao.DataRetrievalFailureException;",
    "QueryTimeoutException": "import org.springframework.dao.QueryTimeoutException;",
    "NamedParameterJdbcTemplate": "import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;",
    "RowMapper": "import org.springframework.jdbc.core.RowMapper;",
    "@Test": "import org.junit.jupiter.api.Test;",
    "@BeforeEach": "import org.junit.jupiter.api.BeforeEach;",
    "@ExtendWith": "import org.junit.jupiter.api.extension.ExtendWith;",
    "MockitoExtension": "import org.mockito.junit.jupiter.MockitoExtension;",
    "@Mock": "import org.mockito.Mock;",
    "@InjectMocks": "import org.mockito.InjectMocks;",
    "any(": "import static org.mockito.ArgumentMatchers.any;",
    "when(": "import static org.mockito.Mockito.when;",
    "doThrow(": "import static org.mockito.Mockito.doThrow;",
    "verify(": "import static org.mockito.Mockito.verify;",
    "assertEquals(": "import static org.junit.jupiter.api.Assertions.assertEquals;",
    "assertThrows(": "import static org.junit.jupiter.api.Assertions.assertThrows;",
}

def discover_project_types(src_root: str = "src/main/java") -> dict[str, tuple[str, str]]:
    """Maps simple type names -> (package_name, full_import_statement) across the project."""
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
    project_types = discover_project_types()
    for java_file in Path(src_root).rglob("*.java"):
        text = java_file.read_text(encoding="utf-8-sig").replace(".namedParameter.", ".namedparam.")
        text = re.sub(r"new\s+(?:org\.springframework\.dao\.)?TransientDataAccessException\s*\(", "new QueryTimeoutException(", text)
        text = re.sub(r"new\s+(?:org\.springframework\.dao\.)?DataAccessException\s*\(", "new DataRetrievalFailureException(", text)
        pkg_m = re.search(r"^package\s+([\w.]+);", text, re.MULTILINE)
        current_pkg = pkg_m.group(1) if pkg_m else ""
        missing = []

        # 1. Standard Java / Spring / Mockito imports
        for token, imp in SYMBOL_IMPORTS.items():
            pattern = rf"(?<![\w.]){re.escape(token)}" if token.endswith("(") else rf"(?<![\w.]){re.escape(token)}(?![\w])"
            if re.search(pattern, text) and imp not in text:
                missing.append(imp)

        # 2. Project-local cross-package imports (OrderSummary, OrderQueryException, etc.)
        for type_name, (type_pkg, imp) in project_types.items():
            if type_pkg != current_pkg and imp not in text:
                if re.search(rf"(?<![\w.]){re.escape(type_name)}(?![\w])", text):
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