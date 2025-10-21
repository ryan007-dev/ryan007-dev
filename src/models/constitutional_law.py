"""Constitutional law models and validation"""

from typing import List, Dict, Any, Optional
from datetime import datetime
from pydantic import BaseModel, Field
from enum import Enum


class RightType(str, Enum):
    """Types of constitutional rights"""
    EQUALITY = "equality"
    HUMAN_DIGNITY = "human_dignity"
    LIFE = "life"
    FREEDOM_SECURITY = "freedom_security"
    PRIVACY = "privacy"
    FREEDOM_RELIGION = "freedom_religion"
    FREEDOM_EXPRESSION = "freedom_expression"
    FREEDOM_ASSOCIATION = "freedom_association"
    FREEDOM_MOVEMENT = "freedom_movement"
    FREEDOM_TRADE = "freedom_trade"
    LABOUR_RIGHTS = "labour_rights"
    PROPERTY = "property"
    ACCESS_TO_JUSTICE = "access_to_justice"
    ADMINISTRATIVE_JUSTICE = "administrative_justice"


class DiscriminationGround(str, Enum):
    """Prohibited grounds of discrimination (Section 9)"""
    RACE = "race"
    GENDER = "gender"
    SEX = "sex"
    PREGNANCY = "pregnancy"
    MARITAL_STATUS = "marital_status"
    ETHNIC_ORIGIN = "ethnic_origin"
    SOCIAL_ORIGIN = "social_origin"
    COLOUR = "colour"
    SEXUAL_ORIENTATION = "sexual_orientation"
    AGE = "age"
    DISABILITY = "disability"
    RELIGION = "religion"
    CONSCIENCE = "conscience"
    BELIEF = "belief"
    CULTURE = "culture"
    LANGUAGE = "language"
    BIRTH = "birth"


class ConstitutionalRight(BaseModel):
    """A constitutional right with its constraints"""

    right_type: RightType = Field(description="Type of constitutional right")
    section: int = Field(description="Section number in Constitution")
    description: str = Field(description="Description of the right")

    # Afrikaans translation
    description_af: Optional[str] = Field(default=None, description="Beskrywing in Afrikaans")

    # Limitations
    can_be_limited: bool = Field(
        default=True,
        description="Can be limited under Section 36"
    )

    absolute: bool = Field(
        default=False,
        description="Absolute right that cannot be limited"
    )

    def __str__(self) -> str:
        return f"Section {self.section}: {self.description}"


class BillOfRights(BaseModel):
    """The Bill of Rights (Chapter 2 of Constitution)"""

    rights: List[ConstitutionalRight] = Field(default_factory=list)

    @classmethod
    def create_default(cls) -> "BillOfRights":
        """Create default Bill of Rights with key sections"""
        rights = [
            ConstitutionalRight(
                right_type=RightType.EQUALITY,
                section=9,
                description="Everyone is equal before the law and has the right to equal protection and benefit of the law",
                description_af="Elkeen is gelyk voor die reg en het die reg op gelyke beskerming en voordeel van die reg",
                can_be_limited=False,
                absolute=True
            ),
            ConstitutionalRight(
                right_type=RightType.HUMAN_DIGNITY,
                section=10,
                description="Everyone has inherent dignity and the right to have their dignity respected and protected",
                description_af="Elkeen het inherente waardigheid en die reg dat hul waardigheid gerespekteer en beskerm word",
                can_be_limited=False,
                absolute=True
            ),
            ConstitutionalRight(
                right_type=RightType.LIFE,
                section=11,
                description="Everyone has the right to life",
                description_af="Elkeen het die reg op lewe",
                can_be_limited=False,
                absolute=True
            ),
            ConstitutionalRight(
                right_type=RightType.FREEDOM_SECURITY,
                section=12,
                description="Freedom and security of the person",
                description_af="Vryheid en sekuriteit van die persoon",
                can_be_limited=True
            ),
            ConstitutionalRight(
                right_type=RightType.PRIVACY,
                section=14,
                description="Everyone has the right to privacy",
                description_af="Elkeen het die reg op privaatheid",
                can_be_limited=True
            ),
            ConstitutionalRight(
                right_type=RightType.FREEDOM_RELIGION,
                section=15,
                description="Freedom of religion, belief and opinion",
                description_af="Vryheid van godsdiens, oortuiging en mening",
                can_be_limited=True
            ),
            ConstitutionalRight(
                right_type=RightType.FREEDOM_EXPRESSION,
                section=16,
                description="Freedom of expression",
                description_af="Vryheid van uitdrukking",
                can_be_limited=True
            ),
            ConstitutionalRight(
                right_type=RightType.FREEDOM_ASSOCIATION,
                section=18,
                description="Freedom of association",
                description_af="Vryheid van assosiasie",
                can_be_limited=True
            ),
            ConstitutionalRight(
                right_type=RightType.FREEDOM_TRADE,
                section=22,
                description="Freedom of trade, occupation and profession",
                description_af="Vryheid van handel, beroep en professie",
                can_be_limited=True
            ),
        ]
        return cls(rights=rights)

    def get_right(self, right_type: RightType) -> Optional[ConstitutionalRight]:
        """Get a specific constitutional right"""
        for right in self.rights:
            if right.right_type == right_type:
                return right
        return None


class ActionType(str, Enum):
    """Types of legal actions"""
    CIVIL = "civil"
    ADMINISTRATIVE = "administrative"
    LEGISLATIVE = "legislative"
    JUDICIAL = "judicial"
    PRIVATE = "private"


class LegalAction(BaseModel):
    """A legal action to be validated"""

    action_id: str = Field(description="Unique action identifier")
    action_type: ActionType = Field(description="Type of action")
    description: str = Field(description="Description of the action")

    # Parties involved
    actor_id: str = Field(description="ID of entity performing action")
    affected_entities: List[str] = Field(
        default_factory=list,
        description="IDs of entities affected by action"
    )

    # Constitutional analysis
    affects_rights: List[RightType] = Field(
        default_factory=list,
        description="Rights potentially affected"
    )

    # Context
    justification: Optional[str] = Field(
        default=None,
        description="Justification for action"
    )

    legal_basis: Optional[str] = Field(
        default=None,
        description="Legal basis for action"
    )

    timestamp: datetime = Field(default_factory=datetime.now)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ValidationStatus(str, Enum):
    """Result of constitutional validation"""
    VALID = "valid"
    INVALID = "invalid"
    CONDITIONALLY_VALID = "conditionally_valid"
    REQUIRES_REVIEW = "requires_review"


class ValidationResult(BaseModel):
    """Result of validating an action against constitutional law"""

    action_id: str = Field(description="ID of action validated")
    status: ValidationStatus = Field(description="Validation status")

    # Constitutional analysis
    violates_rights: List[RightType] = Field(
        default_factory=list,
        description="Rights violated by this action"
    )

    complies_with_rights: List[RightType] = Field(
        default_factory=list,
        description="Rights this action complies with"
    )

    # Section 36 limitation analysis
    is_limitation: bool = Field(
        default=False,
        description="Is this a limitation of rights?"
    )

    limitation_justified: Optional[bool] = Field(
        default=None,
        description="If limitation, is it justified under Section 36?"
    )

    # Reasoning
    reasoning: str = Field(description="Explanation of validation decision")
    reasoning_af: Optional[str] = Field(
        default=None,
        description="Verduideliking in Afrikaans"
    )

    # Recommendations
    recommendations: List[str] = Field(
        default_factory=list,
        description="Recommendations for compliance"
    )

    # Metadata
    validated_at: datetime = Field(default_factory=datetime.now)
    validator_id: Optional[str] = Field(default=None, description="ID of validator")

    def is_valid(self) -> bool:
        """Check if action is valid"""
        return self.status == ValidationStatus.VALID

    def is_invalid(self) -> bool:
        """Check if action is invalid"""
        return self.status == ValidationStatus.INVALID
