"""Legal scenario framework for Afrikaans law simulations"""

from typing import List, Optional, Dict, Any
from datetime import datetime

from ...models.legal_entity import LegalEntity
from ...models.constitutional_law import LegalAction, ActionType, RightType


class LegalScenario:
    """
    A legal scenario with entities and actions

    Beskrywing (Afrikaans):
    'n Regsscenario met entiteite en aksies wat gevalideer kan word
    teen die Grondwet
    """

    def __init__(
        self,
        name: str,
        description: Optional[str] = None,
        description_af: Optional[str] = None
    ):
        """
        Initialize a legal scenario

        Args:
            name: Name of the scenario
            description: Description in English
            description_af: Beskrywing in Afrikaans
        """
        self.name = name
        self.description = description or ""
        self.description_af = description_af or ""

        self.entities: List[LegalEntity] = []
        self.actions: List[LegalAction] = []
        self.metadata: Dict[str, Any] = {}

        self.created_at = datetime.now()

    def add_entity(self, entity: LegalEntity) -> None:
        """Add an entity to the scenario"""
        self.entities.append(entity)

    def add_entities(self, entities: List[LegalEntity]) -> None:
        """Add multiple entities"""
        self.entities.extend(entities)

    def add_action(self, action: LegalAction) -> None:
        """Add an action to the scenario"""
        self.actions.append(action)

    def add_actions(self, actions: List[LegalAction]) -> None:
        """Add multiple actions"""
        self.actions.extend(actions)

    def create_action(
        self,
        action_id: str,
        action_type: ActionType,
        description: str,
        actor_id: str,
        affected_entities: Optional[List[str]] = None,
        affects_rights: Optional[List[RightType]] = None,
        justification: Optional[str] = None,
        legal_basis: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> LegalAction:
        """
        Create and add an action to the scenario

        Returns:
            The created LegalAction
        """
        action = LegalAction(
            action_id=action_id,
            action_type=action_type,
            description=description,
            actor_id=actor_id,
            affected_entities=affected_entities or [],
            affects_rights=affects_rights or [],
            justification=justification,
            legal_basis=legal_basis,
            metadata=metadata or {}
        )

        self.add_action(action)
        return action

    def get_entity_by_name(self, name: str) -> Optional[LegalEntity]:
        """Get an entity by name"""
        for entity in self.entities:
            if entity.name == name:
                return entity
        return None

    def __str__(self) -> str:
        return f"LegalScenario: {self.name} ({len(self.entities)} entities, {len(self.actions)} actions)"

    def __repr__(self) -> str:
        return self.__str__()


class ConstitutionalScenario(LegalScenario):
    """Scenario focused on constitutional law questions"""

    def __init__(
        self,
        name: str,
        constitutional_question: str,
        description: Optional[str] = None,
        description_af: Optional[str] = None
    ):
        super().__init__(name, description, description_af)
        self.constitutional_question = constitutional_question

    def set_constitutional_context(
        self,
        relevant_sections: List[int],
        relevant_rights: List[RightType]
    ) -> None:
        """Set constitutional context for the scenario"""
        self.metadata["constitutional_context"] = {
            "relevant_sections": relevant_sections,
            "relevant_rights": [r.value for r in relevant_rights]
        }


class CivilScenario(LegalScenario):
    """Scenario for civil law matters"""

    def __init__(
        self,
        name: str,
        plaintiff_id: str,
        defendant_id: str,
        description: Optional[str] = None,
        description_af: Optional[str] = None
    ):
        super().__init__(name, description, description_af)
        self.plaintiff_id = plaintiff_id
        self.defendant_id = defendant_id
        self.metadata["scenario_type"] = "civil"


class AdministrativeScenario(LegalScenario):
    """Scenario for administrative law matters"""

    def __init__(
        self,
        name: str,
        government_body_id: str,
        affected_person_id: str,
        administrative_action: str,
        description: Optional[str] = None,
        description_af: Optional[str] = None
    ):
        super().__init__(name, description, description_af)
        self.government_body_id = government_body_id
        self.affected_person_id = affected_person_id
        self.administrative_action = administrative_action
        self.metadata["scenario_type"] = "administrative"
