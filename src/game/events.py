"""Event system for Political Process game"""

from typing import List, Dict, Optional, Any, Callable
from enum import Enum
from pydantic import BaseModel, Field
import random

from . import Resources, ResourceType
from ..models.constitutional_law import RightType


class EventCategory(str, Enum):
    """Categories of events"""
    ECONOMIC = "economic"
    SOCIAL = "social"
    POLITICAL = "political"
    SCANDAL = "scandal"
    CRISIS = "crisis"
    OPPORTUNITY = "opportunity"
    CONSTITUTIONAL = "constitutional"


class EventImpact(str, Enum):
    """Impact level of events"""
    MINOR = "minor"
    MODERATE = "moderate"
    MAJOR = "major"
    CRITICAL = "critical"


class EventChoice(BaseModel):
    """A choice the player can make in response to an event"""
    choice_id: str = Field(description="Choice identifier")
    text: str = Field(description="Choice text")
    text_af: Optional[str] = Field(default=None, description="Afrikaans text")

    # Effects
    popularity_change: float = Field(default=0.0)
    money_change: float = Field(default=0.0)
    support_change: float = Field(default=0.0)

    # Regional effects
    regional_support_change: Dict[str, float] = Field(default_factory=dict)

    # Constitutional implications
    constitutional_violation: bool = Field(default=False)
    violates_right: Optional[RightType] = Field(default=None)
    constitutional_penalty: float = Field(default=0.0)

    # Requirements
    requires_money: float = Field(default=0.0)
    requires_volunteers: int = Field(default=0)

    # Metadata
    metadata: Dict[str, Any] = Field(default_factory=dict)


class GameEvent(BaseModel):
    """A random event that occurs during the game"""
    event_id: str = Field(description="Unique event identifier")
    title: str = Field(description="Event title")
    title_af: Optional[str] = Field(default=None, description="Titel in Afrikaans")

    description: str = Field(description="Event description")
    description_af: Optional[str] = Field(default=None, description="Beskrywing in Afrikaans")

    # Classification
    category: EventCategory = Field(description="Event category")
    impact: EventImpact = Field(description="Impact level")

    # Choices
    choices: List[EventChoice] = Field(description="Available responses")

    # Automatic effects (if no choices made)
    auto_effects: Optional[Dict[str, float]] = Field(default=None)

    # Conditions
    probability: float = Field(default=0.5, ge=0.0, le=1.0, description="Chance of occurring")
    turn_range: Optional[tuple] = Field(default=None, description="(min_turn, max_turn)")

    # Metadata
    triggered: bool = Field(default=False)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class EventLibrary:
    """Library of game events"""

    @staticmethod
    def get_all_events() -> List[GameEvent]:
        """Get all available events"""
        return [
            # Economic events
            GameEvent(
                event_id="econ_001",
                title="Economic Boom",
                title_af="Ekonomiese Bloei",
                description="The economy is growing rapidly. Unemployment is down and business confidence is high.",
                description_af="Die ekonomie groei vinnig. Werkloosheid is af en besigheidsvertroue is hoog.",
                category=EventCategory.ECONOMIC,
                impact=EventImpact.MODERATE,
                probability=0.3,
                choices=[
                    EventChoice(
                        choice_id="econ_001_take_credit",
                        text="Take credit for economic growth",
                        text_af="Neem krediet vir ekonomiese groei",
                        popularity_change=5.0,
                        support_change=3.0,
                    ),
                    EventChoice(
                        choice_id="econ_001_cautious",
                        text="Remain cautious about sustainability",
                        text_af="Bly versigtig oor volhoubaarheid",
                        popularity_change=2.0,
                        support_change=1.0,
                    ),
                ]
            ),

            GameEvent(
                event_id="econ_002",
                title="Recession Fears",
                title_af="Resessie Vrese",
                description="Economic indicators suggest a recession is coming. Businesses are cutting jobs.",
                description_af="Ekonomiese aanwysers dui daarop dat 'n resessie kom. Besighede sny werke.",
                category=EventCategory.ECONOMIC,
                impact=EventImpact.MAJOR,
                probability=0.25,
                choices=[
                    EventChoice(
                        choice_id="econ_002_stimulus",
                        text="Promise economic stimulus package",
                        text_af="Beloof ekonomiese stimulusp pakket",
                        popularity_change=4.0,
                        support_change=5.0,
                        money_change=-50000.0,
                        requires_money=50000.0,
                    ),
                    EventChoice(
                        choice_id="econ_002_austerity",
                        text="Call for fiscal discipline and austerity",
                        text_af="Roep vir fiskale dissipline en besnoeiing",
                        popularity_change=-3.0,
                        support_change=-2.0,
                    ),
                    EventChoice(
                        choice_id="econ_002_blame",
                        text="Blame the current government",
                        text_af="Blameer die huidige regering",
                        popularity_change=2.0,
                        support_change=3.0,
                    ),
                ]
            ),

            # Social events
            GameEvent(
                event_id="social_001",
                title="Service Delivery Protests",
                title_af="Dienslewering Proteste",
                description="Widespread protests over lack of water and electricity in townships.",
                description_af="Wydverspreide proteste oor gebrek aan water en elektrisiteit in townships.",
                category=EventCategory.SOCIAL,
                impact=EventImpact.MAJOR,
                probability=0.4,
                choices=[
                    EventChoice(
                        choice_id="social_001_support",
                        text="Support protesters' demands",
                        text_af="Ondersteun betogers se eise",
                        popularity_change=6.0,
                        support_change=8.0,
                        regional_support_change={"Eastern Cape": 10.0, "Limpopo": 8.0},
                    ),
                    EventChoice(
                        choice_id="social_001_law_order",
                        text="Call for law and order",
                        text_af="Roep vir wet en orde",
                        popularity_change=-4.0,
                        support_change=-3.0,
                    ),
                    EventChoice(
                        choice_id="social_001_investigate",
                        text="Promise to investigate service delivery failures",
                        text_af="Beloof om dienslewering mislukkings te ondersoek",
                        popularity_change=3.0,
                        support_change=4.0,
                    ),
                ]
            ),

            # Scandal events
            GameEvent(
                event_id="scandal_001",
                title="Corruption Allegations",
                title_af="Korrupsie Bewerings",
                description="A leading politician is accused of corruption and tender fraud.",
                description_af="'n Vooraanstaande politikus word beskuldig van korrupsie en tender bedrog.",
                category=EventCategory.SCANDAL,
                impact=EventImpact.MAJOR,
                probability=0.2,
                choices=[
                    EventChoice(
                        choice_id="scandal_001_condemn",
                        text="Strongly condemn corruption",
                        text_af="Veroordeel korrupsie sterk",
                        popularity_change=5.0,
                        support_change=6.0,
                    ),
                    EventChoice(
                        choice_id="scandal_001_defend",
                        text="Defend the accused as innocent until proven guilty",
                        text_af="Verdedig die beskuldigde as onskuldig totdat skuldig bewys",
                        popularity_change=-8.0,
                        support_change=-5.0,
                    ),
                    EventChoice(
                        choice_id="scandal_001_silent",
                        text="Remain silent on the matter",
                        text_af="Bly stil oor die saak",
                        popularity_change=-3.0,
                        support_change=-2.0,
                    ),
                ]
            ),

            # Constitutional crisis
            GameEvent(
                event_id="const_001",
                title="Constitutional Court Judgment",
                title_af="Grondwetlike Hof Uitspraak",
                description="The Constitutional Court ruled that a government policy violates the Bill of Rights.",
                description_af="Die Grondwetlike Hof het besluit dat 'n regeringsbeleid die Handves van Regte skend.",
                category=EventCategory.CONSTITUTIONAL,
                impact=EventImpact.CRITICAL,
                probability=0.15,
                choices=[
                    EventChoice(
                        choice_id="const_001_respect",
                        text="Respect the court's decision and call for compliance",
                        text_af="Respekteer die hof se besluit en roep vir nakoming",
                        popularity_change=8.0,
                        support_change=7.0,
                    ),
                    EventChoice(
                        choice_id="const_001_criticize",
                        text="Criticize the court for judicial overreach",
                        text_af="Kritiseer die hof vir geregtelike oorskryding",
                        popularity_change=-5.0,
                        support_change=3.0,
                        constitutional_violation=True,
                        violates_right=RightType.ACCESS_TO_JUSTICE,
                        constitutional_penalty=10.0,
                    ),
                ]
            ),

            # Crisis events
            GameEvent(
                event_id="crisis_001",
                title="National Emergency: Load Shedding Crisis",
                title_af="Nasionale Noodgeval: Beurtkrag Krisis",
                description="Stage 6 load shedding is destroying the economy. The nation is in crisis.",
                description_af="Fase 6 beurtkrag vernietig die ekonomie. Die nasie is in krisis.",
                category=EventCategory.CRISIS,
                impact=EventImpact.CRITICAL,
                probability=0.3,
                choices=[
                    EventChoice(
                        choice_id="crisis_001_emergency",
                        text="Declare state of emergency and suspend regulations",
                        text_af="Verklaar noodtoestand en skors regulasies",
                        popularity_change=-2.0,
                        support_change=5.0,
                        constitutional_violation=True,
                        constitutional_penalty=8.0,
                    ),
                    EventChoice(
                        choice_id="crisis_001_renewable",
                        text="Fast-track renewable energy projects",
                        text_af="Versnel hernubare energie projekte",
                        popularity_change=10.0,
                        support_change=12.0,
                        money_change=-100000.0,
                        requires_money=100000.0,
                    ),
                    EventChoice(
                        choice_id="crisis_001_privatize",
                        text="Call for privatization of Eskom",
                        text_af="Roep vir privatisering van Eskom",
                        popularity_change=-5.0,
                        support_change=8.0,
                        regional_support_change={"Western Cape": 15.0, "Gauteng": 10.0},
                    ),
                ]
            ),

            # Opportunity events
            GameEvent(
                event_id="opp_001",
                title="Major Donor Offer",
                title_af="Groot Skenker Aanbod",
                description="A wealthy businessperson offers a large donation to your campaign.",
                description_af="'n Ryk sakepersoon bied 'n groot skenking aan jou veldtog.",
                category=EventCategory.OPPORTUNITY,
                impact=EventImpact.MODERATE,
                probability=0.25,
                choices=[
                    EventChoice(
                        choice_id="opp_001_accept",
                        text="Accept the donation",
                        text_af="Aanvaar die skenking",
                        money_change=200000.0,
                        popularity_change=-2.0,
                        metadata={"transparency_issue": True},
                    ),
                    EventChoice(
                        choice_id="opp_001_transparent",
                        text="Accept with full transparency declaration",
                        text_af="Aanvaar met volle deursigtigheid verklaring",
                        money_change=200000.0,
                        popularity_change=4.0,
                        support_change=3.0,
                    ),
                    EventChoice(
                        choice_id="opp_001_reject",
                        text="Reject to maintain independence",
                        text_af="Verwerp om onafhanklikheid te handhaaf",
                        popularity_change=6.0,
                        support_change=5.0,
                    ),
                ]
            ),

            # Political events
            GameEvent(
                event_id="pol_001",
                title="Coalition Opportunity",
                title_af="Koalisie Geleentheid",
                description="A smaller party approaches you about forming a coalition.",
                description_af="'n Kleiner party benader jou oor die vorm van 'n koalisie.",
                category=EventCategory.POLITICAL,
                impact=EventImpact.MODERATE,
                probability=0.2,
                choices=[
                    EventChoice(
                        choice_id="pol_001_accept",
                        text="Form coalition and pool resources",
                        text_af="Vorm koalisie en deel hulpbronne",
                        support_change=8.0,
                        popularity_change=3.0,
                        metadata={"coalition_formed": True},
                    ),
                    EventChoice(
                        choice_id="pol_001_reject",
                        text="Go it alone to maintain purity",
                        text_af="Gaan alleen om suiwerheid te handhaaf",
                        popularity_change=2.0,
                        support_change=-2.0,
                    ),
                ]
            ),
        ]


class EventManager:
    """Manages game events"""

    def __init__(self):
        self.event_library = EventLibrary.get_all_events()
        self.triggered_events: List[str] = []
        self.pending_event: Optional[GameEvent] = None

    def check_for_event(self, current_turn: int) -> Optional[GameEvent]:
        """Check if an event should trigger this turn"""
        if self.pending_event:
            return self.pending_event

        # Filter available events
        available_events = [
            e for e in self.event_library
            if e.event_id not in self.triggered_events
            and (not e.turn_range or e.turn_range[0] <= current_turn <= e.turn_range[1])
        ]

        if not available_events:
            return None

        # Check probabilities
        for event in available_events:
            if random.random() < event.probability:
                event.triggered = True
                self.triggered_events.append(event.event_id)
                self.pending_event = event
                return event

        return None

    def resolve_event(self, event: GameEvent, choice: EventChoice) -> Dict[str, Any]:
        """Resolve an event with the player's choice"""
        self.pending_event = None

        return {
            "event_id": event.event_id,
            "choice_id": choice.choice_id,
            "popularity_change": choice.popularity_change,
            "money_change": choice.money_change,
            "support_change": choice.support_change,
            "regional_changes": choice.regional_support_change,
            "constitutional_violation": choice.constitutional_violation,
            "constitutional_penalty": choice.constitutional_penalty if choice.constitutional_violation else 0.0,
        }

    def reset(self) -> None:
        """Reset event manager for new game"""
        self.triggered_events = []
        self.pending_event = None
