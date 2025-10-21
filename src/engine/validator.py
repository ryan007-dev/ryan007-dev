"""Constitutional rule validator"""

from typing import List, Optional
from ..models.constitutional_law import (
    LegalAction,
    ValidationResult,
    ValidationStatus,
    BillOfRights,
    RightType,
    DiscriminationGround,
)
from ..models.legal_entity import LegalEntity, Person


class RuleValidator:
    """Validates legal actions against constitutional boundaries"""

    def __init__(self, bill_of_rights: Optional[BillOfRights] = None):
        """Initialize validator with Bill of Rights"""
        self.bill_of_rights = bill_of_rights or BillOfRights.create_default()

    def validate_action(
        self,
        action: LegalAction,
        entities: dict[str, LegalEntity]
    ) -> ValidationResult:
        """
        Validate an action against constitutional law

        Args:
            action: The legal action to validate
            entities: Dictionary of entity_id -> LegalEntity

        Returns:
            ValidationResult with validation decision
        """

        # Get actor
        actor = entities.get(action.actor_id)
        if not actor:
            return ValidationResult(
                action_id=action.action_id,
                status=ValidationStatus.INVALID,
                reasoning="Actor entity not found",
                reasoning_af="Akteur entiteit nie gevind nie"
            )

        # Check each potentially affected right
        violates_rights = []
        complies_with_rights = []

        for right_type in action.affects_rights:
            right = self.bill_of_rights.get_right(right_type)
            if not right:
                continue

            # Check if action violates this right
            violation = self._check_right_violation(
                action, right_type, entities
            )

            if violation:
                # If absolute right, cannot be limited
                if right.absolute:
                    violates_rights.append(right_type)
                # If can be limited, check Section 36 justification
                elif right.can_be_limited:
                    if not self._check_section_36_justification(action):
                        violates_rights.append(right_type)
                    else:
                        complies_with_rights.append(right_type)
                else:
                    violates_rights.append(right_type)
            else:
                complies_with_rights.append(right_type)

        # Determine validation status
        if violates_rights:
            status = ValidationStatus.INVALID
            reasoning = f"Action violates constitutional rights: {', '.join([r.value for r in violates_rights])}"
            reasoning_af = f"Aksie skend grondwetlike regte: {', '.join([r.value for r in violates_rights])}"
        elif action.affects_rights and not complies_with_rights:
            status = ValidationStatus.REQUIRES_REVIEW
            reasoning = "Action requires constitutional review"
            reasoning_af = "Aksie vereis grondwetlike hersiening"
        else:
            status = ValidationStatus.VALID
            reasoning = "Action complies with constitutional requirements"
            reasoning_af = "Aksie voldoen aan grondwetlike vereistes"

        # Generate recommendations if invalid
        recommendations = []
        if status == ValidationStatus.INVALID:
            recommendations = self._generate_recommendations(
                action, violates_rights
            )

        return ValidationResult(
            action_id=action.action_id,
            status=status,
            violates_rights=violates_rights,
            complies_with_rights=complies_with_rights,
            is_limitation=len(action.affects_rights) > 0,
            limitation_justified=status != ValidationStatus.INVALID if action.affects_rights else None,
            reasoning=reasoning,
            reasoning_af=reasoning_af,
            recommendations=recommendations
        )

    def _check_right_violation(
        self,
        action: LegalAction,
        right_type: RightType,
        entities: dict[str, LegalEntity]
    ) -> bool:
        """
        Check if action violates a specific right

        Returns True if violation detected
        """

        # Equality check (Section 9)
        if right_type == RightType.EQUALITY:
            return self._check_discrimination(action, entities)

        # Human dignity check (Section 10)
        if right_type == RightType.HUMAN_DIGNITY:
            return self._check_dignity_violation(action)

        # Privacy check (Section 14)
        if right_type == RightType.PRIVACY:
            return self._check_privacy_violation(action)

        # Freedom of expression check (Section 16)
        if right_type == RightType.FREEDOM_EXPRESSION:
            return self._check_expression_violation(action)

        # Default: check if justification exists
        return not action.justification

    def _check_discrimination(
        self,
        action: LegalAction,
        entities: dict[str, LegalEntity]
    ) -> bool:
        """Check if action involves unfair discrimination"""

        # Check metadata for discrimination indicators
        discrimination_metadata = action.metadata.get("discrimination", {})

        if "ground" in discrimination_metadata:
            # If discrimination ground is specified, it's potentially unfair
            ground = discrimination_metadata.get("ground")
            is_fair = discrimination_metadata.get("is_fair", False)

            # Unfair discrimination is prohibited
            return not is_fair

        # Check if action treats people differently based on protected grounds
        affected = [entities.get(eid) for eid in action.affected_entities]
        affected_persons = [e for e in affected if isinstance(e, Person)]

        # If affecting multiple people, check for differential treatment
        if len(affected_persons) > 1:
            # This is a simplified check - real implementation would be more complex
            differential_treatment = action.metadata.get("differential_treatment", False)
            return differential_treatment

        return False

    def _check_dignity_violation(self, action: LegalAction) -> bool:
        """Check if action violates human dignity"""

        # Keywords that might indicate dignity violation
        dignity_keywords = [
            "humiliate", "degrade", "dehumanize", "torture",
            "cruel", "inhuman", "degrading"
        ]

        description_lower = action.description.lower()
        for keyword in dignity_keywords:
            if keyword in description_lower:
                return True

        # Check metadata
        if action.metadata.get("affects_dignity", False):
            return True

        return False

    def _check_privacy_violation(self, action: LegalAction) -> bool:
        """Check if action violates privacy without justification"""

        privacy_keywords = [
            "search", "seize", "intercept", "surveil",
            "monitor", "access personal"
        ]

        description_lower = action.description.lower()
        for keyword in privacy_keywords:
            if keyword in description_lower:
                # Privacy intrusion requires strong justification
                if not action.legal_basis or not action.justification:
                    return True

        return False

    def _check_expression_violation(self, action: LegalAction) -> bool:
        """Check if action violates freedom of expression"""

        # Check if action restricts expression
        restriction_keywords = [
            "censor", "prohibit speech", "ban publication",
            "restrict media", "silence"
        ]

        description_lower = action.description.lower()
        for keyword in restriction_keywords:
            if keyword in description_lower:
                # Check if it's excluded expression (Section 16(2))
                excluded_expression = [
                    "propaganda for war",
                    "incitement of imminent violence",
                    "advocacy of hatred"
                ]

                for excluded in excluded_expression:
                    if excluded in description_lower:
                        return False  # Not a violation if it's excluded expression

                # Otherwise it's a violation if not justified
                return not action.justification

        return False

    def _check_section_36_justification(self, action: LegalAction) -> bool:
        """
        Check if limitation is justified under Section 36

        Section 36 allows limitation of rights if:
        - In terms of law of general application
        - Reasonable and justifiable in open and democratic society
        - Based on human dignity, equality and freedom
        """

        # Must have legal basis
        if not action.legal_basis:
            return False

        # Must have justification
        if not action.justification:
            return False

        # Check justification factors
        justification_lower = action.justification.lower()

        # Positive indicators
        positive_indicators = [
            "public interest", "national security", "public safety",
            "public health", "democratic society", "proportional",
            "necessary", "reasonable"
        ]

        has_positive = any(ind in justification_lower for ind in positive_indicators)

        # Negative indicators
        negative_indicators = [
            "arbitrary", "discriminatory", "excessive",
            "disproportionate", "unreasonable"
        ]

        has_negative = any(ind in justification_lower for ind in negative_indicators)

        return has_positive and not has_negative

    def _generate_recommendations(
        self,
        action: LegalAction,
        violated_rights: List[RightType]
    ) -> List[str]:
        """Generate recommendations for compliance"""

        recommendations = []

        for right_type in violated_rights:
            if right_type == RightType.EQUALITY:
                recommendations.append(
                    "Remove discriminatory elements from action"
                )
                recommendations.append(
                    "Ensure equal treatment regardless of protected grounds"
                )

            elif right_type == RightType.HUMAN_DIGNITY:
                recommendations.append(
                    "Ensure action respects human dignity"
                )
                recommendations.append(
                    "Remove degrading or humiliating elements"
                )

            elif right_type == RightType.PRIVACY:
                recommendations.append(
                    "Provide legal basis for privacy intrusion"
                )
                recommendations.append(
                    "Ensure proportionality and necessity"
                )

            elif right_type == RightType.FREEDOM_EXPRESSION:
                recommendations.append(
                    "Provide strong justification for restricting expression"
                )
                recommendations.append(
                    "Consider less restrictive alternatives"
                )

        # General recommendations
        if not action.legal_basis:
            recommendations.append("Provide clear legal basis for action")

        if not action.justification:
            recommendations.append("Provide detailed justification under Section 36")

        return recommendations
