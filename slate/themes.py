"""The look. A theme never changes what a page says, only how it looks.

  noir         dark ground, a faint wall of hex, steel and one acid accent. Editorial
               type: a display serif for the claim, mono for anything a machine says.
  paper        the same voice on warm paper, for docs and READMEs read in light mode.
  enterprise   white ground, navy and slate type, official icons carrying the colour.

Colour roles every theme fills, used by name in specs:

  ink      the brightest text: titles, names
  text     body text
  muted    captions, descriptions
  dim      labels you only read when you look for them
  accent   the thing: the happy path, the answer, the word that matters
  danger   what breaks, what's refused, what was tampered with
  surface  panels and the inside of drawn objects
  line     connectors that aren't the point
  metal    a vertical gradient for drawn hardware (chain links, rails)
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
    # editorial
    frame: str = "classic"       # classic: title and subtitle. editorial: eyebrow, display claim, what, why
    display: str = ""            # font families; empty means `font`
    body: str = ""
    mono: str = ""
    ink: str = ""                # empty means `title`
    dim: str = "#8A93A3"
    danger: str = "#C62828"
    metal: tuple[str, str, str] = ("#9AA3AF", "#5B6577", "#9AA3AF")
    texture: float = 0           # opacity of the background hex wall; 0 for none
    texture_color: str = "#FFFFFF"

    def group(self, kind: str) -> GroupStyle:
        return self.groups.get(kind) or self.groups["generic"]

    @property
    def editorial(self) -> bool:
        return self.frame == "editorial"

    def family(self, role: str) -> str:
        """display | body | mono -> a font family."""
        return {"display": self.display, "body": self.body, "mono": self.mono}.get(role) or self.font

    def colour(self, name: str | None, default: str) -> str:
        if not name:
            return default
        named = {"accent": self.accent, "text": self.text, "title": self.title, "muted": self.muted,
                 "soft": self.soft, "rule": self.rule, "edge": self.edge, "background": self.background,
                 "ink": self.ink or self.title, "dim": self.dim, "danger": self.danger,
                 "surface": self.soft, "line": self.edge, "white": "#FFFFFF", "none": "none"}
        return named.get(name, name)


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

_EDITORIAL = dict(frame="editorial", font="Inter", display="Newsreader Display", body="Inter", mono="JetBrains Mono")

NOIR = Theme(
    name="noir", **_EDITORIAL,
    background="#0B0B0D", ink="#F3F0E8", title="#F3F0E8", text="#C9C6BF", muted="#9BA0A8", dim="#5E636B",
    accent="#B8FF5C", danger="#FF4A3D", soft="#141418", rule="#26272D", edge="#4A4E56", badge="#B8FF5C",
    metal=("#F4F2EC", "#9A9EA6", "#D8D6D0"), texture=0.024, texture_color="#FFFFFF",
    groups={**AWS_GROUPS, "lane": GroupStyle("#26272D", fill="#111114"), "generic": GroupStyle("#4A4E56", dashed=True),
            "external": GroupStyle("#4A4E56", dashed=True)},
)

PAPER = Theme(
    name="paper", **_EDITORIAL,
    background="#F4F1EA", ink="#16161A", title="#16161A", text="#2E2D2A", muted="#5E5A52", dim="#9A958B",
    accent="#1F7A4D", danger="#D4381E", soft="#EAE6DC", rule="#D9D4C8", edge="#A8A397", badge="#1F7A4D",
    metal=("#55585F", "#24262B", "#4A4D54"), texture=0.032, texture_color="#16161A",
    groups=AWS_GROUPS,
)

THEMES = {t.name: t for t in (ENTERPRISE, NOIR, PAPER)}
