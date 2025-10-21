"""Main game engine for Political Process"""

from typing import Dict, List, Optional
import random

from . import GameState, GamePhase, GameSettings, Difficulty, ActionType as GameActionType
from .entities import (
    Region, PoliticalParty, PlayerParty, AIParty,
    PoliticalIdeology, Province, ElectionResults
)
from .events import EventManager, GameEvent, EventChoice
from .campaign import CampaignEngine
from .election import ElectionSystem
from ..engine.validator import RuleValidator


class PoliticalProcessGame:
    """Main game engine for Political Process simulation"""

    def __init__(self, difficulty: Difficulty = Difficulty.NORMAL):
        # Game state
        self.state = GameState(
            game_id=f"game_{random.randint(1000, 9999)}",
            settings=GameSettings(difficulty=difficulty)
        )

        # Core systems
        self.validator = RuleValidator()
        self.event_manager = EventManager()

        # Game entities
        self.regions: Dict[str, Region] = {}
        self.parties: Dict[str, PoliticalParty] = {}
        self.player_party: Optional[PlayerParty] = None

        # Systems
        self.campaign_engine: Optional[CampaignEngine] = None
        self.election_system: Optional[ElectionSystem] = None

        # Election results history
        self.election_history: List[ElectionResults] = []

    def initialize_game(
        self,
        player_party_name: str,
        player_party_abbr: str,
        player_ideology: PoliticalIdeology = PoliticalIdeology.CENTER
    ) -> None:
        """Initialize a new game"""

        print("=" * 70)
        print("POLITICAL PROCESS: AFRIKAANS LAW EDITION")
        print("POLITIEKE PROSES: AFRIKAANSE REG UITGAWE")
        print("=" * 70)
        print()
        print("Initializing game...")
        print()

        # Create regions
        self._create_regions()

        # Create player party
        self._create_player_party(player_party_name, player_party_abbr, player_ideology)

        # Create AI parties
        self._create_ai_parties()

        # Initialize systems
        self.campaign_engine = CampaignEngine(self.validator)
        self.election_system = ElectionSystem(self.regions, self.parties)

        # Set initial regional support
        self._distribute_initial_support()

        # Change phase
        self.state.phase = GamePhase.CAMPAIGN

        print("Game initialized!")
        print(f"Your party: {self.player_party.name} ({self.player_party.abbreviation})")
        print(f"Ideology: {self.player_party.ideology.value}")
        print(f"Difficulty: {self.state.settings.difficulty.value}")
        print()
        print(f"Campaign funds: R{self.player_party.resources.money:,.0f}")
        print(f"Volunteers: {self.player_party.resources.volunteers}")
        print(f"Popularity: {self.player_party.resources.popularity:.1f}%")
        print()
        print(f"Election in {self.state.settings.turns_per_election} turns")
        print()

    def _create_regions(self) -> None:
        """Create game regions"""
        regions_data = [
            ("gauteng", "Gauteng", Province.GAUTENG, 15000000, 68.0, PoliticalIdeology.CENTER, True),
            ("western_cape", "Western Cape", Province.WESTERN_CAPE, 7000000, 72.0, PoliticalIdeology.CENTER_RIGHT, True),
            ("kwazulu_natal", "KwaZulu-Natal", Province.KWAZULU_NATAL, 11500000, 65.0, PoliticalIdeology.CENTER_LEFT, True),
            ("eastern_cape", "Eastern Cape", Province.EASTERN_CAPE, 6700000, 61.0, PoliticalIdeology.LEFT, False),
            ("limpopo", "Limpopo", Province.LIMPOPO, 6000000, 59.0, PoliticalIdeology.LEFT, False),
        ]

        for region_id, name, province, pop, turnout, ideology, swing in regions_data:
            region = Region(
                region_id=region_id,
                name=name,
                province=province,
                population=pop,
                voter_turnout_base=turnout,
                dominant_ideology=ideology,
                swing_region=swing,
                key_issues=["Economy", "Service Delivery", "Crime"],
            )
            self.regions[region_id] = region

    def _create_player_party(
        self,
        name: str,
        abbr: str,
        ideology: PoliticalIdeology
    ) -> None:
        """Create the player's party"""

        self.player_party = PlayerParty(
            party_id="player_party",
            name=name,
            abbreviation=abbr,
            ideology=ideology,
            leader_name="Player Leader",
            leader_id="player_leader",
            actions_remaining=self.state.settings.max_actions_per_turn,
        )

        # Set starting resources based on difficulty
        if self.state.settings.difficulty == Difficulty.EASY:
            self.player_party.resources.money = 200000.0
            self.player_party.resources.volunteers = 100
            self.player_party.resources.popularity = 55.0
        elif self.state.settings.difficulty == Difficulty.NORMAL:
            self.player_party.resources.money = 100000.0
            self.player_party.resources.volunteers = 50
            self.player_party.resources.popularity = 50.0
        else:  # HARD or VERY_HARD
            self.player_party.resources.money = 50000.0
            self.player_party.resources.volunteers = 30
            self.player_party.resources.popularity = 45.0

        self.parties["player_party"] = self.player_party

    def _create_ai_parties(self) -> None:
        """Create AI opponent parties"""

        ai_parties_data = [
            ("anc", "African National Congress", "ANC", PoliticalIdeology.CENTER_LEFT, 0.6),
            ("da", "Democratic Alliance", "DA", PoliticalIdeology.CENTER_RIGHT, 0.5),
            ("eff", "Economic Freedom Fighters", "EFF", PoliticalIdeology.FAR_LEFT, 0.7),
            ("ff_plus", "Freedom Front Plus", "FF+", PoliticalIdeology.RIGHT, 0.4),
        ]

        for party_id, name, abbr, ideology, aggression in ai_parties_data:
            party = AIParty(
                party_id=party_id,
                name=name,
                abbreviation=abbr,
                ideology=ideology,
                leader_name=f"{name} Leader",
                leader_id=f"{party_id}_leader",
                ai_personality="balanced",
                aggression_level=aggression,
            )

            # AI parties start with more resources (they're established)
            party.resources.money = 500000.0
            party.resources.volunteers = 200
            party.resources.popularity = 55.0

            self.parties[party_id] = party

    def _distribute_initial_support(self) -> None:
        """Distribute initial support across regions"""

        for region in self.regions.values():
            # Allocate support based on ideology match
            for party_id, party in self.parties.items():
                if party_id == "player_party":
                    # Player starts with low support
                    base_support = random.uniform(5.0, 15.0)
                else:
                    # AI parties based on ideology match
                    if region.dominant_ideology == party.ideology:
                        base_support = random.uniform(25.0, 40.0)
                    else:
                        base_support = random.uniform(10.0, 25.0)

                region.party_support[party_id] = base_support

            # Normalize to 100%
            total = sum(region.party_support.values())
            region.party_support = {
                pid: (sup / total) * 100.0
                for pid, sup in region.party_support.items()
            }

    def start_turn(self) -> None:
        """Start a new turn"""

        self.state.advance_turn()

        print("\n" + "=" * 70)
        print(f"TURN {self.state.current_turn}")
        print("=" * 70)
        print()

        # Reset player actions
        if self.player_party:
            self.player_party.reset_actions(self.state.settings.max_actions_per_turn)

        # Check for random event
        if self.state.settings.enable_random_events:
            event = self.event_manager.check_for_event(self.state.current_turn)
            if event:
                self._handle_event(event)

        # Show status
        self._show_status()

    def _handle_event(self, event: GameEvent) -> None:
        """Handle a random event"""

        print("\n" + "!" * 70)
        print("RANDOM EVENT / WILLEKEURIGE GEBEURTENIS")
        print("!" * 70)
        print()
        print(f"{event.title}")
        if event.title_af:
            print(f"({event.title_af})")
        print()
        print(event.description)
        if event.description_af:
            print(f"({event.description_af})")
        print()

        # For now, auto-select first choice
        # In interactive mode, this would be player choice
        choice = event.choices[0]

        print(f"Choice: {choice.text}")
        print()

        result = self.event_manager.resolve_event(event, choice)

        # Apply effects
        if self.player_party:
            if result["popularity_change"]:
                self.player_party.resources.popularity += result["popularity_change"]
                print(f"Popularity: {result['popularity_change']:+.1f}%")

            if result["money_change"]:
                self.player_party.resources.money += result["money_change"]
                print(f"Funds: R{result['money_change']:+,.0f}")

            if result["support_change"]:
                self.player_party.resources.support += result["support_change"]
                print(f"Support: {result['support_change']:+.1f}%")

            if result["constitutional_violation"]:
                print(f"\n⚠ CONSTITUTIONAL VIOLATION!")
                print(f"Penalty: -{result['constitutional_penalty']:.1f}% popularity")
                self.player_party.resources.popularity -= result["constitutional_penalty"]
                self.player_party.constitutional_violations += 1

        print()

    def _show_status(self) -> None:
        """Show current game status"""

        if not self.player_party:
            return

        print(f"Party: {self.player_party.name}")
        print(f"Funds: R{self.player_party.resources.money:,.0f}")
        print(f"Volunteers: {self.player_party.resources.volunteers}")
        print(f"National Popularity: {self.player_party.resources.popularity:.1f}%")
        print(f"Actions Remaining: {self.player_party.actions_remaining}/{self.state.settings.max_actions_per_turn}")
        print()

        # Show regional support
        print("Regional Support:")
        for region in self.regions.values():
            support = region.get_support("player_party")
            print(f"  {region.name:20s}: {support:5.1f}%")
        print()

        # Countdown to election
        turns_until_election = self.state.settings.turns_per_election - (
            self.state.current_turn % self.state.settings.turns_per_election
        )
        print(f"Election in: {turns_until_election} turns")
        print()

    def check_for_election(self) -> Optional[ElectionResults]:
        """Check if election should occur"""

        if self.state.is_election_turn() and self.election_system:
            results = self.election_system.hold_election(self.state.current_turn)
            self.election_history.append(results)
            self.election_system.apply_election_results(results)

            # Check win condition
            if results.winning_party_id == "player_party":
                if results.majority_achieved:
                    self._end_game(victory=True, message="CONGRATULATIONS! You won a majority!")
                else:
                    print("\nYou won the most votes but need a coalition to govern.")

            return results

        return None

    def _end_game(self, victory: bool, message: str) -> None:
        """End the game"""

        self.state.phase = GamePhase.ENDED
        self.state.is_active = False

        if victory:
            self.state.winner_id = "player_party"

        print("\n" + "=" * 70)
        print("GAME OVER")
        print("=" * 70)
        print()
        print(message)
        print()

    def get_available_actions(self) -> List[GameActionType]:
        """Get list of available actions"""

        return list(GameActionType)

    def is_game_over(self) -> bool:
        """Check if game is over"""

        return not self.state.is_active
