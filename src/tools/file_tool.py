import os
import glob
from typing import List, Dict, Any
from pathlib import Path

class FileTool:
    def __init__(self):
        self.safe_dirs = [
            os.path.expanduser("~"),
            os.getcwd(),
            "/tmp",  # For Unix-like systems
            "C:\\Temp",  # For Windows
        ]
        self.forbidden_paths = [
            "/etc", "/usr", "/bin", "/sbin", "/sys", "/proc", "/dev",
            "C:\\Windows", "C:\\Program Files", "C:\\Program Files (x86)"
        ]

    def _is_safe_path(self, path: str) -> bool:
        """Check if the path is safe to access"""
        abs_path = os.path.abspath(path)

        # Check if path is within safe directories
        for safe_dir in self.safe_dirs:
            if abs_path.startswith(os.path.abspath(safe_dir)):
                # Ensure it's not in forbidden subdirectories
                for forbidden in self.forbidden_paths:
                    if abs_path.startswith(os.path.abspath(forbidden)):
                        return False
                return True
        return False

    async def list_files(self, **kwargs) -> List[str]:
        # -------- folder intent --------
        raw_folder = (
            kwargs.get("directory")
            or kwargs.get("path")
            or kwargs.get("folder")
            or kwargs.get("location")
            or kwargs.get("dir")
            or kwargs.get("query") # Sometimes agent treats list as search
        )

        target_dir = self._resolve_folder(raw_folder)

        if not target_dir:
            # Fix 3 (refined): Fallback to Home instead of crashing
            # This handles "list files" with no args safely
            target_dir = os.path.expanduser("~")

        if not self._is_safe_path(target_dir):
            raise ValueError(f"Access to directory {target_dir} is not allowed")

        if not os.path.exists(target_dir):
            raise ValueError(f"Directory {target_dir} does not exist")

        try:
            # -------- numeric intent --------
            limit = self._normalize_limit(kwargs.get("limit"), **kwargs)

            # -------- sorting intent --------
            # Check for explicit sort parameter or boolean flags
            sort_arg = kwargs.get("sort_by") or kwargs.get("sort")
            sort_recent = (
                kwargs.get("recent")
                or kwargs.get("latest")
                or (isinstance(sort_arg, str) and sort_arg.lower() in ["recent", "latest", "newest", "date", "time"])
            )

            files = os.listdir(target_dir)
            files = [f for f in files if not f.startswith('.')]  # Exclude hidden files
            
            if sort_recent:
                # Sort by modification time (newest first)
                full_paths = [os.path.join(target_dir, f) for f in files]
                # Filter out broken links/files we can't stat
                valid_files = []
                for f, fp in zip(files, full_paths):
                    try: 
                        if os.path.exists(fp): valid_files.append((f, os.path.getmtime(fp))) 
                    except: pass
                    
                valid_files.sort(key=lambda x: x[1], reverse=True)
                files = [f[0] for f in valid_files]

            return files[:limit]
        except PermissionError:
            raise ValueError(f"Permission denied for directory {target_dir}")

    async def recent_files(self, limit: int = 5, **kwargs) -> List[str]:
        """Get recently accessed/modified files across strictly safe directories"""
        # Normalize limit
        limit = self._normalize_limit(limit, **kwargs)
        
        # We scan safe user dirs. Walking entire ~ can be slow, so we limit to common folders.
        home = os.path.expanduser("~")
        scanned_roots = [
            os.path.join(home, "Downloads"),
            os.path.join(home, "Desktop"),
            os.path.join(home, "Documents")
        ]
        
        files = []

        for root_dir in scanned_roots:
            if not os.path.exists(root_dir):
                continue
                
            # Perform a shallow scan (depth 1 or 2) to be fast
            # We don't want to walk the entire drive
            try:
                for root, dirs, filenames in os.walk(root_dir):
                    if not self._is_safe_path(root):
                        continue
                        
                    # Stop if we go too deep (simple heuristic: if path has > 2 levels from root_dir)
                    # rel_depth = len(os.path.relpath(root, root_dir).split(os.sep))
                    # if rel_depth > 2:
                    #     continue

                    for name in filenames:
                        if name.startswith('.'): continue
                        
                        path = os.path.join(root, name)
                        try:
                            # Use getmtime (modified) or getatime (accessed)
                            # getatime can be noisy on Windows, getmtime is often what users mean by "worked on"
                            stats = os.stat(path)
                            mtime = stats.st_mtime
                            files.append((path, mtime))
                        except:
                            continue
            except:
                continue

        # Sort by time, descending
        files.sort(key=lambda x: x[1], reverse=True)
        
        # Return just the valid paths
        return [f[0] for f in files[:limit]]

    def _resolve_folder(self, raw: str) -> str:
        if not raw:
            return None

        raw = raw.lower().strip()
        home = os.path.expanduser("~")

        COMMON_FOLDERS = {
            "downloads": os.path.join(home, "Downloads"),
            "desktop": os.path.join(home, "Desktop"),
            "documents": os.path.join(home, "Documents"),
            "pictures": os.path.join(home, "Pictures"),
            "music": os.path.join(home, "Music"),
            "videos": os.path.join(home, "Videos"),
            "home": home,
            "~": home
        }

        if raw in COMMON_FOLDERS:
            return COMMON_FOLDERS[raw]

        # allow absolute or relative paths
        if os.path.exists(raw):
            return raw
            
        # check if it is a relative path in current dir
        abs_path = os.path.abspath(raw)
        if os.path.exists(abs_path):
            return abs_path

        # allow "~/something"
        if raw.startswith("~"):
            expanded = os.path.expanduser(raw)
            if os.path.exists(expanded):
                return expanded
                
        return None

    def _normalize_limit(self, limit, **kwargs) -> int:
        DEFAULT = 10
        MAX = 100

        candidates = [
            limit,
            kwargs.get("count"),
            kwargs.get("n"),
            kwargs.get("top"),
            kwargs.get("number"),
            kwargs.get("max_results")
        ]

        for c in candidates:
            if c is None:
                continue
            if isinstance(c, str):
                if c.lower() in ["all", "everything"]:
                    return MAX
                try:
                    return min(int(c), MAX)
                except ValueError:
                    continue
            if isinstance(c, int):
                return min(c, MAX)

        return DEFAULT

    async def read_file(self, path: str) -> str:
        if not self._is_safe_path(path):
            raise ValueError(f"Access to file {path} is not allowed")

        if not os.path.exists(path):
            raise ValueError(f"File {path} does not exist")

        if not os.path.isfile(path):
            raise ValueError(f"{path} is not a file")

        try:
            with open(path, 'r', encoding='utf-8') as f:
                content = f.read()
            return content
        except PermissionError:
            raise ValueError(f"Permission denied for file {path}")
        except UnicodeDecodeError:
            raise ValueError(f"File {path} is not a text file")

    async def write_file(self, path: str, content: str) -> bool:
        if not self._is_safe_path(path):
            raise ValueError(f"Writing to {path} is not allowed")

        # Ensure the directory exists
        directory = os.path.dirname(path)
        if directory and not os.path.exists(directory):
            os.makedirs(directory, exist_ok=True)

        try:
            with open(path, 'w', encoding='utf-8') as f:
                f.write(content)
            return True
        except PermissionError:
            raise ValueError(f"Permission denied for writing to {path}")

    async def search_files(self, query: str, directory: str = None, pattern: str = "*") -> List[Dict[str, Any]]:
        if directory is None:
            directory = os.getcwd()

        if not self._is_safe_path(directory):
            raise ValueError(f"Access to directory {directory} is not allowed")

        results = []
        search_path = os.path.join(directory, pattern)

        try:
            for file_path in glob.glob(search_path, recursive=True):
                if os.path.isfile(file_path) and self._is_safe_path(file_path):
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            content = f.read()
                            if query.lower() in content.lower():
                                results.append({
                                    'path': file_path,
                                    'matches': content.count(query)
                                })
                    except (PermissionError, UnicodeDecodeError):
                        continue  # Skip files we can't read
        except Exception as e:
            raise ValueError(f"Error during file search: {str(e)}")

        return results[:50]  # Limit results to prevent overload

    async def get_file_info(self, path: str) -> Dict[str, Any]:
        if not self._is_safe_path(path):
            raise ValueError(f"Access to file {path} is not allowed")

        if not os.path.exists(path):
            raise ValueError(f"File {path} does not exist")

        stat = os.stat(path)
        return {
            'path': path,
            'size': stat.st_size,
            'modified': stat.st_mtime,
            'is_file': os.path.isfile(path),
            'is_dir': os.path.isdir(path)
        }
