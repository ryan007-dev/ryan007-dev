"""Legal entity models for the simulation"""

from typing import List, Dict, Any, Optional
from datetime import datetime
from pydantic import BaseModel, Field
from enum import Enum


class EntityType(str, Enum):
    """Types of legal entities"""
    PERSON = "person"
    ORGANIZATION = "organization"
    GOVERNMENT_BODY = "government_body"


class Gender(str, Enum):
    """Gender classifications"""
    MALE = "male"
    FEMALE = "female"
    OTHER = "other"
    PREFER_NOT_TO_SAY = "prefer_not_to_say"


class LegalEntity(BaseModel):
    """Base class for all legal entities in the simulation"""

    id: str = Field(description="Unique identifier")
    entity_type: EntityType = Field(description="Type of entity")
    name: str = Field(description="Name of the entity")
    created_at: datetime = Field(default_factory=datetime.now)
    metadata: Dict[str, Any] = Field(default_factory=dict)

    def __str__(self) -> str:
        return f"{self.entity_type.value}: {self.name}"


class Person(LegalEntity):
    """Natural person with constitutional rights"""

    entity_type: EntityType = EntityType.PERSON
    age: int = Field(ge=0, le=150, description="Age in years")
    gender: Optional[Gender] = Field(default=None, description="Gender")
    nationality: str = Field(default="South African", description="Nationality")
    id_number: Optional[str] = Field(default=None, description="ID number")

    # Constitutional attributes
    has_rights: bool = Field(default=True, description="Has constitutional rights")
    is_citizen: bool = Field(default=True, description="Is South African citizen")

    # Address and contact
    province: Optional[str] = Field(default=None, description="Province")
    city: Optional[str] = Field(default=None, description="City")

    def is_adult(self) -> bool:
        """Check if person is an adult (18+)"""
        return self.age >= 18

    def is_child(self) -> bool:
        """Check if person is a child (<18)"""
        return self.age < 18


class OrganizationType(str, Enum):
    """Types of organizations"""
    COMPANY = "company"
    NPO = "npo"
    TRUST = "trust"
    PARTNERSHIP = "partnership"
    COOPERATIVE = "cooperative"
    OTHER = "other"


class Organization(LegalEntity):
    """Legal entity representing an organization"""

    entity_type: EntityType = EntityType.ORGANIZATION
    org_type: OrganizationType = Field(description="Type of organization")
    registration_number: Optional[str] = Field(default=None, description="Registration number")
    registered_date: Optional[datetime] = Field(default=None, description="Registration date")

    # Legal attributes
    has_legal_personality: bool = Field(default=True, description="Has separate legal personality")
    directors: List[str] = Field(default_factory=list, description="List of director IDs")
    members: List[str] = Field(default_factory=list, description="List of member IDs")

    # Location
    province: Optional[str] = Field(default=None, description="Province of registration")


class GovernmentLevel(str, Enum):
    """Levels of government"""
    NATIONAL = "national"
    PROVINCIAL = "provincial"
    LOCAL = "local"


class GovernmentBody(LegalEntity):
    """Government institution or agency"""

    entity_type: EntityType = EntityType.GOVERNMENT_BODY
    government_level: GovernmentLevel = Field(description="Level of government")
    department: Optional[str] = Field(default=None, description="Department name")

    # Constitutional powers
    constitutional_mandate: List[str] = Field(
        default_factory=list,
        description="Constitutional powers and mandates"
    )

    # Oversight
    accountable_to: Optional[str] = Field(
        default=None,
        description="Body to which this entity is accountable"
    )

    def has_mandate(self, power: str) -> bool:
        """Check if body has specific constitutional mandate"""
        return power in self.constitutional_mandate
