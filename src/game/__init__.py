"""Game mechanics for Political Process simulation"""

from typing import Dict, List, Optional, Any
from enum import Enum
from pydantic import BaseModel, Field
from datetime import datetime


class ResourceType(str, Enum):
    """Types of resources in the game"""
    MONEY = "money"  # Campaign funds (Rand)
    SUPPORT = "support"  # Public support percentage
    VOLUNTEERS = "volunteers"  # Active volunteers
    POPULARITY = "popularity"  # General popularity rating
    MEDIA_INFLUENCE = "media_influence"  # Media coverage score


class Resources(BaseModel):
    """Resource pool for political entities"""
    money: float = Field(default=0.0, description="Campaign funds in Rand")
    support: float = Field(default=0.0, ge=0.0, le=100.0, description="Support percentage")
    volunteers: int = Field(default=0, ge=0, description="Number of volunteers")
    popularity: float = Field(default=50.0, ge=0.0, le=100.0, description="Popularity rating")
    media_influence: float = Field(default=0.0, ge=0.0, le=100.0, description="Media influence")

    def add(self, resource_type: ResourceType, amount: float) -> None:
        """Add resources"""
        if resource_type == ResourceType.MONEY:
            self.money += amount
        elif resource_type == ResourceType.SUPPORT:
            self.support = min(100.0, self.support + amount)
        elif resource_type == ResourceType.VOLUNTEERS:
            self.volunteers += int(amount)
        elif resource_type == ResourceType.POPULARITY:
            self.popularity = min(100.0, max(0.0, self.popularity + amount))
        elif resource_type == ResourceType.MEDIA_INFLUENCE:
            self.media_influence = min(100.0, self.media_influence + amount)

    def subtract(self, resource_type: ResourceType, amount: float) -> bool:
        """Subtract resources. Returns True if successful, False if insufficient"""
        if resource_type == ResourceType.MONEY:
            if self.money >= amount:
                self.money -= amount
                return True
            return False
        elif resource_type == ResourceType.SUPPORT:
            self.support = max(0.0, self.support - amount)
            return True
        elif resource_type == ResourceType.VOLUNTEERS:
            if self.volunteers >= int(amount):
                self.volunteers -= int(amount)
                return True
            return False
        elif resource_type == ResourceType.POPULARITY:
            self.popularity = max(0.0, self.popularity - amount)
            return True
        elif resource_type == ResourceType.MEDIA_INFLUENCE:
            self.media_influence = max(0.0, self.media_influence - amount)
            return True
        return False

    def can_afford(self, resource_type: ResourceType, amount: float) -> bool:
        """Check if entity can afford cost"""
        if resource_type == ResourceType.MONEY:
            return self.money >= amount
        elif resource_type == ResourceType.VOLUNTEERS:
            return self.volunteers >= int(amount)
        elif resource_type == ResourceType.SUPPORT:
            return self.support >= amount
        return True


class GamePhase(str, Enum):
    """Phases of the political game"""
    SETUP = "setup"
    CAMPAIGN = "campaign"
    ELECTION = "election"
    GOVERNANCE = "governance"
    ENDED = "ended"


class Difficulty(str, Enum):
    """Game difficulty levels"""
    EASY = "easy"
    NORMAL = "normal"
    HARD = "hard"
    VERY_HARD = "very_hard"


class GameSettings(BaseModel):
    """Game configuration settings"""
    difficulty: Difficulty = Field(default=Difficulty.NORMAL)
    turns_per_election: int = Field(default=20, description="Number of turns before election")
    starting_money: float = Field(default=100000.0, description="Starting campaign funds")
    starting_volunteers: int = Field(default=50, description="Starting volunteers")
    starting_popularity: float = Field(default=50.0, description="Starting popularity")

    # Game rules
    max_actions_per_turn: int = Field(default=3, description="Max actions per turn")
    enable_random_events: bool = Field(default=True)
    enforce_constitutional_limits: bool = Field(default=True)

    # Constitutional boundaries
    constitution_violation_penalty: float = Field(
        default=20.0,
        description="Popularity penalty for constitutional violations"
    )


class GameState(BaseModel):
    """Current state of the game"""
    game_id: str = Field(description="Unique game identifier")
    phase: GamePhase = Field(default=GamePhase.SETUP)
    current_turn: int = Field(default=0)

    # Time
    started_at: datetime = Field(default_factory=datetime.now)
    current_date: str = Field(default="2024-01-01", description="In-game date")

    # Settings
    settings: GameSettings = Field(default_factory=GameSettings)

    # Win conditions
    is_active: bool = Field(default=True)
    winner_id: Optional[str] = Field(default=None)

    # Game log
    turn_history: List[Dict[str, Any]] = Field(default_factory=list)

    def advance_turn(self) -> int:
        """Advance to next turn"""
        self.current_turn += 1
        return self.current_turn

    def is_election_turn(self) -> bool:
        """Check if this is an election turn"""
        return self.current_turn > 0 and self.current_turn % self.settings.turns_per_election == 0

    def record_turn(self, turn_data: Dict[str, Any]) -> None:
        """Record turn in history"""
        turn_data["turn"] = self.current_turn
        turn_data["timestamp"] = datetime.now().isoformat()
        self.turn_history.append(turn_data)


class ActionType(str, Enum):
    """Types of actions players can take"""
    # Campaign actions
    HOLD_RALLY = "hold_rally"
    RUN_AD_CAMPAIGN = "run_ad_campaign"
    DOOR_TO_DOOR = "door_to_door"
    SOCIAL_MEDIA = "social_media"

    # Fundraising
    FUNDRAISE = "fundraise"
    RECRUIT_VOLUNTEERS = "recruit_volunteers"

    # Policy
    ANNOUNCE_POLICY = "announce_policy"
    DEBATE = "debate"
    PRESS_CONFERENCE = "press_conference"

    # Strategic
    COALITION_BUILDING = "coalition_building"
    OPPOSE_POLICY = "oppose_policy"
    INVESTIGATE_OPPONENT = "investigate_opponent"


class ActionCost(BaseModel):
    """Cost of an action"""
    money: float = Field(default=0.0)
    volunteers: int = Field(default=0)
    support: float = Field(default=0.0)


class ActionResult(BaseModel):
    """Result of performing an action"""
    success: bool = Field(description="Was action successful?")
    message: str = Field(description="Result message")
    message_af: Optional[str] = Field(default=None, description="Afrikaans message")

    # Resource changes
    resource_changes: Dict[str, float] = Field(default_factory=dict)

    # Constitutional check
    constitutional_violation: bool = Field(default=False)
    constitutional_message: Optional[str] = Field(default=None)


class GameAction(BaseModel):
    """An action taken by a player"""
    action_id: str = Field(description="Unique action ID")
    action_type: ActionType = Field(description="Type of action")
    actor_id: str = Field(description="ID of entity performing action")
    target_region: Optional[str] = Field(default=None, description="Target region")

    # Action details
    description: str = Field(description="Description of action")
    cost: ActionCost = Field(description="Cost to perform action")

    # Constitutional aspects
    requires_constitutional_check: bool = Field(default=False)
    policy_content: Optional[str] = Field(default=None)

    # Metadata
    metadata: Dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=datetime.now)
