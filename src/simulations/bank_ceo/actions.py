"""
Bank CEO Game - CEO Actions
============================
All player-available actions per quarter, grounded in real banking operations
and US regulatory requirements.

Each action consumes 1 of the CEO's 3 quarterly action slots.
Actions have costs, requirements, and effects on the bank's state.
"""

import random
from dataclasses import dataclass
from typing import List, Optional, Callable

from .state import BankState, CreditStandard, PCACategory


def _clamp(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, val))


@dataclass
class ActionResult:
    """Result of a CEO action"""
    success: bool
    message: str
    law_note: Optional[str] = None  # Regulatory / legal context


@dataclass
class CEOAction:
    """A single CEO action available in the menu"""
    id: str
    category: str
    name: str
    description: str
    cost_note: str            # Human-readable cost
    law_reference: str        # US law/regulation it involves
    execute: Callable[[BankState], ActionResult]
    requires: Optional[Callable[[BankState], bool]] = None   # Prerequisite check
    requires_msg: str = ""   # Message if not eligible


# ────────────────────────────────────────────────────────────────────────────
#  LENDING ACTIONS
# ────────────────────────────────────────────────────────────────────────────

def _action_boost_commercial_lending(state: BankState) -> ActionResult:
    """Hire a commercial banker and ramp up C&I lending"""
    salary_cost = 0.025  # $25K per quarter for new officer
    state.financial.retained_earnings -= salary_cost
    state.financial.noninterest_expense += salary_cost
    state.operations.loan_officers += 1
    state.operations.employees += 1

    # Loan growth depends on deposits available
    capacity = state.financial.total_deposits * 0.75 - state.financial.loans_gross
    new_loans = min(capacity, 2.5 * state.economy_modifier)
    new_loans = max(0, new_loans)

    if new_loans > 0:
        state.financial.commercial_loans += new_loans
        state.financial.cash -= new_loans
        # Some new loans may be to LMI businesses
        if state.operations.credit_standard != CreditStandard.STRICT.value:
            state.regulatory.lmi_loans_pct = min(40, state.regulatory.lmi_loans_pct + 1.0)
        return ActionResult(
            success=True,
            message=(
                f"Hired commercial loan officer (${salary_cost*1000:.0f}K/qtr salary). "
                f"Originated ${new_loans:.2f}M in new commercial loans. "
                f"Loan portfolio now ${state.financial.commercial_loans:.2f}M."
            ),
            law_note=(
                "Commercial loans subject to OCC concentration limits (12 CFR § 32) "
                "and Regulation O (insider lending restrictions: 12 U.S.C. § 375b)."
            )
        )
    else:
        return ActionResult(
            success=True,
            message=(
                f"Hired loan officer but loan-to-deposit ratio is near limit — "
                "only $0 in new loans originated. Need more deposit funding first."
            )
        )


def _action_boost_mortgage_lending(state: BankState) -> ActionResult:
    """Originate residential mortgage loans"""
    capacity = state.financial.total_deposits * 0.75 - state.financial.loans_gross
    new_loans = min(capacity, 3.0 * state.economy_modifier)
    new_loans = max(0, new_loans)

    if new_loans > 0:
        state.financial.mortgage_loans += new_loans
        state.financial.cash -= new_loans
        state.regulatory.lmi_loans_pct = min(40, state.regulatory.lmi_loans_pct + 2.0)
        fee_income = new_loans * 0.01  # 1% origination fee income
        state.financial.noninterest_income += fee_income
        return ActionResult(
            success=True,
            message=(
                f"Originated ${new_loans:.2f}M in residential mortgages. "
                f"Earned ${fee_income:.3f}M in origination fee income. "
                "Mortgage lending counts strongly for CRA credit."
            ),
            law_note=(
                "Residential mortgages must comply with Regulation Z (Truth in Lending) "
                "and RESPA. HMDA data reported annually (12 U.S.C. § 2803). "
                "Loan limit: conforming ($766,550 in 2024 per FHFA)."
            )
        )
    return ActionResult(success=False, message="Insufficient deposit funding capacity for new mortgages.")


def _action_boost_consumer_lending(state: BankState) -> ActionResult:
    """Expand consumer/personal loan products"""
    cost = 0.005  # Marketing
    state.financial.retained_earnings -= cost
    capacity = state.financial.total_deposits * 0.75 - state.financial.loans_gross
    new_loans = min(capacity, 1.5 * state.economy_modifier)
    new_loans = max(0, new_loans)

    if new_loans > 0:
        state.financial.consumer_loans += new_loans
        state.financial.cash -= new_loans
        fee_income = new_loans * 0.005
        state.financial.noninterest_income += fee_income
        return ActionResult(
            success=True,
            message=(
                f"Consumer loan campaign originated ${new_loans:.2f}M. "
                f"Marketing cost ${cost*1000:.0f}K. "
                "Higher-yield product but more credit risk than mortgages."
            ),
            law_note=(
                "Consumer loans subject to Regulation Z (Truth in Lending: 15 U.S.C. § 1601), "
                "Regulation B (ECOA: non-discrimination), "
                "and state usury laws."
            )
        )
    return ActionResult(success=False, message="Insufficient deposit funding for consumer loans.")


def _action_tighten_credit(state: BankState) -> ActionResult:
    """Raise credit standards to reduce NPL risk"""
    state.operations.credit_standard = CreditStandard.STRICT.value
    return ActionResult(
        success=True,
        message=(
            "Credit standards tightened. New loan approvals will require higher FICO scores, "
            "lower debt-to-income ratios, and more collateral. "
            "Loan growth will slow but asset quality will improve."
        ),
        law_note=(
            "OCC Guidance on Credit Risk: Prudent underwriting is expected. "
            "Over-tightening during downturns can harm CRA performance "
            "(regulators look at CRA activity during stressed periods)."
        )
    )


def _action_loosen_credit(state: BankState) -> ActionResult:
    """Relax credit standards to grow loan book faster"""
    state.operations.credit_standard = CreditStandard.LOOSE.value
    state.regulatory.cra_score = _clamp(state.regulatory.cra_score + 3, 0, 100)
    return ActionResult(
        success=True,
        message=(
            "Credit standards relaxed. Will originate more loans and serve more borrowers, "
            "including some with marginal credit. CRA score up (serving underserved borrowers). "
            "WARNING: Looser standards increase NPL risk. Monitor quarterly."
        ),
        law_note=(
            "ECOA (15 U.S.C. § 1691) prohibits discriminatory denial, "
            "but also requires creditworthiness evaluation. "
            "Predatory lending (e.g., steering to high-cost loans) violates UDAP "
            "regulations (12 CFR § 1.2) and state consumer protection laws."
        )
    )


def _action_sell_mortgages(state: BankState) -> ActionResult:
    """Sell mortgage loans to GSEs (Fannie/Freddie) — earn fees, reduce interest rate risk"""
    mortgages = state.financial.mortgage_loans
    if mortgages < 1.0:
        return ActionResult(success=False, message="Need at least $1M in mortgage loans to sell.")

    sold = min(mortgages, mortgages * 0.5)
    gain = sold * 0.015  # ~1.5% gain-on-sale
    state.financial.mortgage_loans -= sold
    state.financial.cash += sold + gain
    state.financial.noninterest_income += gain

    return ActionResult(
        success=True,
        message=(
            f"Sold ${sold:.2f}M in conforming mortgages to the secondary market. "
            f"Gain on sale: ${gain:.3f}M. Cash liquidity increased. "
            "Interest rate risk on sold loans eliminated."
        ),
        law_note=(
            "Mortgage sales to Fannie Mae/Freddie Mac (GSEs) require compliance with "
            "their Seller/Servicer guidelines. "
            "Qualified Mortgage (QM) rules (12 CFR § 1026.43) govern eligible loans."
        )
    )


# ────────────────────────────────────────────────────────────────────────────
#  DEPOSIT / FUNDING ACTIONS
# ────────────────────────────────────────────────────────────────────────────

def _action_raise_deposit_rates(state: BankState) -> ActionResult:
    """Increase deposit rates to attract more funds"""
    increase = 0.25
    new_rate = min(state.rates.deposit_rate_offered + increase, 8.0)
    state.rates.deposit_rate_offered = new_rate

    gain = state.financial.total_deposits * 0.05
    state.financial.savings_deposits += gain * 0.5
    state.financial.time_deposits += gain * 0.5
    state.financial.cash += gain

    return ActionResult(
        success=True,
        message=(
            f"Deposit rates raised by {increase}% to {new_rate:.2f}%. "
            f"Attracted approximately ${gain:.2f}M in new deposits. "
            "Interest expense will rise accordingly."
        ),
        law_note=(
            "Regulation D (12 CFR Part 204) governs reserve requirements. "
            "Regulation Q (repealed 2011) formerly prohibited interest on demand deposits. "
            "Rate caps apply to undercapitalized banks (12 CFR § 337.6)."
        )
    )


def _action_cd_campaign(state: BankState) -> ActionResult:
    """Launch Certificate of Deposit campaign for stable funding"""
    cost = 0.008
    state.financial.retained_earnings -= cost

    new_cds = state.financial.total_deposits * 0.08 + 1.0
    state.financial.time_deposits += new_cds
    state.financial.cash += new_cds

    return ActionResult(
        success=True,
        message=(
            f"CD campaign (${cost*1000:.0f}K marketing cost) raised ${new_cds:.2f}M "
            "in time deposits. This is stable, predictable funding — "
            "CDs can't be withdrawn early without penalty."
        ),
        law_note=(
            "CDs are FDIC-insured up to $250,000 per depositor (12 U.S.C. § 1821). "
            "Early withdrawal penalties must be disclosed per Reg DD (12 CFR Part 230). "
            "Truth in Savings Act requires clear disclosure of rates and terms."
        )
    )


def _action_join_fhlb(state: BankState) -> ActionResult:
    """Apply for Federal Home Loan Bank membership"""
    if state.operations.has_fhlb_membership:
        return ActionResult(success=False, message="Already an FHLB member.")

    cost = 0.01  # Membership/stock purchase requirement
    state.financial.retained_earnings -= cost
    state.financial.cash -= cost
    state.operations.has_fhlb_membership = True

    return ActionResult(
        success=True,
        message=(
            f"FHLB membership approved! Paid ${cost*1000:.0f}K in required stock purchase. "
            "You can now access FHLB advances — affordable wholesale funding "
            "backed by your mortgage loans as collateral."
        ),
        law_note=(
            "Federal Home Loan Banks established by FHLB Act (12 U.S.C. § 1421 et seq.). "
            "Member institutions must purchase FHLB stock (activity-based). "
            "Advances are collateralized; FHLB has 'super-lien' status on collateral."
        )
    )


def _action_fhlb_advance(state: BankState) -> ActionResult:
    """Draw on FHLB advance for liquidity or to fund loans"""
    if not state.operations.has_fhlb_membership:
        return ActionResult(
            success=False,
            message="Must be an FHLB member. Use 'Join FHLB' action first."
        )

    advance = 5.0  # $5M advance
    collateral = state.financial.mortgage_loans + state.financial.us_treasuries
    if collateral < advance * 1.1:
        return ActionResult(
            success=False,
            message=(
                f"Insufficient collateral. FHLB requires 110% collateral. "
                f"You have ${collateral:.2f}M eligible; need ${advance * 1.1:.2f}M."
            )
        )

    state.financial.fhlb_advances += advance
    state.financial.cash += advance

    return ActionResult(
        success=True,
        message=(
            f"Drew ${advance:.1f}M FHLB advance. Cash liquidity improved. "
            "FHLB advances are lower-cost than brokered deposits. "
            "Repay within agreed term to maintain access."
        ),
        law_note=(
            "FHLB advances are secured borrowings (not deposits), so not FDIC-assessed. "
            "Overreliance on FHLB raises CAMELS 'L' concerns if >20% of assets."
        )
    )


# ────────────────────────────────────────────────────────────────────────────
#  INVESTMENT ACTIONS
# ────────────────────────────────────────────────────────────────────────────

def _action_buy_treasuries(state: BankState) -> ActionResult:
    """Invest excess cash in US Treasury securities"""
    available = max(0, state.financial.cash - state.financial.total_deposits * 0.10)
    invest = min(available, 5.0)
    if invest < 0.5:
        return ActionResult(success=False, message="Insufficient excess cash to invest. Need to grow deposits first.")

    state.financial.cash -= invest
    state.financial.us_treasuries += invest

    return ActionResult(
        success=True,
        message=(
            f"Purchased ${invest:.2f}M in US Treasury securities. "
            f"Yield: ~{state.rates.ten_year_treasury:.2f}%. "
            "Zero credit risk, zero regulatory capital charge. Excellent liquidity."
        ),
        law_note=(
            "US Treasury securities have 0% risk weight under Basel III (12 CFR § 3). "
            "No concentration limits. Mark-to-market under ASC 320 (AFS) or "
            "amortized cost (HTM — but transfers restricted after election)."
        )
    )


def _action_buy_mbs(state: BankState) -> ActionResult:
    """Invest in agency mortgage-backed securities for higher yield"""
    available = max(0, state.financial.cash - state.financial.total_deposits * 0.10)
    invest = min(available, 5.0)
    if invest < 0.5:
        return ActionResult(success=False, message="Insufficient excess cash to invest.")

    state.financial.cash -= invest
    state.financial.agency_mbs += invest

    return ActionResult(
        success=True,
        message=(
            f"Purchased ${invest:.2f}M in Agency MBS (Fannie/Freddie/Ginnie guaranteed). "
            f"Yield: ~{state.rates.ten_year_treasury + 0.5:.2f}%. "
            "Higher yield than Treasuries; 20% risk weight. More interest rate risk."
        ),
        law_note=(
            "Agency MBS carry implicit government guarantee. 20% risk weight (12 CFR § 3.32). "
            "Volcker Rule (12 CFR § 248) prohibits proprietary trading but "
            "MBS held-to-maturity or available-for-sale for liquidity is permitted."
        )
    )


def _action_buy_munis(state: BankState) -> ActionResult:
    """Purchase municipal bonds for tax-advantaged yield"""
    available = max(0, state.financial.cash - state.financial.total_deposits * 0.10)
    invest = min(available, 3.0)
    if invest < 0.5:
        return ActionResult(success=False, message="Insufficient excess cash to invest.")

    state.financial.cash -= invest
    state.financial.municipal_bonds += invest
    # Tax-equivalent yield is higher for profitable banks
    tax_benefit = invest * 0.002  # Approximate quarterly tax savings
    state.financial.income_tax = max(0, state.financial.income_tax - tax_benefit)

    return ActionResult(
        success=True,
        message=(
            f"Purchased ${invest:.2f}M in municipal bonds. "
            "Tax-exempt interest income reduces effective tax rate. "
            "Counts for CRA credit if local government bonds."
        ),
        law_note=(
            "Municipal bond interest is exempt from federal income tax (26 U.S.C. § 103). "
            "20% risk weight under Basel III. "
            "Banks may qualify as 'qualified public depositaries' for state muni deposits."
        )
    )


# ────────────────────────────────────────────────────────────────────────────
#  CAPITAL ACTIONS
# ────────────────────────────────────────────────────────────────────────────

def _action_raise_equity(state: BankState) -> ActionResult:
    """Issue new shares to existing or new investors"""
    raise_amount = 3.0  # $3M equity raise
    state.financial.common_stock += raise_amount
    state.financial.cash += raise_amount
    state.stakeholders.investor_satisfaction = _clamp(
        state.stakeholders.investor_satisfaction + 5, 0, 100
    )
    state.stakeholders.board_confidence = _clamp(
        state.stakeholders.board_confidence + 8, 0, 100
    )

    return ActionResult(
        success=True,
        message=(
            f"Raised ${raise_amount:.1f}M in new equity capital from existing investors. "
            "Capital ratios significantly improved. "
            "Existing shareholders are diluted ~23%."
        ),
        law_note=(
            "Bank stock offerings require notice to OCC/Fed (12 U.S.C. § 1831q). "
            "New investors >10% trigger Change in Bank Control Act notice (12 U.S.C. § 1817(j)). "
            "S-corp elections affect tax structure — consult counsel."
        )
    )


def _action_pay_dividend(state: BankState) -> ActionResult:
    """Pay dividend to shareholders"""
    from .regulations import can_pay_dividends
    allowed, reason = can_pay_dividends(state)

    if not allowed:
        return ActionResult(success=False, message=f"Dividend BLOCKED: {reason}")

    dividend = min(state.financial.retained_earnings * 0.3, 0.5)
    if dividend < 0.01:
        return ActionResult(success=False, message="Insufficient retained earnings for dividend.")

    state.financial.retained_earnings -= dividend
    state.financial.cash -= dividend
    state.financial.dividends_paid_ytd += dividend
    state.stakeholders.investor_satisfaction = _clamp(
        state.stakeholders.investor_satisfaction + 12, 0, 100
    )
    state.stakeholders.board_confidence = _clamp(
        state.stakeholders.board_confidence + 6, 0, 100
    )

    return ActionResult(
        success=True,
        message=(
            f"Paid ${dividend:.3f}M dividend to shareholders. "
            "Investors very pleased. Capital ratios decreased slightly."
        ),
        law_note=(
            "National banks must notify OCC before paying dividends exceeding "
            "current-year earnings plus retained earnings of prior 2 years "
            "(12 U.S.C. § 60). Capital Conservation Buffer must be met "
            "(12 CFR § 3.11) for unlimited dividends."
        )
    )


def _action_issue_subdebt(state: BankState) -> ActionResult:
    """Issue subordinated debt — qualifies as Tier 2 capital"""
    if state.financial.total_assets < 20.0:
        return ActionResult(
            success=False,
            message="Sub debt issuance requires at least $20M in total assets. Grow the bank first."
        )

    issuance = 2.0
    state.financial.subordinated_debt += issuance
    state.financial.cash += issuance

    return ActionResult(
        success=True,
        message=(
            f"Issued ${issuance:.1f}M in subordinated debt (10-year term, fixed rate). "
            "Qualifies as Tier 2 capital under Basel III. "
            "Total capital ratio improved."
        ),
        law_note=(
            "Sub debt qualifies as Tier 2 capital per 12 CFR § 3.20. "
            "Must be subordinated to all depositors and senior creditors. "
            "Cannot be repaid without regulatory approval when bank is troubled. "
            "Sub debt holders cannot receive FDIC insurance protection."
        )
    )


# ────────────────────────────────────────────────────────────────────────────
#  BSA/AML COMPLIANCE ACTIONS
# ────────────────────────────────────────────────────────────────────────────

def _action_write_bsa_program(state: BankState) -> ActionResult:
    """Develop and adopt a written BSA/AML compliance program"""
    if state.regulatory.bsa_program_written:
        return ActionResult(success=False, message="BSA/AML program already in place. Update it annually.")

    cost = 0.015
    state.financial.retained_earnings -= cost
    state.regulatory.bsa_program_written = True
    state.stakeholders.regulator_standing = _clamp(
        state.stakeholders.regulator_standing + 8, 0, 100
    )

    return ActionResult(
        success=True,
        message=(
            f"Written BSA/AML program developed and adopted by board (${cost*1000:.0f}K). "
            "Pillar 1 of 4 required BSA pillars completed. "
            "Program covers Customer Identification Program (CIP) and "
            "Customer Due Diligence (CDD) requirements."
        ),
        law_note=(
            "31 U.S.C. § 5318(h) requires every bank to maintain an AML program. "
            "FinCEN Customer Due Diligence Rule (31 CFR § 1020.210) requires CIP, "
            "CDD, and Beneficial Ownership procedures (effective May 2018). "
            "Failure: civil penalties up to $25,000/day."
        )
    )


def _action_hire_bsa_officer(state: BankState) -> ActionResult:
    """Hire a dedicated BSA Compliance Officer"""
    if state.regulatory.bsa_officer_hired:
        return ActionResult(success=False, message="BSA Officer already on staff.")

    salary = 0.025  # $100K/year = $25K/quarter
    state.financial.retained_earnings -= salary
    state.financial.noninterest_expense += salary
    state.operations.compliance_staff += 1
    state.operations.employees += 1
    state.regulatory.bsa_officer_hired = True
    state.stakeholders.regulator_standing = _clamp(
        state.stakeholders.regulator_standing + 6, 0, 100
    )

    return ActionResult(
        success=True,
        message=(
            f"BSA Compliance Officer hired at ${salary*4*1000:.0f}K/year. "
            "Pillar 2 of 4 completed. "
            "BSA Officer will oversee SAR/CTR filings and coordinate with FinCEN."
        ),
        law_note=(
            "31 CFR § 1020.210 requires each bank to designate a BSA compliance officer "
            "responsible for day-to-day compliance. "
            "BSA officers should have direct access to the board of directors. "
            "Officer must be senior enough to effect change — typically VP level or above."
        )
    )


def _action_bsa_training(state: BankState) -> ActionResult:
    """Conduct BSA/AML employee training program"""
    cost = 0.005
    state.financial.retained_earnings -= cost
    state.regulatory.bsa_training_done = True
    state.stakeholders.regulator_standing = _clamp(
        state.stakeholders.regulator_standing + 4, 0, 100
    )
    state.stakeholders.employee_morale = _clamp(
        state.stakeholders.employee_morale + 2, 0, 100
    )

    return ActionResult(
        success=True,
        message=(
            f"Annual BSA/AML training completed for all {state.operations.employees} staff "
            f"(${cost*1000:.0f}K). Pillar 3 of 4 completed. "
            "Staff now knows how to identify suspicious activity and CTR obligations."
        ),
        law_note=(
            "31 U.S.C. § 5318(h)(1)(C) requires ongoing training. "
            "Training must cover: how to identify and report suspicious activity, "
            "currency transaction reporting for cash >$10,000 (CTR), "
            "and the prohibition on tipping off customers (31 U.S.C. § 5318(g)(2))."
        )
    )


def _action_bsa_audit(state: BankState) -> ActionResult:
    """Conduct independent BSA/AML audit (required annually)"""
    cost = 0.012
    state.financial.retained_earnings -= cost
    state.regulatory.bsa_audit_done = True
    state.regulatory.bsa_audit_last_turn = state.turn
    state.stakeholders.regulator_standing = _clamp(
        state.stakeholders.regulator_standing + 7, 0, 100
    )

    return ActionResult(
        success=True,
        message=(
            f"Independent BSA audit completed by external firm (${cost*1000:.0f}K). "
            "Pillar 4 of 4 completed — ALL 4 BSA PILLARS NOW SATISFIED. "
            "Audit found 2 minor process improvements; no significant findings."
        ),
        law_note=(
            "31 U.S.C. § 5318(h)(1)(D) requires independent testing of the AML program. "
            "Can be done by internal audit (if independent from BSA function) or "
            "external auditors. Must be conducted at least annually. "
            "Audit results must be reported to the board."
        )
    )


def _action_upgrade_aml_system(state: BankState) -> ActionResult:
    """Purchase and implement transaction monitoring software"""
    cost = 0.05
    state.financial.retained_earnings -= cost
    state.regulatory.aml_system_strength = min(100, state.regulatory.aml_system_strength + 30)
    state.stakeholders.regulator_standing = _clamp(
        state.stakeholders.regulator_standing + 5, 0, 100
    )

    return ActionResult(
        success=True,
        message=(
            f"AML transaction monitoring system upgraded (${cost*1000:.0f}K). "
            "System now automatically flags suspicious patterns, "
            "generates SAR candidates, and tracks CTR obligations."
        ),
        law_note=(
            "While specific software is not required by law, examiners expect "
            "monitoring systems commensurate with bank's risk profile. "
            "FinCEN guidance on 'effective AML programs' (FIN-2014-G001) "
            "includes technology-based monitoring as a key control."
        )
    )


# ────────────────────────────────────────────────────────────────────────────
#  GROWTH & OPERATIONAL ACTIONS
# ────────────────────────────────────────────────────────────────────────────

def _action_open_branch(state: BankState) -> ActionResult:
    """Apply for new branch license"""
    if state.regulatory.cra_rating == "Substantial Noncompliance":
        return ActionResult(
            success=False,
            message=(
                "Branch denied! CRA rating is 'Substantial Noncompliance.' "
                "Regulators will not approve expansion until CRA performance improves. "
                "(12 U.S.C. § 2903 — CRA performance considered in expansion applications)"
            )
        )

    if state.regulatory.pca_category != "Well Capitalized":
        return ActionResult(
            success=False,
            message=(
                "Branch denied! Bank must be Well Capitalized to open branches. "
                "(12 CFR § 6.4 — PCA restrictions on expansion)"
            )
        )

    cost = 0.25  # Build-out, furniture, equipment
    state.financial.retained_earnings -= cost
    state.financial.premises += 0.15
    state.operations.branches += 1
    state.operations.employees += 3
    state.financial.noninterest_expense += 0.015  # Additional quarterly overhead

    deposit_gain = 2.0 * state.economy_modifier
    state.financial.savings_deposits += deposit_gain
    state.financial.cash += deposit_gain

    state.stakeholders.public_trust = _clamp(state.stakeholders.public_trust + 6, 0, 100)
    state.regulatory.cra_score = _clamp(state.regulatory.cra_score + 5, 0, 100)

    return ActionResult(
        success=True,
        message=(
            f"New branch opened! Capital investment ${cost*1000:.0f}K. "
            f"Hired 3 branch employees. Expected to attract ${deposit_gain:.1f}M in new deposits. "
            f"Now operating {state.operations.branches} branches."
        ),
        law_note=(
            "National bank branch applications require OCC approval (12 U.S.C. § 36). "
            "State bank branches require state regulator approval. "
            "CRA performance considered in all expansion applications (12 U.S.C. § 2903). "
            "Community groups may protest expansion if CRA record is poor."
        )
    )


def _action_launch_mobile_banking(state: BankState) -> ActionResult:
    """Build and launch mobile banking app"""
    if state.operations.has_mobile_banking:
        return ActionResult(success=False, message="Mobile banking already deployed.")

    cost = 0.08
    state.financial.retained_earnings -= cost
    state.operations.has_mobile_banking = True
    state.operations.products.append("Mobile Banking App")

    deposit_gain = state.financial.total_deposits * 0.04
    state.financial.savings_deposits += deposit_gain
    state.financial.cash += deposit_gain
    state.stakeholders.public_trust = _clamp(state.stakeholders.public_trust + 8, 0, 100)

    return ActionResult(
        success=True,
        message=(
            f"Mobile banking app launched (${cost*1000:.0f}K development cost). "
            f"Attracted ${deposit_gain:.2f}M in digital deposits. "
            "Younger demographics now reachable. Employee productivity improved."
        ),
        law_note=(
            "Mobile banking subject to Gramm-Leach-Bliley privacy rules (15 U.S.C. § 6801). "
            "Electronic Fund Transfer Act (Reg E: 12 CFR Part 1005) governs mobile payments. "
            "OCC cybersecurity guidelines apply to mobile channel."
        )
    )


def _action_cra_initiative(state: BankState) -> ActionResult:
    """Launch Community Reinvestment Act initiative"""
    cost = 0.03
    state.financial.retained_earnings -= cost
    state.regulatory.lmi_loans_pct = min(40, state.regulatory.lmi_loans_pct + 5.0)
    state.regulatory.cra_score = _clamp(state.regulatory.cra_score + 10, 0, 100)
    state.stakeholders.public_trust = _clamp(state.stakeholders.public_trust + 10, 0, 100)
    state.stakeholders.regulator_standing = _clamp(
        state.stakeholders.regulator_standing + 6, 0, 100
    )

    return ActionResult(
        success=True,
        message=(
            f"CRA Initiative launched (${cost*1000:.0f}K investment). "
            "Partnering with local housing nonprofits, hosting financial literacy workshops, "
            "and committing $500K to affordable housing loans. "
            "CRA score significantly improved. Community loves it."
        ),
        law_note=(
            "CRA (12 U.S.C. § 2901) requires banks to meet the credit needs of their "
            "entire community, including LMI areas. Examiners assess: "
            "Lending (% of loans in LMI areas), "
            "Investment (community development investments), "
            "Service (branch accessibility, financial education). "
            "'Outstanding' CRA rating helps in all regulatory applications."
        )
    )


def _action_hire_compliance_staff(state: BankState) -> ActionResult:
    """Build out compliance department"""
    salary = 0.020  # $80K/year compliance analyst
    state.financial.retained_earnings -= salary
    state.financial.noninterest_expense += salary
    state.operations.compliance_staff += 1
    state.operations.employees += 1
    state.stakeholders.regulator_standing = _clamp(
        state.stakeholders.regulator_standing + 5, 0, 100
    )
    state.regulatory.camels_management = max(1, state.regulatory.camels_management - 1)

    return ActionResult(
        success=True,
        message=(
            f"Compliance analyst hired at ${salary*4*1000:.0f}K/year. "
            f"Compliance staff now: {state.operations.compliance_staff}. "
            "Management component of CAMELS rating improved."
        ),
        law_note=(
            "OCC expects compliance management systems (CMS) proportional to risk profile. "
            "CFPB examines CMS for banks over $10B (state partner exams below). "
            "Adequate staffing is a key exam finding area."
        )
    )


def _action_submit_call_report(state: BankState) -> ActionResult:
    """File quarterly Call Report (FFIEC 041) on time"""
    state.stakeholders.regulator_standing = _clamp(
        state.stakeholders.regulator_standing + 4, 0, 100
    )
    return ActionResult(
        success=True,
        message=(
            "Call Report (FFIEC 041) filed on time with the FDIC. "
            "All balance sheet, income, and regulatory ratio data submitted. "
            "Timely filing noted favorably by examiners."
        ),
        law_note=(
            "All FDIC-insured institutions must file quarterly Call Reports within "
            "30 days of quarter-end (12 U.S.C. § 1817(a)). "
            "Late filing triggers an MRA. "
            "Call Report data is publicly available on FDIC BankFind."
        )
    )


def _action_community_relations(state: BankState) -> ActionResult:
    """Host community events and build public relations"""
    cost = 0.008
    state.financial.retained_earnings -= cost
    state.stakeholders.public_trust = _clamp(state.stakeholders.public_trust + 8, 0, 100)
    state.regulatory.cra_score = _clamp(state.regulatory.cra_score + 2, 0, 100)

    return ActionResult(
        success=True,
        message=(
            f"Community engagement events hosted (${cost*1000:.0f}K). "
            "Financial literacy seminars, small business roundtables, and "
            "affordable mortgage workshops. Local press coverage was positive."
        ),
        law_note=(
            "CRA examiners credit community development services including "
            "financial literacy programs for LMI individuals (12 CFR § 25.21). "
            "Service component of CRA exam."
        )
    )


def _action_wealth_management(state: BankState) -> ActionResult:
    """Launch wealth management and trust services"""
    if state.financial.total_assets < 50.0:
        return ActionResult(
            success=False,
            message="Wealth management requires at least $50M in total assets to be viable."
        )

    if state.operations.has_wealth_management:
        return ActionResult(success=False, message="Wealth management already operating.")

    cost = 0.12
    state.financial.retained_earnings -= cost
    state.operations.has_wealth_management = True
    state.operations.products.append("Wealth Management & Trust Services")
    state.operations.employees += 2
    fee_income = state.financial.total_assets * 0.001  # ~0.1% AUM fees quarterly
    state.financial.noninterest_income += fee_income

    return ActionResult(
        success=True,
        message=(
            f"Wealth management division launched (${cost*1000:.0f}K). "
            f"Earning ${fee_income:.3f}M/quarter in AUM fees. "
            "Non-interest income stream diversifies revenue — "
            "less dependent on NIM compression from rate changes."
        ),
        law_note=(
            "Bank trust and investment management services regulated under OCC "
            "12 CFR Part 9. Investment advisers registration may be required (15 U.S.C. § 80b). "
            "Broker-dealer activities require FINRA registration (15 U.S.C. § 78o)."
        )
    )


def _action_strategic_review(state: BankState) -> ActionResult:
    """Conduct strategic planning session with board"""
    cost = 0.005
    state.financial.retained_earnings -= cost
    state.stakeholders.board_confidence = _clamp(
        state.stakeholders.board_confidence + 6, 0, 100
    )
    state.stakeholders.investor_satisfaction = _clamp(
        state.stakeholders.investor_satisfaction + 4, 0, 100
    )

    return ActionResult(
        success=True,
        message=(
            f"Strategic planning retreat held with board and senior management (${cost*1000:.0f}K). "
            "5-year plan updated with realistic growth targets. "
            "Board alignment improved. Investors received the plan positively."
        ),
        law_note=(
            "OCC expects banks to have documented strategic plans (12 CFR Part 30 App. A). "
            "Strategic risk is a key component of examination. "
            "Plans should address capital adequacy, growth, and risk appetite."
        )
    )


# ────────────────────────────────────────────────────────────────────────────
#  ACTION CATALOG
# ────────────────────────────────────────────────────────────────────────────

def build_action_catalog() -> List[CEOAction]:
    """Build the complete list of available CEO actions"""
    return [
        # ── LENDING ─────────────────────────────────────────────────────
        CEOAction(
            id="L1", category="Lending",
            name="Expand Commercial Lending",
            description="Hire a commercial banker; originate C&I and CRE loans.",
            cost_note="$25K/qtr salary; requires deposit funding",
            law_reference="12 CFR § 32 (lending limits); 12 U.S.C. § 375b (Reg O)",
            execute=_action_boost_commercial_lending,
        ),
        CEOAction(
            id="L2", category="Lending",
            name="Expand Mortgage Lending",
            description="Originate residential mortgages (1-4 family). Counts for CRA.",
            cost_note="No upfront cost; requires deposit funding",
            law_reference="Truth in Lending / Reg Z; HMDA",
            execute=_action_boost_mortgage_lending,
        ),
        CEOAction(
            id="L3", category="Lending",
            name="Expand Consumer Lending",
            description="Personal loans, auto loans, credit cards.",
            cost_note="$5K marketing; higher yield but more risk",
            law_reference="Reg Z (TILA); Reg B (ECOA); state usury laws",
            execute=_action_boost_consumer_lending,
        ),
        CEOAction(
            id="L4", category="Lending",
            name="Tighten Credit Standards",
            description="Raise underwriting requirements. Fewer loans, better quality.",
            cost_note="No cost — reduces NPL risk",
            law_reference="OCC Credit Risk Guidance; CAMELS 'A' component",
            execute=_action_tighten_credit,
        ),
        CEOAction(
            id="L5", category="Lending",
            name="Loosen Credit Standards",
            description="Approve borderline credits. More loans, higher NPL risk.",
            cost_note="No cost — increases CRA score, raises risk",
            law_reference="ECOA (non-discrimination); UDAP (no predatory lending)",
            execute=_action_loosen_credit,
        ),
        CEOAction(
            id="L6", category="Lending",
            name="Sell Mortgages to Secondary Market",
            description="Sell conforming mortgages to Fannie/Freddie. Earn gain-on-sale fee.",
            cost_note="Requires $1M+ mortgage portfolio",
            law_reference="Qualified Mortgage Rule (12 CFR § 1026.43); GSE guidelines",
            execute=_action_sell_mortgages,
            requires=lambda s: s.financial.mortgage_loans >= 1.0,
            requires_msg="Need at least $1M in mortgage loans.",
        ),

        # ── DEPOSITS / FUNDING ───────────────────────────────────────────
        CEOAction(
            id="D1", category="Deposits & Funding",
            name="Raise Deposit Rates",
            description="Offer higher rates to attract depositors. Grows deposits, compresses NIM.",
            cost_note="Increases interest expense",
            law_reference="Reg D (reserve requirements); Reg DD (Truth in Savings)",
            execute=_action_raise_deposit_rates,
        ),
        CEOAction(
            id="D2", category="Deposits & Funding",
            name="Launch CD Campaign",
            description="Market certificates of deposit for stable long-term funding.",
            cost_note="$8K marketing cost",
            law_reference="Truth in Savings Act; FDIC insurance ($250K/depositor limit)",
            execute=_action_cd_campaign,
        ),
        CEOAction(
            id="D3", category="Deposits & Funding",
            name="Join Federal Home Loan Bank",
            description="Become FHLB member for access to low-cost wholesale funding.",
            cost_note="$10K membership stock purchase",
            law_reference="FHLB Act (12 U.S.C. § 1421 et seq.)",
            execute=_action_join_fhlb,
            requires=lambda s: not s.operations.has_fhlb_membership,
            requires_msg="Already an FHLB member.",
        ),
        CEOAction(
            id="D4", category="Deposits & Funding",
            name="Draw FHLB Advance",
            description="Borrow from FHLB using mortgage loans as collateral.",
            cost_note="Requires FHLB membership and sufficient collateral",
            law_reference="FHLB Act; CAMELS 'L' liquidity assessment",
            execute=_action_fhlb_advance,
            requires=lambda s: s.operations.has_fhlb_membership,
            requires_msg="Must join FHLB first (D3).",
        ),

        # ── INVESTMENTS ──────────────────────────────────────────────────
        CEOAction(
            id="I1", category="Investments",
            name="Buy US Treasuries",
            description="Park excess cash in risk-free Treasuries. 0% capital charge.",
            cost_note="Uses excess cash; 0% risk weight",
            law_reference="Basel III (12 CFR § 3.32); 0% risk weight",
            execute=_action_buy_treasuries,
        ),
        CEOAction(
            id="I2", category="Investments",
            name="Buy Agency MBS",
            description="Agency mortgage-backed securities. Higher yield, 20% risk weight.",
            cost_note="Uses excess cash; watch interest rate risk",
            law_reference="Basel III (12 CFR § 3.32); Volcker Rule exception",
            execute=_action_buy_mbs,
        ),
        CEOAction(
            id="I3", category="Investments",
            name="Buy Municipal Bonds",
            description="Tax-exempt bonds. Lower pre-tax yield but tax savings boost ROE.",
            cost_note="Uses excess cash; 20% risk weight",
            law_reference="26 U.S.C. § 103 (tax exemption); CRA investment credit",
            execute=_action_buy_munis,
        ),

        # ── CAPITAL ──────────────────────────────────────────────────────
        CEOAction(
            id="C1", category="Capital",
            name="Raise Equity Capital",
            description="Issue new shares to investors. Boosts capital ratios.",
            cost_note="$3M raise — dilutes existing shareholders ~23%",
            law_reference="Change in Bank Control Act (12 U.S.C. § 1817(j))",
            execute=_action_raise_equity,
        ),
        CEOAction(
            id="C2", category="Capital",
            name="Pay Shareholder Dividend",
            description="Distribute earnings to investors. Requires adequate capital.",
            cost_note="Up to 30% of retained earnings; capital conservation buffer must be met",
            law_reference="12 U.S.C. § 60 (dividend restrictions); 12 CFR § 3.11 (buffer)",
            execute=_action_pay_dividend,
        ),
        CEOAction(
            id="C3", category="Capital",
            name="Issue Subordinated Debt",
            description="Long-term sub debt qualifies as Tier 2 capital. Requires $20M+ bank.",
            cost_note="$2M issuance — requires adequate bank size",
            law_reference="12 CFR § 3.20 (Tier 2 capital eligibility)",
            execute=_action_issue_subdebt,
        ),

        # ── BSA / COMPLIANCE ─────────────────────────────────────────────
        CEOAction(
            id="B1", category="BSA/AML Compliance",
            name="Write BSA/AML Program [Pillar 1]",
            description="Develop formal written AML program. REQUIRED by law.",
            cost_note="$15K — legal requirement, not optional",
            law_reference="31 U.S.C. § 5318(h); FinCEN CDD Rule",
            execute=_action_write_bsa_program,
            requires=lambda s: not s.regulatory.bsa_program_written,
            requires_msg="Already completed.",
        ),
        CEOAction(
            id="B2", category="BSA/AML Compliance",
            name="Hire BSA Officer [Pillar 2]",
            description="Designate BSA Compliance Officer. REQUIRED by regulation.",
            cost_note="$100K/year salary — legal requirement",
            law_reference="31 CFR § 1020.210; FinCEN rule",
            execute=_action_hire_bsa_officer,
            requires=lambda s: not s.regulatory.bsa_officer_hired,
            requires_msg="Already completed.",
        ),
        CEOAction(
            id="B3", category="BSA/AML Compliance",
            name="Conduct BSA Staff Training [Pillar 3]",
            description="Annual AML training for all employees. REQUIRED annually.",
            cost_note="$5K training materials and time",
            law_reference="31 U.S.C. § 5318(h)(1)(C)",
            execute=_action_bsa_training,
        ),
        CEOAction(
            id="B4", category="BSA/AML Compliance",
            name="Independent BSA Audit [Pillar 4]",
            description="External AML program audit. REQUIRED annually.",
            cost_note="$12K — required at least annually",
            law_reference="31 U.S.C. § 5318(h)(1)(D)",
            execute=_action_bsa_audit,
        ),
        CEOAction(
            id="B5", category="BSA/AML Compliance",
            name="Upgrade AML Monitoring System",
            description="Purchase transaction monitoring software to detect suspicious patterns.",
            cost_note="$50K — improves detection; reduces regulatory risk",
            law_reference="FinCEN guidance FIN-2014-G001",
            execute=_action_upgrade_aml_system,
        ),

        # ── GROWTH & OPERATIONS ──────────────────────────────────────────
        CEOAction(
            id="G1", category="Growth & Operations",
            name="Open New Branch",
            description="Apply for and open a new branch location. Requires Well Capitalized status.",
            cost_note="$250K build-out; requires good CRA rating + Well Capitalized",
            law_reference="12 U.S.C. § 36 (national bank branch); CRA (12 U.S.C. § 2903)",
            execute=_action_open_branch,
            requires=lambda s: (
                s.regulatory.pca_category == "Well Capitalized" and
                s.regulatory.cra_rating != "Substantial Noncompliance"
            ),
            requires_msg="Must be Well Capitalized with satisfactory CRA rating.",
        ),
        CEOAction(
            id="G2", category="Growth & Operations",
            name="Launch Mobile Banking",
            description="Build mobile app. Attracts deposits, modernizes bank.",
            cost_note="$80K one-time development cost",
            law_reference="GLBA Safeguards Rule; Reg E (Electronic Fund Transfers)",
            execute=_action_launch_mobile_banking,
            requires=lambda s: not s.operations.has_mobile_banking,
            requires_msg="Already deployed.",
        ),
        CEOAction(
            id="G3", category="Growth & Operations",
            name="CRA Community Initiative",
            description="Affordable housing programs, financial literacy, LMI lending push.",
            cost_note="$30K — significantly boosts CRA score and public trust",
            law_reference="CRA (12 U.S.C. § 2901); CRA exam: lending + investment + service",
            execute=_action_cra_initiative,
        ),
        CEOAction(
            id="G4", category="Growth & Operations",
            name="Hire Compliance Staff",
            description="Add dedicated compliance analyst to improve CAMELS 'M' rating.",
            cost_note="$80K/year salary",
            law_reference="OCC CMS expectations; CAMELS Management component",
            execute=_action_hire_compliance_staff,
        ),
        CEOAction(
            id="G5", category="Growth & Operations",
            name="File Quarterly Call Report",
            description="Submit FFIEC 041 Call Report on time. Improves regulator standing.",
            cost_note="No cost — legally required; improves relationship",
            law_reference="12 U.S.C. § 1817(a); FFIEC 041",
            execute=_action_submit_call_report,
        ),
        CEOAction(
            id="G6", category="Growth & Operations",
            name="Community Relations Campaign",
            description="Host events, financial literacy workshops, small business forums.",
            cost_note="$8K — CRA service credit + public trust boost",
            law_reference="CRA service component (12 CFR § 25.21)",
            execute=_action_community_relations,
        ),
        CEOAction(
            id="G7", category="Growth & Operations",
            name="Launch Wealth Management",
            description="Start trust and investment management services. Fee income diversification.",
            cost_note="$120K setup; requires $50M+ bank",
            law_reference="OCC 12 CFR Part 9 (trust); Investment Advisers Act",
            execute=_action_wealth_management,
            requires=lambda s: s.financial.total_assets >= 50.0,
            requires_msg="Requires at least $50M in total assets.",
        ),
        CEOAction(
            id="G8", category="Growth & Operations",
            name="Board Strategic Planning Session",
            description="Conduct strategic review with board. Boosts confidence and alignment.",
            cost_note="$5K facilitation cost",
            law_reference="12 CFR Part 30 App. A (strategic risk management)",
            execute=_action_strategic_review,
        ),
    ]
