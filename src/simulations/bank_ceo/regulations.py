"""
Bank CEO Game - US Banking Regulations Engine
==============================================
Implements real US banking regulatory framework as game mechanics.

Key Laws Implemented:
- Basel III Capital Rules (12 CFR Part 3) - OCC implementation
- FDICIA Prompt Corrective Action (12 U.S.C. § 1831o)
- Community Reinvestment Act (12 U.S.C. § 2901)
- Bank Secrecy Act (31 U.S.C. § 5311)
- Federal Deposit Insurance Act - FDIC premiums (12 U.S.C. § 1817)
- CAMELS examination framework (OCC Comptroller's Handbook)
"""

from .state import BankState, PCACategory, CRAGrade


# ── Basel III Capital Minimums (12 CFR Part 3) ──────────────────────────────
CAPITAL_MINIMUMS = {
    # Absolute regulatory minimums (below = undercapitalized)
    "cet1_minimum": 4.5,          # CET1 ratio minimum
    "tier1_minimum": 6.0,         # Tier 1 capital ratio minimum
    "total_capital_minimum": 8.0,  # Total capital ratio minimum
    "leverage_minimum": 4.0,       # Tier 1 leverage ratio minimum

    # Capital Conservation Buffer (12 CFR § 3.11)
    # Banks must maintain this buffer to pay dividends freely
    "conservation_buffer": 2.5,

    # Well-Capitalized thresholds (per FDICIA 12 U.S.C. § 1831o)
    "well_cap_cet1": 6.5,
    "well_cap_tier1": 8.0,
    "well_cap_total": 10.0,
    "well_cap_leverage": 5.0,
}

# ── FDIC Assessment Rates (12 CFR Part 327) ────────────────────────────────
# Annual rates in basis points, applied quarterly (divide by 4)
FDIC_RATES = {
    "I": {"low": 1.5, "high": 16.0},    # Well-capitalized, CAMELS 1-2
    "II": {"low": 3.0, "high": 30.0},   # Adequately capitalized or CAMELS 3
    "III": {"low": 11.0, "high": 45.0},  # Undercapitalized or CAMELS 4
    "IV": {"low": 25.0, "high": 45.0},   # Significantly/Critically undercapitalized
}


def update_capital_ratios(state: BankState) -> None:
    """
    Recalculate all capital ratios per Basel III (12 CFR Part 3).
    Called every quarter after financial calculations.
    """
    f = state.financial
    reg = state.regulatory

    rwa = f.risk_weighted_assets
    avg_assets = f.total_assets  # Simplified; should be 4-quarter average

    if rwa > 0:
        reg.cet1_ratio = (f.cet1_capital / rwa) * 100
        reg.total_capital_ratio = (f.total_capital / rwa) * 100
    else:
        # Brand new bank with no risk-weighted assets yet
        reg.cet1_ratio = 999.0  # Technically infinite, display as "N/A"
        reg.total_capital_ratio = 999.0

    if avg_assets > 0:
        reg.tier1_leverage = (f.tier1_capital / avg_assets) * 100
    else:
        reg.tier1_leverage = 999.0

    # Determine PCA category (FDICIA 12 U.S.C. § 1831o)
    reg.pca_category = _determine_pca_category(reg)


def _determine_pca_category(reg) -> str:
    """
    Prompt Corrective Action classification.

    Thresholds per 12 CFR § 6.4 (OCC) / 12 CFR § 208.43 (Fed):
    - Well Capitalized:                  CET1 ≥ 6.5%, Total ≥ 10%, Leverage ≥ 5%
    - Adequately Capitalized:            CET1 ≥ 4.5%, Total ≥ 8%,  Leverage ≥ 4%
    - Undercapitalized:                  CET1 < 4.5% OR Total < 8% OR Leverage < 4%
    - Significantly Undercapitalized:    CET1 < 3%   OR Total < 6%  OR Leverage < 3%
    - Critically Undercapitalized:       Tangible equity/assets < 2%
      → Mandatory FDIC receivership within 90 days (12 U.S.C. § 1831o(h))
    """
    cet1 = reg.cet1_ratio
    total = reg.total_capital_ratio
    lev = reg.tier1_leverage

    # Cap display values (brand new bank shows 999 when no RWA yet)
    if cet1 > 100:
        cet1 = 99.0
    if total > 100:
        total = 99.0
    if lev > 100:
        lev = 99.0

    # Critically Undercapitalized → FDIC must act (approximate using CET1 < 2%)
    if cet1 < 2.0 or lev < 2.0:
        return PCACategory.CRITICALLY_UNDERCAPITALIZED.value

    # Significantly Undercapitalized
    if cet1 < 3.0 or total < 6.0 or lev < 3.0:
        return PCACategory.SIGNIFICANTLY_UNDERCAPITALIZED.value

    # Undercapitalized
    if cet1 < 4.5 or total < 8.0 or lev < 4.0:
        return PCACategory.UNDERCAPITALIZED.value

    # Adequately Capitalized (not Well)
    if cet1 < 6.5 or total < 10.0 or lev < 5.0:
        return PCACategory.ADEQUATELY_CAPITALIZED.value

    return PCACategory.WELL_CAPITALIZED.value


def can_pay_dividends(state: BankState) -> tuple:
    """
    Check if bank can freely pay dividends.

    Under Basel III (12 CFR § 3.11), a bank that does not maintain the
    Capital Conservation Buffer (2.5% above minimums) faces restrictions
    on capital distributions and discretionary bonuses.

    Returns: (allowed: bool, reason: str)
    """
    reg = state.regulatory
    mins = CAPITAL_MINIMUMS

    if reg.cet1_ratio < mins["cet1_minimum"] + mins["conservation_buffer"]:
        return False, (
            f"Capital Conservation Buffer not met (CET1 {reg.cet1_ratio:.1f}% < "
            f"{mins['cet1_minimum'] + mins['conservation_buffer']:.1f}% required). "
            "Dividends restricted per 12 CFR § 3.11."
        )

    if reg.pca_category in [
        PCACategory.UNDERCAPITALIZED.value,
        PCACategory.SIGNIFICANTLY_UNDERCAPITALIZED.value,
        PCACategory.CRITICALLY_UNDERCAPITALIZED.value,
    ]:
        return False, (
            f"Bank is {reg.pca_category}. Dividend payments prohibited "
            "under FDICIA Prompt Corrective Action (12 U.S.C. § 1831o)."
        )

    return True, "Dividends permitted."


def update_camels(state: BankState) -> None:
    """
    Update CAMELS composite rating based on current metrics.

    CAMELS is assessed during regulatory examinations (OCC Comptroller's
    Handbook). This function estimates the likely rating based on observable
    financial metrics. The actual rating is set during exam events.

    Rating scale: 1 (Strong) → 5 (Critically Deficient)
    """
    reg = state.regulatory
    f = state.financial

    # C - Capital Adequacy
    if reg.cet1_ratio >= 10.0 and reg.tier1_leverage >= 8.0:
        reg.camels_capital = 1
    elif reg.cet1_ratio >= 8.0 and reg.tier1_leverage >= 6.0:
        reg.camels_capital = 2
    elif reg.cet1_ratio >= 6.5 and reg.tier1_leverage >= 5.0:
        reg.camels_capital = 3
    elif reg.cet1_ratio >= 4.5:
        reg.camels_capital = 4
    else:
        reg.camels_capital = 5

    # A - Asset Quality
    npl = reg.npl_ratio
    if npl < 0.5:
        reg.camels_assets = 1
    elif npl < 1.0:
        reg.camels_assets = 2
    elif npl < 2.5:
        reg.camels_assets = 3
    elif npl < 5.0:
        reg.camels_assets = 4
    else:
        reg.camels_assets = 5

    # M - Management (based on compliance, enforcement actions, decisions)
    mgmt_score = 100
    mgmt_score -= len(reg.enforcement_actions) * 15
    mgmt_score -= len(reg.exam_findings) * 5
    if not reg.bsa_compliant:
        mgmt_score -= 20
    if state.stakeholders.employee_morale < 40:
        mgmt_score -= 10

    if mgmt_score >= 85:
        reg.camels_management = 1
    elif mgmt_score >= 70:
        reg.camels_management = 2
    elif mgmt_score >= 50:
        reg.camels_management = 3
    elif mgmt_score >= 30:
        reg.camels_management = 4
    else:
        reg.camels_management = 5

    # E - Earnings
    roa = reg.roa
    if roa >= 1.2:
        reg.camels_earnings = 1
    elif roa >= 0.8:
        reg.camels_earnings = 2
    elif roa >= 0.3:
        reg.camels_earnings = 3
    elif roa >= 0.0:
        reg.camels_earnings = 4
    else:
        reg.camels_earnings = 5

    # L - Liquidity (liquid assets / total deposits)
    deposits = f.total_deposits
    liquid = f.cash + f.us_treasuries
    liquidity_ratio = (liquid / deposits * 100) if deposits > 0 else 100.0

    if liquidity_ratio >= 25:
        reg.camels_liquidity = 1
    elif liquidity_ratio >= 15:
        reg.camels_liquidity = 2
    elif liquidity_ratio >= 10:
        reg.camels_liquidity = 3
    elif liquidity_ratio >= 5:
        reg.camels_liquidity = 4
    else:
        reg.camels_liquidity = 5

    # S - Sensitivity to Market Risk (interest rate risk)
    # Approximate: longer securities = more rate risk
    securities = f.securities
    total_assets = f.total_assets
    securities_pct = (securities / total_assets * 100) if total_assets > 0 else 0

    mbs_pct = (f.agency_mbs / total_assets * 100) if total_assets > 0 else 0
    if mbs_pct < 5 and securities_pct < 20:
        reg.camels_sensitivity = 1
    elif mbs_pct < 15 and securities_pct < 35:
        reg.camels_sensitivity = 2
    elif mbs_pct < 30 and securities_pct < 50:
        reg.camels_sensitivity = 3
    elif securities_pct < 65:
        reg.camels_sensitivity = 4
    else:
        reg.camels_sensitivity = 5

    # Composite = weighted average (Management and Capital weighted heavier)
    components = [
        reg.camels_capital * 1.5,
        reg.camels_assets * 1.2,
        reg.camels_management * 1.5,
        reg.camels_earnings * 1.0,
        reg.camels_liquidity * 1.0,
        reg.camels_sensitivity * 0.8,
    ]
    weights = [1.5, 1.2, 1.5, 1.0, 1.0, 0.8]
    composite = sum(components) / sum(weights)
    reg.camels_composite = max(1, min(5, round(composite)))


def update_performance_ratios(state: BankState) -> None:
    """Calculate key performance and regulatory ratios"""
    f = state.financial
    reg = state.regulatory

    # NPL Ratio
    loans = f.loans_gross
    reg.npl_ratio = (f.nonperforming_loans / loans * 100) if loans > 0 else 0.0

    # Net Interest Margin (annualized)
    earning_assets = f.securities + f.loans_net + f.cash * 0.5  # cash earns at FFR
    reg.nim = (f.net_interest_income * 4 / earning_assets * 100) if earning_assets > 0 else 0.0

    # Efficiency Ratio (lower is better; <60% is good)
    net_revenue = f.net_interest_income + f.noninterest_income
    reg.efficiency_ratio = (f.noninterest_expense / net_revenue * 100) if net_revenue > 0 else 100.0

    # ROA (annualized)
    avg_assets = f.total_assets
    reg.roa = (f.net_income * 4 / avg_assets * 100) if avg_assets > 0 else 0.0

    # ROE (annualized)
    equity = f.total_equity
    reg.roe = (f.net_income * 4 / equity * 100) if equity > 0 else 0.0

    # Loan-to-Deposit Ratio
    deposits = f.total_deposits
    reg.loan_to_deposit = (f.loans_gross / deposits * 100) if deposits > 0 else 0.0


def update_fdic_premium(state: BankState) -> None:
    """
    Calculate quarterly FDIC deposit insurance assessment (12 CFR Part 327).

    Assessment base = Average total assets - Average tangible equity
    Rate depends on CAMELS composite and capital category (Risk Category I-IV).

    Risk Category I (well-capitalized, CAMELS 1-2): 1.5-16 bps annually
    Risk Category II (adequately capitalized or CAMELS 3): 3-30 bps
    Risk Category III (undercapitalized or CAMELS 4): 11-45 bps
    Risk Category IV (significantly/critically undercapitalized): 25-45 bps
    """
    f = state.financial
    reg = state.regulatory

    # Determine risk category
    if reg.pca_category == PCACategory.WELL_CAPITALIZED.value and reg.camels_composite <= 2:
        reg.fdic_risk_category = "I"
        # Within Cat I, rate scales with financial metrics
        risk_score = (reg.npl_ratio * 10 + max(0, 3 - reg.roa) * 5)
        bps_annual = FDIC_RATES["I"]["low"] + (FDIC_RATES["I"]["high"] - FDIC_RATES["I"]["low"]) * min(1, risk_score / 50)
    elif reg.pca_category == PCACategory.ADEQUATELY_CAPITALIZED.value or reg.camels_composite == 3:
        reg.fdic_risk_category = "II"
        bps_annual = FDIC_RATES["II"]["low"] + 10.0
    elif reg.pca_category == PCACategory.UNDERCAPITALIZED.value or reg.camels_composite == 4:
        reg.fdic_risk_category = "III"
        bps_annual = FDIC_RATES["III"]["low"] + 15.0
    else:
        reg.fdic_risk_category = "IV"
        bps_annual = FDIC_RATES["IV"]["high"]

    reg.fdic_annual_premium_rate = bps_annual
    assessment_base = f.total_assets - f.total_equity
    f.fdic_premium = max(0.001, assessment_base * (bps_annual / 10000) / 4)


def update_cra_score(state: BankState) -> None:
    """
    Track CRA performance score (12 U.S.C. § 2906).

    CRA examinations assess lending, investment, and service in the bank's
    assessment area, particularly to low- and moderate-income (LMI)
    borrowers and geographies. Poor CRA rating blocks branch approvals,
    mergers, and new activities.

    Rating thresholds: Outstanding ≥ 85, Satisfactory ≥ 65,
                       Needs to Improve ≥ 40, Substantial Noncompliance < 40
    """
    reg = state.regulatory
    f = state.financial
    ops = state.operations

    # LMI lending percentage affects CRA score
    score = reg.cra_score

    # Reward for LMI lending (the core of CRA examination)
    if reg.lmi_loans_pct >= 30:
        score = min(100, score + 2.0)  # Strong community lending
    elif reg.lmi_loans_pct >= 20:
        score = min(100, score + 1.0)
    elif reg.lmi_loans_pct < 10 and f.loans_gross > 5.0:
        score = max(0, score - 1.5)  # Failing to serve community

    # Branch accessibility
    if ops.branches >= 2:
        score = min(100, score + 0.5)

    # CRA score decays slightly without active LMI lending
    if reg.lmi_loans_pct < 15 and f.loans_gross > 20.0:
        score = max(0, score - 0.5)

    reg.cra_score = score

    # Assign rating
    if score >= 85:
        reg.cra_rating = CRAGrade.OUTSTANDING.value
    elif score >= 65:
        reg.cra_rating = CRAGrade.SATISFACTORY.value
    elif score >= 40:
        reg.cra_rating = CRAGrade.NEEDS_TO_IMPROVE.value
    else:
        reg.cra_rating = CRAGrade.SUBSTANTIAL_NONCOMPLIANCE.value


def check_bsa_violations(state: BankState) -> list:
    """
    Check for potential Bank Secrecy Act violations.

    BSA requires banks to maintain an effective AML program with
    4 pillars (31 U.S.C. § 5318). Failure to maintain any pillar
    exposes the bank to civil money penalties (up to $25,000/day)
    and potential criminal liability.

    Returns list of violation descriptions found.
    """
    reg = state.regulatory
    violations = []

    if not reg.bsa_program_written:
        violations.append(
            "No written BSA/AML program (31 U.S.C. § 5318(h)(1)) - "
            "Required for all federally insured depository institutions"
        )
    if not reg.bsa_officer_hired:
        violations.append(
            "No designated BSA Compliance Officer (31 CFR § 1020.210) - "
            "Required by regulation"
        )
    if not reg.bsa_training_done:
        violations.append(
            "No annual BSA employee training program (31 U.S.C. § 5318(h)(1)(C)) - "
            "All relevant staff must be trained"
        )
    if not reg.bsa_audit_done or (state.turn - reg.bsa_audit_last_turn > 4):
        violations.append(
            "No independent BSA testing/audit (31 U.S.C. § 5318(h)(1)(D)) - "
            "Required at least annually"
        )

    return violations


def check_pca_actions(state: BankState) -> list:
    """
    Determine what Prompt Corrective Action measures apply (12 U.S.C. § 1831o).

    Returns list of mandatory regulatory actions triggered by capital levels.
    """
    reg = state.regulatory
    actions = []
    category = reg.pca_category

    if category == PCACategory.UNDERCAPITALIZED.value:
        actions.extend([
            "MANDATORY: Submit capital restoration plan to primary regulator within 45 days",
            "PROHIBITED: New brokered deposits accepted",
            "RESTRICTED: Asset growth limited without regulatory approval",
            "RESTRICTED: No new branch openings without approval",
        ])
    elif category == PCACategory.SIGNIFICANTLY_UNDERCAPITALIZED.value:
        actions.extend([
            "MANDATORY: Capital restoration plan with specific milestones",
            "MANDATORY: Prior regulatory approval for any new activities",
            "MANDATORY: Restrict senior executive compensation",
            "PROHIBITED: Brokered deposits and above-market deposit rates",
            "POSSIBLE: Regulatory order to sell or merge",
        ])
    elif category == PCACategory.CRITICALLY_UNDERCAPITALIZED.value:
        actions.extend([
            "CRITICAL: FDIC must appoint receiver within 90 days (12 U.S.C. § 1831o(h))",
            "PROHIBITED: All capital distributions (dividends, buybacks)",
            "PROHIBITED: Any payments of management fees to affiliates",
            "MANDATORY: No new credit extended without regulatory approval",
        ])

    return actions


def get_capital_status_display(state: BankState) -> str:
    """Return colored status string for capital adequacy"""
    cat = state.regulatory.pca_category
    if cat == PCACategory.WELL_CAPITALIZED.value:
        return f"[WELL CAPITALIZED]"
    elif cat == PCACategory.ADEQUATELY_CAPITALIZED.value:
        return f"[ADEQUATELY CAPITALIZED]"
    elif cat == PCACategory.UNDERCAPITALIZED.value:
        return f"*** UNDERCAPITALIZED ***"
    elif cat == PCACategory.SIGNIFICANTLY_UNDERCAPITALIZED.value:
        return f"!!! SIGNIFICANTLY UNDERCAPITALIZED !!!"
    else:
        return f"!!! CRITICALLY UNDERCAPITALIZED - FDIC INTERVENTION IMMINENT !!!"


def run_regulatory_examination(state: BankState) -> list:
    """
    Conduct annual regulatory examination. Updates CAMELS, may issue findings.

    Annual exams are required for all federally insured banks. De novo banks
    (first 3 years) are examined more frequently (12 CFR § 4.6).

    Returns list of examination outcomes/findings.
    """
    reg = state.regulatory
    outcomes = []

    # Update metrics first
    update_camels(state)

    reg.last_exam_turn = state.turn
    reg.exam_due_turn = state.turn + 4  # Next exam in 4 quarters

    exam_type = "OCC Examination" if "National" in state.charter_type else "FDIC Examination"
    outcomes.append(f"--- {exam_type} Completed: {state.quarter_label} ---")
    outcomes.append(f"CAMELS Composite Rating: {reg.camels_composite}/5")

    camels_labels = {1: "Strong", 2: "Satisfactory", 3: "Fair",
                     4: "Deficient", 5: "Critically Deficient"}
    outcomes.append(f"Rating: {camels_labels.get(reg.camels_composite, 'Unknown')}")

    # Capital component
    if reg.camels_capital >= 4:
        finding = "MRIA: Capital adequacy requires immediate corrective action"
        reg.exam_findings.append(finding)
        outcomes.append(f"Finding: {finding}")
    elif reg.camels_capital == 3:
        finding = "MRA: Capital planning process needs strengthening"
        reg.exam_findings.append(finding)
        outcomes.append(f"Finding: {finding}")

    # BSA/AML
    bsa_violations = check_bsa_violations(state)
    for v in bsa_violations:
        finding = f"BSA/AML Finding: {v}"
        reg.exam_findings.append(finding)
        outcomes.append(f"Finding: {finding}")

    # Asset quality
    if reg.npl_ratio > 3.0:
        finding = "MRIA: Elevated non-performing loans require immediate workout plan"
        reg.exam_findings.append(finding)
        outcomes.append(f"Finding: {finding}")
    elif reg.npl_ratio > 1.5:
        finding = "MRA: Non-performing loan ratio elevated; enhance credit monitoring"
        reg.exam_findings.append(finding)
        outcomes.append(f"Finding: {finding}")

    # Earnings
    if reg.roa < 0 and state.stakeholders.consecutive_loss_quarters >= 2:
        finding = "MRA: Sustained operating losses require earnings improvement plan"
        reg.exam_findings.append(finding)
        outcomes.append(f"Finding: {finding}")

    # Consequences
    # Each finding hurts regulator standing
    new_findings_count = len([o for o in outcomes if "Finding:" in o])
    state.stakeholders.regulator_standing = max(
        0, state.stakeholders.regulator_standing - new_findings_count * 8
    )

    # Good exam → improve standing
    if reg.camels_composite <= 2 and new_findings_count == 0:
        state.stakeholders.regulator_standing = min(
            100, state.stakeholders.regulator_standing + 10
        )
        state.stakeholders.board_confidence = min(
            100, state.stakeholders.board_confidence + 5
        )
        outcomes.append("Clean exam - no findings! Regulator standing improved.")

    # CAMELS 4 or 5 triggers enforcement action discussion
    if reg.camels_composite >= 4:
        action = "Memorandum of Understanding (MOU) issued - bank must meet agreed targets"
        reg.enforcement_actions.append(action)
        outcomes.append(f"ENFORCEMENT ACTION: {action}")
        state.stakeholders.regulator_standing = max(0, state.stakeholders.regulator_standing - 20)
        state.stakeholders.board_confidence = max(0, state.stakeholders.board_confidence - 15)
        state.stakeholders.public_trust = max(0, state.stakeholders.public_trust - 10)

    # Trim findings list (keep last 20)
    reg.exam_findings = reg.exam_findings[-20:]

    return outcomes
