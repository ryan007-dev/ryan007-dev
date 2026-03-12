"""
Bank CEO Game - Random Events System
=====================================
Realistic events drawn from actual US banking history and regulatory experience.

Events are triggered probabilistically each quarter and often present
the CEO with choices that have real tradeoffs — just like real banking.
"""

import random
from dataclasses import dataclass, field
from typing import List, Callable, Optional, Dict

from .state import BankState, CreditStandard


@dataclass
class EventChoice:
    """A choice the player can make in response to an event"""
    label: str
    description: str
    effect_fn: Callable[[BankState], str]  # Returns outcome message


@dataclass
class GameEvent:
    """A narrative event with multiple response options"""
    id: str
    title: str
    narrative: str
    law_reference: str  # Actual law/regulation involved
    choices: List[EventChoice]
    min_turn: int = 1           # Earliest this event can appear
    requires_loans: bool = False  # Only if bank has loans > $1M
    requires_deposits: bool = False  # Only if bank has deposits > $1M
    probability: float = 0.15  # Base probability per quarter


def _clamp(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, val))


# ────────────────────────────────────────────────────────────────────────────
#  EVENT DEFINITIONS
# ────────────────────────────────────────────────────────────────────────────

def build_event_catalog() -> List[GameEvent]:
    """Build and return the complete event catalog"""
    events = []

    # ── E01: Fed Rate Change ──────────────────────────────────────────────
    events.append(GameEvent(
        id="E01_fed_rate_change",
        title="Federal Reserve Adjusts Interest Rates",
        narrative=(
            "The Federal Open Market Committee (FOMC) has voted to change the "
            "federal funds target rate. This will ripple through your bank's "
            "net interest margin — affecting what you earn on loans and pay on deposits. "
            "Rate-sensitive assets and liabilities will reprice at different speeds "
            "depending on your balance sheet structure."
        ),
        law_reference="Federal Reserve Act, 12 U.S.C. § 225a (mandate for price stability)",
        choices=[
            EventChoice(
                label="Raise deposit rates proactively",
                description=(
                    "Get ahead of the market. Retain depositors but compress margin short-term. "
                    "Builds public trust."
                ),
                effect_fn=lambda s: _fed_rate_raise_deposits(s),
            ),
            EventChoice(
                label="Hold deposit rates steady",
                description=(
                    "Protect your net interest margin. Risk losing rate-sensitive depositors "
                    "to competitors."
                ),
                effect_fn=lambda s: _fed_rate_hold(s),
            ),
            EventChoice(
                label="Hedge with interest rate swap",
                description=(
                    "Pay a fixed rate, receive floating. Reduces NIM volatility. Costs fees. "
                    "Requires board approval."
                ),
                effect_fn=lambda s: _fed_rate_hedge(s),
            ),
        ],
        probability=0.20,
    ))

    # ── E02: Suspicious Transaction Alert ────────────────────────────────
    events.append(GameEvent(
        id="E02_suspicious_transaction",
        title="Suspicious Transaction Detected",
        narrative=(
            "Your teller has flagged a series of cash transactions just under $10,000 each "
            "(a known technique called 'structuring'). Over 3 days, the same customer deposited "
            "$9,500, $9,800, and $9,700 — totaling $29,000 in structured deposits. "
            "Under 31 U.S.C. § 5324, structuring to evade CTR requirements is a federal felony."
        ),
        law_reference=(
            "Bank Secrecy Act §5324 (structuring prohibition); "
            "31 CFR §1020.320 (SAR filing requirements for banks)"
        ),
        choices=[
            EventChoice(
                label="File a Suspicious Activity Report (SAR) immediately",
                description=(
                    "File FinCEN Form 111 within 30 days. Do NOT tell the customer "
                    "(tipping off is illegal per 31 U.S.C. § 5318(g)(2)). Correct legal response."
                ),
                effect_fn=lambda s: _file_sar(s),
            ),
            EventChoice(
                label="Ask the customer to explain the transactions",
                description=(
                    "WARNING: This may constitute illegal 'tipping off' under 31 U.S.C. § 5318(g)(2). "
                    "SAR confidentiality is strictly protected."
                ),
                effect_fn=lambda s: _tip_off_customer(s),
            ),
            EventChoice(
                label="Ignore it — amounts are below $10,000",
                description=(
                    "DANGEROUS: Deliberately ignoring structuring is itself a BSA violation. "
                    "Regulators look for patterns, not just individual transactions."
                ),
                effect_fn=lambda s: _ignore_structuring(s),
            ),
        ],
        min_turn=2,
        requires_deposits=True,
        probability=0.18,
    ))

    # ── E03: Large Depositor Withdrawal ──────────────────────────────────
    events.append(GameEvent(
        id="E03_large_withdrawal",
        title="Major Depositor Announces Withdrawal",
        narrative=(
            "A local manufacturing company — your largest commercial depositor with $3.2M in "
            "demand deposits — notifies you they are moving funds to a larger bank offering "
            "treasury management services you don't provide. They plan to withdraw within 30 days. "
            "This could create a liquidity stress event."
        ),
        law_reference=(
            "FDIC insurance limit: $250,000 per depositor (12 U.S.C. § 1821(a)(1)(E)); "
            "Liquidity management: 12 CFR § 30 Appendix D"
        ),
        choices=[
            EventChoice(
                label="Negotiate a retention package",
                description=(
                    "Offer a higher CD rate and fee waivers to retain the account. "
                    "Costs income but preserves liquidity."
                ),
                effect_fn=lambda s: _negotiate_retention(s),
            ),
            EventChoice(
                label="Access FHLB advance for liquidity",
                description=(
                    "Borrow from the Federal Home Loan Bank to cover the liquidity gap. "
                    "Requires FHLB membership and collateral."
                ),
                effect_fn=lambda s: _use_fhlb(s),
            ),
            EventChoice(
                label="Let them go — sell securities to cover",
                description=(
                    "Accept the withdrawal and liquidate investment securities. "
                    "May realize gains or losses depending on rates."
                ),
                effect_fn=lambda s: _sell_securities(s),
            ),
        ],
        min_turn=3,
        requires_deposits=True,
        probability=0.12,
    ))

    # ── E04: ECOA Discrimination Complaint ───────────────────────────────
    events.append(GameEvent(
        id="E04_ecoa_complaint",
        title="Fair Lending Complaint Filed with CFPB",
        narrative=(
            "The Consumer Financial Protection Bureau (CFPB) has notified you that "
            "a loan applicant filed a complaint alleging your bank denied their mortgage "
            "application based on their ZIP code — an area with a predominantly minority "
            "population. This implicates the Equal Credit Opportunity Act (ECOA) and the "
            "Fair Housing Act. The CFPB has requested your HMDA data and loan files."
        ),
        law_reference=(
            "Equal Credit Opportunity Act (15 U.S.C. § 1691 et seq.); "
            "Fair Housing Act (42 U.S.C. § 3605); "
            "Home Mortgage Disclosure Act (12 U.S.C. § 2801)"
        ),
        choices=[
            EventChoice(
                label="Conduct internal fair lending review immediately",
                description=(
                    "Hire a consultant to audit your HMDA data and underwriting decisions. "
                    "Self-identify any patterns before regulators do. Demonstrates good faith."
                ),
                effect_fn=lambda s: _fair_lending_review(s),
            ),
            EventChoice(
                label="Cooperate fully with CFPB investigation",
                description=(
                    "Provide all requested documents and data. Transparent cooperation "
                    "typically leads to better outcomes."
                ),
                effect_fn=lambda s: _cooperate_cfpb(s),
            ),
            EventChoice(
                label="Contest the complaint through legal counsel",
                description=(
                    "Fight it. If your underwriting was truly based on creditworthiness alone, "
                    "you may prevail — but legal costs and reputational risk are real."
                ),
                effect_fn=lambda s: _contest_ecoa(s),
            ),
        ],
        min_turn=4,
        requires_loans=True,
        probability=0.10,
    ))

    # ── E05: Data Breach / Cybersecurity Incident ─────────────────────────
    events.append(GameEvent(
        id="E05_data_breach",
        title="Cybersecurity Incident: Customer Data Exposed",
        narrative=(
            "Your IT department has discovered unauthorized access to your customer database. "
            "Approximately 2,400 customer records — including Social Security numbers and "
            "account numbers — may have been compromised. The Gramm-Leach-Bliley Act (GLBA) "
            "and the Interagency Guidelines require prompt notification and response."
        ),
        law_reference=(
            "Gramm-Leach-Bliley Act Safeguards Rule (15 U.S.C. § 6801); "
            "Interagency Guidelines on Information Security (12 CFR Part 30 App. B); "
            "OCC notification requirement: within 36 hours of determining a breach is significant"
        ),
        choices=[
            EventChoice(
                label="Notify regulators and affected customers immediately",
                description=(
                    "File notification with OCC/FDIC within 36 hours as required. "
                    "Notify customers. Offer credit monitoring. Correct approach, "
                    "builds trust despite the incident."
                ),
                effect_fn=lambda s: _notify_breach(s),
            ),
            EventChoice(
                label="Investigate quietly before notifying",
                description=(
                    "Spend 2 weeks confirming scope before alerting anyone. "
                    "WARNING: Regulators require notification within 36 hours of "
                    "determining incident significance. Delay may violate notification rules."
                ),
                effect_fn=lambda s: _delay_breach_notification(s),
            ),
            EventChoice(
                label="Hire a cybersecurity firm and overhaul systems",
                description=(
                    "Immediate investment in cybersecurity. Notify properly. "
                    "Costly but dramatically reduces future risk."
                ),
                effect_fn=lambda s: _cyber_overhaul(s),
            ),
        ],
        min_turn=2,
        probability=0.10,
    ))

    # ── E06: Opportunity — Economic Boom ─────────────────────────────────
    events.append(GameEvent(
        id="E06_economic_boom",
        title="Regional Economic Expansion",
        narrative=(
            "Your region is experiencing an economic boom driven by a major employer expanding "
            "operations. Unemployment has dropped to 3.2%, commercial real estate values are up "
            "18%, and loan demand is surging. This is a growth opportunity — but rapid growth "
            "carries risk if underwriting standards slip."
        ),
        law_reference=(
            "OCC Guidance on Sound Risk Management (OCC 2006-47); "
            "Concentrations of Credit: 12 CFR Part 30 Appendix A"
        ),
        choices=[
            EventChoice(
                label="Aggressively pursue loan growth",
                description=(
                    "Hire 3 loan officers, loosen standards slightly, capture market share. "
                    "High growth, higher risk."
                ),
                effect_fn=lambda s: _boom_aggressive(s),
            ),
            EventChoice(
                label="Grow prudently with strict underwriting",
                description=(
                    "Accept more loans but maintain standards. Slower growth, "
                    "better asset quality long-term."
                ),
                effect_fn=lambda s: _boom_prudent(s),
            ),
            EventChoice(
                label="Focus on deposit gathering while others chase loans",
                description=(
                    "Build the funding base now. When the boom ends, you'll have "
                    "liquidity while competitors struggle."
                ),
                effect_fn=lambda s: _boom_deposits(s),
            ),
        ],
        probability=0.15,
    ))

    # ── E07: Economic Recession ───────────────────────────────────────────
    events.append(GameEvent(
        id="E07_recession",
        title="Economic Recession Hits Your Market",
        narrative=(
            "The regional economy has entered recession. Unemployment has risen to 8.5%, "
            "commercial real estate values have dropped 15%, and several of your borrowers "
            "are calling to discuss payment difficulties. Non-performing loans will likely "
            "increase. Your loan loss reserve adequacy will be scrutinized in the next exam."
        ),
        law_reference=(
            "ASC 326 (CECL) - Current Expected Credit Loss standard requires forward-looking "
            "loss estimates; 12 CFR Part 30 App. A (guidance on loan loss reserves)"
        ),
        choices=[
            EventChoice(
                label="Increase loan loss reserves preemptively",
                description=(
                    "Boost the ALLL by $0.5M. Hurts earnings this quarter but "
                    "demonstrates prudent management. Regulators will approve."
                ),
                effect_fn=lambda s: _recession_increase_reserves(s),
            ),
            EventChoice(
                label="Implement proactive loan workout program",
                description=(
                    "Hire workout officers to restructure troubled loans. "
                    "Keeps borrowers afloat, avoids foreclosures, preserves asset quality."
                ),
                effect_fn=lambda s: _recession_workout(s),
            ),
            EventChoice(
                label="Tighten new loan standards dramatically",
                description=(
                    "Stop new loans to anything risky. Preserve capital. "
                    "CRA score may suffer if community needs aren't met."
                ),
                effect_fn=lambda s: _recession_tighten(s),
            ),
        ],
        probability=0.12,
    ))

    # ── E08: Board Conflict ───────────────────────────────────────────────
    events.append(GameEvent(
        id="E08_board_conflict",
        title="Board Member Challenges Your Strategy",
        narrative=(
            "At this quarter's board meeting, your Lead Independent Director raised concerns "
            "about the bank's growth trajectory, saying: 'We're growing faster than our "
            "infrastructure can support. I'm moving to increase board oversight of large credit "
            "decisions.' Two other directors signaled agreement. Under 12 CFR Part 30 App. A, "
            "boards are responsible for establishing risk appetite."
        ),
        law_reference=(
            "OCC Guidelines for Federal Savings Associations and National Banks: "
            "12 CFR Part 30 Appendix A (Board Responsibilities); "
            "Interagency Policy Statement on the Internal Audit Function (2003)"
        ),
        choices=[
            EventChoice(
                label="Welcome increased oversight — present a risk framework",
                description=(
                    "Prepare a formal Enterprise Risk Management (ERM) framework. "
                    "Shows leadership. Boosts board confidence."
                ),
                effect_fn=lambda s: _board_erm(s),
            ),
            EventChoice(
                label="Agree to slow growth to regain board confidence",
                description=(
                    "Commit to lower growth targets. Board happy, but growth slows."
                ),
                effect_fn=lambda s: _board_slow_growth(s),
            ),
            EventChoice(
                label="Stand firm on your strategy — defend your track record",
                description=(
                    "Present your metrics and argue the strategy is sound. "
                    "High risk: board conflict escalates if results disappoint."
                ),
                effect_fn=lambda s: _board_stand_firm(s),
            ),
        ],
        min_turn=4,
        probability=0.12,
    ))

    # ── E09: Competitor Bank Failure ──────────────────────────────────────
    events.append(GameEvent(
        id="E09_competitor_failure",
        title="Competitor Bank Placed in FDIC Receivership",
        narrative=(
            "First Community Bank of Springfield — your main competitor — has been closed "
            "by regulators and placed in FDIC receivership. The FDIC is seeking acquirers for "
            "their $45M deposit franchise. Former customers are looking for new banking relationships. "
            "This is a rare opportunity — but also a warning about your own practices."
        ),
        law_reference=(
            "FDIC receivership authority: 12 U.S.C. § 1821(c); "
            "Purchase & Assumption transactions: FDIC regulations"
        ),
        choices=[
            EventChoice(
                label="Bid for the failed bank's deposits (P&A transaction)",
                description=(
                    "Submit a bid to the FDIC to assume their deposits and some assets. "
                    "Could double your size. Requires capital strength."
                ),
                effect_fn=lambda s: _acquire_failed_bank(s),
            ),
            EventChoice(
                label="Market aggressively to displaced customers",
                description=(
                    "Run ads targeting former customers of the failed bank. "
                    "Quick deposit growth without acquisition risk."
                ),
                effect_fn=lambda s: _poach_customers(s),
            ),
            EventChoice(
                label="Use it as a learning moment — internal audit",
                description=(
                    "Commission an internal review to ensure your bank doesn't have "
                    "the same vulnerabilities. Costs time but is prudent."
                ),
                effect_fn=lambda s: _internal_audit_after_failure(s),
            ),
        ],
        min_turn=4,
        probability=0.08,
    ))

    # ── E10: Whistleblower Complaint ──────────────────────────────────────
    events.append(GameEvent(
        id="E10_whistleblower",
        title="Whistleblower Report Filed with Regulators",
        narrative=(
            "The OCC has informed you that an anonymous complaint was filed under the "
            "Financial Institutions Reform, Recovery and Enforcement Act (FIRREA) alleging "
            "that loan officers are approving loans outside your written credit policy and "
            "falsifying income documentation. The OCC is requesting loan files for review."
        ),
        law_reference=(
            "FIRREA whistleblower protections: 12 U.S.C. § 1831j; "
            "OCC examination authority: 12 U.S.C. § 481"
        ),
        choices=[
            EventChoice(
                label="Conduct immediate internal investigation",
                description=(
                    "Suspend the loan officers pending investigation. "
                    "Full cooperation with OCC. If true, self-report and remediate."
                ),
                effect_fn=lambda s: _whistleblower_investigate(s),
            ),
            EventChoice(
                label="Fully cooperate with OCC and provide all records",
                description=(
                    "Open your books to examiners immediately. "
                    "Transparency reduces penalty risk even if violations are found."
                ),
                effect_fn=lambda s: _whistleblower_cooperate(s),
            ),
            EventChoice(
                label="Defend the loan officers — claim complaint is false",
                description=(
                    "WARNING: Retaliation against whistleblowers violates 12 U.S.C. § 1831j. "
                    "If violations exist, concealment compounds the penalty."
                ),
                effect_fn=lambda s: _whistleblower_deny(s),
            ),
        ],
        min_turn=5,
        requires_loans=True,
        probability=0.08,
    ))

    # ── E11: Capital Raise Opportunity ────────────────────────────────────
    events.append(GameEvent(
        id="E11_capital_raise",
        title="Private Equity Investor Approaches the Bank",
        narrative=(
            "A regional private equity firm has expressed interest in investing $5M in "
            "new equity capital in your bank. This would boost your capital ratios significantly. "
            "However, any ownership of 10% or more of voting shares triggers Change in Bank "
            "Control Act notice requirements, and 25%+ triggers Bank Holding Company Act "
            "approval from the Federal Reserve."
        ),
        law_reference=(
            "Change in Bank Control Act: 12 U.S.C. § 1817(j); "
            "Bank Holding Company Act: 12 U.S.C. § 1841 et seq.; "
            "Federal Reserve Regulation Y: 12 CFR Part 225"
        ),
        choices=[
            EventChoice(
                label="Accept the investment — file required notices",
                description=(
                    "Raise $5M in new equity. File change in control notice with OCC. "
                    "Capital ratios improve dramatically."
                ),
                effect_fn=lambda s: _accept_pe_investment(s),
            ),
            EventChoice(
                label="Accept but negotiate below 10% stake",
                description=(
                    "Limit investor to <10% to avoid regulatory notices. "
                    "Raise $2M instead. Smaller but simpler."
                ),
                effect_fn=lambda s: _small_pe_investment(s),
            ),
            EventChoice(
                label="Decline — preserve ownership structure",
                description=(
                    "Turn down the offer. Maintain control. "
                    "Capital remains at current level."
                ),
                effect_fn=lambda s: _decline_pe(s),
            ),
        ],
        probability=0.10,
    ))

    # ── E12: Media Story ──────────────────────────────────────────────────
    events.append(GameEvent(
        id="E12_media_story",
        title="Local Newspaper Investigates Bank Practices",
        narrative=(
            "The Springfield Gazette is running a story questioning why your bank has "
            "approved fewer home mortgage loans in the Eastside neighborhood — an area with "
            "a predominantly minority population — compared to wealthier neighborhoods. "
            "The reporter is asking about your HMDA data, CRA examination results, and "
            "lending policies."
        ),
        law_reference=(
            "Home Mortgage Disclosure Act (HMDA): 12 U.S.C. § 2801; "
            "HMDA data is public record — Reg C (12 CFR Part 1003); "
            "CRA examination reports are public under 12 U.S.C. § 2906(b)"
        ),
        choices=[
            EventChoice(
                label="Engage transparently — invite the reporter for a meeting",
                description=(
                    "Explain your underwriting criteria and CRA initiatives. "
                    "Point to public CRA report. Demonstrate good faith."
                ),
                effect_fn=lambda s: _media_transparent(s),
            ),
            EventChoice(
                label="Issue a press release with your HMDA statistics",
                description=(
                    "Proactively publish your data. Let the facts speak. "
                    "May or may not help depending on the numbers."
                ),
                effect_fn=lambda s: _media_press_release(s),
            ),
            EventChoice(
                label="No comment — refer to legal counsel",
                description=(
                    "Stay silent. Legal advice is to say nothing. "
                    "Looks defensive in print."
                ),
                effect_fn=lambda s: _media_no_comment(s),
            ),
        ],
        min_turn=3,
        probability=0.10,
    ))

    # ── E13: SBA Program Opportunity ─────────────────────────────────────
    events.append(GameEvent(
        id="E13_sba_opportunity",
        title="Small Business Administration Partnership",
        narrative=(
            "The SBA has offered your bank the opportunity to become a Preferred Lender "
            "(PLP status) for SBA 7(a) small business loans. PLP lenders can approve SBA "
            "loans without prior SBA approval, speeding the process. SBA loans are 75-85% "
            "guaranteed, significantly reducing credit risk. This would also improve your "
            "CRA performance."
        ),
        law_reference=(
            "Small Business Act: 15 U.S.C. § 636(a) (SBA 7(a) program); "
            "SBA Preferred Lender Program: 13 CFR § 120.442; "
            "SBA loans count favorably in CRA examinations"
        ),
        choices=[
            EventChoice(
                label="Apply for SBA Preferred Lender status",
                description=(
                    "Hire an SBA specialist, train staff, apply for PLP status. "
                    "Initial cost of $0.08M. CRA score improves. Lower-risk loans."
                ),
                effect_fn=lambda s: _sba_preferred(s),
            ),
            EventChoice(
                label="Offer SBA loans as a standard lender (non-PLP)",
                description=(
                    "Submit SBA loans for approval through normal channels. "
                    "No upfront investment but slower turnaround time."
                ),
                effect_fn=lambda s: _sba_standard(s),
            ),
            EventChoice(
                label="Pass — focus on conventional lending",
                description=(
                    "SBA paperwork is complex. Stick to conventional loans for now."
                ),
                effect_fn=lambda s: _sba_decline(s),
            ),
        ],
        min_turn=3,
        probability=0.08,
    ))

    # ── E14: Interest Rate Environment Shift ─────────────────────────────
    events.append(GameEvent(
        id="E14_rate_environment",
        title="Inverted Yield Curve Squeezes Net Interest Margin",
        narrative=(
            "The Treasury yield curve has inverted — short-term rates are now higher than "
            "long-term rates. Banks that fund long-term loans with short-term deposits are "
            "seeing net interest margin compression. Your deposit costs are rising faster "
            "than your loan income because your loan book is mostly fixed-rate. This is "
            "classic interest rate risk (Sensitivity component of CAMELS)."
        ),
        law_reference=(
            "OCC Interest Rate Risk: 12 CFR § 3 (capital charge for rate risk); "
            "FFIEC Advisory on Interest Rate Risk Management (2010)"
        ),
        choices=[
            EventChoice(
                label="Shift to variable-rate loans going forward",
                description=(
                    "Require floating rates on new commercial loans. "
                    "New loans track the prime rate. NIM stabilizes over time."
                ),
                effect_fn=lambda s: _rate_shift_variable(s),
            ),
            EventChoice(
                label="Invest in shorter-duration securities",
                description=(
                    "Sell long-duration bonds and buy short-duration Treasuries. "
                    "Reduces interest rate risk. May realize losses if rates rose."
                ),
                effect_fn=lambda s: _rate_shift_shorter(s),
            ),
            EventChoice(
                label="Offer long-term CDs to lock in funding costs",
                description=(
                    "Issue 3-year CDs at today's rates. Fixes your cost of funds, "
                    "but rates are high — may be expensive if rates fall later."
                ),
                effect_fn=lambda s: _rate_lock_funding(s),
            ),
        ],
        probability=0.12,
    ))

    return events


# ────────────────────────────────────────────────────────────────────────────
#  EFFECT FUNCTIONS
# ────────────────────────────────────────────────────────────────────────────

def _fed_rate_raise_deposits(s: BankState) -> str:
    s.rates.deposit_rate_offered = min(s.rates.deposit_rate_offered + 0.25, 8.0)
    s.stakeholders.public_trust = _clamp(s.stakeholders.public_trust + 3, 0, 100)
    return ("You raised deposit rates 0.25%. Customers appreciate it. "
            "Deposit growth should improve. NIM will compress slightly this quarter.")


def _fed_rate_hold(s: BankState) -> str:
    deposits = s.financial.total_deposits
    outflow = deposits * 0.04 * random.uniform(0.5, 1.5)
    s.financial.savings_deposits = max(0, s.financial.savings_deposits - outflow * 0.6)
    s.financial.time_deposits = max(0, s.financial.time_deposits - outflow * 0.4)
    s.stakeholders.public_trust = _clamp(s.stakeholders.public_trust - 2, 0, 100)
    return (f"You held deposit rates. About ${outflow:.2f}M in rate-sensitive deposits "
            "moved to competitors. NIM protected for now.")


def _fed_rate_hedge(s: BankState) -> str:
    hedge_cost = 0.05
    s.financial.retained_earnings -= hedge_cost
    s.regulatory.camels_sensitivity = max(1, s.regulatory.camels_sensitivity - 1)
    return (f"You paid ${hedge_cost:.2f}M for interest rate protection. "
            "Interest rate risk (CAMELS 'S') improved. Board is impressed with sophistication.")


def _file_sar(s: BankState) -> str:
    s.regulatory.sars_filed_ytd += 1
    s.regulatory.bsa_program_written = True
    s.stakeholders.regulator_standing = _clamp(s.stakeholders.regulator_standing + 5, 0, 100)
    return ("SAR filed with FinCEN as required by 31 CFR §1020.320. "
            "Account flagged for enhanced monitoring. You did NOT notify the customer "
            "(as required by law). BSA compliance score improved.")


def _tip_off_customer(s: BankState) -> str:
    fine = 0.05 + random.uniform(0, 0.05)
    s.financial.retained_earnings -= fine
    s.stakeholders.regulator_standing = _clamp(s.stakeholders.regulator_standing - 25, 0, 100)
    s.regulatory.exam_findings.append("VIOLATION: Tipping off customer in SAR case (31 U.S.C. §5318(g)(2))")
    return (f"VIOLATION: You notified the customer — this is 'tipping off,' a federal crime "
            f"(31 U.S.C. §5318(g)(2)). FinCEN was alerted. Civil money penalty of ${fine:.2f}M imposed. "
            "Regulator standing severely damaged.")


def _ignore_structuring(s: BankState) -> str:
    fine = 0.10 + random.uniform(0, 0.10)
    s.financial.retained_earnings -= fine
    s.stakeholders.regulator_standing = _clamp(s.stakeholders.regulator_standing - 30, 0, 100)
    s.stakeholders.public_trust = _clamp(s.stakeholders.public_trust - 10, 0, 100)
    s.regulatory.enforcement_actions.append("BSA Consent Order: Failure to file SAR / structuring")
    return (f"Regulators discovered the structuring pattern during an exam. "
            f"Civil money penalty of ${fine:.2f}M. Consent Order issued. "
            "This BSA failure will appear in every future examination.")


def _negotiate_retention(s: BankState) -> str:
    cost = 0.03
    s.financial.retained_earnings -= cost
    s.financial.time_deposits += 2.0
    s.stakeholders.public_trust = _clamp(s.stakeholders.public_trust + 4, 0, 100)
    return (f"You negotiated a 3-year CD package. Retained $2M in deposits at cost of "
            f"${cost:.2f}M in rate concessions. Liquidity preserved.")


def _use_fhlb(s: BankState) -> str:
    if s.operations.has_fhlb_membership:
        s.financial.fhlb_advances += 3.0
        s.financial.cash += 3.0
        return ("Accessed $3M FHLB advance. Liquidity maintained. "
                "FHLB borrowings increase leverage slightly.")
    else:
        s.stakeholders.board_confidence = _clamp(s.stakeholders.board_confidence - 5, 0, 100)
        return ("You don't have FHLB membership yet — application takes 60-90 days. "
                "You had to sell securities instead. Apply for FHLB membership next quarter.")


def _sell_securities(s: BankState) -> str:
    can_sell = s.financial.us_treasuries + s.financial.agency_mbs
    sold = min(3.2, can_sell)
    gain_loss = sold * random.uniform(-0.05, 0.02)
    s.financial.us_treasuries = max(0, s.financial.us_treasuries - sold * 0.5)
    s.financial.agency_mbs = max(0, s.financial.agency_mbs - sold * 0.5)
    s.financial.cash += sold + gain_loss
    return (f"Sold ${sold:.1f}M in securities. "
            f"{'Realized gain' if gain_loss >= 0 else 'Realized loss'} of ${abs(gain_loss):.2f}M. "
            "Depositor departed without incident.")


def _fair_lending_review(s: BankState) -> str:
    cost = 0.04
    s.financial.retained_earnings -= cost
    s.stakeholders.regulator_standing = _clamp(s.stakeholders.regulator_standing + 8, 0, 100)
    s.regulatory.cra_score = _clamp(s.regulatory.cra_score + 5, 0, 100)
    return (f"Internal fair lending review cost ${cost:.2f}M. "
            "No systemic violations found. Updated underwriting guidelines. "
            "Regulator standing improved. CFPB closed investigation.")


def _cooperate_cfpb(s: BankState) -> str:
    s.stakeholders.regulator_standing = _clamp(s.stakeholders.regulator_standing + 3, 0, 100)
    return ("Full cooperation with CFPB. Investigation ongoing but your transparency "
            "was noted favorably. Outcome will depend on HMDA data analysis.")


def _contest_ecoa(s: BankState) -> str:
    legal_cost = 0.08
    s.financial.retained_earnings -= legal_cost
    if random.random() < 0.4:
        s.stakeholders.public_trust = _clamp(s.stakeholders.public_trust + 2, 0, 100)
        return (f"Legal fees of ${legal_cost:.2f}M. Case dismissed — your underwriting "
                "was found to be race-neutral. Reputation intact.")
    else:
        fine = 0.15
        s.financial.retained_earnings -= fine
        s.stakeholders.public_trust = _clamp(s.stakeholders.public_trust - 15, 0, 100)
        s.regulatory.enforcement_actions.append("ECOA / Fair Housing consent order")
        return (f"Legal fees ${legal_cost:.2f}M + CFPB settlement ${fine:.2f}M. "
                "Disparate impact found in lending patterns. Consent order issued. "
                "Fair lending remediation plan required.")


def _notify_breach(s: BankState) -> str:
    cost = 0.06
    s.financial.retained_earnings -= cost
    s.stakeholders.public_trust = _clamp(s.stakeholders.public_trust - 5, 0, 100)
    s.stakeholders.regulator_standing = _clamp(s.stakeholders.regulator_standing + 5, 0, 100)
    return (f"Notified OCC within 36 hours and sent customer letters. "
            f"Credit monitoring offered at cost of ${cost:.2f}M. "
            "Regulators commended your transparency. Trust dip short-term but recovers faster.")


def _delay_breach_notification(s: BankState) -> str:
    fine = 0.12
    s.financial.retained_earnings -= fine
    s.stakeholders.regulator_standing = _clamp(s.stakeholders.regulator_standing - 20, 0, 100)
    s.stakeholders.public_trust = _clamp(s.stakeholders.public_trust - 15, 0, 100)
    s.regulatory.exam_findings.append("MRIA: Delayed cybersecurity incident notification")
    return (f"Delay violated the 36-hour notification requirement. "
            f"OCC imposed ${fine:.2f}M penalty and issued MRIA. "
            "Media covered both the breach AND the cover-up delay.")


def _cyber_overhaul(s: BankState) -> str:
    cost = 0.15
    s.financial.retained_earnings -= cost
    s.stakeholders.public_trust = _clamp(s.stakeholders.public_trust - 3, 0, 100)
    s.stakeholders.regulator_standing = _clamp(s.stakeholders.regulator_standing + 8, 0, 100)
    s.stakeholders.board_confidence = _clamp(s.stakeholders.board_confidence + 5, 0, 100)
    return (f"${cost:.2f}M cybersecurity investment. Properly notified all parties. "
            "New systems are now best-in-class for community banks. "
            "Regulators impressed. Board confident in risk management.")


def _boom_aggressive(s: BankState) -> str:
    s.operations.loan_officers += 3
    s.operations.employees += 3
    s.operations.credit_standard = CreditStandard.LOOSE.value
    s.financial.noninterest_expense += 0.05  # hiring costs
    state_msg = "Hired 3 loan officers, loosened standards. "
    state_msg += "Loan growth will accelerate. Watch NPL ratio carefully next recession."
    return state_msg


def _boom_prudent(s: BankState) -> str:
    s.operations.loan_officers += 1
    s.operations.employees += 1
    s.stakeholders.regulator_standing = _clamp(s.stakeholders.regulator_standing + 3, 0, 100)
    return ("Hired 1 loan officer, maintained strict standards. "
            "Moderate loan growth. Regulators will note your disciplined approach.")


def _boom_deposits(s: BankState) -> str:
    deposit_gain = s.financial.total_deposits * 0.10
    s.financial.savings_deposits += deposit_gain
    s.financial.cash += deposit_gain
    return (f"Focused on deposit gathering. Added ${deposit_gain:.2f}M in savings deposits. "
            "Strong liquidity position for when the cycle turns.")


def _recession_increase_reserves(s: BankState) -> str:
    increase = 0.50
    s.financial.loan_loss_reserve += increase
    s.financial.provision_for_loan_losses += increase
    s.financial.retained_earnings -= increase
    s.stakeholders.regulator_standing = _clamp(s.stakeholders.regulator_standing + 5, 0, 100)
    return (f"Increased ALLL by ${increase:.2f}M. Earnings hit this quarter, "
            "but CAMELS 'A' rating improved. Regulators will view this favorably.")


def _recession_workout(s: BankState) -> str:
    cost = 0.08
    s.financial.retained_earnings -= cost
    s.financial.nonperforming_loans = max(0, s.financial.nonperforming_loans - 0.5)
    s.stakeholders.public_trust = _clamp(s.stakeholders.public_trust + 5, 0, 100)
    return (f"Loan workout program cost ${cost:.2f}M. Reduced NPLs by $0.5M. "
            "Community sees you as a partner, not just a lender. CRA score improves.")


def _recession_tighten(s: BankState) -> str:
    s.operations.credit_standard = CreditStandard.STRICT.value
    s.regulatory.cra_score = max(0, s.regulatory.cra_score - 5)
    return ("Tightened standards dramatically. New loans will be much safer. "
            "CRA score dipped — community groups noted reduced lending to LMI areas.")


def _board_erm(s: BankState) -> str:
    cost = 0.03
    s.financial.retained_earnings -= cost
    s.stakeholders.board_confidence = _clamp(s.stakeholders.board_confidence + 15, 0, 100)
    s.stakeholders.regulator_standing = _clamp(s.stakeholders.regulator_standing + 5, 0, 100)
    return (f"Enterprise Risk Management framework implemented at ${cost:.2f}M. "
            "Board fully satisfied. OCC will note strong governance in next exam.")


def _board_slow_growth(s: BankState) -> str:
    s.stakeholders.board_confidence = _clamp(s.stakeholders.board_confidence + 8, 0, 100)
    return ("Committed to lower growth targets. Board tension resolved. "
            "Asset growth will be slower this year.")


def _board_stand_firm(s: BankState) -> str:
    if s.regulatory.roa >= 1.0:
        s.stakeholders.board_confidence = _clamp(s.stakeholders.board_confidence + 3, 0, 100)
        return ("Your numbers backed up your strategy. Board satisfied for now. "
                "Keep delivering results.")
    else:
        s.stakeholders.board_confidence = _clamp(s.stakeholders.board_confidence - 12, 0, 100)
        return ("Board wasn't convinced. Without strong financials to back you up, "
                "your defense fell flat. Board confidence dropped significantly.")


def _acquire_failed_bank(s: BankState) -> str:
    if s.regulatory.pca_category == "Well Capitalized" and s.financial.total_equity >= 15.0:
        deposit_gain = 45.0 * 0.7  # Assume you win 70% of deposits
        loan_gain = 20.0
        s.financial.savings_deposits += deposit_gain * 0.5
        s.financial.time_deposits += deposit_gain * 0.5
        s.financial.cash += deposit_gain
        s.financial.commercial_loans += loan_gain
        s.financial.loan_loss_reserve += loan_gain * 0.05  # Acquired loans need reserves
        s.stakeholders.board_confidence = _clamp(s.stakeholders.board_confidence + 10, 0, 100)
        return (f"FDIC P&A transaction approved! Assumed ${deposit_gain:.1f}M in deposits "
                f"and ${loan_gain:.1f}M in loans. Bank grew substantially. "
                "Integration will take 2-3 quarters.")
    else:
        return ("Bid rejected by FDIC — insufficient capital or not Well Capitalized. "
                "You must be Well Capitalized to participate in P&A transactions.")


def _poach_customers(s: BankState) -> str:
    cost = 0.05
    s.financial.retained_earnings -= cost
    deposit_gain = random.uniform(2.0, 6.0)
    s.financial.savings_deposits += deposit_gain
    s.financial.cash += deposit_gain
    s.stakeholders.public_trust = _clamp(s.stakeholders.public_trust + 5, 0, 100)
    return (f"Marketing campaign cost ${cost:.2f}M. Attracted ${deposit_gain:.1f}M "
            "in deposits from displaced customers. Community goodwill increased.")


def _internal_audit_after_failure(s: BankState) -> str:
    cost = 0.02
    s.financial.retained_earnings -= cost
    s.stakeholders.regulator_standing = _clamp(s.stakeholders.regulator_standing + 8, 0, 100)
    s.stakeholders.board_confidence = _clamp(s.stakeholders.board_confidence + 5, 0, 100)
    return (f"Internal audit (${cost:.2f}M) identified 3 process improvements. "
            "Regulators saw your proactive review — CAMELS 'M' rating will improve.")


def _whistleblower_investigate(s: BankState) -> str:
    if random.random() < 0.5:
        fine = 0.08
        s.financial.retained_earnings -= fine
        s.operations.loan_officers -= 1
        s.stakeholders.regulator_standing = _clamp(s.stakeholders.regulator_standing - 5, 0, 100)
        return (f"Investigation confirmed violations. Two loan officers terminated. "
                f"Self-reported to OCC. ${fine:.2f}M remediation cost. "
                "Self-reporting reduced penalty by 60%.")
    else:
        s.stakeholders.regulator_standing = _clamp(s.stakeholders.regulator_standing + 5, 0, 100)
        return ("Investigation found no violations — complaint was unfounded. "
                "Your loan files showed proper documentation. OCC satisfied.")


def _whistleblower_cooperate(s: BankState) -> str:
    s.stakeholders.regulator_standing = _clamp(s.stakeholders.regulator_standing + 8, 0, 100)
    return ("Full cooperation appreciated by OCC. "
            "If violations exist, they'll be found — but cooperation mitigates penalties.")


def _whistleblower_deny(s: BankState) -> str:
    fine = 0.20
    s.financial.retained_earnings -= fine
    s.stakeholders.regulator_standing = _clamp(s.stakeholders.regulator_standing - 30, 0, 100)
    s.stakeholders.board_confidence = _clamp(s.stakeholders.board_confidence - 20, 0, 100)
    s.regulatory.enforcement_actions.append("FIRREA violation: Obstruction of examination")
    return (f"OCC found violations and discovered you discouraged witnesses. "
            f"FIRREA obstruction charge. ${fine:.2f}M penalty. "
            "OCC examining all loan files. Board emergency meeting called.")


def _accept_pe_investment(s: BankState) -> str:
    investment = 5.0
    s.financial.common_stock += investment
    s.financial.cash += investment
    s.stakeholders.investor_satisfaction = _clamp(s.stakeholders.investor_satisfaction + 10, 0, 100)
    return (f"${investment:.1f}M equity investment accepted. OCC Change in Control "
            "notice filed per 12 U.S.C. §1817(j). Capital ratios significantly improved. "
            "New investor joins board.")


def _small_pe_investment(s: BankState) -> str:
    investment = 2.0
    s.financial.common_stock += investment
    s.financial.cash += investment
    return (f"${investment:.1f}M equity at <10% stake — no regulatory notice required. "
            "Simpler transaction. Capital improved moderately.")


def _decline_pe(s: BankState) -> str:
    return ("Declined the investment. Ownership structure preserved. "
            "Capital ratios unchanged. Growth must come from retained earnings.")


def _media_transparent(s: BankState) -> str:
    s.stakeholders.public_trust = _clamp(s.stakeholders.public_trust + 8, 0, 100)
    s.regulatory.cra_score = _clamp(s.regulatory.cra_score + 3, 0, 100)
    return ("Positive story ran: 'Bank CEO meets with community, explains lending decisions.' "
            "Public trust improved. CRA examiner will note community engagement.")


def _media_press_release(s: BankState) -> str:
    if s.regulatory.lmi_loans_pct >= 20:
        s.stakeholders.public_trust = _clamp(s.stakeholders.public_trust + 5, 0, 100)
        return ("HMDA data showed strong LMI lending. Story was favorable. Trust improved.")
    else:
        s.stakeholders.public_trust = _clamp(s.stakeholders.public_trust - 8, 0, 100)
        return ("HMDA data confirmed below-average LMI lending. Story was damaging. "
                "Community groups organizing response. CRA examination may accelerate.")


def _media_no_comment(s: BankState) -> str:
    s.stakeholders.public_trust = _clamp(s.stakeholders.public_trust - 10, 0, 100)
    return ("'Bank refuses to comment' headline ran. Worst outcome. "
            "Community groups have formally complained to your regulator.")


def _sba_preferred(s: BankState) -> str:
    cost = 0.08
    s.financial.retained_earnings -= cost
    s.operations.has_sba_lending = True
    s.operations.products.append("SBA 7(a) & 504 Loans")
    s.regulatory.cra_score = _clamp(s.regulatory.cra_score + 8, 0, 100)
    s.stakeholders.public_trust = _clamp(s.stakeholders.public_trust + 5, 0, 100)
    return (f"SBA Preferred Lender status approved! Initial investment ${cost:.2f}M. "
            "SBA loans count strongly in CRA exams. Small business community excited. "
            "SBA guarantee reduces credit risk on these loans to near zero.")


def _sba_standard(s: BankState) -> str:
    s.operations.has_sba_lending = True
    s.regulatory.cra_score = _clamp(s.regulatory.cra_score + 3, 0, 100)
    return ("Standard SBA lender approved. Longer approval times but "
            "CRA benefit still counts. Low-cost entry into SBA market.")


def _sba_decline(s: BankState) -> str:
    return ("Declined SBA partnership. Loan portfolio will remain conventional. "
            "Missed a CRA opportunity.")


def _rate_shift_variable(s: BankState) -> str:
    s.regulatory.camels_sensitivity = max(1, s.regulatory.camels_sensitivity - 1)
    return ("New commercial loans will now use floating rates tied to prime. "
            "Interest rate risk (CAMELS 'S') improving. "
            "NIM will be more stable as rates move.")


def _rate_shift_shorter(s: BankState) -> str:
    loss = s.financial.agency_mbs * 0.02
    moved = min(s.financial.agency_mbs, 2.0)
    s.financial.agency_mbs = max(0, s.financial.agency_mbs - moved)
    s.financial.us_treasuries += moved
    s.financial.retained_earnings -= loss
    return (f"Repositioned ${moved:.1f}M from MBS to short Treasuries. "
            f"Realized ${loss:.2f}M loss (rates were up). "
            "But interest rate risk substantially reduced.")


def _rate_lock_funding(s: BankState) -> str:
    new_cds = 3.0
    s.financial.time_deposits += new_cds
    s.financial.cash += new_cds
    s.rates.deposit_rate_offered = min(s.rates.deposit_rate_offered + 0.10, 8.0)
    return (f"Issued ${new_cds:.1f}M in 3-year CDs at current rates. "
            "Funding cost locked in. If rates fall, you locked in low cost. "
            "If rates stay high, you're protected.")


# ────────────────────────────────────────────────────────────────────────────
#  EVENT MANAGER
# ────────────────────────────────────────────────────────────────────────────

class EventManager:
    """Manages random event selection and execution"""

    def __init__(self):
        self.catalog = build_event_catalog()
        self.recent_events: List[str] = []  # Avoid repeating same event

    def get_quarterly_event(self, state: BankState) -> Optional[GameEvent]:
        """
        Select a random event for this quarter, if any.
        Events have prerequisites and probability filters.
        """
        eligible = []
        for event in self.catalog:
            # Check turn minimum
            if state.turn < event.min_turn:
                continue
            # Check loan requirement
            if event.requires_loans and state.financial.loans_gross < 1.0:
                continue
            # Check deposit requirement
            if event.requires_deposits and state.financial.total_deposits < 1.0:
                continue
            # Avoid same event back-to-back
            if event.id in self.recent_events[-3:]:
                continue
            eligible.append(event)

        if not eligible:
            return None

        # Economic conditions affect probability weights
        weights = []
        for event in eligible:
            prob = event.probability
            if state.economy_label == "Recession" and event.id in ("E07_recession",):
                prob *= 3.0
            elif state.economy_label == "Boom" and event.id in ("E06_economic_boom",):
                prob *= 2.5
            weights.append(prob)

        # Roll for each event
        chosen = None
        for event, prob in zip(eligible, weights):
            if random.random() < prob:
                chosen = event
                break

        if chosen:
            self.recent_events.append(chosen.id)
            if len(self.recent_events) > 10:
                self.recent_events = self.recent_events[-10:]

        return chosen
