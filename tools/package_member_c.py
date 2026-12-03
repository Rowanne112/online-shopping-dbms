"""Build a C-only overlay and identical patches from committed Git bytes.

Run after committing on the personal branch. No network writes are performed.
The package is applied and compared in a new ignored local Git repository.
"""
import argparse
from datetime import datetime
import hashlib
import io
import json
from pathlib import Path
import subprocess
import uuid
import zipfile

ROOT = Path(__file__).resolve().parents[1]
BASE = '7cc2d9281a109aa82550fe5650e0cedee0148838'
PREFIX = 'MemberC_Database_User/'
PROTECTED = {'README.md', 'CONTRIBUTING.md', 'docs/reuse-guide.md',
             'sql/campus_trade.sql', 'web/home.php', 'web/admin.php',
             'web/includes/db_functions.php', 'web/style.css'}


def git(*args, cwd=ROOT):
    return subprocess.run(['git', *args], cwd=cwd, check=True,
                          capture_output=True).stdout


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT.parent)
    args = parser.parse_args()
    output = args.output.resolve()
    if output != ROOT.parent:
        parser.error('Delivery output must be the workspace parent of this repository.')
    if git('status', '--porcelain').strip():
        parser.error('Commit the reviewed changes first; the working tree must be clean.')
    if git('branch', '--show-current').strip() == b'main':
        parser.error('Use the personal development branch.')
    head = git('rev-parse', 'HEAD').decode().strip()
    changed = git('diff', '--name-only', '-z', BASE, head).decode().split('\0')
    changed = [p for p in changed if p]
    if PROTECTED.intersection(changed):
        parser.error('A protected teammate/shared file changed.')
    paths = sorted(p for p in changed if not p.startswith('docs/superpowers/'))
    allowed = ('.gitignore', 'sql/online_shopping.sql')
    for path in paths:
        if path not in allowed and not path.startswith(('web/', 'tests/', 'tools/', 'docs/member-c/')):
            parser.error('Unexpected delivery path: ' + path)
        if '.local' in Path(path).parts or path.endswith('db_config.local.php'):
            parser.error('Private runtime file in delivery.')
    source = {p: git('show', head + ':' + p) for p in paths}
    patch = git('diff', '--binary', BASE, head, '--', *paths)
    manifest = {'base_commit': BASE, 'source_commit': head,
                'patch_sha256': digest(patch),
                'files': {p: digest(data) for p, data in source.items()}}
    readme = f'''Member C: Database and User Module
Source commit: {head}
Team base: {BASE}

This is a C-only overlay for the existing team repository, not a standalone
implementation of the Product or nine-query modules. Keep teammates' files.
Use either the files or the patch, not both. For the patch, start from the
listed base (or carefully review conflicts on a newer base), run
  git apply --check MemberC_Database_User.patch
  git apply MemberC_Database_User.patch
The identical patch inside this archive is named member-c.patch.

Read docs/member-c/setup.md, acceptance.md and handoff.md before integration.
Requires MySQL 8.0.31+, PHP 8.1+ with mysqli/mysqlnd. Supply explicit dedicated
DB credentials. APP_ENV=demo is required for public course accounts.
Do not import demonstration data into a deployed service.

Evidence: original 24 tests passed; final 54 tests passed without skips on
MySQL 8.0.46/PHP 8.4.28. Real browser/recorded CLI screenshots are included.
Order and Complaint retain documented non-3NF dependencies; B/D/E must agree
on exceptions or coordinated decomposition. Root README needs the leader's
update. D must adapt the legacy pages before removing the temporary block.
No main push, PR publication or merge was performed.

Runtime binaries, credentials, private test manifests and internal plans are
excluded. Use tools/verify_member_c.py for a new isolated test environment.
delivery-manifest.json contains committed-source and patch SHA-256 hashes.
'''.encode()
    entries = {PREFIX+p: data for p, data in source.items()}
    entries[PREFIX+'member-c.patch'] = patch
    entries[PREFIX+'README_FIRST.txt'] = readme
    entries[PREFIX+'delivery-manifest.json'] = (json.dumps(manifest, indent=2)+'\n').encode()
    archive = output/'MemberC_Database_User.zip'
    stamp = datetime.fromisoformat(git('show', '-s', '--format=%cI', head).decode().strip())
    with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as bundle:
        for name, data in sorted(entries.items()):
            info = zipfile.ZipInfo(name, (stamp.year,stamp.month,stamp.day,stamp.hour,stamp.minute,stamp.second))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            bundle.writestr(info, data)
    with zipfile.ZipFile(archive) as bundle:
        assert bundle.testzip() is None
        assert set(bundle.namelist()) == set(entries)
        for name, data in entries.items():
            assert bundle.read(name) == data, name
    external = output/'MemberC_Database_User.patch'
    external.write_bytes(patch)
    check = ROOT/'.local'/('package-check-'+uuid.uuid4().hex[:12])
    check.mkdir(parents=True, exist_ok=False)
    # git archive honors core.autocrlf; force committed LF bytes on Windows.
    with zipfile.ZipFile(io.BytesIO(git('-c', 'core.autocrlf=false', 'archive', '--format=zip', BASE))) as base:
        for item in base.infolist():
            assert (check/item.filename).resolve().is_relative_to(check.resolve())
        base.extractall(check)
    git('init', '-q', cwd=check)  # Do not let Git find the parent repository.
    git('config', 'core.autocrlf', 'false', cwd=check)
    git('apply', '--check', str(external), cwd=check)
    git('apply', str(external), cwd=check)
    for path, data in source.items():
        assert (check/path).read_bytes() == data, path
    assert external.read_bytes() == entries[PREFIX+'member-c.patch']
    report = {'source_commit': head, 'base_commit': BASE,
              'source_files': len(source), 'archive_entries': len(entries),
              'zip_sha256': digest(archive.read_bytes()), 'patch_sha256': digest(patch),
              'archive_crc_and_bytes': 'passed', 'isolated_base_patch_apply': 'passed',
              'applied_files_equal_committed_source': 'passed'}
    (output/'MemberC_Database_User.verification.json').write_text(
        json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
