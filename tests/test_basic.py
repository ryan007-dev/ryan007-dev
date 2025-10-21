"""Basic tests for the simulation framework"""

import pytest
from src.models.legal_entity import Person, Organization, GovernmentBody
from src.models.legal_entity import OrganizationType, GovernmentLevel
from src.models.constitutional_law import (
    LegalAction,
    ActionType,
    RightType,
    BillOfRights,
    ValidationStatus
)
from src.engine.executor import SimulationEngine


class TestLegalEntities:
    """Test legal entity models"""

    def test_create_person(self):
        """Test creating a person"""
        person = Person(
            id="test_person_001",
            name="Test Person",
            age=30,
            nationality="South African"
        )

        assert person.id == "test_person_001"
        assert person.name == "Test Person"
        assert person.age == 30
        assert person.is_adult()
        assert not person.is_child()

    def test_create_child(self):
        """Test creating a child"""
        child = Person(
            id="test_child_001",
            name="Test Child",
            age=15,
            nationality="South African"
        )

        assert child.is_child()
        assert not child.is_adult()

    def test_create_organization(self):
        """Test creating an organization"""
        org = Organization(
            id="test_org_001",
            name="Test Company",
            org_type=OrganizationType.COMPANY
        )

        assert org.id == "test_org_001"
        assert org.name == "Test Company"
        assert org.org_type == OrganizationType.COMPANY

    def test_create_government_body(self):
        """Test creating a government body"""
        gov = GovernmentBody(
            id="test_gov_001",
            name="Test Department",
            government_level=GovernmentLevel.NATIONAL,
            constitutional_mandate=["Test power"]
        )

        assert gov.id == "test_gov_001"
        assert gov.has_mandate("Test power")
        assert not gov.has_mandate("Other power")


class TestConstitutionalLaw:
    """Test constitutional law models"""

    def test_bill_of_rights_default(self):
        """Test default Bill of Rights"""
        bor = BillOfRights.create_default()

        assert len(bor.rights) > 0

        # Check equality right exists
        equality = bor.get_right(RightType.EQUALITY)
        assert equality is not None
        assert equality.section == 9
        assert equality.absolute

    def test_create_legal_action(self):
        """Test creating a legal action"""
        action = LegalAction(
            action_id="test_action_001",
            action_type=ActionType.PRIVATE,
            description="Test action",
            actor_id="actor_001",
            affected_entities=["entity_001"],
            affects_rights=[RightType.PRIVACY]
        )

        assert action.action_id == "test_action_001"
        assert RightType.PRIVACY in action.affects_rights


class TestSimulationEngine:
    """Test simulation engine"""

    def test_create_simulation(self):
        """Test creating a simulation"""
        engine = SimulationEngine()
        state_manager = engine.create_simulation("test_sim_001")

        assert state_manager.state.simulation_id == "test_sim_001"
        assert state_manager.state.is_active

    def test_validate_valid_action(self):
        """Test validating a valid action"""
        engine = SimulationEngine()

        person = Person(
            id="person_001",
            name="Test Person",
            age=30
        )

        action = LegalAction(
            action_id="action_001",
            action_type=ActionType.PRIVATE,
            description="Lawful trade activity",
            actor_id=person.id,
            affects_rights=[RightType.FREEDOM_TRADE],
            justification="Voluntary trade",
            legal_basis="Common law"
        )

        validation = engine.validate_single_action(action, [person])

        assert validation.is_valid()
        assert not validation.is_invalid()

    def test_validate_discrimination(self):
        """Test validating discriminatory action"""
        engine = SimulationEngine()

        person1 = Person(id="person_001", name="Person 1", age=30)
        person2 = Person(id="person_002", name="Person 2", age=30)

        action = LegalAction(
            action_id="action_002",
            action_type=ActionType.PRIVATE,
            description="Discriminatory action",
            actor_id=person1.id,
            affected_entities=[person2.id],
            affects_rights=[RightType.EQUALITY],
            metadata={
                "discrimination": {
                    "ground": "race",
                    "is_fair": False
                }
            }
        )

        validation = engine.validate_single_action(action, [person1, person2])

        assert validation.is_invalid()
        assert RightType.EQUALITY in validation.violates_rights

    def test_validate_privacy_with_justification(self):
        """Test validating privacy intrusion with justification"""
        engine = SimulationEngine()

        person = Person(id="person_001", name="Test Person", age=30)
        gov = GovernmentBody(
            id="gov_001",
            name="Police",
            government_level=GovernmentLevel.NATIONAL,
            constitutional_mandate=["Law enforcement"]
        )

        action = LegalAction(
            action_id="action_003",
            action_type=ActionType.ADMINISTRATIVE,
            description="Search home with valid warrant",
            actor_id=gov.id,
            affected_entities=[person.id],
            affects_rights=[RightType.PRIVACY],
            justification="Valid search warrant for serious crime investigation",
            legal_basis="Criminal Procedure Act - Section 21"
        )

        validation = engine.validate_single_action(action, [person, gov])

        # Should be valid because of proper justification
        assert validation.is_valid() or validation.status == ValidationStatus.CONDITIONALLY_VALID

    def test_full_simulation(self):
        """Test full simulation with multiple actions"""
        engine = SimulationEngine()

        # Entities
        person = Person(id="person_001", name="Test Person", age=30)
        company = Organization(
            id="company_001",
            name="Test Corp",
            org_type=OrganizationType.COMPANY
        )

        # Actions
        valid_action = LegalAction(
            action_id="action_valid",
            action_type=ActionType.PRIVATE,
            description="Valid employment offer",
            actor_id=company.id,
            affected_entities=[person.id],
            affects_rights=[RightType.FREEDOM_TRADE],
            justification="Voluntary employment",
            legal_basis="Labour Relations Act"
        )

        invalid_action = LegalAction(
            action_id="action_invalid",
            action_type=ActionType.PRIVATE,
            description="Discriminatory hiring",
            actor_id=company.id,
            affected_entities=[person.id],
            affects_rights=[RightType.EQUALITY],
            metadata={
                "discrimination": {
                    "ground": "age",
                    "is_fair": False
                }
            }
        )

        # Execute
        result = engine.execute(
            [valid_action, invalid_action],
            [person, company],
            simulation_id="test_full_sim"
        )

        # Check results
        assert len(result.validations) == 2
        assert len(result.get_violations()) >= 1  # At least the invalid action
        assert len(result.get_compliant_actions()) >= 1  # At least the valid action

        summary = result.state_manager.get_validation_summary()
        assert summary["total"] == 2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
