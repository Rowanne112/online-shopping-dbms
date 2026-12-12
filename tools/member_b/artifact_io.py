"""Publish generated files without truncation; restore a bundle on write failure."""
import hashlib
import os
from pathlib import Path
import tempfile


ROOT = Path(__file__).resolve().parents[2]


def sha256_lf(path):
    return hashlib.sha256(Path(path).read_bytes().replace(b'\r\n', b'\n')).hexdigest()


def publish(outputs):
    """Stage every changed file before replacing any; preserve unchanged mtimes.

    Rollback covers ordinary I/O failures, not a machine power loss. Readers of
    validation evidence additionally check its content hashes.
    """
    staged, backups, changed, recovery, seen = {}, {}, [], set(), set()
    try:
        for raw_path, data in outputs.items():
            path = Path(raw_path)
            key=os.path.normcase(str(path.absolute()))
            if key in seen:
                raise ValueError('Duplicate artifact destination: '+str(path))
            seen.add(key)
            if path.is_symlink():
                raise ValueError('Refuse to replace an artifact symlink: '+str(path))
            payload = data.encode('utf-8') if isinstance(data, str) else data
            old = path.read_bytes() if path.exists() else None
            if old == payload:
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            for collection, content in [(staged, payload), (backups, old)]:
                if content is None:
                    collection[path] = None
                    continue
                with tempfile.NamedTemporaryFile(prefix='.'+path.name+'.', suffix='.tmp', dir=path.parent, delete=False) as file:
                    collection[path] = Path(file.name)
                    file.write(content)
                    file.flush()
                    os.fsync(file.fileno())
        for path, temporary in staged.items():
            os.replace(temporary, path)
            changed.append(path)
    except BaseException as error:
        failures=[]
        for path in reversed(changed):
            backup = backups[path]
            try:
                if backup is None:
                    path.unlink()
                else:
                    os.replace(backup, path)
            except OSError:
                if backup is not None:recovery.add(backup)
                failures.append(str(path))
        if failures:
            raise RuntimeError('Artifact rollback incomplete; retained recovery files for: '+', '.join(failures)) from error
        raise
    finally:
        for temporary in [*staged.values(), *backups.values()]:
            if temporary is not None and temporary not in recovery:
                temporary.unlink(missing_ok=True)
    return len(changed)
