#!/usr/bin/env python3
"""
BANK CEO — A Realistic US Banking Simulation
=============================================
You are the newly appointed CEO of a de novo (newly chartered) commercial bank.
Grow your bank from $10M in startup capital to a thriving institution — while
navigating the real laws and regulations that govern US banking.

Governing Laws & Regulations:
  - National Bank Act (12 U.S.C. § 1 et seq.)
  - Federal Deposit Insurance Act (12 U.S.C. § 1811 et seq.)
  - FDICIA Prompt Corrective Action (12 U.S.C. § 1831o)
  - Basel III Capital Framework (12 CFR Part 3)
  - Bank Secrecy Act / AML (31 U.S.C. § 5311 et seq.)
  - Community Reinvestment Act (12 U.S.C. § 2901 et seq.)
  - Equal Credit Opportunity Act (15 U.S.C. § 1691 et seq.)
  - Truth in Lending Act / Reg Z (15 U.S.C. § 1601 et seq.)
  - Gramm-Leach-Bliley Act (15 U.S.C. § 6801 et seq.)
  - Dodd-Frank Wall Street Reform and Consumer Protection Act

How to win: Grow to your asset target with a CAMELS ≤ 2 rating, satisfactory
CRA grade, and board confidence ≥ 60%.

How to lose: Let capital fall below 2% (FDIC closes you), lose the board's
confidence, or receive a Cease & Desist order.

Usage:
    python bank_ceo_game.py

Controls:
    - Enter number to select action or event choice
    - 'd' to see detailed regulatory status
    - 'l' to see law reference guide
    - 'n' to see news log
    - '?' for help
"""

import sys
import os

# Ensure the project root is in the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.simulations.bank_ceo.engine import BankCEOGame
from src.simulations.bank_ceo.state import Difficulty, CharterType
from src.simulations.bank_ceo.display import (
    print_banner,
    print_dashboard,
    print_action_menu,
    print_action_result,
    print_event,
    print_event_outcome,
    print_quarter_results,
    print_news_log,
    print_regulatory_detail,
    print_law_reference,
    print_game_over,
    print_separator,
)


def get_input(prompt: str, valid_options: list = None) -> str:
    """Get player input with optional validation"""
    while True:
        try:
            response = input(prompt).strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("\n\nExiting game. Thanks for playing!")
            sys.exit(0)

        if valid_options is None:
            return response

        if response in [str(v).lower() for v in valid_options]:
            return response

        print(f"  Invalid input. Please choose from: {', '.join(str(v) for v in valid_options)}")


def setup_game(game: BankCEOGame) -> None:
    """Interactive game setup"""
    print_banner()

    print("=" * 78)
    print("  WELCOME TO BANK CEO")
    print("  You are the newly appointed CEO of a de novo commercial bank.")
    print("  Grow your institution while navigating the real rules of US banking.")
    print("=" * 78)
    print()

    # Bank name
    print("  First, let's set up your bank.")
    print()
    bank_name = input("  What will you name your bank? ").strip()
    if not bank_name:
        bank_name = "First National Bank"

    # CEO name
    ceo_name = input("  Your name (CEO): ").strip()
    if not ceo_name:
        ceo_name = "A. Banker"

    # City
    city = input("  What city/town will your bank serve? ").strip()
    if not city:
        city = "Springfield"

    state_abbr = input("  State abbreviation (e.g., IL, TX, NY): ").strip().upper()
    if not state_abbr or len(state_abbr) != 2:
        state_abbr = "IL"

    print()
    print("  CHARTER TYPE:")
    print("  1. National Bank (chartered by OCC — Office of the Comptroller of the Currency)")
    print("     → 'National Bank' or 'N.A.' in name; OCC is primary regulator")
    print("     → Must comply with 12 CFR Part 3 (OCC capital rules)")
    print()
    print("  2. State Member Bank (chartered by state; member of Federal Reserve)")
    print("     → State regulator + Federal Reserve as regulators")
    print("     → Subject to Regulation Y and Fed oversight")
    print()
    print("  3. State Non-Member Bank (chartered by state; FDIC supervised)")
    print("     → State regulator + FDIC as primary federal regulator")
    print("     → Most community banks choose this option")
    print()
    charter_choice = get_input("  Choose charter type (1-3): ", ["1", "2", "3"])
    charter_map = {
        "1": CharterType.NATIONAL.value,
        "2": CharterType.STATE_FED.value,
        "3": CharterType.STATE_NONMEMBER.value,
    }
    charter_type = charter_map[charter_choice]

    print()
    print("  DIFFICULTY:")
    print("  1. Easy    — $15M starting capital, target $100M in 5 years, 4 actions/quarter")
    print("  2. Normal  — $10M starting capital, target $250M in 7 years, 3 actions/quarter")
    print("  3. Hard    — $8M starting capital,  target $500M in 10 years, 2 actions/quarter")
    print()
    diff_choice = get_input("  Choose difficulty (1-3): ", ["1", "2", "3"])
    diff_map = {
        "1": Difficulty.EASY.value,
        "2": Difficulty.NORMAL.value,
        "3": Difficulty.HARD.value,
    }
    difficulty = diff_map[diff_choice]

    print()
    print("  ─" * 39)
    print()
    print(f"  Bank Name:    {bank_name}")
    print(f"  CEO:          {ceo_name}")
    print(f"  Location:     {city}, {state_abbr}")
    print(f"  Charter:      {charter_type}")
    print(f"  Difficulty:   {difficulty.upper()}")
    print()

    confirm = get_input("  Start game? (y/n): ", ["y", "n", "yes", "no"])
    if confirm in ["n", "no"]:
        print("  Goodbye!")
        sys.exit(0)

    # Create game
    state = game.new_game(
        bank_name=bank_name,
        ceo_name=ceo_name,
        city=city,
        charter_type=charter_type,
        difficulty=difficulty,
    )
    state.state_loc = state_abbr

    print()
    print("  Congratulations! Your bank charter has been approved.")
    print()
    print("  OPENING BRIEFING:")
    print("  ─────────────────────────────────────────────────────────────────────")
    print("  Your bank opens with $10M in equity capital and no deposits or loans.")
    print("  Your immediate priorities:")
    print()
    print("  1. LEGAL COMPLIANCE: You must have all 4 BSA/AML pillars in place")
    print("     before your first regulatory examination.")
    print("     (Actions B1, B2, B3, B4 in the BSA/AML Compliance category)")
    print()
    print("  2. ATTRACT DEPOSITS: Without deposits, you can't make loans.")
    print("     Raise your deposit rate (D1) and launch a CD campaign (D2).")
    print()
    print("  3. DEPLOY CAPITAL: Once you have deposits, make loans to earn income.")
    print("     Consider: Commercial Lending (L1), Mortgage Lending (L2).")
    print()
    print("  4. COMMUNITY REINVESTMENT: Your CRA performance matters for all")
    print("     future expansion applications. Start building it early (G3).")
    print()
    print("  REMEMBER: Your first regulatory examination is in Q4 of Year 1.")
    print("  ─────────────────────────────────────────────────────────────────────")
    print()
    input("  Press Enter to begin your first quarter...")


def show_help() -> None:
    """Show help screen"""
    print()
    print_separator("═", "HELP")
    print("""
  GAME CONTROLS:
    [number]  Select an action or event choice
    d         View detailed regulatory status (CAMELS, BSA, CRA, capital ratios)
    l         View US banking law reference guide
    n         View recent news log
    ?         Show this help screen
    q         Quit game

  HOW THE GAME WORKS:
    Each turn = 1 quarter. You have 2-4 actions per quarter (depends on difficulty).
    After your actions, the quarter closes automatically and financials are processed.

  QUARTERLY CYCLE:
    1. Take your CEO actions (lending, deposits, compliance, growth)
    2. Random event may occur (choose your response)
    3. Quarter closes: financials calculated, regulatory metrics updated
    4. If examination is due, it happens automatically
    5. Win/loss checked

  WIN CONDITIONS:
    - Grow assets to target size ($100M/$250M/$500M depending on difficulty)
    - Maintain CAMELS composite rating of 2 or better
    - Keep CRA rating at 'Satisfactory' or above
    - Board confidence must be ≥ 60%

  LOSS CONDITIONS:
    - Capital falls below 2% (Critically Undercapitalized → FDIC closure)
    - Board confidence reaches 0 (you're fired)
    - Receive a Cease & Desist enforcement order

  KEY METRICS TO WATCH:
    CET1 Ratio:     Keep above 8% comfortably. Below 4.5% triggers PCA.
    CAMELS Rating:  Aim for 1-2. 3 = warning. 4-5 = danger.
    NPL Ratio:      Keep below 1%. Above 3% = regulators take notice.
    BSA Pillars:    All 4 MUST be complete before first exam!
    CRA Rating:     Needs to be 'Satisfactory' to open branches.

  TIPS:
    - Build BSA compliance first — regulators will cite you hard on day 1
    - Don't grow loans faster than deposits (watch loan-to-deposit ratio)
    - A good CAMELS rating reduces FDIC premiums (saves real money)
    - CRA initiative is cheap and pays dividends in regulator goodwill
    - Economic downturns hit banks with loose credit standards hardest
""")


def play_turn(game: BankCEOGame) -> None:
    """Play one quarter (turn)"""
    s = game.state
    if not s:
        return

    # Check for pending event first
    if game.current_event:
        event = game.current_event
        print_event(event)
        valid = [str(i) for i in range(1, len(event.choices) + 1)]
        choice_str = get_input(f"\n  Your choice (1-{len(event.choices)}): ", valid)
        choice_idx = int(choice_str) - 1
        outcome = game.execute_event_choice(choice_idx)
        print_event_outcome(outcome)
        input("  Press Enter to continue...")
        print_dashboard(s)

    # Action loop
    while s.actions_remaining > 0 and not game.is_game_over():
        print_dashboard(s)

        actions_by_category = game.get_actions_by_category()
        action_map = print_action_menu(actions_by_category, s)

        all_valid = list(action_map.keys()) + ["0", "d", "l", "n", "?", "q"]
        choice = get_input("  Your choice: ", all_valid)

        if choice == "0":
            # End quarter
            break
        elif choice == "q":
            print("\n  Thanks for playing Bank CEO!")
            sys.exit(0)
        elif choice == "d":
            print_regulatory_detail(s)
            input("  Press Enter to continue...")
            continue
        elif choice == "l":
            print_law_reference()
            input("  Press Enter to continue...")
            continue
        elif choice == "n":
            print_news_log(s)
            input("  Press Enter to continue...")
            continue
        elif choice == "?":
            show_help()
            input("  Press Enter to continue...")
            continue
        else:
            action_id = action_map.get(choice)
            if not action_id:
                print("  Invalid choice.")
                continue

            success, message, law_note = game.execute_action(action_id)
            print_action_result(success, message, law_note)
            input("  Press Enter to continue...")

    # End the quarter
    if not game.is_game_over():
        print()
        print("  ─" * 39)
        print(f"  Processing end of {s.quarter_label}...")
        print()
        results = game.end_quarter()
        print_quarter_results(results)

        # Check for event triggered after quarter close
        if game.current_event:
            event = game.current_event
            print_event(event)
            valid = [str(i) for i in range(1, len(event.choices) + 1)]
            choice_str = get_input(f"\n  Your choice (1-{len(event.choices)}): ", valid)
            choice_idx = int(choice_str) - 1
            outcome = game.execute_event_choice(choice_idx)
            print_event_outcome(outcome)

        input("  Press Enter to continue to next quarter...")


def main() -> None:
    """Main game loop"""
    game = BankCEOGame()

    # Setup
    setup_game(game)

    # Main game loop
    while not game.is_game_over():
        try:
            play_turn(game)
        except KeyboardInterrupt:
            print("\n\n  Game interrupted. Thanks for playing!")
            return

    # Game over screen
    s = game.state
    print_dashboard(s)
    print_game_over(s)

    if s.game_won:
        print("  Congratulations on building a successful bank!")
    else:
        print("  Better luck next time. Banking is hard work.")
    print()

    play_again = get_input("  Play again? (y/n): ", ["y", "n", "yes", "no"])
    if play_again in ["y", "yes"]:
        main()
    else:
        print()
        print("  Thank you for playing Bank CEO.")
        print("  Remember: Good banking regulation protects everyone.")
        print()


if __name__ == "__main__":
    main()
