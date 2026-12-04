"""Entity linking event ↔ asset ↔ issuer ↔ ESPI (stub, Etap 2+)."""

from __future__ import annotations

from typing import Literal

EntityLinkType = Literal["event", "asset", "issuer", "espi_disclosure"]


def link_placeholder() -> None:
    """Reserved for Etap 2 text and ESPI linking."""
    return None