"""Political entities for the game"""

from typing import List, Dict, Optional, Any
from enum import Enum
from pydantic import BaseModel, Field
from datetime import datetime

from . import Resources, GameSettings


class PoliticalIdeology(str, Enum):
    """Political ideologies"""
    FAR_LEFT = "far_left"
    LEFT = "left"
    CENTER_LEFT = "center_left"
    CENTER = "center"
    CENTER_RIGHT = "center_right"
    RIGHT = "right"
    FAR_RIGHT = "far_right"


class Province(str, Enum):
    """South African provinces"""
    GAUTENG = "Gauteng"
    WESTERN_CAPE = "Western Cape"
    KWAZULU_NATAL = "KwaZulu-Natal"
    EASTERN_CAPE = "Eastern Cape"
    LIMPOPO = "Limpopo"
    MPUMALANGA = "Mpumalanga"
    NORTH_WEST = "North West"
    FREE_STATE = "Free State"
    NORTHERN_CAPE = "Northern Cape"


class Region(BaseModel):
    """A geographic region/province for campaigning"""
    region_id: str = Field(description="Region identifier")
    name: str = Field(description="Region name")
    province: Province = Field(description="Province")

    # Demographics
    population: int = Field(description="Population size")
    voter_turnout_base: float = Field(default=65.0, description="Base voter turnout %")

    # Political landscape
    dominant_ideology: Optional[PoliticalIdeology] = Field(default=None)
    swing_region: bool = Field(default=False, description="Is this a swing region?")

    # Support by party
    party_support: Dict[str, float] = Field(
        default_factory=dict,
        description="Party ID -> support percentage"
    )

    # Issues
    key_issues: List[str] = Field(default_factory=list, description="Important local issues")

    # Metadata
    metadata: Dict[str, Any] = Field(default_factory=dict)

    def get_support(self, party_id: str) -> float:
        """Get support for a party in this region"""
        return self.party_support.get(party_id, 0.0)

    def adjust_support(self, party_id: str, change: float) -> None:
        """Adjust support for a party"""
        current = self.party_support.get(party_id, 0.0)
        self.party_support[party_id] = max(0.0, min(100.0, current + change))


class PoliticalParty(BaseModel):
    """A political party in the game"""
    party_id: str = Field(description="Unique party identifier")
    name: str = Field(description="Party name")
    abbreviation: str = Field(description="Party abbreviation")

    # Political position
    ideology: PoliticalIdeology = Field(description="Political ideology")

    # Leader
    leader_name: str = Field(description="Party leader name")
    leader_id: str = Field(description="Leader entity ID")

    # Resources
    resources: Resources = Field(default_factory=Resources)

    # Policy platform
    policy_positions: Dict[str, str] = Field(
        default_factory=dict,
        description="Issue -> position"
    )

    # Campaign strength by region
    regional_presence: Dict[str, float] = Field(
        default_factory=dict,
        description="Region ID -> campaign strength (0-100)"
    )

    # Political capital
    seats_held: int = Field(default=0, description="Parliamentary seats")
    in_government: bool = Field(default=False)
    in_coalition: Optional[List[str]] = Field(default=None, description="Coalition partner IDs")

    # Reputation
    scandal_count: int = Field(default=0)
    constitutional_violations: int = Field(default=0)

    # Metadata
    color: Optional[str] = Field(default=None, description="Party color")
    founded: Optional[str] = Field(default=None, description="Year founded")
    metadata: Dict[str, Any] = Field(default_factory=dict)

    def can_afford_action(self, money: float, volunteers: int) -> bool:
        """Check if party can afford an action"""
        return self.resources.money >= money and self.resources.volunteers >= volunteers

    def get_regional_support_average(self) -> float:
        """Get average support across all regions with presence"""
        if not self.regional_presence:
            return 0.0
        return sum(self.regional_presence.values()) / len(self.regional_presence)


class PlayerParty(PoliticalParty):
    """The player's political party (human controlled)"""
    is_player: bool = Field(default=True)
    actions_remaining: int = Field(default=3, description="Actions remaining this turn")

    def use_action(self) -> bool:
        """Use one action. Returns True if action available"""
        if self.actions_remaining > 0:
            self.actions_remaining -= 1
            return True
        return False

    def reset_actions(self, max_actions: int) -> None:
        """Reset actions for new turn"""
        self.actions_remaining = max_actions


class AIParty(PoliticalParty):
    """AI-controlled political party"""
    is_player: bool = Field(default=False)
    ai_personality: str = Field(
        default="balanced",
        description="AI strategy: aggressive, defensive, balanced"
    )
    aggression_level: float = Field(default=0.5, ge=0.0, le=1.0)


class Candidate(BaseModel):
    """A political candidate"""
    candidate_id: str = Field(description="Unique candidate ID")
    name: str = Field(description="Candidate name")
    party_id: str = Field(description="Party affiliation")

    # Demographics
    age: int = Field(description="Age")
    province: Province = Field(description="Home province")

    # Attributes
    charisma: float = Field(default=50.0, ge=0.0, le=100.0)
    experience: float = Field(default=50.0, ge=0.0, le=100.0)
    integrity: float = Field(default=50.0, ge=0.0, le=100.0)

    # Campaign
    running_in_region: Optional[str] = Field(default=None)
    debate_skill: float = Field(default=50.0, ge=0.0, le=100.0)

    # Scandals and issues
    has_scandal: bool = Field(default=False)
    scandal_description: Optional[str] = Field(default=None)


class ElectionResults(BaseModel):
    """Results of an election"""
    election_id: str = Field(description="Unique election ID")
    election_date: str = Field(description="Date of election")
    turn_number: int = Field(description="Turn when election occurred")

    # National results
    national_results: Dict[str, float] = Field(
        default_factory=dict,
        description="Party ID -> vote percentage"
    )

    seats_won: Dict[str, int] = Field(
        default_factory=dict,
        description="Party ID -> seats won"
    )

    # Regional breakdown
    regional_results: Dict[str, Dict[str, float]] = Field(
        default_factory=dict,
        description="Region ID -> (Party ID -> vote %)"
    )

    # Winner
    winning_party_id: Optional[str] = Field(default=None)
    majority_achieved: bool = Field(default=False)
    coalition_needed: bool = Field(default=True)

    # Voter turnout
    total_votes_cast: int = Field(default=0)
    turnout_percentage: float = Field(default=0.0)

    timestamp: datetime = Field(default_factory=datetime.now)
