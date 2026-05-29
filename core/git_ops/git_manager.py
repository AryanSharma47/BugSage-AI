"""
Git Manager — creates fix branches, commits changes, and optionally pushes to remote.
All operations are safe: changes only go to a new branch, never main.
"""
import logging
import os
import shutil
from pathlib import Path
from typing import Dict, List, Optional

logger = logging.getLogger("bugsage.git")

try:
    import git
    GIT_AVAILABLE = True
except ImportError:
    GIT_AVAILABLE = False


class GitManager:
    def __init__(self, repo_path: str):
        self.repo_path = Path(repo_path)

    def _get_repo(self):
        if not GIT_AVAILABLE:
            raise ImportError("gitpython not installed. Run: pip install gitpython")
        return git.Repo(str(self.repo_path))

    def is_git_repo(self) -> bool:
        try:
            self._get_repo()
            return True
        except Exception:
            return False

    def apply_fix(self, ticket_id: str, fix: Dict,
                  temp_dir: str) -> Dict:
        """
        Create a new branch bugsage/fix-<ticket_id>, apply the fix files
        from temp_dir, commit. Returns result dict.
        """
        if not GIT_AVAILABLE:
            return {"success": False, "error": "gitpython not installed"}

        try:
            repo = self._get_repo()
            branch_name = f"bugsage/fix-{ticket_id[:8]}"

            # Create new branch from current HEAD
            try:
                new_branch = repo.create_head(branch_name)
            except git.exc.GitCommandError:
                # Branch may already exist — delete and recreate
                repo.delete_head(branch_name, force=True)
                new_branch = repo.create_head(branch_name)

            new_branch.checkout()

            # Apply each change
            applied = []
            p_repo = self.repo_path.resolve()
            for change in fix.get("changes", []):
                fpath = change.get("filepath", "")
                fixed_code = change.get("fixed_code", "")
                original_code = change.get("original_code", "")
                if not fpath:
                    continue

                # Resolve fpath relative to repo path if it's absolute
                p_fpath = Path(fpath).resolve()
                if p_fpath.is_absolute():
                    try:
                        rel_fpath = p_fpath.relative_to(p_repo)
                    except ValueError:
                        rel_fpath = Path(p_fpath.name)
                else:
                    rel_fpath = Path(fpath)

                target = self.repo_path / rel_fpath
                if not target.exists():
                    matches = list(self.repo_path.rglob(rel_fpath.name))
                    if matches:
                        target = matches[0]
                    else:
                        continue

                content = target.read_text(encoding="utf-8", errors="ignore")
                if original_code in content:
                    new_content = content.replace(original_code, fixed_code, 1)
                    target.write_text(new_content, encoding="utf-8")
                    repo.index.add([str(target.relative_to(self.repo_path))])
                    applied.append(str(target.relative_to(self.repo_path)))

            if not applied:
                # Restore original branch
                repo.heads.main.checkout() if hasattr(repo.heads, "main") else None
                return {"success": False, "error": "No changes could be applied to repo files"}

            summary = fix.get("fix_summary", "Auto-fix")[:80]
            commit_msg = f"[BugSage] {ticket_id[:8]}: {summary}"
            repo.index.commit(commit_msg)

            return {
                "success": True,
                "branch": branch_name,
                "files_changed": applied,
                "commit_message": commit_msg,
                "commit_sha": repo.head.commit.hexsha[:8],
            }

        except Exception as e:
            logger.error(f"Git apply failed: {e}")
            return {"success": False, "error": str(e)}

    def push_branch(self, branch_name: str, remote: str = "origin") -> Dict:
        """Push a branch to the remote. User must explicitly call this."""
        try:
            repo = self._get_repo()
            push_info = repo.remotes[remote].push(branch_name)
            return {"success": True, "branch": branch_name, "remote": remote}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_current_branch(self) -> str:
        try:
            return self._get_repo().active_branch.name
        except Exception:
            return "unknown"

    def get_remote_url(self) -> Optional[str]:
        try:
            repo = self._get_repo()
            if repo.remotes:
                return repo.remotes[0].url
            return None
        except Exception:
            return None
