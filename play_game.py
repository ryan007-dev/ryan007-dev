#!/usr/bin/env python3
"""
Political Process: Afrikaans Law Edition
Interactive political campaign simulation game

Play as a political party campaigning in South Africa,
managing resources, making strategic decisions, and competing in elections
- all within constitutional boundaries!
"""

import sys
from typing import Optional

from src.game.engine import PoliticalProcessGame
from src.game import Difficulty, ActionType as GameActionType
from src.game.entities import PoliticalIdeology
from src.game.campaign import CampaignAction


def print_banner():
    """Print game banner"""
    banner = """
╔══════════════════════════════════════════════════════════════════════╗
║                                                                      ║
║           POLITICAL PROCESS: AFRIKAANS LAW EDITION                   ║
║           POLITIEKE PROSES: AFRIKAANSE REG UITGAWE                   ║
║                                                                      ║
║     Campaign for election within constitutional boundaries           ║
║                                                                      ║
╚══════════════════════════════════════════════════════════════════════╝
"""
    print(banner)


def get_player_input(prompt: str, options: Optional[list] = None) -> str:
    """Get input from player with optional validation"""
    while True:
        response = input(prompt).strip()

        if not options:
            return response

        if response.lower() in [str(o).lower() for o in options]:
            return response

        print(f"Invalid choice. Please choose from: {', '.join(map(str, options))}")


def setup_game() -> PoliticalProcessGame:
    """Setup a new game"""

    print_banner()

    print("\nWelcome to Political Process!")
    print("Welkom by Politieke Proses!")
    print()

    # Choose difficulty
    print("Select difficulty:")
    print("1. Easy (Maklik) - More resources, easier competition")
    print("2. Normal (Normaal) - Balanced challenge")
    print("3. Hard (Moeilik) - Limited resources, tough opponents")
    print()

    diff_choice = get_player_input("Choose (1-3): ", ["1", "2", "3"])

    difficulty_map = {
        "1": Difficulty.EASY,
        "2": Difficulty.NORMAL,
        "3": Difficulty.HARD,
    }
    difficulty = difficulty_map[diff_choice]

    # Create party
    print("\nCreate your political party:")
    party_name = get_player_input("Party name: ")
    party_abbr = get_player_input("Abbreviation (e.g., ABC): ")

    print("\nChoose your ideology:")
    print("1. Far Left (Ver Links)")
    print("2. Left (Links)")
    print("3. Center-Left (Middel-Links)")
    print("4. Center (Middel)")
    print("5. Center-Right (Middel-Regs)")
    print("6. Right (Regs)")
    print()

    ideology_choice = get_player_input("Choose (1-6): ", ["1", "2", "3", "4", "5", "6"])

    ideology_map = {
        "1": PoliticalIdeology.FAR_LEFT,
        "2": PoliticalIdeology.LEFT,
        "3": PoliticalIdeology.CENTER_LEFT,
        "4": PoliticalIdeology.CENTER,
        "5": PoliticalIdeology.CENTER_RIGHT,
        "6": PoliticalIdeology.RIGHT,
    }
    ideology = ideology_map[ideology_choice]

    # Initialize game
    game = PoliticalProcessGame(difficulty=difficulty)
    game.initialize_game(party_name, party_abbr, ideology)

    return game


def show_action_menu() -> None:
    """Show available actions"""

    print("\nAvailable Actions:")
    print()

    actions = [
        (GameActionType.HOLD_RALLY, "1", "Hold Rally (Hou Byeenkoms)"),
        (GameActionType.RUN_AD_CAMPAIGN, "2", "Run Ad Campaign (Advertensie Veldtog)"),
        (GameActionType.DOOR_TO_DOOR, "3", "Door-to-Door Canvassing (Deur-tot-Deur)"),
        (GameActionType.SOCIAL_MEDIA, "4", "Social Media Campaign (Sosiale Media)"),
        (GameActionType.FUNDRAISE, "5", "Fundraise (Fondswerwing)"),
        (GameActionType.RECRUIT_VOLUNTEERS, "6", "Recruit Volunteers (Werf Vrywilligers)"),
        (GameActionType.ANNOUNCE_POLICY, "7", "Announce Policy (Kondig Beleid Aan)"),
        (GameActionType.DEBATE, "8", "Participate in Debate (Debat)"),
        (GameActionType.PRESS_CONFERENCE, "9", "Press Conference (Perskonferensie)"),
    ]

    for action_type, num, description in actions:
        details = CampaignAction.get_action_details(action_type)
        cost = details.get("base_cost")
        if cost:
            print(f"{num}. {description}")
            print(f"   Cost: R{cost.money:,.0f}, {cost.volunteers} volunteers")
        else:
            print(f"{num}. {description}")

    print()
    print("0. End Turn (Eindig Beurt)")
    print()


def execute_player_action(game: PoliticalProcessGame) -> bool:
    """Execute a player action. Returns True if action taken, False if turn ended"""

    if not game.player_party or game.player_party.actions_remaining <= 0:
        print("\nNo actions remaining this turn!")
        return False

    show_action_menu()

    choice = get_player_input("Choose action: ", [str(i) for i in range(10)])

    if choice == "0":
        return False  # End turn

    action_map = {
        "1": GameActionType.HOLD_RALLY,
        "2": GameActionType.RUN_AD_CAMPAIGN,
        "3": GameActionType.DOOR_TO_DOOR,
        "4": GameActionType.SOCIAL_MEDIA,
        "5": GameActionType.FUNDRAISE,
        "6": GameActionType.RECRUIT_VOLUNTEERS,
        "7": GameActionType.ANNOUNCE_POLICY,
        "8": GameActionType.DEBATE,
        "9": GameActionType.PRESS_CONFERENCE,
    }

    action_type = action_map[choice]

    # Check if action requires region
    details = CampaignAction.get_action_details(action_type)
    target_region = None

    if details.get("regional"):
        print("\nSelect target region:")
        regions_list = list(game.regions.values())
        for i, region in enumerate(regions_list, 1):
            support = region.get_support("player_party")
            print(f"{i}. {region.name} (Current support: {support:.1f}%)")

        region_choice = get_player_input(
            f"Choose (1-{len(regions_list)}): ",
            [str(i) for i in range(1, len(regions_list) + 1)]
        )
        target_region = regions_list[int(region_choice) - 1]

    # Policy details for policy announcement
    policy_details = None
    if action_type == GameActionType.ANNOUNCE_POLICY:
        print("\nEnter your policy announcement:")
        policy_details = input("Policy: ").strip()

        if not policy_details:
            print("Policy cannot be empty!")
            return True

    # Execute action
    if game.campaign_engine and game.player_party:
        result = game.campaign_engine.execute_action(
            party=game.player_party,
            action_type=action_type,
            target_region=target_region,
            policy_details=policy_details,
            all_regions=game.regions
        )

        # Display result
        print("\n" + "-" * 70)
        print(f"Result: {result.message}")
        if result.message_af:
            print(f"({result.message_af})")
        print()

        if result.resource_changes:
            for resource, change in result.resource_changes.items():
                if resource == "support":
                    print(f"  Support: {change:+.1f}%")
                elif resource == "money":
                    print(f"  Funds: R{change:+,.0f}")
                elif resource == "volunteers":
                    print(f"  Volunteers: {change:+.0f}")

        if result.constitutional_violation:
            print(f"\n  ⚠ CONSTITUTIONAL VIOLATION!")
            print(f"  {result.constitutional_message}")
            print(f"  Your party's reputation has been damaged!")

        print("-" * 70)

        # Use action
        if result.success:
            game.player_party.use_action()

    return True


def play_turn(game: PoliticalProcessGame) -> None:
    """Play one turn"""

    game.start_turn()

    # Player actions
    while game.player_party and game.player_party.actions_remaining > 0:
        if not execute_player_action(game):
            break

    # AI actions (simplified - they act automatically)
    # In a full implementation, AI would make smart decisions

    # Check for election
    results = game.check_for_election()

    if results:
        input("\nPress Enter to continue...")


def main():
    """Main game loop"""

    # Setup
    game = setup_game()

    print("\nGame starting!")
    print("Your goal: Win the election!")
    print("Manage resources, campaign in regions, and respect the Constitution!")
    print()
    input("Press Enter to begin...")

    # Main loop
    try:
        while not game.is_game_over():
            play_turn(game)

            # Check if player wants to continue
            if game.state.current_turn % 5 == 0:
                cont = get_player_input("\nContinue playing? (y/n): ", ["y", "n", "yes", "no"])
                if cont.lower() in ["n", "no"]:
                    print("\nThanks for playing!")
                    break

    except KeyboardInterrupt:
        print("\n\nGame interrupted. Thanks for playing!")
        return

    # Game over
    print("\n" + "=" * 70)
    print("FINAL RESULTS")
    print("=" * 70)
    print()

    if game.player_party:
        print(f"Final Popularity: {game.player_party.resources.popularity:.1f}%")
        print(f"Seats Won: {game.player_party.seats_held}")
        print(f"Constitutional Violations: {game.player_party.constitutional_violations}")

    if game.election_history:
        last_election = game.election_history[-1]
        if last_election.winning_party_id == "player_party":
            print("\n🎉 VICTORY! You won the election!")
        else:
            winner_name = game.parties[last_election.winning_party_id].name
            print(f"\nYou lost to {winner_name}")

    print("\nThanks for playing Political Process!")
    print("Dankie vir speel!")


if __name__ == "__main__":
    main()
