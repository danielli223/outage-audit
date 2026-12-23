"""Fetch the two study years and dictionary. Refuse silently updated versions."""
import argparse
import hashlib
from pathlib import Path
import json
import tempfile
import requests

def check(path, resource):
    with path.open("rb") as f:
        digest=hashlib.file_digest(f,"sha256").hexdigest()
    if path.stat().st_size != resource["bytes"] or digest != resource["sha256"]:
        raise ValueError(f'{resource["filename"]} has changed. Obtain the cited revision or label a new replication. Observed SHA-256 {digest}.')

if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination",type=Path)
    args=parser.parse_args()
    meta=json.loads(Path(__file__).with_name("manifest.json").read_text(encoding="utf-8"))
    print(meta["attribution"],meta["license_url"])
    args.destination.mkdir(exist_ok=True,parents=True)
    for r in meta["files"]:
        dst=args.destination/r["filename"]
        if not dst.exists():
            with requests.get(r["url"],timeout=90,stream=True) as stream:
                stream.raise_for_status()
                with tempfile.TemporaryDirectory(dir=dst.parent) as temp:
                    part=Path(temp)/dst.name
                    with part.open("xb") as f:
                        for b in stream.iter_content(262144):
                            f.write(b)
                    check(part,r)
                    dst.hardlink_to(part)
        check(dst,r)
        print(r["sha256"],dst.name)
