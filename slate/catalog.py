"""The icon catalog: stable ids for vendored icon packs.

  aws.lambda            service icon     (icons/aws/service/Arch_AWS-Lambda_64.svg)
  aws.res.lambda-function   resource icon
  aws.gen.users         general icon (users, internet, client, database...)
  aws.group.region      group icon (for containers)
  aws.cat.compute       category icon

Ids come from the official file names, so a new icon release needs no code.
ALIASES adds the short names people actually use (s3, sqs, iam...).
"""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

_HERE = Path(__file__).resolve().parent
ICONS = _HERE / "icons" if (_HERE / "icons").is_dir() else _HERE.parent / "icons"  # installed wheel, or a checkout

ALIASES = {
    "aws.s3": "aws.simple-storage-service",
    "aws.glacier": "aws.simple-storage-service-glacier",
    "aws.sqs": "aws.simple-queue-service",
    "aws.sns": "aws.simple-notification-service",
    "aws.iam": "aws.identity-and-access-management",
    "aws.acm": "aws.certificate-manager",
    "aws.ecs": "aws.elastic-container-service",
    "aws.ecr": "aws.elastic-container-registry",
    "aws.eks": "aws.elastic-kubernetes-service",
    "aws.vpc": "aws.virtual-private-cloud",
    "aws.route53": "aws.route-53",
    "aws.apigateway": "aws.api-gateway",
    "aws.ses": "aws.simple-email-service",
}


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


@lru_cache(maxsize=1)
def index() -> dict[str, Path]:
    out: dict[str, Path] = {}
    aws = ICONS / "aws"
    for f in (aws / "service").glob("*.svg"):
        name = re.sub(r"^Arch_|_\d+$", "", f.stem)
        out["aws." + _slug(re.sub(r"^(Amazon|AWS)-", "", name))] = f
    for f in (aws / "resource").glob("*.svg"):
        name = re.sub(r"^Res_|_\d+$", "", f.stem)
        out["aws.res." + _slug(re.sub(r"^(Amazon|AWS)-", "", name))] = f
    for f in (aws / "general").glob("*.svg"):
        out["aws.gen." + _slug(re.sub(r"^Res_|_\d+_Light$", "", f.stem))] = f
    for f in (aws / "group").glob("*.svg"):
        out["aws.group." + _slug(re.sub(r"_\d+(_Dark)?$", "", f.stem))] = f
    for f in (aws / "category").glob("*.svg"):
        out["aws.cat." + _slug(re.sub(r"^Arch-Category_|_\d+$", "", f.stem))] = f
    for alias, target in ALIASES.items():
        if target in out:
            out.setdefault(alias, out[target])
    return out


def resolve(icon_id: str) -> Path:
    try:
        return index()[icon_id]
    except KeyError:
        near = suggest(icon_id)
        raise KeyError(f"no icon '{icon_id}'" + (f"; did you mean {', '.join(near)}?" if near else "")) from None


def search(term: str) -> list[str]:
    t = _slug(term)
    hits = [k for k in index() if t in k]
    return sorted(hits, key=lambda k: (k.count("."), len(k)))


def suggest(icon_id: str, n: int = 3) -> list[str]:
    """Close matches for a mistyped id: substring hits first, then fuzzy ones."""
    import difflib
    hits = search(icon_id.split(".")[-1])
    return (hits or difflib.get_close_matches(icon_id, list(index()), n=n, cutoff=0.6))[:n]
