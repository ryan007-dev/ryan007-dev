"""
Bank CEO Game - Display / UI
==============================
ASCII dashboard and all terminal output functions.
No external dependencies — uses only Python's built-in terminal capabilities.
"""

from .state import BankState, PCACategory
from .actions import CEOAction
from typing import List


W = 78  # Terminal width


def _bar(value: float, max_val: float, width: int = 20) -> str:
    """ASCII progress bar"""
    filled = int(min(1.0, value / max_val) * width)
    empty = width - filled
    return f"[{'#' * filled}{'.' * empty}]"


def _pct_bar(value: float, width: int = 20) -> str:
    return _bar(value, 100.0, width)


def _fmt_m(value: float) -> str:
    """Format a dollar value in millions"""
    if abs(value) >= 1000:
        return f"${value/1000:.1f}B"
    elif abs(value) >= 0.001:
        return f"${value:.2f}M"
    return f"${value*1000:.0f}K"


def _pad(text: str, width: int) -> str:
    """Pad text to width"""
    return text.ljust(width)[:width]


def print_separator(char: str = "─", label: str = "") -> None:
    if label:
        side = (W - len(label) - 2) // 2
        print(f"{'─' * side} {label} {'─' * side}")
    else:
        print(char * W)


def print_banner() -> None:
    """Print game title banner"""
    print("╔" + "═" * (W - 2) + "╗")
    print("║" + " " * (W - 2) + "║")
    title = "BANK CEO"
    subtitle = "A Realistic US Banking Simulation"
    subtitle2 = "Navigate the Fed, the Board, and the Public — or Fail."
    print("║" + title.center(W - 2) + "║")
    print("║" + subtitle.center(W - 2) + "║")
    print("║" + subtitle2.center(W - 2) + "║")
    print("║" + " " * (W - 2) + "║")
    print("╚" + "═" * (W - 2) + "╝")
    print()


def print_dashboard(state: BankState) -> None:
    """Print the main CEO dashboard"""
    s = state
    f = s.financial
    reg = s.regulatory
    ops = s.operations
    st = s.stakeholders

    print()
    print("╔" + "═" * (W - 2) + "╗")
    bank_line = f"  {s.bank_name}  |  CEO: {s.ceo_name}  |  {s.quarter_label}"
    print("║" + bank_line.center(W - 2) + "║")
    charter_line = f"  {s.charter_type}  |  {s.city}, {s.state_loc}"
    print("║" + charter_line.center(W - 2) + "║")
    difficulty_line = f"  Difficulty: {s.difficulty.upper()}  |  Turn {s.turn}/{s.turns_limit}"
    print("║" + difficulty_line.center(W - 2) + "║")
    print("╠" + "═" * (W - 2) + "╣")

    # ── Balance Sheet ────────────────────────────────────────────────────
    print("║  BALANCE SHEET" + " " * (W - 17) + "║")
    print("║" + "─" * (W - 2) + "║")
    _print_two_col(f"  Total Assets:    {_fmt_m(f.total_assets):>10}",
                   f"  Total Deposits:  {_fmt_m(f.total_deposits):>10}")
    _print_two_col(f"  Gross Loans:     {_fmt_m(f.loans_gross):>10}",
                   f"  Borrowings:      {_fmt_m(f.fhlb_advances):>10}")
    _print_two_col(f"    Consumer:       {_fmt_m(f.consumer_loans):>10}",
                   f"    Demand Dep.:   {_fmt_m(f.demand_deposits):>10}")
    _print_two_col(f"    Commercial:     {_fmt_m(f.commercial_loans):>10}",
                   f"    Savings Dep.:  {_fmt_m(f.savings_deposits):>10}")
    _print_two_col(f"    Mortgage:       {_fmt_m(f.mortgage_loans):>10}",
                   f"    Time Dep. (CDs):{_fmt_m(f.time_deposits):>10}")
    _print_two_col(f"  Loan Loss Reserve:{_fmt_m(f.loan_loss_reserve):>10}",
                   f"  Sub Debt:        {_fmt_m(f.subordinated_debt):>10}")
    _print_two_col(f"  Securities:      {_fmt_m(f.securities):>10}",
                   f"  Total Equity:    {_fmt_m(f.total_equity):>10}")
    _print_two_col(f"  Cash & Reserves: {_fmt_m(f.cash):>10}",
                   f"  Retained Earnings:{_fmt_m(f.retained_earnings):>10}")

    # ── Capital Ratios ────────────────────────────────────────────────────
    print("╠" + "═" * (W - 2) + "╣")
    print("║  CAPITAL ADEQUACY (Basel III / 12 CFR Part 3)" + " " * (W - 48) + "║")
    print("║" + "─" * (W - 2) + "║")

    cet1_display = f"{min(reg.cet1_ratio, 999.0):.1f}%" if reg.cet1_ratio < 999 else "N/A*"
    total_cap_display = f"{min(reg.total_capital_ratio, 999.0):.1f}%" if reg.total_capital_ratio < 999 else "N/A*"
    lev_display = f"{min(reg.tier1_leverage, 999.0):.1f}%" if reg.tier1_leverage < 999 else "N/A*"

    line1 = (f"  CET1: {cet1_display:>6} (min 4.5%/wc 6.5%)    "
             f"Total Capital: {total_cap_display:>6} (min 8%/wc 10%)")
    print("║" + line1[:W - 2].ljust(W - 2) + "║")
    line2 = (f"  Leverage: {lev_display:>6} (min 4.0%/wc 5.0%)    "
             f"PCA Status: {reg.pca_category}")
    print("║" + line2[:W - 2].ljust(W - 2) + "║")

    # PCA warning
    if reg.pca_category != PCACategory.WELL_CAPITALIZED.value:
        warn = f"  *** WARNING: {reg.pca_category} — Regulatory action required ***"
        print("║" + warn[:W - 2].ljust(W - 2) + "║")

    # ── Performance Ratios ────────────────────────────────────────────────
    print("╠" + "═" * (W - 2) + "╣")
    print("║  PERFORMANCE METRICS" + " " * (W - 23) + "║")
    print("║" + "─" * (W - 2) + "║")
    eff = min(reg.efficiency_ratio, 999.9)
    nim_line = f"  NIM: {reg.nim:.2f}% (target 3-4%)     ROA: {reg.roa:.2f}% (target >1%)"
    roa_line = f"  Eff.Ratio: {eff:.1f}% (target <60%)  ROE: {reg.roe:.2f}% (target >10%)"
    npl_line = f"  NPL Ratio: {reg.npl_ratio:.2f}% (target <1%)   LDR: {reg.loan_to_deposit:.1f}% (target <80%)"
    print("║" + nim_line[:W - 2].ljust(W - 2) + "║")
    print("║" + roa_line[:W - 2].ljust(W - 2) + "║")
    print("║" + npl_line[:W - 2].ljust(W - 2) + "║")

    # ── CAMELS + Regulatory ────────────────────────────────────────────────
    print("╠" + "═" * (W - 2) + "╣")
    print("║  CAMELS RATING & REGULATORY STATUS" + " " * (W - 37) + "║")
    print("║" + "─" * (W - 2) + "║")

    camels_labels = {1: "Strong", 2: "Satisfactory", 3: "Fair", 4: "Deficient", 5: "Critical"}
    composite_label = camels_labels.get(reg.camels_composite, "?")
    _print_two_col(
        f"  CAMELS Composite:  {reg.camels_composite}/5 ({composite_label})",
        f"  FDIC Risk Category: {reg.fdic_risk_category}"
    )
    camels_detail = (
        f"  C:{reg.camels_capital} A:{reg.camels_assets} M:{reg.camels_management} "
        f"E:{reg.camels_earnings} L:{reg.camels_liquidity} S:{reg.camels_sensitivity}"
    )
    _print_two_col(camels_detail, f"  FDIC Premium: {reg.fdic_annual_premium_rate:.1f} bps/yr")
    _print_two_col(
        f"  CRA Rating: {reg.cra_rating}",
        f"  BSA Pillars Complete: {reg.bsa_pillars_complete}/4"
    )

    bsa_status = []
    bsa_status.append("Written:" + ("Y" if reg.bsa_program_written else "N"))
    bsa_status.append("Officer:" + ("Y" if reg.bsa_officer_hired else "N"))
    bsa_status.append("Training:" + ("Y" if reg.bsa_training_done else "N"))
    bsa_status.append("Audit:" + ("Y" if reg.bsa_audit_done else "N"))

    exam_due = f"Next Exam: Q{((reg.exam_due_turn-1)%4)+1} {s.year + (reg.exam_due_turn-1)//4}"
    _print_two_col(
        "  BSA: [" + " | ".join(bsa_status) + "]",
        f"  {exam_due}"
    )

    if reg.enforcement_actions:
        ea_line = f"  ENFORCEMENT ACTIONS: {len(reg.enforcement_actions)} active"
        print("║" + ea_line.ljust(W - 2) + "║")

    # ── Stakeholders ──────────────────────────────────────────────────────
    print("╠" + "═" * (W - 2) + "╣")
    print("║  STAKEHOLDERS" + " " * (W - 16) + "║")
    print("║" + "─" * (W - 2) + "║")
    _print_two_col(
        f"  Board Confidence:  {st.board_confidence:.0f}% {_pct_bar(st.board_confidence, 14)}",
        f"  Public Trust:   {st.public_trust:.0f}% {_pct_bar(st.public_trust, 14)}"
    )
    _print_two_col(
        f"  Regulator Stand.:  {st.regulator_standing:.0f}% {_pct_bar(st.regulator_standing, 14)}",
        f"  Employee Morale:{st.employee_morale:.0f}% {_pct_bar(st.employee_morale, 14)}"
    )

    # ── Operations ──────────────────────────────────────────────────────────
    print("╠" + "═" * (W - 2) + "╣")
    print("║  OPERATIONS" + " " * (W - 14) + "║")
    print("║" + "─" * (W - 2) + "║")
    _print_two_col(
        f"  Employees: {ops.employees} | Compliance: {ops.compliance_staff} | Loan Officers: {ops.loan_officers}",
        f"  Branches: {ops.branches} | Credit Std: {ops.credit_standard}"
    )

    products = ", ".join(ops.products[:4])
    if len(ops.products) > 4:
        products += f" (+{len(ops.products)-4} more)"
    print("║  Products: " + products[:W - 14].ljust(W - 14) + "║")

    eco_line = f"  Economy: {s.economy_label}  |  Fed Funds Rate: {s.rates.fed_funds_rate:.2f}%  |  Actions Left: {s.actions_remaining}/{s.actions_per_turn}"
    print("║" + eco_line[:W - 2].ljust(W - 2) + "║")

    # ── Win Progress ──────────────────────────────────────────────────────────
    print("╠" + "═" * (W - 2) + "╣")
    asset_pct = min(100, f.total_assets / s.win_asset_target * 100)
    turns_left = max(0, s.turns_limit - s.turn)
    goal_line = (
        f"  WIN GOAL: {_fmt_m(f.total_assets)} / {_fmt_m(s.win_asset_target)}  "
        f"{_bar(f.total_assets, s.win_asset_target, 20)}  "
        f"{asset_pct:.0f}%  |  {turns_left} turns remaining"
    )
    print("║" + goal_line[:W - 2].ljust(W - 2) + "║")
    print("╚" + "═" * (W - 2) + "╝")
    print()


def _print_two_col(left: str, right: str) -> None:
    """Print two columns in the dashboard"""
    col = (W - 2) // 2
    l = left[:col].ljust(col)
    r = right[:col].ljust(col)
    line = l + r
    print("║" + line[:W - 2].ljust(W - 2) + "║")


def print_action_menu(actions_by_category: dict, state: BankState) -> None:
    """Print numbered action menu grouped by category"""
    print()
    print_separator("═", "AVAILABLE ACTIONS")
    print(f"Actions remaining this quarter: {state.actions_remaining}")
    print()

    idx = 1
    action_map = {}

    for category, actions in actions_by_category.items():
        print(f"── {category} ──")
        for action in actions:
            print(f"  {idx:2d}. [{action.id}] {action.name}")
            print(f"       {action.description[:60]}")
            print(f"       Cost: {action.cost_note[:60]}")
            action_map[str(idx)] = action.id
            idx += 1
        print()

    print("   0. [END] End Quarter (process financials & advance time)")
    print()

    return action_map


def print_action_result(success: bool, message: str, law_note: str = None) -> None:
    """Print the result of an action"""
    print()
    if success:
        print("  ✓ ACTION TAKEN:")
    else:
        print("  ✗ ACTION FAILED:")
    print()
    # Word-wrap the message
    for line in _wrap_text(message, W - 6):
        print(f"    {line}")
    if law_note:
        print()
        print("  LAW/REGULATION:")
        for line in _wrap_text(law_note, W - 6):
            print(f"    {line}")
    print()


def print_event(event) -> None:
    """Print a random event with choices"""
    print()
    print("╔" + "═" * (W - 2) + "╗")
    print("║  EVENT: " + event.title[:W - 11].ljust(W - 11) + "║")
    print("╠" + "═" * (W - 2) + "╣")
    print("║" + " " * (W - 2) + "║")
    for line in _wrap_text(event.narrative, W - 6):
        print("║   " + line.ljust(W - 5) + "║")
    print("║" + " " * (W - 2) + "║")
    print("╠" + "─" * (W - 2) + "╣")
    print("║  Regulatory Reference: " + event.law_reference[:W - 26].ljust(W - 26) + "║")
    print("╠" + "─" * (W - 2) + "╣")
    print("║  HOW DO YOU RESPOND?" + " " * (W - 23) + "║")
    print("╠" + "─" * (W - 2) + "╣")
    for i, choice in enumerate(event.choices, 1):
        print(f"║  {i}. {choice.label[:W - 7].ljust(W - 7)}║")
        for line in _wrap_text(choice.description, W - 10):
            print(f"║     {line.ljust(W - 7)}║")
        print("║" + " " * (W - 2) + "║")
    print("╚" + "═" * (W - 2) + "╝")


def print_event_outcome(outcome: str) -> None:
    """Print the outcome of an event choice"""
    print()
    print_separator("─", "EVENT OUTCOME")
    for line in _wrap_text(outcome, W - 4):
        print(f"  {line}")
    print()


def print_quarter_results(messages: List[str]) -> None:
    """Print end-of-quarter results"""
    print()
    print("╔" + "═" * (W - 2) + "╗")
    for msg in messages:
        if msg.startswith("═══"):
            print("╠" + "═" * (W - 2) + "╣")
            print("║  " + msg[:W - 4].ljust(W - 4) + "║")
            print("╠" + "─" * (W - 2) + "╣")
        elif msg.startswith("---"):
            print("╠" + "─" * (W - 2) + "╣")
            print("║  " + msg[:W - 4].ljust(W - 4) + "║")
            print("╠" + "─" * (W - 2) + "╣")
        else:
            for line in _wrap_text(msg, W - 6):
                print("║  " + line.ljust(W - 4) + "║")
    print("╚" + "═" * (W - 2) + "╝")
    print()


def print_news_log(state: BankState, last_n: int = 8) -> None:
    """Print recent news/events log"""
    print()
    print_separator("─", "NEWS LOG")
    news = state.news_log[-last_n:]
    for item in news:
        for line in _wrap_text(item, W - 4):
            print(f"  {line}")
        print()


def print_regulatory_detail(state: BankState) -> None:
    """Print detailed regulatory status"""
    reg = state.regulatory
    print()
    print_separator("═", "REGULATORY DETAIL")

    print("\n  CAPITAL ADEQUACY (Basel III - 12 CFR Part 3):")
    cet1 = reg.cet1_ratio if reg.cet1_ratio < 100 else 99.9
    total = reg.total_capital_ratio if reg.total_capital_ratio < 100 else 99.9
    lev = reg.tier1_leverage if reg.tier1_leverage < 100 else 99.9
    print(f"    CET1 Ratio:             {cet1:6.1f}%   (Well-cap: ≥6.5%  |  Minimum: ≥4.5%)")
    print(f"    Total Capital Ratio:    {total:6.1f}%   (Well-cap: ≥10.0% |  Minimum: ≥8.0%)")
    print(f"    Tier 1 Leverage:        {lev:6.1f}%   (Well-cap: ≥5.0%  |  Minimum: ≥4.0%)")
    print(f"    PCA Category:     {reg.pca_category}")

    print("\n  CAMELS EXAMINATION RATINGS (1=Strong, 5=Critical):")
    components = [
        ("C - Capital Adequacy", reg.camels_capital),
        ("A - Asset Quality", reg.camels_assets),
        ("M - Management", reg.camels_management),
        ("E - Earnings", reg.camels_earnings),
        ("L - Liquidity", reg.camels_liquidity),
        ("S - Sensitivity to Market Risk", reg.camels_sensitivity),
    ]
    for label, rating in components:
        stars = "★" * rating + "☆" * (5 - rating)
        print(f"    {label:<35} {rating}/5  {stars}")
    print(f"    COMPOSITE:                         {reg.camels_composite}/5")

    print("\n  COMMUNITY REINVESTMENT ACT (12 U.S.C. § 2901):")
    print(f"    CRA Rating:       {reg.cra_rating}")
    print(f"    CRA Score:        {reg.cra_score:.1f}/100")
    print(f"    LMI Lending:      {reg.lmi_loans_pct:.1f}% of originations in LMI areas")
    print(f"    NOTE: CRA rating < 'Satisfactory' blocks branch approvals and mergers")

    print("\n  BSA/AML COMPLIANCE (31 U.S.C. § 5318):")
    print(f"    Four Required Pillars:")
    print(f"      1. Written AML Program:    {'COMPLETE' if reg.bsa_program_written else '*** MISSING ***'}")
    print(f"      2. BSA Compliance Officer: {'COMPLETE' if reg.bsa_officer_hired else '*** MISSING ***'}")
    print(f"      3. Employee Training:      {'COMPLETE' if reg.bsa_training_done else '*** MISSING ***'}")
    print(f"      4. Independent Audit:      {'COMPLETE' if reg.bsa_audit_done else '*** MISSING ***'}")
    print(f"    AML System Strength:  {reg.aml_system_strength}/100")
    print(f"    SARs Filed YTD:       {reg.sars_filed_ytd}")
    print(f"    CTRs Filed YTD:       {reg.ctrs_filed_ytd}")

    if reg.enforcement_actions:
        print("\n  ENFORCEMENT ACTIONS:")
        for ea in reg.enforcement_actions:
            print(f"    !! {ea}")

    if reg.exam_findings:
        print(f"\n  RECENT EXAM FINDINGS ({len(reg.exam_findings)}):")
        for finding in reg.exam_findings[-5:]:
            print(f"    > {finding[:75]}")

    print()


def print_law_reference() -> None:
    """Print a reference guide to key US banking laws"""
    print()
    print_separator("═", "US BANKING LAW REFERENCE")
    laws = [
        ("National Bank Act", "12 U.S.C. § 1 et seq.",
         "Authorizes OCC to charter and supervise national banks"),
        ("Federal Deposit Insurance Act", "12 U.S.C. § 1811",
         "Establishes FDIC insurance ($250K/depositor) and examination authority"),
        ("FDICIA — Prompt Corrective Action", "12 U.S.C. § 1831o",
         "5-tier capital system; FDIC must close critically undercapitalized banks"),
        ("Basel III Capital Rules", "12 CFR Part 3",
         "CET1 ≥4.5%, Tier1 ≥6%, Total ≥8%, +2.5% conservation buffer"),
        ("Bank Secrecy Act", "31 U.S.C. § 5311",
         "AML program, SAR/CTR filing, Customer Due Diligence requirements"),
        ("Community Reinvestment Act", "12 U.S.C. § 2901",
         "Banks must serve credit needs of entire community, including LMI areas"),
        ("Equal Credit Opportunity Act", "15 U.S.C. § 1691",
         "No discrimination in lending based on race, gender, national origin, etc."),
        ("Truth in Lending Act (Reg Z)", "15 U.S.C. § 1601",
         "Require disclosure of APR, fees, and terms on all consumer loans"),
        ("Gramm-Leach-Bliley Act", "15 U.S.C. § 6801",
         "Requires privacy notices and security of customer financial information"),
        ("Dodd-Frank Act", "Pub.L. 111-203",
         "Consumer protection (CFPB), Volcker Rule, enhanced supervision"),
        ("FHLB Act", "12 U.S.C. § 1421",
         "Federal Home Loan Banks provide wholesale funding to member institutions"),
        ("Change in Bank Control Act", "12 U.S.C. § 1817(j)",
         "Regulatory approval required for acquisition of 10%+ of bank stock"),
    ]
    for name, citation, description in laws:
        print(f"\n  {name}")
        print(f"    Citation: {citation}")
        print(f"    Summary:  {description}")
    print()


def print_game_over(state: BankState) -> None:
    """Print the game over screen"""
    s = state
    print()
    print("╔" + "═" * (W - 2) + "╗")
    if s.game_won:
        print("║" + " *** VICTORY! *** ".center(W - 2) + "║")
    else:
        print("║" + " *** GAME OVER *** ".center(W - 2) + "║")
    print("╠" + "═" * (W - 2) + "╣")
    print("║" + " " * (W - 2) + "║")
    for line in _wrap_text(s.game_over_reason, W - 6):
        print("║   " + line.ljust(W - 5) + "║")
    print("║" + " " * (W - 2) + "║")
    print("╠" + "─" * (W - 2) + "╣")
    print("║  FINAL SCORECARD" + " " * (W - 19) + "║")
    print("╠" + "─" * (W - 2) + "╣")
    f = s.financial
    reg = s.regulatory
    st = s.stakeholders
    lines = [
        f"  Bank:             {s.bank_name}",
        f"  Years Operated:   {s.years_in_operation:.1f} years",
        f"  Final Assets:     {_fmt_m(f.total_assets)} (target: {_fmt_m(s.win_asset_target)})",
        f"  Final CET1 Ratio: {reg.cet1_ratio:.1f}% ({reg.pca_category})",
        f"  CAMELS Rating:    {reg.camels_composite}/5",
        f"  CRA Rating:       {reg.cra_rating}",
        f"  Board Confidence: {st.board_confidence:.0f}%",
        f"  Public Trust:     {st.public_trust:.0f}%",
        f"  Enforcement Actions: {len(reg.enforcement_actions)}",
        f"  BSA Compliant:    {'YES' if reg.bsa_compliant else 'NO'}",
        f"  Net Income (last qtr): {_fmt_m(f.net_income)}",
    ]
    for line in lines:
        print("║" + line.ljust(W - 2) + "║")
    print("╚" + "═" * (W - 2) + "╝")
    print()


def _wrap_text(text: str, width: int) -> List[str]:
    """Simple word wrap"""
    words = text.split()
    lines = []
    current = ""
    for word in words:
        if len(current) + len(word) + 1 <= width:
            current = (current + " " + word).strip()
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines if lines else [""]
