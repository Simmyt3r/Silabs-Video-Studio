"""Verify release volumes before uploading, without duplicating installed files."""
import json,sys
from pathlib import Path
from pack import digest,safe
root=Path(sys.argv[1]);m=json.loads((root/'manifest.json').read_text(encoding='utf-8'))
assert m['parts'] and m['files']
for p in m['parts']:
    f=safe(root,p['name']);assert f.stat().st_size==p['size'] and digest(f)==p['sha256'],p['name']
assert (root/'Setup.exe').is_file()
print(f"Verified {len(m['parts'])} volumes; {m['installed_bytes']/1024**3:.2f} GiB installed")

