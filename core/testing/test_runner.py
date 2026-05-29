"""
Test Runner — applies the generated fix to a temp directory and runs pytest.
"""
import os
import sys
import shutil
import subprocess
import tempfile
import logging
from pathlib import Path
from typing import Dict, List, Optional

logger = logging.getLogger("bugsage.test_runner")


class TestRunner:
    def __init__(self, timeout: int = 60, temp_base: str = "data/temp_tests"):
        self.timeout = timeout
        self.temp_base = Path(temp_base)
        self.temp_base.mkdir(parents=True, exist_ok=True)

    def run(self, ticket_id: str, repo_path: str, fix: Dict,
            test_code: str) -> Dict:
        """
        Apply the fix to a temp copy of the repo, write the test file,
        run pytest, and return results dict.
        """
        temp_dir = self.temp_base / ticket_id
        if temp_dir.exists():
            shutil.rmtree(temp_dir)

        try:
            # 1. Copy repo to temp dir, keeping its root folder name so imports work
            repo_name = Path(repo_path).name
            target_repo_dir = temp_dir / repo_name if repo_name and repo_name not in (".", "..") else temp_dir
            
            shutil.copytree(
                repo_path, target_repo_dir,
                ignore=shutil.ignore_patterns(
                    ".git", "__pycache__", "*.pyc",
                    "data", "faiss_index", ".venv", "venv"
                ),
            )

            # 2. Apply fixes
            applied_changes = []
            p_repo = Path(repo_path).resolve()
            for change in fix.get("changes", []):
                fpath = change.get("filepath", "")
                original = change.get("original_code", "")
                fixed = change.get("fixed_code", "")
                if not fpath or not original:
                    continue

                # Resolve fpath relative to the repo path if it's absolute
                p_fpath = Path(fpath).resolve()
                if p_fpath.is_absolute():
                    try:
                        rel_fpath = p_fpath.relative_to(p_repo)
                    except ValueError:
                        rel_fpath = Path(p_fpath.name)
                else:
                    rel_fpath = Path(fpath)

                # Resolve relative to target_repo_dir
                target = target_repo_dir / rel_fpath
                if not target.exists():
                    # Try to find by basename in target_repo_dir
                    matches = list(target_repo_dir.rglob(rel_fpath.name))
                    if matches:
                        target = matches[0]
                    else:
                        logger.warning(f"File not found for fix: {fpath}")
                        continue

                content = target.read_text(encoding="utf-8", errors="ignore")
                if original in content:
                    content = content.replace(original, fixed, 1)
                    target.write_text(content, encoding="utf-8")
                    applied_changes.append(str(target.relative_to(temp_dir)))
                else:
                    logger.warning(f"Original code not found verbatim in {fpath}, skipping patch")

            # 3. Write test file
            test_file = temp_dir / f"test_bugsage_{ticket_id}.py"
            test_file.write_text(test_code, encoding="utf-8")
            
            # DEBUG: Log test file creation
            logger.info(f"📝 Test file created: {test_file}")
            logger.info(f"📝 Test file size: {len(test_code)} bytes")
            if len(test_code) > 500:
                logger.info(f"📝 Test code preview:\n{test_code[:500]}...")
            else:
                logger.info(f"📝 Test code:\n{test_code}")

            # 4. Run pytest (use just the filename since cwd is already the temp_dir)
            result = subprocess.run(
                [sys.executable, "-m", "pytest",
                 test_file.name,
                 "-v", "--tb=short", "--timeout=30",
                 "--no-header", "-rN", "-p", "no:cacheprovider"],
                capture_output=True,
                text=True,
                timeout=self.timeout,
                cwd=str(temp_dir),
            )
            passed, failed, errors = _parse_pytest_output(result.stdout)
            
            # DEBUG: Log pytest output
            logger.info(f"🧪 Pytest return code: {result.returncode}")
            logger.info(f"🧪 Pytest stdout:\n{result.stdout}")
            if result.stderr:
                logger.info(f"🧪 Pytest stderr:\n{result.stderr}")

            return {
                "success": result.returncode == 0,
                "returncode": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "passed": passed,
                "failed": failed,
                "errors": errors,
                "applied_changes": applied_changes,
                "temp_dir": str(temp_dir),
            }

        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "returncode": -1,
                "stdout": "",
                "stderr": f"Tests timed out after {self.timeout}s",
                "passed": 0, "failed": 0, "errors": 1,
                "applied_changes": [],
                "temp_dir": str(temp_dir),
            }
        except Exception as e:
            return {
                "success": False,
                "returncode": -1,
                "stdout": "",
                "stderr": str(e),
                "passed": 0, "failed": 0, "errors": 1,
                "applied_changes": [],
                "temp_dir": str(temp_dir),
            }


def _parse_pytest_output(output: str) -> tuple:
    """Parse pytest output for pass/fail counts."""
    passed = failed = errors = 0
    for line in output.splitlines():
        line_lower = line.lower()
        if " passed" in line_lower:
            import re
            m = re.search(r"(\d+) passed", line_lower)
            if m:
                passed = int(m.group(1))
        if " failed" in line_lower:
            import re
            m = re.search(r"(\d+) failed", line_lower)
            if m:
                failed = int(m.group(1))
        if " error" in line_lower:
            import re
            m = re.search(r"(\d+) error", line_lower)
            if m:
                errors = int(m.group(1))
    return passed, failed, errors
