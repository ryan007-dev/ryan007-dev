"""Main simulation engine executor"""

from typing import List, Dict, Any, Optional
from datetime import datetime

from ..models.legal_entity import LegalEntity
from ..models.constitutional_law import (
    LegalAction,
    ValidationResult,
    BillOfRights
)
from .validator import RuleValidator
from .state_manager import StateManager


class SimulationResult:
    """Result of a simulation execution"""

    def __init__(
        self,
        simulation_id: str,
        state_manager: StateManager,
        validations: List[ValidationResult]
    ):
        self.simulation_id = simulation_id
        self.state_manager = state_manager
        self.validations = validations

    def summary(self) -> str:
        """Generate a summary of the simulation"""
        summary_data = self.state_manager.get_validation_summary()

        lines = [
            f"Simulation ID: {self.simulation_id}",
            f"Total Entities: {len(self.state_manager.get_all_entities())}",
            f"Total Actions: {len(self.state_manager.state.actions)}",
            f"Total Events: {len(self.state_manager.state.events)}",
            "",
            "Validation Summary:",
            f"  Valid: {summary_data['valid']}",
            f"  Invalid: {summary_data['invalid']}",
            f"  Conditionally Valid: {summary_data['conditionally_valid']}",
            f"  Requires Review: {summary_data['requires_review']}",
        ]

        # Add details about invalid actions
        if summary_data['invalid'] > 0:
            lines.append("")
            lines.append("Invalid Actions:")
            for validation in self.validations:
                if validation.is_invalid():
                    lines.append(f"  - {validation.action_id}: {validation.reasoning}")

        return "\n".join(lines)

    def get_violations(self) -> List[ValidationResult]:
        """Get all constitutional violations"""
        return [v for v in self.validations if v.is_invalid()]

    def get_compliant_actions(self) -> List[ValidationResult]:
        """Get all compliant actions"""
        return [v for v in self.validations if v.is_valid()]

    def export_report(self) -> Dict[str, Any]:
        """Export detailed report"""
        return {
            "simulation_id": self.simulation_id,
            "summary": self.state_manager.get_validation_summary(),
            "state": self.state_manager.export_state(),
            "validations": [v.model_dump() for v in self.validations],
            "violations": [v.model_dump() for v in self.get_violations()],
            "audit_trail": self.state_manager.get_audit_trail()
        }


class SimulationEngine:
    """Main simulation engine for constitutional law scenarios"""

    def __init__(self, bill_of_rights: Optional[BillOfRights] = None):
        """
        Initialize simulation engine

        Args:
            bill_of_rights: Custom Bill of Rights, or None for default
        """
        self.validator = RuleValidator(bill_of_rights)
        self.simulation_counter = 0

    def create_simulation(self, simulation_id: Optional[str] = None) -> StateManager:
        """Create a new simulation"""
        if not simulation_id:
            self.simulation_counter += 1
            simulation_id = f"sim_{self.simulation_counter}_{datetime.now().timestamp()}"

        return StateManager(simulation_id)

    def execute(
        self,
        actions: List[LegalAction],
        entities: List[LegalEntity],
        simulation_id: Optional[str] = None
    ) -> SimulationResult:
        """
        Execute a simulation with given actions and entities

        Args:
            actions: List of legal actions to validate
            entities: List of entities involved
            simulation_id: Optional simulation ID

        Returns:
            SimulationResult with validation results
        """

        # Create state manager
        state_manager = self.create_simulation(simulation_id)

        # Add entities
        for entity in entities:
            state_manager.add_entity(entity)

        # Get entities dict
        entities_dict = state_manager.get_all_entities()

        # Validate each action
        validations = []
        for action in actions:
            # Record action
            state_manager.record_action(action)

            # Validate
            validation = self.validator.validate_action(action, entities_dict)

            # Record validation
            state_manager.record_validation(action.action_id, validation)

            validations.append(validation)

        # Finalize
        state_manager.finalize()

        return SimulationResult(
            simulation_id=state_manager.state.simulation_id,
            state_manager=state_manager,
            validations=validations
        )

    def validate_single_action(
        self,
        action: LegalAction,
        entities: List[LegalEntity]
    ) -> ValidationResult:
        """
        Validate a single action

        Args:
            action: Legal action to validate
            entities: List of entities involved

        Returns:
            ValidationResult
        """
        entities_dict = {e.id: e for e in entities}
        return self.validator.validate_action(action, entities_dict)
