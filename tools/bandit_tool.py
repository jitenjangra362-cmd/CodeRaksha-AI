import json
import subprocess
import sys
import tempfile
from pathlib import Path

def analyze_with_bandit(source_code: str) -> list[dict]:
    """
    Analyze Python source code for security vulnerabilities
    using Bandit.

    Returns:
        A list of security findings.
    """
    if not isinstance(source_code, str):
        raise TypeError("Source code must be a string")

    with tempfile.TemporaryDirectory() as temp_dir:
        file_path = Path(temp_dir) / "uploaded_code.py"

        file_path.write_text(source_code, encoding="utf-8")

        try:
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "bandit",
                    "-f",
                    "json",
                    "-q",
                    str(file_path)
                ],
                capture_output=True,
                text=True,
                timeout=30
            )
        except subprocess.TimeoutExpired:
            raise RuntimeError("Bandit analysis timed out")

        if result.returncode not in (0,1):
            raise RuntimeError(f"Bandit execution failed: {result.stderr}")

        report = json.loads(result.stdout or "{}")
        return report.get("results", [])
