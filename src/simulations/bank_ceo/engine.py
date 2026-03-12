"""
Bank CEO Game - Main Game Engine
==================================
Orchestrates the quarterly game loop: financial calculations, regulatory updates,
random events, and win/loss condition checking.
"""

import random
from typing import List, Optional, Tuple

from .state import BankState, Difficulty, CreditStandard
from .regulations import (
    update_capital_ratios,
    update_performance_ratios,
    update_fdic_premium,
    update_camels,
    update_cra_score,
    run_regulatory_examination,
    check_pca_actions,
)
from .events import EventManager, GameEvent
from .actions import build_action_catalog, CEOAction


class BankCEOGame:
    """
    Main game engine for the Bank CEO simulation.
    Manages all quarterly processing and game state.
    """

    def __init__(self):
        self.state: Optional[BankState] = None
        self.event_manager = EventManager()
        self.action_catalog: List[CEOAction] = build_action_catalog()
        self.current_event: Optional[GameEvent] = None

    # ────────────────────────────────────────────────────────────────────
    #  INITIALIZATION
    # ────────────────────────────────────────────────────────────────────

    def new_game(
        self,
        bank_name: str,
        ceo_name: str,
        city: str,
        charter_type: str,
        difficulty: str,
    ) -> BankState:
        """Initialize a brand new game"""
        self.state = BankState(
            bank_name=bank_name,
            ceo_name=ceo_name,
            city=city,
            charter_type=charter_type,
            difficulty=difficulty,
        )

        # Apply difficulty settings
        self._apply_difficulty(difficulty)

        # Add opening news
        self.state.add_news(
            f"CHARTER APPROVED: {bank_name} has received its bank charter "
            f"and opened for business with $10.0M in equity capital."
        )
        self.state.add_news(
            "OPENING DAY: Your first branch is open. You have $10M in cash "
            "and no deposits or loans yet. Time to build a bank."
        )
        self.state.add_news(
            "REGULATORY NOTICE: Your first OCC examination is scheduled for Q4 of this year. "
            "Ensure BSA/AML compliance is in place before then."
        )

        # Initial regulatory calculations
        update_capital_ratios(self.state)
        update_performance_ratios(self.state)

        return self.state

    def _apply_difficulty(self, difficulty: str) -> None:
        """Configure starting conditions per difficulty"""
        s = self.state
        if difficulty == Difficulty.EASY.value:
            s.financial.common_stock = 15.0
            s.financial.cash = 15.0
            s.stakeholders.board_confidence = 85.0
            s.stakeholders.public_trust = 65.0
            s.stakeholders.regulator_standing = 75.0
            s.win_asset_target = 100.0
            s.turns_limit = 20
            s.actions_per_turn = 4
            s.actions_remaining = 4
            s.add_news("Difficulty: EASY — Starting capital $15M, target $100M assets in 5 years.")
        elif difficulty == Difficulty.HARD.value:
            s.financial.common_stock = 8.0
            s.financial.cash = 8.0
            s.stakeholders.board_confidence = 70.0
            s.stakeholders.public_trust = 45.0
            s.stakeholders.regulator_standing = 55.0
            s.win_asset_target = 500.0
            s.turns_limit = 40
            s.actions_per_turn = 2
            s.actions_remaining = 2
            s.add_news("Difficulty: HARD — Starting capital $8M, target $500M assets in 10 years.")
        else:  # NORMAL
            s.win_asset_target = 250.0
            s.turns_limit = 28
            s.add_news("Difficulty: NORMAL — Starting capital $10M, target $250M assets in 7 years.")

    # ────────────────────────────────────────────────────────────────────
    #  QUARTERLY PROCESSING
    # ────────────────────────────────────────────────────────────────────

    def end_quarter(self) -> List[str]:
        """
        Process end-of-quarter: calculate financials, update regulatory metrics,
        trigger events, check win/loss. Returns list of quarterly summary messages.
        """
        s = self.state
        if not s:
            return ["Error: No game state"]

        messages = []
        messages.append(f"═══ END OF {s.quarter_label} RESULTS ═══")

        # 1. Organic deposit growth
        msgs = self._process_deposit_growth()
        messages.extend(msgs)

        # 2. Organic loan growth / repayment
        msgs = self._process_loan_activity()
        messages.extend(msgs)

        # 3. Income statement
        msgs = self._calculate_income()
        messages.extend(msgs)

        # 4. Update regulatory metrics
        update_capital_ratios(s)
        update_performance_ratios(s)
        update_fdic_premium(s)
        update_cra_score(s)
        update_camels(s)

        # 5. Regulatory examination (if scheduled)
        if s.turn >= s.regulatory.exam_due_turn:
            messages.append("\n--- REGULATORY EXAMINATION ---")
            exam_msgs = run_regulatory_examination(s)
            messages.extend(exam_msgs)

        # 6. PCA actions if undercapitalized
        pca_msgs = check_pca_actions(s)
        if pca_msgs:
            messages.append("\n--- PROMPT CORRECTIVE ACTION ---")
            messages.extend(pca_msgs)

        # 7. Economy changes
        self._update_economy()

        # 8. Stakeholder updates
        self._update_stakeholders()

        # 9. Random event
        event = self.event_manager.get_quarterly_event(s)
        if event:
            self.current_event = event
        else:
            self.current_event = None

        # 10. Advance to next quarter
        s.advance_quarter()

        # 11. Win/loss check
        self._check_game_over()

        return messages

    def _process_deposit_growth(self) -> List[str]:
        """Organic deposit growth based on rates, trust, economy"""
        s = self.state
        f = s.financial
        msgs = []

        existing = f.total_deposits
        if existing == 0:
            base_rate = 0.08  # De novo banks grow fast initially
        else:
            base_rate = 0.03  # Quarterly organic growth rate

        # Rate premium vs. market
        rate_diff = s.rates.deposit_rate_offered - s.rates.market_deposit_rate
        rate_effect = rate_diff * 0.08  # 1% above market = ~8% more deposit growth

        # Trust effect
        trust_effect = (s.stakeholders.public_trust - 50) / 50 * 0.04

        # Economy effect
        economy_effect = (s.economy_modifier - 1.0) * 0.03

        # Branch effect
        branch_effect = (s.operations.branches - 1) * 0.01

        # Mobile banking
        mobile_effect = 0.01 if s.operations.has_mobile_banking else 0

        total_growth_rate = max(0, base_rate + rate_effect + trust_effect +
                                economy_effect + branch_effect + mobile_effect)

        # Add noise
        total_growth_rate *= random.uniform(0.7, 1.3)

        growth = existing * total_growth_rate + (0.5 * s.economy_modifier if existing < 5.0 else 0)
        growth = max(0, round(growth, 3))

        if growth > 0:
            # Split growth between deposit types
            f.savings_deposits += growth * 0.5
            f.time_deposits += growth * 0.3
            f.demand_deposits += growth * 0.2
            f.cash += growth

            msgs.append(f"Deposits: +${growth:.2f}M organic growth (total: ${f.total_deposits:.2f}M)")

        # Deposit outflow (rate-sensitive)
        if rate_diff < -0.5 and existing > 5.0:
            outflow = existing * 0.02 * random.uniform(0.5, 1.5)
            f.savings_deposits = max(0, f.savings_deposits - outflow)
            f.cash = max(f.cash - outflow, f.total_deposits * 0.05)
            msgs.append(
                f"DEPOSIT OUTFLOW: Lost ${outflow:.2f}M to higher-rate competitors "
                f"(your rate: {s.rates.deposit_rate_offered:.2f}% vs market {s.rates.market_deposit_rate:.2f}%)"
            )

        return msgs

    def _process_loan_activity(self) -> List[str]:
        """Loan repayments and organic loan demand"""
        s = self.state
        f = s.financial
        msgs = []

        # Loan repayments / amortization (quarterly)
        repayment_rate = 0.03  # ~12% annual amortization
        repayments = f.loans_gross * repayment_rate
        f.consumer_loans = max(0, f.consumer_loans - repayments * 0.4)
        f.commercial_loans = max(0, f.commercial_loans - repayments * 0.35)
        f.mortgage_loans = max(0, f.mortgage_loans - repayments * 0.25)
        f.cash += repayments

        # Loan demand (new applications from market)
        # Organic loan growth — additional to player-initiated actions
        if s.operations.loan_officers > 1 and f.total_deposits > f.loans_gross:
            max_new = (f.total_deposits * 0.80 - f.loans_gross)
            organic_rate = 0.02 * s.economy_modifier
            if s.operations.credit_standard == CreditStandard.LOOSE.value:
                organic_rate *= 1.4
            elif s.operations.credit_standard == CreditStandard.STRICT.value:
                organic_rate *= 0.5

            organic_loans = min(max_new, f.total_deposits * organic_rate)
            organic_loans = max(0, organic_loans * random.uniform(0.5, 1.5))

            if organic_loans > 0.1:
                split = organic_loans
                f.commercial_loans += split * 0.5
                f.consumer_loans += split * 0.3
                f.mortgage_loans += split * 0.2
                f.cash -= organic_loans
                msgs.append(f"Loans: +${organic_loans:.2f}M new originations (organic demand)")

        # Non-performing loan migration
        if f.loans_gross > 0:
            # New NPLs based on credit standards, economy, NPL rate
            npl_migration_rate = 0.003  # Base: 0.3% of performing loans go NPL
            if s.operations.credit_standard == CreditStandard.LOOSE.value:
                npl_migration_rate *= 2.0
            elif s.operations.credit_standard == CreditStandard.STRICT.value:
                npl_migration_rate *= 0.4
            if s.economy_label == "Recession":
                npl_migration_rate *= 3.5
            elif s.economy_label == "Boom":
                npl_migration_rate *= 0.4

            performing = f.loans_gross - f.nonperforming_loans
            new_npls = max(0, performing * npl_migration_rate * random.uniform(0.5, 1.5))
            f.nonperforming_loans += new_npls

            # NPL resolutions (workout, payoff, charge-off)
            resolution_rate = 0.15 + (0.05 if s.operations.employees > 10 else 0)
            resolved = f.nonperforming_loans * resolution_rate
            charge_off_rate = 0.5
            charge_offs = resolved * charge_off_rate
            payoffs = resolved * (1 - charge_off_rate)

            f.nonperforming_loans = max(0, f.nonperforming_loans - resolved)
            f.loans_net  # trigger recalc via property
            f.charge_offs_ytd += charge_offs
            f.loan_loss_reserve = max(0, f.loan_loss_reserve - charge_offs)
            f.cash += payoffs * 0.5  # partial recovery on charge-offs

            if new_npls > 0.05:
                msgs.append(
                    f"NPLs: ${new_npls:.2f}M new non-performing loans "
                    f"(NPL ratio: {(f.nonperforming_loans/f.loans_gross*100):.2f}%)"
                )

        return msgs

    def _calculate_income(self) -> List[str]:
        """Calculate quarterly income statement"""
        s = self.state
        f = s.financial
        msgs = []

        # Interest Income
        consumer_income = f.consumer_loans * (s.rates.loan_rate_consumer / 100 / 4)
        commercial_income = f.commercial_loans * (s.rates.loan_rate_commercial / 100 / 4)
        mortgage_income = f.mortgage_loans * (s.rates.loan_rate_mortgage / 100 / 4)
        securities_income = f.securities * (s.rates.securities_yield / 100 / 4)
        fed_funds_income = f.cash * (s.rates.fed_funds_rate / 100 / 4) * 0.3  # Partial: excess reserves

        # NPLs generate no interest
        npl_lost_income = f.nonperforming_loans * (s.rates.loan_rate_commercial / 100 / 4)
        f.interest_income = max(0, (
            consumer_income + commercial_income + mortgage_income +
            securities_income + fed_funds_income - npl_lost_income
        ))

        # Interest Expense
        deposit_expense = f.total_deposits * (s.rates.deposit_rate_offered / 100 / 4)
        fhlb_expense = f.fhlb_advances * (s.rates.fed_funds_rate / 100 / 4 + 0.001)  # FFR + 10bps
        subdebt_expense = f.subordinated_debt * 0.015  # ~6% annual sub debt rate / 4
        f.interest_expense = deposit_expense + fhlb_expense + subdebt_expense

        # Provision for Loan Losses
        target_llr = f.loans_gross * 0.012  # Target ~1.2% coverage ratio
        if s.operations.credit_standard == CreditStandard.LOOSE.value:
            target_llr = f.loans_gross * 0.018
        elif s.operations.credit_standard == CreditStandard.STRICT.value:
            target_llr = f.loans_gross * 0.008
        if s.economy_label == "Recession":
            target_llr *= 1.5

        provision_needed = max(0, target_llr - f.loan_loss_reserve)
        provision_needed += f.charge_offs_ytd * 0.1  # Replenish for charge-offs
        f.provision_for_loan_losses = min(provision_needed, f.loans_gross * 0.02)
        f.loan_loss_reserve += f.provision_for_loan_losses

        # Non-Interest Income (service charges, fees, wealth mgmt)
        base_fee = f.total_deposits * 0.0015  # Service charges on deposits
        if s.operations.has_wealth_management:
            base_fee += f.total_assets * 0.001
        if s.operations.has_sba_lending:
            base_fee += f.commercial_loans * 0.003  # SBA guarantee fees
        f.noninterest_income += base_fee  # Accumulates from action effects too

        # Non-Interest Expense
        base_salary = s.operations.employees * 0.020  # $80K/year = $20K/quarter per employee
        occupancy = s.operations.branches * 0.010  # $40K/year per branch
        technology = 0.015 + (0.005 if s.operations.has_mobile_banking else 0)
        other_overhead = 0.008
        compliance_cost = s.operations.compliance_staff * 0.020
        f.noninterest_expense = (base_salary + occupancy + technology +
                                  other_overhead + compliance_cost)

        # FDIC Premium (calculated in regulations)
        # f.fdic_premium already set by update_fdic_premium

        # Pre-tax income
        pretax = (f.net_interest_income + f.noninterest_income -
                  f.provision_for_loan_losses - f.noninterest_expense - f.fdic_premium)

        # Corporate income tax (21% — Tax Cuts and Jobs Act of 2017)
        f.income_tax = max(0, pretax * 0.21)
        f.net_income = pretax - f.income_tax

        # Update retained earnings
        f.retained_earnings += f.net_income

        # Track consecutive losses
        if f.net_income < 0:
            s.stakeholders.consecutive_loss_quarters += 1
        else:
            s.stakeholders.consecutive_loss_quarters = 0

        # Income summary
        msgs.append(
            f"Net Interest Income: ${f.net_interest_income:.3f}M | "
            f"Non-Interest Income: ${f.noninterest_income:.3f}M"
        )
        msgs.append(
            f"Operating Expense: ${f.noninterest_expense:.3f}M | "
            f"Provision: ${f.provision_for_loan_losses:.3f}M | "
            f"FDIC Premium: ${f.fdic_premium:.3f}M"
        )

        if f.net_income >= 0:
            msgs.append(f"Net Income: +${f.net_income:.3f}M (profitable quarter)")
        else:
            msgs.append(f"Net Income: ${f.net_income:.3f}M (LOSS — {s.stakeholders.consecutive_loss_quarters} consecutive loss quarters)")

        # Reset quarterly income items (accumulate fresh each quarter)
        f.noninterest_income = 0.0  # Reset; will rebuild from base fees next quarter

        return msgs

    def _update_economy(self) -> None:
        """Occasionally shift the economic environment"""
        s = self.state
        roll = random.random()

        if s.economy_label == "Stable":
            if roll < 0.06:
                s.economy_label = "Boom"
                s.economy_modifier = 1.30
                s.rates.market_deposit_rate += 0.25
                s.add_news("ECONOMIC BOOM: Regional economy surging. Loan demand up, asset values rising.")
            elif roll < 0.10:
                s.economy_label = "Recession"
                s.economy_modifier = 0.60
                s.rates.market_deposit_rate -= 0.25
                s.add_news(
                    "RECESSION: Economic contraction underway. Unemployment rising. "
                    "Expect increased NPLs and reduced loan demand."
                )
        elif s.economy_label == "Boom":
            if roll < 0.15:
                s.economy_label = "Stable"
                s.economy_modifier = 1.0
                s.add_news("ECONOMY NORMALIZING: Boom conditions moderating to stable growth.")
        elif s.economy_label == "Recession":
            if roll < 0.12:
                s.economy_label = "Stable"
                s.economy_modifier = 1.0
                s.rates.market_deposit_rate += 0.25
                s.add_news("RECOVERY: Economic conditions improving. NPL pressure easing.")

        # Fed rate changes (every ~8 quarters on average)
        if random.random() < 0.12:
            change = random.choice([-0.25, -0.25, 0.25, 0.25, 0.50])
            s.rates.fed_funds_rate = max(0.25, min(8.0, s.rates.fed_funds_rate + change))
            s.rates.prime_rate = s.rates.fed_funds_rate + 3.0
            s.rates.market_deposit_rate = max(0.5, s.rates.fed_funds_rate - 0.75)
            s.rates.ten_year_treasury = max(1.0, s.rates.fed_funds_rate + random.uniform(-1.5, 0.5))
            direction = "raised" if change > 0 else "cut"
            s.add_news(
                f"FEDERAL RESERVE {direction.upper()} RATES by {abs(change):.2f}%. "
                f"New Fed Funds Rate: {s.rates.fed_funds_rate:.2f}%. "
                f"Prime Rate: {s.rates.prime_rate:.2f}%."
            )

    def _update_stakeholders(self) -> None:
        """Update stakeholder satisfaction based on performance"""
        s = self.state
        f = s.financial
        reg = s.regulatory

        # Board confidence
        if reg.roa >= 1.0:
            s.stakeholders.board_confidence = min(100, s.stakeholders.board_confidence + 3)
        elif reg.roa >= 0.5:
            s.stakeholders.board_confidence = min(100, s.stakeholders.board_confidence + 1)
        elif reg.roa < 0:
            s.stakeholders.board_confidence = max(0, s.stakeholders.board_confidence - 5)

        if reg.camels_composite <= 2:
            s.stakeholders.board_confidence = min(100, s.stakeholders.board_confidence + 2)
        elif reg.camels_composite >= 4:
            s.stakeholders.board_confidence = max(0, s.stakeholders.board_confidence - 8)

        # Public trust
        if reg.nim >= 3.0:
            s.stakeholders.public_trust = min(100, s.stakeholders.public_trust + 0.5)

        if len(reg.enforcement_actions) > 0:
            s.stakeholders.public_trust = max(0, s.stakeholders.public_trust - 1)

        # Regulator standing
        if reg.camels_composite == 1:
            s.stakeholders.regulator_standing = min(100, s.stakeholders.regulator_standing + 2)
        elif reg.camels_composite >= 4:
            s.stakeholders.regulator_standing = max(0, s.stakeholders.regulator_standing - 5)

        # BSA compliance affects regulator standing
        if not reg.bsa_compliant and s.turn > 3:
            s.stakeholders.regulator_standing = max(0, s.stakeholders.regulator_standing - 3)

        # Investor satisfaction
        if f.net_income > 0:
            s.stakeholders.investor_satisfaction = min(100, s.stakeholders.investor_satisfaction + 2)
        elif f.net_income < 0:
            s.stakeholders.investor_satisfaction = max(0, s.stakeholders.investor_satisfaction - 4)

        # Slow natural recovery/decay
        s.stakeholders.public_trust = s.stakeholders.public_trust * 0.99 + 0.3
        s.stakeholders.employee_morale = _clamp_float(
            s.stakeholders.employee_morale * 0.98 + 0.5,
            0, 100
        )

    def _check_game_over(self) -> None:
        """Check all win and loss conditions"""
        s = self.state

        # ── LOSS CONDITIONS ──────────────────────────────────────────────

        # 1. FDIC closure — Critically Undercapitalized
        if s.regulatory.pca_category == "Critically Undercapitalized":
            s.game_over = True
            s.game_won = False
            s.game_over_reason = (
                "BANK FAILURE: Your bank has been declared Critically Undercapitalized "
                "(tangible equity < 2% of assets). Under FDICIA 12 U.S.C. § 1831o(h), "
                "the FDIC has appointed a receiver. Your bank has been closed. "
                "FDIC will protect insured deposits up to $250,000 per depositor."
            )
            return

        # 2. Board fires CEO
        if s.stakeholders.board_confidence <= 0:
            s.game_over = True
            s.game_won = False
            s.game_over_reason = (
                "FIRED BY BOARD: The Board of Directors has voted to terminate your employment. "
                "A combination of poor financial performance, regulatory issues, and "
                "loss of stakeholder confidence led to your dismissal. "
                "The bank will continue operations under new leadership."
            )
            return

        # 3. Major enforcement action (Cease & Desist)
        if any("Cease and Desist" in ea for ea in s.regulatory.enforcement_actions):
            s.game_over = True
            s.game_won = False
            s.game_over_reason = (
                "CEASE AND DESIST ORDER: Regulators have issued a mandatory C&D order. "
                "Under this order, you are required to step down as CEO immediately. "
                "All bank activities are restricted pending a compliance plan."
            )
            return

        # 4. Time limit exceeded without winning
        if s.turn > s.turns_limit:
            s.game_over = True
            total_assets = s.financial.total_assets
            if total_assets >= s.win_asset_target:
                s.game_won = True
                s.game_over_reason = (
                    f"VICTORY! You successfully grew {s.bank_name} to ${total_assets:.1f}M "
                    f"in total assets within the time limit. Your bank is a thriving institution."
                )
            else:
                s.game_won = False
                s.game_over_reason = (
                    f"TIME'S UP: After {s.turns_limit // 4} years, {s.bank_name} reached "
                    f"${total_assets:.1f}M in assets — short of the ${s.win_asset_target:.0f}M target. "
                    "The board accepted your resignation to bring in leadership for the next phase."
                )
            return

        # ── WIN CONDITION ────────────────────────────────────────────────
        if (s.financial.total_assets >= s.win_asset_target and
                s.regulatory.camels_composite <= 2 and
                s.regulatory.cra_rating in ["Outstanding", "Satisfactory"] and
                s.stakeholders.board_confidence >= 60):
            s.game_over = True
            s.game_won = True
            s.game_over_reason = (
                f"VICTORY! {s.bank_name} has grown to ${s.financial.total_assets:.1f}M "
                f"in total assets with a CAMELS {s.regulatory.camels_composite} rating "
                f"and a '{s.regulatory.cra_rating}' CRA grade. "
                "You've built a successful, well-regulated community bank. "
                "The board has offered you a long-term contract and a performance bonus."
            )

    # ────────────────────────────────────────────────────────────────────
    #  ACTION EXECUTION
    # ────────────────────────────────────────────────────────────────────

    def execute_action(self, action_id: str) -> Tuple[bool, str, Optional[str]]:
        """
        Execute a player-chosen CEO action.
        Returns (success, message, law_note)
        """
        s = self.state
        if not s:
            return False, "No game in progress.", None

        if s.actions_remaining <= 0:
            return False, "No actions remaining this quarter. End the quarter.", None

        action = next((a for a in self.action_catalog if a.id == action_id), None)
        if not action:
            return False, f"Unknown action: {action_id}", None

        # Check prerequisites
        if action.requires and not action.requires(s):
            return False, f"Cannot perform action: {action.requires_msg}", None

        # Execute
        result = action.execute(s)

        if result.success:
            s.actions_remaining -= 1
            s.action_log.append(f"{action.name}: {result.message[:80]}...")

        return result.success, result.message, result.law_note

    def execute_event_choice(self, choice_idx: int) -> str:
        """Execute the player's choice for the current event"""
        if not self.current_event:
            return "No event pending."

        event = self.current_event
        if choice_idx < 0 or choice_idx >= len(event.choices):
            return "Invalid choice."

        choice = event.choices[choice_idx]
        outcome = choice.effect_fn(self.state)

        # Update regulatory metrics after event
        update_capital_ratios(self.state)
        update_performance_ratios(self.state)

        self.state.add_news(f"EVENT [{event.title}]: {outcome[:100]}")
        self.current_event = None

        return outcome

    # ────────────────────────────────────────────────────────────────────
    #  QUERIES
    # ────────────────────────────────────────────────────────────────────

    def get_available_actions(self) -> List[CEOAction]:
        """Return actions the player can currently perform (pass prereq check)"""
        if not self.state:
            return []
        return [
            a for a in self.action_catalog
            if not a.requires or a.requires(self.state)
        ]

    def get_actions_by_category(self) -> dict:
        """Group available actions by category"""
        result = {}
        for action in self.get_available_actions():
            result.setdefault(action.category, []).append(action)
        return result

    def is_game_over(self) -> bool:
        return self.state is not None and self.state.game_over


def _clamp_float(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, val))
