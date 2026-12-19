
from pathlib import Path

from backend.analyzer.python_analyzer import PythonAnalyzer


class RepositoryScanner:

    EXCLUDED_DIRECTORIES = {
        ".git",
        ".venv",
        "venv",
        "env",
        "__pycache__",
        "node_modules",
        "build",
        "dist",
        ".mypy_cache",
        ".pytest_cache",
        ".ruff_cache",
        ".tox",
        "site-packages",
    }

    TEST_DIRECTORIES = {
        "test",
        "tests",
        "testing",
    }

    GENERATED_SUFFIXES = (
        "_pb2.py",
        "_pb2_grpc.py",
        "_generated.py",
        ".gen.py",
        ".min.py",
    )

    def __init__(self, repository_path):
        self.repository_path = Path(repository_path)

    def is_excluded(self, file_path):
        relative_path = file_path.relative_to(
            self.repository_path
        )

        # Exclude files inside unwanted directories.
        if any(
            part in self.EXCLUDED_DIRECTORIES
            for part in relative_path.parts[:-1]
        ):
            return True

        # Exclude generated Python files.
        filename = file_path.name.lower()

        if filename.endswith(self.GENERATED_SUFFIXES):
            return True

        if filename.startswith("generated_"):
            return True

        return False

    def is_test_file(self, file_path):
        relative_path = file_path.relative_to(
            self.repository_path
        )

        parts = {
            part.lower()
            for part in relative_path.parts[:-1]
        }

        filename = file_path.name.lower()

        if parts.intersection(self.TEST_DIRECTORIES):
            return True

        if filename.startswith("test_"):
            return True

        if filename.endswith("_test.py"):
            return True

        if filename == "conftest.py":
            return True

        return False

    def find_python_files(self):
        if not self.repository_path.exists():
            return []

        python_files = self.repository_path.rglob("*.py")

        return sorted(
            file_path
            for file_path in python_files
            if not self.is_excluded(file_path)
        )

    def scan(self):
        python_files = self.find_python_files()
        results = []

        for file_path in python_files:
            try:
                analyzer = PythonAnalyzer(file_path)
                result = analyzer.analyze()

                result["file"] = str(
                    file_path.relative_to(self.repository_path)
                )

                result["code_type"] = (
                    "test"
                    if self.is_test_file(file_path)
                    else "production"
                )

                results.append(result)

            except Exception as error:
                results.append({
                    "file": str(
                        file_path.relative_to(self.repository_path)
                    ),
                    "code_type": (
                        "test"
                        if self.is_test_file(file_path)
                        else "production"
                    ),
                    "error": str(error),
                })

        return results
