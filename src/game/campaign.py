"""Campaign mechanics and action system"""

from typing import Dict, List, Optional, Any
import random
from pydantic import BaseModel, Field

from . import ActionType, ActionCost, ActionResult, Resources, ResourceType
from .entities import PoliticalParty, Region
from ..models.constitutional_law import RightType, LegalAction, ActionType as LegalActionType
from ..engine.validator import RuleValidator


class CampaignAction:
    """Defines campaign actions and their effects"""

    @staticmethod
    def get_action_details(action_type: ActionType) -> Dict[str, Any]:
        """Get details about an action"""
        actions = {
            ActionType.HOLD_RALLY: {
                "name": "Hold Rally",
                "name_af": "Hou Byeenkoms",
                "description": "Hold a public rally to energize supporters",
                "description_af": "Hou 'n publieke byeenkoms om ondersteuners te energiseer",
                "base_cost": ActionCost(money=25000.0, volunteers=20),
                "base_support_gain": 5.0,
                "regional": True,
                "constitutional_check": False,
            },
            ActionType.RUN_AD_CAMPAIGN: {
                "name": "Run Ad Campaign",
                "name_af": "Voer Advertensie Veldtog",
                "description": "Run television and radio advertisements",
                "description_af": "Voer televisie en radio advertensies",
                "base_cost": ActionCost(money=50000.0, volunteers=5),
                "base_support_gain": 8.0,
                "regional": True,
                "constitutional_check": False,
            },
            ActionType.DOOR_TO_DOOR: {
                "name": "Door-to-Door Canvassing",
                "name_af": "Deur-tot-Deur Kanvassering",
                "description": "Send volunteers door-to-door to talk to voters",
                "description_af": "Stuur vrywilligers deur-tot-deur om met kiesers te praat",
                "base_cost": ActionCost(money=5000.0, volunteers=50),
                "base_support_gain": 4.0,
                "regional": True,
                "constitutional_check": False,
            },
            ActionType.SOCIAL_MEDIA: {
                "name": "Social Media Campaign",
                "name_af": "Sosiale Media Veldtog",
                "description": "Launch targeted social media campaign",
                "description_af": "Begin geteikende sosiale media veldtog",
                "base_cost": ActionCost(money=10000.0, volunteers=10),
                "base_support_gain": 6.0,
                "regional": False,
                "constitutional_check": False,
            },
            ActionType.FUNDRAISE: {
                "name": "Fundraising Event",
                "name_af": "Fondswerwing Gebeurtenis",
                "description": "Hold fundraising dinner or event",
                "description_af": "Hou fondswerw ingsete of gebeurtenis",
                "base_cost": ActionCost(money=5000.0, volunteers=10),
                "base_money_gain": 40000.0,
                "regional": False,
                "constitutional_check": False,
            },
            ActionType.RECRUIT_VOLUNTEERS: {
                "name": "Recruit Volunteers",
                "name_af": "Werf Vrywilligers",
                "description": "Recruit and train new campaign volunteers",
                "description_af": "Werf en lei nuwe veldtog vrywilligers",
                "base_cost": ActionCost(money=8000.0, volunteers=5),
                "base_volunteer_gain": 30,
                "regional": False,
                "constitutional_check": False,
            },
            ActionType.ANNOUNCE_POLICY: {
                "name": "Announce Policy",
                "name_af": "Kondig Beleid Aan",
                "description": "Announce a major policy position",
                "description_af": "Kondig 'n groot beleidsposisie aan",
                "base_cost": ActionCost(money=15000.0, volunteers=10),
                "base_support_gain": 7.0,
                "regional": False,
                "constitutional_check": True,  # Must pass constitutional check
            },
            ActionType.DEBATE: {
                "name": "Participate in Debate",
                "name_af": "Neem Deel aan Debat",
                "description": "Participate in televised political debate",
                "description_af": "Neem deel aan uitgesiende politieke debat",
                "base_cost": ActionCost(money=0.0, volunteers=15),
                "base_support_gain": 10.0,  # High variance
                "regional": False,
                "constitutional_check": False,
            },
            ActionType.PRESS_CONFERENCE: {
                "name": "Press Conference",
                "name_af": "Perskonferensie",
                "description": "Hold press conference to address issues",
                "description_af": "Hou perskonferensie om kwessies aan te spreek",
                "base_cost": ActionCost(money=5000.0, volunteers=8),
                "base_support_gain": 5.0,
                "regional": False,
                "constitutional_check": False,
            },
            ActionType.COALITION_BUILDING: {
                "name": "Coalition Building",
                "name_af": "Koalisie Bou",
                "description": "Build coalitions with other parties or groups",
                "description_af": "Bou koalisies met ander partye of groepe",
                "base_cost": ActionCost(money=20000.0, volunteers=15),
                "base_support_gain": 8.0,
                "regional": False,
                "constitutional_check": False,
            },
            ActionType.OPPOSE_POLICY: {
                "name": "Oppose Policy",
                "name_af": "Stel Teen Beleid",
                "description": "Publicly oppose government policy",
                "description_af": "Stel publiek teen regeringsbeleid",
                "base_cost": ActionCost(money=10000.0, volunteers=10),
                "base_support_gain": 6.0,
                "regional": False,
                "constitutional_check": False,
            },
            ActionType.INVESTIGATE_OPPONENT: {
                "name": "Investigate Opponent",
                "name_af": "Ondersoek Teenstander",
                "description": "Research opponent's record for weaknesses",
                "description_af": "Ondersoek teenstander se rekord vir swakhede",
                "base_cost": ActionCost(money=30000.0, volunteers=5),
                "base_support_gain": 0.0,  # Variable based on findings
                "regional": False,
                "constitutional_check": False,
            },
        }
        return actions.get(action_type, {})


class CampaignEngine:
    """Engine for executing campaign actions"""

    def __init__(self, validator: Optional[RuleValidator] = None):
        self.validator = validator or RuleValidator()

    def execute_action(
        self,
        party: PoliticalParty,
        action_type: ActionType,
        target_region: Optional[Region] = None,
        policy_details: Optional[str] = None,
        all_regions: Optional[Dict[str, Region]] = None
    ) -> ActionResult:
        """Execute a campaign action"""

        action_details = CampaignAction.get_action_details(action_type)

        if not action_details:
            return ActionResult(
                success=False,
                message="Unknown action type",
            )

        # Check if action requires region
        if action_details.get("regional") and not target_region:
            return ActionResult(
                success=False,
                message="This action requires a target region",
                message_af="Hierdie aksie vereis 'n teiken streek",
            )

        # Check costs
        cost = action_details.get("base_cost", ActionCost())
        if not party.can_afford_action(cost.money, cost.volunteers):
            return ActionResult(
                success=False,
                message="Insufficient resources for this action",
                message_af="Onvoldoende hulpbronne vir hierdie aksie",
            )

        # Pay costs
        party.resources.subtract(ResourceType.MONEY, cost.money)
        party.resources.subtract(ResourceType.VOLUNTEERS, cost.volunteers)

        # Constitutional check if required
        constitutional_violation = False
        constitutional_message = None

        if action_details.get("constitutional_check") and policy_details:
            legal_action = LegalAction(
                action_id=f"policy_{party.party_id}_{action_type.value}",
                action_type=LegalActionType.LEGISLATIVE,
                description=policy_details,
                actor_id=party.party_id,
                affects_rights=[],  # Could be detected from policy text
            )

            # For now, simple keyword check
            if self._check_policy_constitutional(policy_details):
                constitutional_violation = True
                constitutional_message = "Policy violates constitutional rights"

        # Calculate effects
        resource_changes = {}

        if action_type == ActionType.HOLD_RALLY:
            support_gain = self._calculate_rally_effect(party, target_region)
            resource_changes["support"] = support_gain
            if target_region:
                target_region.adjust_support(party.party_id, support_gain)

        elif action_type == ActionType.RUN_AD_CAMPAIGN:
            support_gain = self._calculate_ad_effect(party, target_region)
            resource_changes["support"] = support_gain
            if target_region:
                target_region.adjust_support(party.party_id, support_gain)

        elif action_type == ActionType.DOOR_TO_DOOR:
            support_gain = self._calculate_canvassing_effect(party, target_region)
            resource_changes["support"] = support_gain
            if target_region:
                target_region.adjust_support(party.party_id, support_gain)

        elif action_type == ActionType.SOCIAL_MEDIA:
            support_gain = action_details.get("base_support_gain", 0)
            support_gain += random.uniform(-2, 3)  # Viral potential
            party.resources.add(ResourceType.SUPPORT, support_gain)
            resource_changes["support"] = support_gain

        elif action_type == ActionType.FUNDRAISE:
            money_gain = action_details.get("base_money_gain", 0)
            money_gain *= random.uniform(0.7, 1.3)  # Variability
            party.resources.add(ResourceType.MONEY, money_gain)
            resource_changes["money"] = money_gain

        elif action_type == ActionType.RECRUIT_VOLUNTEERS:
            volunteer_gain = action_details.get("base_volunteer_gain", 0)
            volunteer_gain += random.randint(-5, 10)
            party.resources.add(ResourceType.VOLUNTEERS, volunteer_gain)
            resource_changes["volunteers"] = volunteer_gain

        elif action_type == ActionType.ANNOUNCE_POLICY:
            if constitutional_violation:
                support_gain = -10.0  # Backlash
                party.constitutional_violations += 1
            else:
                support_gain = action_details.get("base_support_gain", 0)
                support_gain += random.uniform(-3, 5)
            party.resources.add(ResourceType.SUPPORT, support_gain)
            resource_changes["support"] = support_gain

        elif action_type == ActionType.DEBATE:
            support_gain = self._calculate_debate_effect(party)
            party.resources.add(ResourceType.SUPPORT, support_gain)
            resource_changes["support"] = support_gain

        elif action_type == ActionType.PRESS_CONFERENCE:
            support_gain = action_details.get("base_support_gain", 0)
            support_gain += random.uniform(-2, 3)
            party.resources.add(ResourceType.SUPPORT, support_gain)
            resource_changes["support"] = support_gain

        elif action_type == ActionType.INVESTIGATE_OPPONENT:
            # Chance to find scandal
            if random.random() < 0.3:
                support_gain = 8.0
                resource_changes["scandal_found"] = True
            else:
                support_gain = 0.0
                resource_changes["scandal_found"] = False
            party.resources.add(ResourceType.SUPPORT, support_gain)
            resource_changes["support"] = support_gain

        # Build result message
        if constitutional_violation:
            message = f"{action_details['name']} violated constitutional rights! Support lost."
            message_af = f"{action_details.get('name_af', '')} het grondwetlike regte geskend! Ondersteuning verloor."
        else:
            message = f"{action_details['name']} executed successfully!"
            message_af = f"{action_details.get('name_af', '')} suksesvol uitgevoer!"

        return ActionResult(
            success=not constitutional_violation,
            message=message,
            message_af=message_af,
            resource_changes=resource_changes,
            constitutional_violation=constitutional_violation,
            constitutional_message=constitutional_message,
        )

    def _check_policy_constitutional(self, policy: str) -> bool:
        """Simple check if policy might violate constitution"""
        # Keywords that suggest constitutional problems
        violation_keywords = [
            "ban all", "prohibit", "restrict speech",
            "limit freedom", "discriminate", "deny rights"
        ]

        policy_lower = policy.lower()
        for keyword in violation_keywords:
            if keyword in policy_lower:
                return True
        return False

    def _calculate_rally_effect(self, party: PoliticalParty, region: Optional[Region]) -> float:
        """Calculate effect of a rally"""
        base = 5.0
        variance = random.uniform(-2, 4)

        # Charisma bonus (if we track it)
        charisma_bonus = party.resources.popularity / 100.0 * 2

        return base + variance + charisma_bonus

    def _calculate_ad_effect(self, party: PoliticalParty, region: Optional[Region]) -> float:
        """Calculate effect of ad campaign"""
        base = 8.0
        variance = random.uniform(-1, 3)

        # Money multiplier - more money = better ads
        money_bonus = min(party.resources.money / 1000000.0 * 2, 5.0)

        return base + variance + money_bonus

    def _calculate_canvassing_effect(self, party: PoliticalParty, region: Optional[Region]) -> float:
        """Calculate effect of door-to-door canvassing"""
        base = 4.0
        variance = random.uniform(-1, 2)

        # Volunteer multiplier
        volunteer_bonus = min(party.resources.volunteers / 100.0 * 3, 4.0)

        return base + variance + volunteer_bonus

    def _calculate_debate_effect(self, party: PoliticalParty) -> float:
        """Calculate debate performance effect"""
        # High variance - debates can go very well or poorly
        base = random.uniform(-5, 15)

        # Popularity helps
        popularity_bonus = (party.resources.popularity - 50) / 10.0

        return base + popularity_bonus
