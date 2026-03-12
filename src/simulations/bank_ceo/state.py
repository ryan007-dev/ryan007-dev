"""
Bank CEO Game - State Definitions
==================================
All game state dataclasses for the Bank CEO simulation.

Regulatory references:
- Basel III Capital Framework (12 CFR Part 3 / OCC regulations)
- Federal Deposit Insurance Act (12 U.S.C. § 1811 et seq.)
- Bank Secrecy Act (31 U.S.C. § 5311 et seq.)
- Community Reinvestment Act (12 U.S.C. § 2901 et seq.)
"""

from dataclasses import dataclass, field
from typing import List, Optional
from enum import Enum


class Difficulty(Enum):
    EASY = "easy"
    NORMAL = "normal"
    HARD = "hard"


class CharterType(Enum):
    NATIONAL = "National Bank (OCC regulated)"
    STATE_FED = "State Member Bank (Fed regulated)"
    STATE_NONMEMBER = "State Non-Member Bank (FDIC regulated)"


class PCACategory(Enum):
    """
    Prompt Corrective Action categories per FDICIA (12 U.S.C. § 1831o).
    Regulators must take progressively severe actions as capital deteriorates.
    """
    WELL_CAPITALIZED = "Well Capitalized"
    ADEQUATELY_CAPITALIZED = "Adequately Capitalized"
    UNDERCAPITALIZED = "Undercapitalized"
    SIGNIFICANTLY_UNDERCAPITALIZED = "Significantly Undercapitalized"
    CRITICALLY_UNDERCAPITALIZED = "Critically Undercapitalized"


class CRAGrade(Enum):
    """
    Community Reinvestment Act ratings (12 U.S.C. § 2906).
    Banks must demonstrate they serve the credit needs of their communities,
    including low- and moderate-income (LMI) neighborhoods.
    """
    OUTSTANDING = "Outstanding"
    SATISFACTORY = "Satisfactory"
    NEEDS_TO_IMPROVE = "Needs to Improve"
    SUBSTANTIAL_NONCOMPLIANCE = "Substantial Noncompliance"


class CreditStandard(Enum):
    STRICT = "strict"
    MODERATE = "moderate"
    LOOSE = "loose"


@dataclass
class FinancialState:
    """
    Bank balance sheet and income statement (all values in $millions).

    The Call Report (FFIEC 041/051) requires quarterly reporting of these
    figures to the FDIC, Federal Reserve, and OCC.
    """
    # ── Balance Sheet: Assets ────────────────────────────────────────────
    cash: float = 10.0           # Vault cash + Fed Reserve account (0% risk weight)
    us_treasuries: float = 0.0   # U.S. Treasury securities (0% risk weight)
    agency_mbs: float = 0.0      # Agency mortgage-backed securities (20% risk weight)
    municipal_bonds: float = 0.0  # Municipal bonds (20% risk weight)
    consumer_loans: float = 0.0  # Consumer/personal loans (100% risk weight)
    commercial_loans: float = 0.0  # C&I / commercial real estate (100% risk weight)
    mortgage_loans: float = 0.0  # 1-4 family residential mortgages (50% risk weight)
    loan_loss_reserve: float = 0.0  # Allowance for Loan and Lease Losses (ALLL)
    premises: float = 0.5        # Bank building and equipment
    other_assets: float = 0.2    # Accrued interest, deferred tax assets, etc.

    # ── Balance Sheet: Liabilities ────────────────────────────────────────
    demand_deposits: float = 0.0   # Non-interest-bearing checking accounts
    savings_deposits: float = 0.0  # Interest-bearing savings / money market
    time_deposits: float = 0.0     # Certificates of Deposit (CDs)
    brokered_deposits: float = 0.0  # Brokered deposits (restricted under FDIC rules if <well-capitalized)
    fhlb_advances: float = 0.0     # Federal Home Loan Bank advances (wholesale funding)
    subordinated_debt: float = 0.0  # Sub debt counts as Tier 2 capital
    other_liabilities: float = 0.1  # Accrued expenses, escrow, etc.

    # ── Balance Sheet: Equity ─────────────────────────────────────────────
    common_stock: float = 10.0    # Paid-in capital from shareholders
    retained_earnings: float = 0.0  # Accumulated net income after dividends

    # ── Loan Quality ──────────────────────────────────────────────────────
    nonperforming_loans: float = 0.0  # 90+ days past due or nonaccrual
    charge_offs_ytd: float = 0.0      # Net charge-offs year-to-date

    # ── Quarterly Income Statement ────────────────────────────────────────
    interest_income: float = 0.0       # Total interest & fee income
    interest_expense: float = 0.0      # Total interest paid on deposits/borrowings
    provision_for_loan_losses: float = 0.0  # Expense to build ALLL
    noninterest_income: float = 0.0    # Service charges, mortgage banking, fees
    noninterest_expense: float = 0.0   # Salaries, occupancy, technology, compliance
    fdic_premium: float = 0.0          # FDIC deposit insurance assessment
    income_tax: float = 0.0            # Corporate income tax (21%)
    net_income: float = 0.0            # Bottom line

    # ── Dividends ─────────────────────────────────────────────────────────
    dividends_paid_ytd: float = 0.0

    @property
    def securities(self) -> float:
        return self.us_treasuries + self.agency_mbs + self.municipal_bonds

    @property
    def loans_gross(self) -> float:
        return self.consumer_loans + self.commercial_loans + self.mortgage_loans

    @property
    def loans_net(self) -> float:
        return max(0.0, self.loans_gross - self.loan_loss_reserve)

    @property
    def total_deposits(self) -> float:
        return self.demand_deposits + self.savings_deposits + self.time_deposits + self.brokered_deposits

    @property
    def total_assets(self) -> float:
        return (self.cash + self.securities + self.loans_net +
                self.premises + self.other_assets)

    @property
    def total_liabilities(self) -> float:
        return (self.total_deposits + self.fhlb_advances +
                self.subordinated_debt + self.other_liabilities)

    @property
    def total_equity(self) -> float:
        return self.common_stock + self.retained_earnings

    @property
    def risk_weighted_assets(self) -> float:
        """
        Basel III Risk-Weighted Assets calculation (12 CFR Part 3).
        Standard approach risk weights:
        - Cash, Treasuries: 0%
        - Agency MBS, Munis: 20%
        - Residential mortgages: 50%
        - Consumer & commercial loans: 100%
        - Premises: 100%
        """
        return (
            self.us_treasuries * 0.00 +
            self.agency_mbs * 0.20 +
            self.municipal_bonds * 0.20 +
            self.mortgage_loans * 0.50 +
            self.consumer_loans * 1.00 +
            self.commercial_loans * 1.00 +
            self.premises * 1.00 +
            self.other_assets * 1.00
        )

    @property
    def cet1_capital(self) -> float:
        """Common Equity Tier 1 = common stock + retained earnings (minus deductions)"""
        return max(0.0, self.common_stock + self.retained_earnings)

    @property
    def tier1_capital(self) -> float:
        """Tier 1 capital = CET1 (for community banks without preferred stock)"""
        return self.cet1_capital

    @property
    def tier2_capital(self) -> float:
        """Tier 2 = loan loss reserve (up to 1.25% of RWA) + sub debt"""
        rwa = self.risk_weighted_assets
        llr_eligible = min(self.loan_loss_reserve, rwa * 0.0125)
        return llr_eligible + self.subordinated_debt * 0.5  # sub debt phased in

    @property
    def total_capital(self) -> float:
        return self.tier1_capital + self.tier2_capital

    @property
    def net_interest_income(self) -> float:
        return self.interest_income - self.interest_expense


@dataclass
class RateEnvironment:
    """Federal Reserve interest rate environment"""
    fed_funds_rate: float = 5.25      # Current Fed Funds Target Rate (%)
    prime_rate: float = 8.50          # Prime Rate = FFR + 3.00% (convention)
    ten_year_treasury: float = 4.20   # 10-Year Treasury yield (benchmark)
    market_deposit_rate: float = 4.75  # What competitors offer on savings/CDs

    # Bank's chosen rates
    deposit_rate_offered: float = 4.50   # Weighted avg rate offered to depositors
    loan_rate_commercial: float = 7.50   # Commercial loan rate
    loan_rate_consumer: float = 9.00     # Consumer loan rate
    loan_rate_mortgage: float = 7.00     # 30-year mortgage rate
    securities_yield: float = 4.80      # Weighted avg yield on securities portfolio


@dataclass
class RegulatoryState:
    """Regulatory metrics, ratings, and compliance status"""

    # ── Capital Ratios (%) ────────────────────────────────────────────────
    # Basel III minimums: CET1 ≥ 4.5%, Tier1 ≥ 6%, Total ≥ 8%
    # Capital Conservation Buffer: +2.5% → effective minimums: CET1 7%, Total 10.5%
    cet1_ratio: float = 0.0
    tier1_leverage: float = 0.0      # Tier 1 / Average Total Assets ≥ 4%
    total_capital_ratio: float = 0.0
    pca_category: str = PCACategory.WELL_CAPITALIZED.value

    # ── CAMELS Rating (1=best, 5=critical) ────────────────────────────────
    # Composite rating from annual regulatory examination
    camels_capital: int = 2       # C - Adequacy of capital
    camels_assets: int = 2        # A - Asset quality (NPL ratio, charge-offs)
    camels_management: int = 2    # M - Management competence & compliance
    camels_earnings: int = 2      # E - Earnings quality & sufficiency
    camels_liquidity: int = 2     # L - Liquidity adequacy
    camels_sensitivity: int = 2   # S - Sensitivity to market risk
    camels_composite: int = 2

    # ── Community Reinvestment Act (CRA) ──────────────────────────────────
    # 12 U.S.C. § 2901 - Must demonstrate service to entire community
    cra_rating: str = CRAGrade.SATISFACTORY.value
    cra_score: float = 70.0          # Internal tracking score (0-100)
    lmi_loans_pct: float = 0.0       # % of loan originations to LMI borrowers/areas
    cra_exam_due_turn: int = 8       # Turn when CRA exam occurs

    # ── BSA/AML Compliance ────────────────────────────────────────────────
    # Bank Secrecy Act (31 U.S.C. § 5311) requires:
    # 1. Written AML program  2. BSA compliance officer
    # 3. Employee training  4. Independent testing/audit
    bsa_program_written: bool = False   # Written BSA/AML program document
    bsa_officer_hired: bool = False     # Designated BSA Compliance Officer
    bsa_training_done: bool = False     # Annual staff training completed
    bsa_audit_done: bool = False        # Independent BSA audit completed
    bsa_audit_last_turn: int = 0        # When last audit was done
    aml_system_strength: int = 20       # Quality of transaction monitoring (0-100)
    sars_filed_ytd: int = 0             # Suspicious Activity Reports filed
    ctrs_filed_ytd: int = 0             # Currency Transaction Reports filed (>$10K cash)

    @property
    def bsa_pillars_complete(self) -> int:
        """Count of 4 required BSA pillars satisfied"""
        pillars = [
            self.bsa_program_written,
            self.bsa_officer_hired,
            self.bsa_training_done,
            self.bsa_audit_done,
        ]
        return sum(pillars)

    @property
    def bsa_compliant(self) -> bool:
        """All 4 pillars required by 31 U.S.C. § 5318"""
        return self.bsa_pillars_complete == 4

    # ── FDIC Insurance & Examination ─────────────────────────────────────
    fdic_risk_category: str = "I"        # I (safest) → IV (highest risk)
    fdic_annual_premium_rate: float = 0.05   # bps of assessment base (annualized)
    last_exam_turn: int = 0
    exam_due_turn: int = 4               # Annual exam (first year is critical for de novo)
    exam_findings: List[str] = field(default_factory=list)   # MRAs and MRIAs
    enforcement_actions: List[str] = field(default_factory=list)  # MOU, C&D, etc.

    # ── Performance Ratios (%) ────────────────────────────────────────────
    npl_ratio: float = 0.0          # Non-performing loans / total loans
    nim: float = 0.0                 # Net Interest Margin
    efficiency_ratio: float = 0.0   # Non-interest expense / net revenue
    roa: float = 0.0                 # Return on assets (annualized)
    roe: float = 0.0                 # Return on equity (annualized)
    loan_to_deposit: float = 0.0    # Loan-to-deposit ratio


@dataclass
class StakeholderState:
    """
    Relationships with key stakeholders.
    Board confidence < 20 → board fires CEO (game over).
    """
    board_confidence: float = 80.0   # Board of Directors confidence in CEO (0-100)
    public_trust: float = 55.0       # Public/customer trust (de novo starts lower)
    regulator_standing: float = 65.0  # Regulatory goodwill / standing (0-100)
    employee_morale: float = 75.0    # Staff morale and retention
    investor_satisfaction: float = 70.0  # Shareholder satisfaction

    # Board metrics they watch
    consecutive_loss_quarters: int = 0   # Board patience wears thin after 2+ losses


@dataclass
class OperationalState:
    """Bank operations and capabilities"""
    employees: int = 8              # Total full-time employees
    compliance_staff: int = 0       # Dedicated compliance FTEs
    loan_officers: int = 1          # Loan production staff
    branches: int = 1               # Number of physical locations
    credit_standard: str = CreditStandard.MODERATE.value

    # Products & capabilities
    has_mobile_banking: bool = False
    has_wealth_management: bool = False
    has_fhlb_membership: bool = False
    has_brokered_deposit_access: bool = False
    has_sba_lending: bool = False    # SBA 7(a) / 504 loan programs
    has_mortgage_banking: bool = False  # Originate and sell mortgages

    products: List[str] = field(default_factory=lambda: [
        "Checking Accounts",
        "Savings Accounts",
        "Consumer Loans",
        "Commercial Loans",
    ])


@dataclass
class BankState:
    """
    Master game state object. All game state lives here.
    Passed to all modules for read/write access.
    """
    # ── Identity ──────────────────────────────────────────────────────────
    bank_name: str = "First National Bank"
    ceo_name: str = "CEO"
    city: str = "Springfield"
    state_loc: str = "IL"
    charter_type: str = CharterType.NATIONAL.value

    # ── Time ──────────────────────────────────────────────────────────────
    year: int = 2024
    quarter: int = 1      # 1-4
    turn: int = 1         # Overall turn number (quarter 1 of year 1 = turn 1)

    # ── Game Settings ─────────────────────────────────────────────────────
    difficulty: str = Difficulty.NORMAL.value
    actions_per_turn: int = 3
    actions_remaining: int = 3

    # ── Win/Lose ──────────────────────────────────────────────────────────
    game_over: bool = False
    game_won: bool = False
    game_over_reason: str = ""
    win_asset_target: float = 250.0   # $M needed to win (Normal difficulty)
    turns_limit: int = 28             # 7 years (Normal difficulty)

    # ── State Components ──────────────────────────────────────────────────
    financial: FinancialState = field(default_factory=FinancialState)
    rates: RateEnvironment = field(default_factory=RateEnvironment)
    regulatory: RegulatoryState = field(default_factory=RegulatoryState)
    stakeholders: StakeholderState = field(default_factory=StakeholderState)
    operations: OperationalState = field(default_factory=OperationalState)

    # ── Logs & History ────────────────────────────────────────────────────
    news_log: List[str] = field(default_factory=list)      # Persistent news archive
    turn_events: List[str] = field(default_factory=list)   # This quarter's events
    action_log: List[str] = field(default_factory=list)    # Actions taken this turn

    # ── Economic Environment ──────────────────────────────────────────────
    economy_modifier: float = 1.0    # 0.5 = recession, 1.0 = normal, 1.3 = boom
    economy_label: str = "Stable"    # "Recession", "Stable", "Boom"

    @property
    def quarter_label(self) -> str:
        return f"Q{self.quarter} {self.year}"

    @property
    def years_in_operation(self) -> float:
        return (self.turn - 1) / 4.0

    def advance_quarter(self) -> None:
        """Move to next quarter/year"""
        self.quarter += 1
        if self.quarter > 4:
            self.quarter = 1
            self.year += 1
        self.turn += 1
        self.actions_remaining = self.actions_per_turn
        self.turn_events = []
        self.action_log = []
        # Reset year-to-date trackers at year start
        if self.quarter == 1:
            self.financial.charge_offs_ytd = 0.0
            self.financial.dividends_paid_ytd = 0.0
            self.regulatory.sars_filed_ytd = 0
            self.regulatory.ctrs_filed_ytd = 0

    def add_news(self, message: str) -> None:
        """Add to both current turn events and persistent log"""
        self.turn_events.append(message)
        entry = f"[{self.quarter_label}] {message}"
        self.news_log.append(entry)
        if len(self.news_log) > 100:
            self.news_log = self.news_log[-100:]
