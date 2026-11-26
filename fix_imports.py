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
}

def auto_fix_imports(src_root: str = "src"):
    for java_file in Path(src_root).rglob("*.java"):
        text = java_file.read_text(encoding="utf-8")
        missing = []
        for token, imp in SYMBOL_IMPORTS.items():
            pattern = rf"(?<![\w.]){re.escape(token)}" if token.endswith("(") else rf"(?<![\w.]){re.escape(token)}(?![\w])"
            if re.search(pattern, text) and imp not in text:
                missing.append(imp)
        if missing:
            text = re.sub(
                r"(^package\s+[\w.]+;\s*\r?\n)",
                r"\1\n" + "\n".join(missing) + "\n",
                text,
                count=1,
            )
            java_file.write_text(text, encoding="utf-8")
            print(f"[IMPORT-FIX] Added {len(missing)} import(s) to {java_file}")

if __name__ == "__main__":
    auto_fix_imports()