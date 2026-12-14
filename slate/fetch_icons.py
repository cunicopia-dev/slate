"""Refresh the AWS icon pack from aws.amazon.com.

  slate icons fetch            find the newest official package and unpack it into icons/aws/

The files are copied unmodified (they are licensed CC BY-ND 2.0; see
icons/aws/README.md). The catalog builds ids from file names, so a new release
needs no code change.
"""
from __future__ import annotations

import io
import re
import shutil
import urllib.request
import zipfile
from pathlib import Path

from .catalog import ICONS, index

PAGE = "https://aws.amazon.com/architecture/icons/"
UA = "slate (diagram tool; github.com/cunicopia-dev/slate)"


def _get(url: str) -> bytes:
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=120).read()


def package_url() -> str:
    html = _get(PAGE).decode("utf-8", "replace")
    found = sorted(set(re.findall(r"https://[^\"']*Icon-package_[^\"']*\.zip", html)))
    if not found:
        raise RuntimeError(f"no icon package link found on {PAGE}; download it by hand and unpack with --zip")
    return found[-1]


def unpack(data: bytes, dest: Path = ICONS / "aws") -> dict[str, int]:
    """Copy the files slate uses out of the official zip, unchanged."""
    picks = {
        "service": lambda n: "Architecture-Service-Icons" in n and "/64/" in n and n.endswith("_64.svg"),
        "resource": lambda n: "Resource-Icons" in n and "General-Icons" not in n and n.endswith("_48.svg") and "_Dark" not in n,
        "general": lambda n: "Res_General-Icons" in n and n.endswith("_48_Light.svg"),
        "group": lambda n: "Architecture-Group-Icons" in n and n.endswith("_32.svg"),
        "category": lambda n: "Arch-Category_64" in n and n.endswith("_64.svg"),
    }
    counts = {}
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        names = [n for n in z.namelist() if "__MACOSX" not in n and not Path(n).name.startswith("._")]
        for folder, keep in picks.items():
            out = dest / folder
            if out.exists():
                shutil.rmtree(out)
            out.mkdir(parents=True)
            chosen = [n for n in names if keep(n)]
            for n in chosen:
                (out / Path(n).name).write_bytes(z.read(n))
            counts[folder] = len(chosen)
    index.cache_clear()
    return counts


def fetch(zip_path: str | None = None) -> None:
    if zip_path:
        data = Path(zip_path).read_bytes()
    else:
        url = package_url()
        print("downloading", url)
        data = _get(url)
    for folder, n in unpack(data).items():
        print(f"{folder}: {n} icons")
    print(f"catalog: {len(index())} ids")
