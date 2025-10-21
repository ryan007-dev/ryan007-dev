#!/usr/bin/env python3
"""
Basic Afrikaans Law Simulation Example

This example demonstrates:
1. Creating entities (people, organizations, government bodies)
2. Creating legal actions
3. Validating actions against constitutional boundaries
4. Reviewing results
"""

from src.models.legal_entity import Person, Organization, GovernmentBody
from src.models.legal_entity import OrganizationType, GovernmentLevel
from src.models.constitutional_law import LegalAction, ActionType, RightType
from src.engine.executor import SimulationEngine


def main():
    print("=" * 70)
    print("Afrikaans Law Simulation - Basic Example")
    print("Afrikaanse Regsimulasie - Basiese Voorbeeld")
    print("=" * 70)
    print()

    # Create simulation engine
    engine = SimulationEngine()

    # Create entities
    print("Creating entities / Skep entiteite...")
    print()

    # Person
    person1 = Person(
        id="person_001",
        name="Jan Smit",
        age=35,
        nationality="South African",
        is_citizen=True,
        province="Western Cape",
        city="Cape Town"
    )
    print(f"✓ Created: {person1}")

    # Organization
    company1 = Organization(
        id="org_001",
        name="TechCorp (Pty) Ltd",
        org_type=OrganizationType.COMPANY,
        registration_number="2020/123456/07",
        province="Gauteng"
    )
    print(f"✓ Created: {company1}")

    # Government body
    gov_body = GovernmentBody(
        id="gov_001",
        name="Department of Home Affairs",
        government_level=GovernmentLevel.NATIONAL,
        department="Home Affairs",
        constitutional_mandate=["Immigration", "Citizenship", "Identity documents"]
    )
    print(f"✓ Created: {gov_body}")

    print()
    print("-" * 70)
    print()

    # Create legal actions
    entities = [person1, company1, gov_body]

    # Action 1: Valid action - Company hiring person
    action1 = LegalAction(
        action_id="action_001",
        action_type=ActionType.PRIVATE,
        description="TechCorp offers employment to Jan Smit",
        actor_id=company1.id,
        affected_entities=[person1.id],
        affects_rights=[RightType.FREEDOM_TRADE],
        justification="Voluntary employment agreement",
        legal_basis="Labour Relations Act, 1995"
    )

    # Action 2: Invalid action - Discrimination
    action2 = LegalAction(
        action_id="action_002",
        action_type=ActionType.PRIVATE,
        description="Company refuses to hire based on race",
        actor_id=company1.id,
        affected_entities=[person1.id],
        affects_rights=[RightType.EQUALITY],
        metadata={
            "discrimination": {
                "ground": "race",
                "is_fair": False
            }
        }
    )

    # Action 3: Valid but limited - Government search with warrant
    action3 = LegalAction(
        action_id="action_003",
        action_type=ActionType.ADMINISTRATIVE,
        description="Department conducts search of person's home with valid warrant",
        actor_id=gov_body.id,
        affected_entities=[person1.id],
        affects_rights=[RightType.PRIVACY],
        justification="Valid search warrant issued by magistrate for investigation of serious crime",
        legal_basis="Criminal Procedure Act, 1977 - Section 21"
    )

    # Action 4: Invalid - Privacy violation without justification
    action4 = LegalAction(
        action_id="action_004",
        action_type=ActionType.ADMINISTRATIVE,
        description="Government intercepts private communications without warrant",
        actor_id=gov_body.id,
        affected_entities=[person1.id],
        affects_rights=[RightType.PRIVACY]
        # No justification or legal basis - should be invalid
    )

    actions = [action1, action2, action3, action4]

    # Execute simulation
    print("Executing simulation / Voer simulasie uit...")
    print()
    result = engine.execute(actions, entities, simulation_id="basic_example_001")

    # Display results
    print("=" * 70)
    print("SIMULATION RESULTS / SIMULASIE RESULTATE")
    print("=" * 70)
    print()
    print(result.summary())
    print()

    # Detailed validation results
    print("-" * 70)
    print("DETAILED VALIDATION RESULTS / GEDETAILLEERDE VALIDASIE RESULTATE")
    print("-" * 70)
    print()

    for i, validation in enumerate(result.validations, 1):
        print(f"Action {i}: {actions[i-1].description}")
        print(f"Status: {validation.status.value.upper()}")
        print(f"Reasoning: {validation.reasoning}")
        if validation.reasoning_af:
            print(f"Rede (Afrikaans): {validation.reasoning_af}")

        if validation.violates_rights:
            print(f"Violates rights: {', '.join([r.value for r in validation.violates_rights])}")

        if validation.recommendations:
            print("Recommendations:")
            for rec in validation.recommendations:
                print(f"  - {rec}")

        print()

    # Constitutional violations
    violations = result.get_violations()
    if violations:
        print("-" * 70)
        print(f"CONSTITUTIONAL VIOLATIONS DETECTED: {len(violations)}")
        print("-" * 70)
        print()
        for v in violations:
            print(f"⚠ Action {v.action_id}:")
            print(f"  Rights violated: {', '.join([r.value for r in v.violates_rights])}")
            print(f"  Reasoning: {v.reasoning}")
            print()

    print("=" * 70)
    print("Simulation complete / Simulasie voltooi")
    print("=" * 70)


if __name__ == "__main__":
    main()
