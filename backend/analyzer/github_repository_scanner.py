
import json
import tempfile
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlparse
from urllib.request import Request, urlopen

from backend.analyzer.python_analyzer import PythonAnalyzer


class GitHubRepositoryScanner:
    API_BASE = "https://api.github.com"
    MAX_FILES = 50
    MAX_FILE_SIZE = 200_000
    TIMEOUT = 15

    def __init__(self, repository_url):
        self.repository_url = repository_url
        self.owner, self.repo = self._parse_url()

    def _parse_url(self):
        parsed = urlparse(self.repository_url)

        if parsed.scheme != "https" or parsed.netloc.lower() != "github.com":
            raise ValueError("Please provide a valid public GitHub HTTPS URL.")

        parts = [part for part in parsed.path.strip("/").split("/") if part]

        if len(parts) != 2:
            raise ValueError("Use a repository URL like https://github.com/owner/repository")

        owner, repo = parts
        repo = repo.removesuffix(".git")

        if not owner or not repo:
            raise ValueError("Invalid GitHub repository URL.")

        return owner, repo

    def _get_json(self, url):
        request = Request(
            url,
            headers={
                "Accept": "application/vnd.github+json",
                "User-Agent": "CodeSense-AI/1.0"
            }
        )

        try:
            with urlopen(request, timeout=self.TIMEOUT) as response:
                return json.loads(response.read().decode("utf-8"))

        except HTTPError as error:
            if error.code == 404:
                raise ValueError("Repository not found or it is private.")
            if error.code == 403:
                raise RuntimeError("GitHub API rate limit reached. Try again later.")
            raise RuntimeError(f"GitHub API returned HTTP {error.code}.")

        except URLError:
            raise RuntimeError("Could not connect to GitHub.")

    def _get_file_content(self, branch, file_path):
        encoded_owner = quote(self.owner, safe="")
        encoded_repo = quote(self.repo, safe="")
        encoded_branch = quote(branch, safe="/")
        encoded_path = quote(file_path, safe="/")

        url = (
            f"https://raw.githubusercontent.com/"
            f"{encoded_owner}/{encoded_repo}/"
            f"{encoded_branch}/{encoded_path}"
        )

        request = Request(
            url,
            headers={"User-Agent": "CodeSense-AI/1.0"}
        )

        try:
            with urlopen(request, timeout=self.TIMEOUT) as response:
                content = response.read(self.MAX_FILE_SIZE + 1)

            if len(content) > self.MAX_FILE_SIZE:
                return None

            return content.decode("utf-8")

        except (HTTPError, URLError, UnicodeDecodeError):
            return None

    def scan(self):
        repository_url = (
            f"{self.API_BASE}/repos/"
            f"{quote(self.owner)}/{quote(self.repo)}"
        )

        repository = self._get_json(repository_url)
        branch = repository.get("default_branch")

        if not branch:
            raise RuntimeError("Could not identify the repository's default branch.")

        tree_url = (
            f"{repository_url}/git/trees/"
            f"{quote(branch, safe='/')}?recursive=1"
        )

        tree = self._get_json(tree_url)

        if tree.get("truncated"):
            raise RuntimeError(
                "Repository is too large for a complete scan. "
                "Please try a smaller repository."
            )

        python_files = [
            item["path"]
            for item in tree.get("tree", [])
            if item.get("type") == "blob"
            and item.get("path", "").endswith(".py")
            and item.get("size", 0) <= self.MAX_FILE_SIZE
        ]

        if not python_files:
            raise ValueError("No eligible Python files were found in this repository.")

        if len(python_files) > self.MAX_FILES:
            raise ValueError(
                f"Repository contains too many Python files. "
                f"Maximum supported: {self.MAX_FILES}."
            )

        results = []

        for file_path in python_files:
            source_code = self._get_file_content(branch, file_path)

            if source_code is None:
                results.append({
                    "file": file_path,
                    "error": "File could not be downloaded or decoded."
                })
                continue

            try:
                with tempfile.TemporaryDirectory() as temp_dir:
                    temporary_file = Path(temp_dir) / "source.py"
                    temporary_file.write_text(
                        source_code,
                        encoding="utf-8"
                    )

                    analyzer = PythonAnalyzer(temporary_file)
                    result = analyzer.analyze()
                    result["file"] = file_path
                    results.append(result)

            except SyntaxError as error:
                results.append({
                    "file": file_path,
                    "error": f"Python syntax error: {error}"
                })

            except Exception as error:
                results.append({
                    "file": file_path,
                    "error": str(error)
                })

        return {
            "repository": repository.get("full_name"),
            "repository_url": repository.get("html_url"),
            "default_branch": branch,
            "files": results
        }
