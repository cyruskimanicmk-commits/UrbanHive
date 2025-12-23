"""
Shared Core Domain Models.

These models provide the canonical data structures shared across
Website, REMS, and AFMS modules.
"""

from shared.core_domain.models.canonical_ids import (
    CanonicalEntityType,
    SourceSystem,
    OwnershipBoundary,
    ENTITY_OWNERSHIP_MAP,
    CanonicalEntity,
    CanonicalRelationship,
)

__all__ = [
    "CanonicalEntityType",
    "SourceSystem",
    "OwnershipBoundary",
    "ENTITY_OWNERSHIP_MAP",
    "CanonicalEntity",
    "CanonicalRelationship",
]









