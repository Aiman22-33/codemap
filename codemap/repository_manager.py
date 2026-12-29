
import json
from functools import wraps
from filelock import FileLock
import hashlib
import os
import tempfile
from pathlib import Path
from datetime import datetime, timezone

from .incremental_indexer import incremental_index_repo



def _locked(method):
    @wraps(method)
    def wrapper(self, *args, **kwargs):
        with self.lock:
            return method(self, *args, **kwargs)
    return wrapper


class RepositoryManager:

    def __init__(self, workspace=".codemap_workspace"):
        self.workspace = Path(workspace).resolve()
        self.workspace.mkdir(parents=True, exist_ok=True)

        self.index_dir = self.workspace / "indexes"
        self.index_dir.mkdir(exist_ok=True)

        self.registry_path = self.workspace / "repositories.json"
        self.lock = FileLock(
            str(self.workspace / "repositories.lock"),
            timeout=600
        )

    def _load(self):
        if not self.registry_path.exists():
            return {}

        return json.loads(
            self.registry_path.read_text(encoding="utf-8")
        )

    def _save(self, repositories):
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=self.workspace,
            delete=False
        ) as temp:
            temp_path = Path(temp.name)
            json.dump(repositories, temp, indent=4)

        try:
            os.replace(temp_path, self.registry_path)
        finally:
            temp_path.unlink(missing_ok=True)

    def list_repositories(self):
        return list(self._load().values())

    def get_repository(self, repo_id):
        repositories = self._load()

        if repo_id not in repositories:
            raise KeyError("Repository not found.")

        return repositories[repo_id]

    @_locked
    def add_repository(self, name, repo_path, embed=True):
        name = name.strip()
        root = Path(repo_path).resolve()

        if not name:
            raise ValueError("Repository name is required.")

        if not root.is_dir():
            raise FileNotFoundError(f"Repository not found: {root}")

        repo_id = hashlib.sha256(
            str(root).encode()
        ).hexdigest()[:16]

        repositories = self._load()

        if repo_id in repositories:
            raise ValueError("Repository already registered.")

        db_path = self.index_dir / f"{repo_id}.db"

        stats = incremental_index_repo(
            str(root),
            str(db_path),
            embed=embed
        )

        repository = {
            "id": repo_id,
            "name": name,
            "path": str(root),
            "db_path": str(db_path),
            "embed": embed,
            "files": stats["files"],
            "symbols": stats["symbols"],
            "edges": stats["edges"],
            "indexing_mode": stats["mode"],
            "added_files": stats["added_files"],
            "modified_files": stats["modified_files"],
            "deleted_files": stats["deleted_files"],
            "unchanged_files": stats["unchanged_files"],
            "reindexed_files": stats["reindexed_files"],
            "removed_symbols": stats["removed_symbols"],
            "generated_embeddings": stats["generated_embeddings"],
            "indexing_seconds": stats["elapsed_seconds"],
            "revision": stats["revision"],
            "embedding_model": stats["embedding_model"],
            "size_mb": round(
                db_path.stat().st_size / 1024 / 1024, 2
            ),
            "updated_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "status": "Ready"
        }

        repositories[repo_id] = repository
        self._save(repositories)

        return repository

    @_locked
    def refresh_repository(self, repo_id):
        repositories = self._load()
        repo = self.get_repository(repo_id)

        stats = incremental_index_repo(
            repo["path"],
            repo["db_path"],
            embed=repo["embed"]
        )

        repo.update({
            "files": stats["files"],
            "symbols": stats["symbols"],
            "edges": stats["edges"],
            "indexing_mode": stats["mode"],
            "added_files": stats["added_files"],
            "modified_files": stats["modified_files"],
            "deleted_files": stats["deleted_files"],
            "unchanged_files": stats["unchanged_files"],
            "reindexed_files": stats["reindexed_files"],
            "removed_symbols": stats["removed_symbols"],
            "generated_embeddings": stats["generated_embeddings"],
            "indexing_seconds": stats["elapsed_seconds"],
            "revision": stats["revision"],
            "embedding_model": stats["embedding_model"],
            "size_mb": round(
                Path(repo["db_path"]).stat().st_size
                / 1024 / 1024, 2
            ),
            "updated_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "status": "Ready"
        })

        repositories[repo_id] = repo
        self._save(repositories)

        return repo

    @_locked
    def remove_repository(self, repo_id):
        repositories = self._load()
        repo = self.get_repository(repo_id)

        db_path = Path(repo["db_path"]).resolve()

        if db_path.parent != self.index_dir.resolve():
            raise ValueError("Unsafe database path.")

        del repositories[repo_id]
        self._save(repositories)

        db_path.unlink(missing_ok=True)

        return True
