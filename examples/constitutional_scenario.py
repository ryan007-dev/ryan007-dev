#!/usr/bin/env python3
"""
Constitutional Law Scenario Example

This example demonstrates a complex constitutional scenario:
- Freedom of expression vs hate speech
- Privacy rights vs law enforcement
- Equality and non-discrimination
"""

from src.models.legal_entity import Person, GovernmentBody, Organization
from src.models.legal_entity import GovernmentLevel, OrganizationType, Gender
from src.models.constitutional_law import LegalAction, ActionType, RightType
from src.simulations.afrikaans_law.scenario import ConstitutionalScenario
from src.engine.executor import SimulationEngine


def main():
    print("=" * 70)
    print("Constitutional Law Scenario")
    print("Grondwetlike Reg Scenario")
    print("=" * 70)
    print()

    # Create scenario
    scenario = ConstitutionalScenario(
        name="Freedom of Expression Case",
        constitutional_question="Does this speech constitute protected expression or hate speech?",
        description="A case involving freedom of expression and equality rights",
        description_af="'n Saak wat vryheid van uitdrukking en gelykheidsregte betref"
    )

    # Set constitutional context
    scenario.set_constitutional_context(
        relevant_sections=[9, 16],  # Equality and Freedom of Expression
        relevant_rights=[RightType.EQUALITY, RightType.FREEDOM_EXPRESSION]
    )

    # Create entities
    print("Scenario: University Speech Controversy")
    print("Scenario: Universiteit Spraak Omstredenheid")
    print()

    # Student making controversial speech
    student = Person(
        id="person_student_001",
        name="Pieter van der Merwe",
        age=22,
        gender=Gender.MALE,
        nationality="South African",
        is_citizen=True,
        province="Gauteng",
        city="Pretoria"
    )

    # Affected student
    affected_student = Person(
        id="person_student_002",
        name="Thandiwe Nkosi",
        age=21,
        gender=Gender.FEMALE,
        nationality="South African",
        is_citizen=True,
        province="Gauteng",
        city="Pretoria"
    )

    # University
    university = Organization(
        id="org_university_001",
        name="University of Pretoria",
        org_type=OrganizationType.OTHER,
        province="Gauteng"
    )

    # Government body (if escalated)
    equality_court = GovernmentBody(
        id="gov_court_001",
        name="Equality Court",
        government_level=GovernmentLevel.PROVINCIAL,
        department="Justice and Constitutional Development",
        constitutional_mandate=["Equality enforcement", "Discrimination cases"]
    )

    scenario.add_entities([student, affected_student, university, equality_court])

    # Scenario 1: Protected political speech
    print("Test 1: Political speech criticizing government policy")
    action1 = scenario.create_action(
        action_id="action_political_speech",
        action_type=ActionType.PRIVATE,
        description="Student gives speech criticizing government immigration policy",
        actor_id=student.id,
        affected_entities=[],
        affects_rights=[RightType.FREEDOM_EXPRESSION],
        justification="Political speech is protected under Section 16",
        legal_basis="Constitution Section 16(1) - Freedom of Expression"
    )

    # Scenario 2: Hate speech (excluded from protection)
    print("Test 2: Alleged hate speech based on race")
    action2 = scenario.create_action(
        action_id="action_hate_speech",
        action_type=ActionType.PRIVATE,
        description="Student makes speech advocating hatred based on race",
        actor_id=student.id,
        affected_entities=[affected_student.id],
        affects_rights=[RightType.FREEDOM_EXPRESSION, RightType.EQUALITY],
        metadata={
            "speech_type": "advocacy of hatred",
            "discrimination": {
                "ground": "race",
                "is_fair": False
            }
        }
    )

    # Scenario 3: University disciplinary action (valid)
    print("Test 3: University disciplinary action for hate speech")
    action3 = scenario.create_action(
        action_id="action_university_discipline",
        action_type=ActionType.ADMINISTRATIVE,
        description="University suspends student for hate speech violation",
        actor_id=university.id,
        affected_entities=[student.id],
        affects_rights=[RightType.FREEDOM_EXPRESSION],
        justification="Hate speech is not protected under Section 16(2). University has duty to prevent discrimination.",
        legal_basis="University Code of Conduct; Promotion of Equality and Prevention of Unfair Discrimination Act"
    )

    # Scenario 4: Equality Court intervention
    print("Test 4: Equality Court hearing")
    action4 = scenario.create_action(
        action_id="action_equality_court",
        action_type=ActionType.JUDICIAL,
        description="Equality Court finds hate speech violated equality rights",
        actor_id=equality_court.id,
        affected_entities=[student.id, affected_student.id],
        affects_rights=[RightType.EQUALITY],
        justification="Speech constituted unfair discrimination and advocacy of hatred based on race",
        legal_basis="Constitution Section 9; PEPUDA"
    )

    print()
    print("-" * 70)
    print()

    # Execute simulation
    engine = SimulationEngine()
    result = engine.execute(
        scenario.actions,
        scenario.entities,
        simulation_id="constitutional_scenario_001"
    )

    # Display results
    print("=" * 70)
    print("SCENARIO RESULTS")
    print("=" * 70)
    print()
    print(f"Scenario: {scenario.name}")
    print(f"Constitutional Question: {scenario.constitutional_question}")
    print()
    print(result.summary())
    print()

    # Detailed analysis
    print("-" * 70)
    print("CONSTITUTIONAL ANALYSIS")
    print("-" * 70)
    print()

    for i, validation in enumerate(result.validations, 1):
        action = scenario.actions[i-1]
        print(f"\nAction {i}: {action.description}")
        print(f"Actor: {scenario.get_entity_by_name(next(e.name for e in scenario.entities if e.id == action.actor_id))}")
        print(f"\nValidation Status: {validation.status.value.upper()}")

        if validation.is_valid():
            print("✓ CONSTITUTIONALLY VALID")
        elif validation.is_invalid():
            print("✗ CONSTITUTIONALLY INVALID")

        print(f"\nReasoning: {validation.reasoning}")

        if validation.violates_rights or validation.complies_with_rights:
            print(f"\nRights Analysis:")
            if validation.violates_rights:
                print(f"  Violates: {', '.join([r.value for r in validation.violates_rights])}")
            if validation.complies_with_rights:
                print(f"  Complies with: {', '.join([r.value for r in validation.complies_with_rights])}")

        if validation.is_limitation:
            justified = "YES" if validation.limitation_justified else "NO"
            print(f"\nSection 36 Limitation Analysis:")
            print(f"  Is this a limitation of rights? YES")
            print(f"  Is limitation justified? {justified}")

        if validation.recommendations:
            print(f"\nRecommendations:")
            for rec in validation.recommendations:
                print(f"  • {rec}")

        print("\n" + "-" * 70)

    # Summary
    print()
    print("=" * 70)
    print("CONSTITUTIONAL SUMMARY")
    print("=" * 70)
    print()
    print("This scenario demonstrates:")
    print("  1. Protected political speech (Section 16)")
    print("  2. Hate speech exclusion (Section 16(2))")
    print("  3. Equality rights protection (Section 9)")
    print("  4. Justified limitations under Section 36")
    print()
    print("Die scenario demonstreer:")
    print("  1. Beskermde politieke spraak (Artikel 16)")
    print("  2. Haatspraak uitsluiting (Artikel 16(2))")
    print("  3. Gelykheidsregte beskerming (Artikel 9)")
    print("  4. Geregverdigde beperkings onder Artikel 36")
    print()


if __name__ == "__main__":
    main()
