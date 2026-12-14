"""The look. One restrained enterprise style, shared by every component:
white ground, navy and slate type, a single accent, official icons carrying
the colour. A theme never changes what a page says, only how it looks.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class GroupStyle:
    stroke: str
    fill: str = "none"
    dashed: bool = False
    icon: str | None = None  # catalog id shown at the top-left corner


@dataclass(frozen=True)
class Theme:
    name: str
    font: str = "Arial, Helvetica, sans-serif"
    background: str = "#FFFFFF"
    title: str = "#16213A"       # page titles
    text: str = "#232F3E"        # body text, node names
    muted: str = "#5B6577"       # descriptions, edge labels
    rule: str = "#D5DAE1"        # dividers, card borders
    accent: str = "#1F3A5F"      # pillar bars, badges
    soft: str = "#F5F7FA"        # card and panel fill
    edge: str = "#545B64"
    badge: str = "#1F3A5F"
    # architecture
    icon_size: int = 56
    label_size: int = 16
    sub_size: int = 13
    groups: dict[str, GroupStyle] = field(default_factory=dict)

    def group(self, kind: str) -> GroupStyle:
        return self.groups.get(kind) or self.groups["generic"]


# AWS architecture diagram conventions (group colours and icons per the official deck).
AWS_GROUPS = {
    "aws.cloud": GroupStyle("#232F3E", icon="aws.group.aws-cloud-logo"),
    "aws.account": GroupStyle("#E7157B", icon="aws.group.aws-account"),
    "aws.region": GroupStyle("#00A4A6", dashed=True, icon="aws.group.region"),
    "aws.vpc": GroupStyle("#8C4FFF", icon="aws.group.virtual-private-cloud-vpc"),
    "aws.subnet.public": GroupStyle("#7AA116", fill="#F2F6E8", icon="aws.group.public-subnet"),
    "aws.subnet.private": GroupStyle("#00A4A6", fill="#E6F6F7", icon="aws.group.private-subnet"),
    "aws.asg": GroupStyle("#ED7100", dashed=True, icon="aws.group.auto-scaling-group"),
    "datacenter": GroupStyle("#7D8998", icon="aws.group.corporate-data-center"),
    "lane": GroupStyle("#B9C1CC", fill="#FAFBFC"),
    "external": GroupStyle("#9AA3AF", dashed=True),
    "generic": GroupStyle("#9AA3AF", dashed=True),
}

ENTERPRISE = Theme(name="enterprise", groups=AWS_GROUPS)

THEMES = {t.name: t for t in (ENTERPRISE,)}
