
import json
import urllib.error
import urllib.request
from pathlib import PurePosixPath

from backend.analyzer.python_analyzer import PythonAnalyzer


class GitHubRepositoryScanner:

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

    MAX_FILES = 50
    MAX_FILE_SIZE = 200_000

    def __init__(self):
        self.analyzer = PythonAnalyzer()

    def _parse_url(self, repo_url):
        repo_url = repo_url.strip().rstrip("/")

        prefix = "https://github.com/"

        if not repo_url.startswith(prefix):
            raise ValueError("Please provide a valid HTTPS GitHub repository URL.")

        path = repo_url[len(prefix):].split("/")

        if len(path) != 2 or not all(path):
            raise ValueError(
                "Repository URL must look like https://github.com/owner/repository"
            )

        owner, repo = path

        if repo.endswith(".git"):
            repo = repo[:-4]

        if not owner or not repo:
            raise ValueError("Invalid GitHub repository URL.")

        return owner, repo

    def _get_json(self, url):
        request = urllib.request.Request(
            url,
            headers={
                "Accept": "application/vnd.github+json",
                "User-Agent": "CodeSense-AI",
            },
        )

        with urllib.request.urlopen(request, timeout=20) as response:
            return json.loads(response.read().decode("utf-8"))

    def _get_file_content(self, url):
        request = urllib.request.Request(
            url,
            headers={"User-Agent": "CodeSense-AI"},
        )

        with urllib.request.urlopen(request, timeout=20) as response:
            return response.read().decode("utf-8", errors="replace")

    def _is_excluded(self, file_path):
        path = PurePosixPath(file_path)

        if any(
            part.lower() in self.EXCLUDED_DIRECTORIES
            for part in path.parts[:-1]
        ):
            return True

        filename = path.name.lower()

        if filename.endswith(self.GENERATED_SUFFIXES):
            return True

        return False

    def _get_code_type(self, file_path):
        path = PurePosixPath(file_path)
        filename = path.name.lower()

        if any(
            part.lower() in self.TEST_DIRECTORIES
            for part in path.parts[:-1]
        ):
            return "test"

        if (
            filename.startswith("test_")
            or filename.endswith("_test.py")
            or filename == "conftest.py"
        ):
            return "test"

        return "production"

    def _analyze_source(self, file_path, source_code):
        import ast

        try:
            tree = ast.parse(source_code)

            functions = []
            classes = []

            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    functions.append(
                        self.analyzer.analyze_function(node)
                    )

                elif isinstance(node, ast.ClassDef):
                    classes.append(node.name)

            lines = source_code.splitlines()

            return {
                "file": file_path,
                "lines_of_code": sum(
                    1 for line in lines if line.strip()
                ),
                "functions": functions,
                "classes": classes,
                "function_count": len(functions),
                "class_count": len(classes),
                "code_type": self._get_code_type(file_path),
            }

        except SyntaxError as error:
            return {
                "file": file_path,
                "error": f"Syntax error: {error}",
                "code_type": self._get_code_type(file_path),
            }

    def scan(self, repo_url):
        owner, repo = self._parse_url(repo_url)

        api_url = f"https://api.github.com/repos/{owner}/{repo}"

        repository_info = self._get_json(api_url)

        default_branch = repository_info["default_branch"]

        tree_url = (
            f"https://api.github.com/repos/{owner}/{repo}"
            f"/git/trees/{default_branch}?recursive=1"
        )

        tree_data = self._get_json(tree_url)

        if tree_data.get("truncated"):
            raise ValueError(
                "Repository is too large to scan completely. "
                "Try a smaller repository."
            )

        python_files = []

        for item in tree_data.get("tree", []):
            file_path = item.get("path", "")

            if item.get("type") != "blob":
                continue

            if not file_path.endswith(".py"):
                continue

            if self._is_excluded(file_path):
                continue

            if item.get("size", 0) > self.MAX_FILE_SIZE:
                continue

            python_files.append(item)

        python_files = python_files[:self.MAX_FILES]

        results = []

        for item in python_files:
            file_path = item["path"]

            raw_url = (
                f"https://raw.githubusercontent.com/"
                f"{owner}/{repo}/{default_branch}/{file_path}"
            )

            try:
                source_code = self._get_file_content(raw_url)

                result = self._analyze_source(
                    file_path,
                    source_code,
                )

                results.append(result)

            except (urllib.error.URLError, TimeoutError, UnicodeError) as error:
                results.append({
                    "file": file_path,
                    "error": str(error),
                    "code_type": self._get_code_type(file_path),
                })

        return {
            "repository": repository_info.get("full_name"),
            "repository_url": repository_info.get("html_url"),
            "default_branch": default_branch,
            "files": results,
        }
