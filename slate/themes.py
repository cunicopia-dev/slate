"""Themes: how a spec looks. The spec never says colours or sizes; the theme does.

  technical   official cloud icons, AWS group conventions, labels under icons. For engineers.
  functional  no vendor icons: labelled capability boxes. For executives and clients.
  hybrid      functional boxes with a small service icon. The consulting middle ground.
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
    font: str
    text: str           # labels
    muted: str          # sublabels, edge labels
    edge: str
    background: str
    node_mode: str      # icon | box | box-icon
    icon_size: int
    node_fill: str = "#FFFFFF"
    node_stroke: str = "#232F3E"
    node_radius: int = 6
    title: str = "#232F3E"
    label_size: int = 15          # node names
    sub_size: int = 12            # node descriptions
    badge: str = "#232F3E"        # numbered step markers
    panel: str = "#F7F8F8"        # the steps panel: a light tint, never a heavy block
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
    "external": GroupStyle("#7D8998", dashed=True),
    "generic": GroupStyle("#7D8998", dashed=True),
}

TECHNICAL = Theme(
    name="technical", font="Arial, Helvetica, sans-serif", text="#232F3E", muted="#545B64",
    edge="#545B64", background="#FFFFFF", node_mode="icon", icon_size=48, groups=AWS_GROUPS)

# Consulting-slide look: navy and slate, quiet groups, no vendor marks.
_FUNC_GROUPS = {k: GroupStyle("#B4BCC8", fill="#F5F7FA") for k in AWS_GROUPS}
_FUNC_GROUPS["external"] = GroupStyle("#B4BCC8", dashed=True)

FUNCTIONAL = Theme(
    name="functional", font="Helvetica Neue, Arial, sans-serif", text="#1B2A41", muted="#5B6B82",
    edge="#8A96A8", background="#FFFFFF", node_mode="box", icon_size=0,
    node_fill="#1F3A5F", node_stroke="#1F3A5F", node_radius=4, title="#1B2A41",
    badge="#E07A2E", panel="#F4F6F9", groups=_FUNC_GROUPS)

HYBRID = Theme(
    name="hybrid", font="Helvetica Neue, Arial, sans-serif", text="#1B2A41", muted="#5B6B82",
    edge="#8A96A8", background="#FFFFFF", node_mode="box-icon", icon_size=24,
    node_fill="#FFFFFF", node_stroke="#C5CDD8", node_radius=6, title="#1B2A41",
    badge="#1F3A5F", panel="#F4F6F9",
    groups={**{k: GroupStyle(v.stroke, fill="none", dashed=v.dashed, icon=v.icon) for k, v in AWS_GROUPS.items()}})

THEMES = {t.name: t for t in (TECHNICAL, FUNCTIONAL, HYBRID)}
