#!/usr/bin/env python3
"""
Quick Game Example - Automated playthrough demonstration

This demonstrates the game mechanics without player input.
"""

from src.game.engine import PoliticalProcessGame
from src.game import Difficulty, ActionType as GameActionType
from src.game.entities import PoliticalIdeology
import random


def main():
    print("=" * 70)
    print("POLITICAL PROCESS - QUICK DEMO")
    print("=" * 70)
    print()

    # Create game
    game = PoliticalProcessGame(difficulty=Difficulty.NORMAL)
    game.initialize_game(
        player_party_name="People's Democratic Party",
        player_party_abbr="PDP",
        player_ideology=PoliticalIdeology.CENTER_LEFT
    )

    print("\nStarting automated demo playthrough...")
    print("The AI will play 20 turns leading to an election.")
    print()
    input("Press Enter to continue...")

    # Play 20 turns (one election cycle)
    for turn in range(20):
        game.start_turn()

        # Take some actions
        if game.player_party and game.campaign_engine:
            actions_this_turn = min(3, game.player_party.actions_remaining)

            for _ in range(actions_this_turn):
                # Choose random action
                action_types = [
                    GameActionType.HOLD_RALLY,
                    GameActionType.RUN_AD_CAMPAIGN,
                    GameActionType.SOCIAL_MEDIA,
                    GameActionType.FUNDRAISE,
                    GameActionType.RECRUIT_VOLUNTEERS,
                ]

                action_type = random.choice(action_types)

                # Choose random region if needed
                from src.game.campaign import CampaignAction
                details = CampaignAction.get_action_details(action_type)

                target_region = None
                if details.get("regional"):
                    target_region = random.choice(list(game.regions.values()))

                # Execute
                result = game.campaign_engine.execute_action(
                    party=game.player_party,
                    action_type=action_type,
                    target_region=target_region,
                )

                if result.success:
                    print(f"  Action: {details['name']} - {result.message}")
                    game.player_party.use_action()

        # Check for election
        results = game.check_for_election()

        if results:
            break

    print("\n" + "=" * 70)
    print("DEMO COMPLETE")
    print("=" * 70)
    print()

    if game.player_party:
        print(f"Your Party: {game.player_party.name}")
        print(f"Final Popularity: {game.player_party.resources.popularity:.1f}%")
        print(f"Seats Won: {game.player_party.seats_held}")
        print(f"Final Funds: R{game.player_party.resources.money:,.0f}")
        print()

    if game.election_history:
        last_election = game.election_history[-1]
        if last_election.winning_party_id == "player_party":
            print("🎉 Your party WON the election!")
        else:
            winner = game.parties[last_election.winning_party_id]
            print(f"Your party lost to {winner.name}")
            player_vote = last_election.national_results.get("player_party", 0)
            print(f"Your vote share: {player_vote:.1f}%")

    print()
    print("To play interactively, run: python play_game.py")


if __name__ == "__main__":
    main()
