"""Simulation state manager"""

from typing import Dict, List, Any, Optional
from datetime import datetime
from pydantic import BaseModel, Field

from ..models.legal_entity import LegalEntity
from ..models.constitutional_law import LegalAction, ValidationResult


class SimulationEvent(BaseModel):
    """An event in the simulation"""

    event_id: str = Field(description="Unique event identifier")
    timestamp: datetime = Field(default_factory=datetime.now)
    event_type: str = Field(description="Type of event")
    description: str = Field(description="Event description")
    actor_id: Optional[str] = Field(default=None, description="Entity that triggered event")
    metadata: Dict[str, Any] = Field(default_factory=dict)


class SimulationState(BaseModel):
    """Current state of the simulation"""

    simulation_id: str = Field(description="Unique simulation identifier")
    started_at: datetime = Field(default_factory=datetime.now)
    current_time: datetime = Field(default_factory=datetime.now)

    # Entities
    entities: Dict[str, Dict[str, Any]] = Field(
        default_factory=dict,
        description="Entity ID -> entity data"
    )

    # Events and history
    events: List[SimulationEvent] = Field(
        default_factory=list,
        description="Chronological list of events"
    )

    # Actions and validations
    actions: Dict[str, Dict[str, Any]] = Field(
        default_factory=dict,
        description="Action ID -> action data"
    )

    validations: Dict[str, Dict[str, Any]] = Field(
        default_factory=dict,
        description="Action ID -> validation result"
    )

    # Status
    is_active: bool = Field(default=True, description="Is simulation active")
    metadata: Dict[str, Any] = Field(default_factory=dict)


class StateManager:
    """Manages simulation state and history"""

    def __init__(self, simulation_id: str):
        """Initialize state manager"""
        self.state = SimulationState(simulation_id=simulation_id)
        self._entity_objects: Dict[str, LegalEntity] = {}

    def add_entity(self, entity: LegalEntity) -> None:
        """Add an entity to the simulation"""
        self._entity_objects[entity.id] = entity
        self.state.entities[entity.id] = entity.model_dump()

        # Record event
        event = SimulationEvent(
            event_id=f"entity_added_{entity.id}_{datetime.now().timestamp()}",
            event_type="entity_added",
            description=f"Entity added: {entity.name}",
            actor_id=entity.id
        )
        self.state.events.append(event)

    def get_entity(self, entity_id: str) -> Optional[LegalEntity]:
        """Get an entity by ID"""
        return self._entity_objects.get(entity_id)

    def get_all_entities(self) -> Dict[str, LegalEntity]:
        """Get all entities"""
        return self._entity_objects.copy()

    def record_action(self, action: LegalAction) -> None:
        """Record a legal action"""
        self.state.actions[action.action_id] = action.model_dump()

        # Record event
        event = SimulationEvent(
            event_id=f"action_{action.action_id}_{datetime.now().timestamp()}",
            event_type="action_recorded",
            description=f"Action: {action.description}",
            actor_id=action.actor_id,
            metadata={"action_type": action.action_type.value}
        )
        self.state.events.append(event)

    def record_validation(
        self,
        action_id: str,
        validation: ValidationResult
    ) -> None:
        """Record a validation result"""
        self.state.validations[action_id] = validation.model_dump()

        # Record event
        event = SimulationEvent(
            event_id=f"validation_{action_id}_{datetime.now().timestamp()}",
            event_type="validation_completed",
            description=f"Validation: {validation.status.value}",
            metadata={
                "action_id": action_id,
                "status": validation.status.value,
                "is_valid": validation.is_valid()
            }
        )
        self.state.events.append(event)

    def record_event(
        self,
        event_type: str,
        description: str,
        actor_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """Record a custom event"""
        event = SimulationEvent(
            event_id=f"{event_type}_{datetime.now().timestamp()}",
            event_type=event_type,
            description=description,
            actor_id=actor_id,
            metadata=metadata or {}
        )
        self.state.events.append(event)

    def get_events_by_type(self, event_type: str) -> List[SimulationEvent]:
        """Get all events of a specific type"""
        return [e for e in self.state.events if e.event_type == event_type]

    def get_events_by_actor(self, actor_id: str) -> List[SimulationEvent]:
        """Get all events involving a specific actor"""
        return [e for e in self.state.events if e.actor_id == actor_id]

    def get_validation_summary(self) -> Dict[str, int]:
        """Get summary of validation results"""
        summary = {
            "total": len(self.state.validations),
            "valid": 0,
            "invalid": 0,
            "conditionally_valid": 0,
            "requires_review": 0
        }

        for validation_data in self.state.validations.values():
            status = validation_data.get("status")
            if status == "valid":
                summary["valid"] += 1
            elif status == "invalid":
                summary["invalid"] += 1
            elif status == "conditionally_valid":
                summary["conditionally_valid"] += 1
            elif status == "requires_review":
                summary["requires_review"] += 1

        return summary

    def get_audit_trail(self) -> List[Dict[str, Any]]:
        """Get complete audit trail"""
        return [e.model_dump() for e in self.state.events]

    def finalize(self) -> None:
        """Finalize the simulation"""
        self.state.is_active = False
        self.record_event(
            event_type="simulation_finalized",
            description="Simulation completed and finalized"
        )

    def export_state(self) -> Dict[str, Any]:
        """Export complete simulation state"""
        return self.state.model_dump()
