import json
import subprocess
import tempfile
from pathlib import Path

def analyze_with_ruff(source_code: str) -> list[dict]:
    """
     Analyze Python source code using Ruff.

    The source code is written to a temporary file.
    Ruff performs static analysis without executing it.

    Returns:
        A list of Ruff findings in JSON-compatible dictionaries.
    """

    if not isinstance(source_code, str):
        raise TypeError("Source code must be a string")

    with tempfile.TemporaryDirectory() as temp_dir:
        file_path = Path(temp_dir) / "uploaded_code.py"
        file_path.write_text(source_code, encoding="utf-8")

        try:
            result = subprocess.run(
                [
                    "ruff",
                    "check",
                    "--output-format",
                    "json",
                    str(file_path)
                ],
                capture_output=True,
                text=True,
                timeout=30
            )
        except subprocess.TimeoutExpired:
            raise RuntimeError("Ruff analysis timed out")

        if result.returncode not in (0,1):
            raise RuntimeError(f"Ruff execution failed: {result.stderr}")

        findings = json.loads(result.stdout or "[]")

        return findings