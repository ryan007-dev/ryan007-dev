"""Legal entity and law models"""

from .legal_entity import LegalEntity, Person, Organization, GovernmentBody
from .constitutional_law import ConstitutionalRight, BillOfRights, LegalAction, ValidationResult

__all__ = [
    "LegalEntity",
    "Person",
    "Organization",
    "GovernmentBody",
    "ConstitutionalRight",
    "BillOfRights",
    "LegalAction",
    "ValidationResult",
]
