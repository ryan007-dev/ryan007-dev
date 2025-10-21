"""Election system for Political Process game"""

from typing import Dict, List, Optional
import random
from datetime import datetime

from .entities import PoliticalParty, Region, ElectionResults


class ElectionSystem:
    """Handles election mechanics and vote calculation"""

    def __init__(self, regions: Dict[str, Region], parties: Dict[str, PoliticalParty]):
        self.regions = regions
        self.parties = parties

    def hold_election(self, turn_number: int) -> ElectionResults:
        """Conduct an election and return results"""

        print("\n" + "=" * 70)
        print("ELECTION DAY / VERKIESING DAG")
        print("=" * 70)
        print()

        # Calculate votes by region
        regional_results = {}
        total_votes = 0

        for region_id, region in self.regions.items():
            print(f"Counting votes in {region.name}...")

            # Calculate votes for each party in this region
            region_votes = {}
            region_total = 0

            for party_id, party in self.parties.items():
                # Base: regional support
                base_support = region.get_support(party_id)

                # Modifiers
                # 1. National popularity
                popularity_modifier = (party.resources.popularity - 50) / 100.0 * 10

                # 2. Resource advantage (money, volunteers)
                resource_modifier = min(party.resources.money / 500000.0 * 5, 10.0)
                resource_modifier += min(party.resources.volunteers / 200.0 * 3, 5.0)

                # 3. Campaign presence in region
                presence = party.regional_presence.get(region_id, 0.0)
                presence_modifier = presence / 10.0

                # 4. Random variance
                variance = random.uniform(-5, 5)

                # Calculate final vote share
                vote_share = base_support + popularity_modifier + resource_modifier / 3 + presence_modifier + variance
                vote_share = max(0.0, min(100.0, vote_share))

                region_votes[party_id] = vote_share

            # Normalize to 100%
            total_share = sum(region_votes.values())
            if total_share > 0:
                region_votes = {
                    party_id: (share / total_share) * 100.0
                    for party_id, share in region_votes.items()
                }

            # Calculate actual votes
            turnout = region.voter_turnout_base + random.uniform(-5, 5)
            turnout = max(40.0, min(85.0, turnout))  # Realistic range

            votes_cast = int(region.population * (turnout / 100.0))
            total_votes += votes_cast

            regional_results[region_id] = region_votes

            # Print regional results
            print(f"  {region.name}: {turnout:.1f}% turnout")
            for party_id, vote_pct in sorted(region_votes.items(), key=lambda x: x[1], reverse=True):
                party_name = self.parties[party_id].abbreviation
                print(f"    {party_name}: {vote_pct:.1f}%")
            print()

        # Calculate national results (weighted by population)
        national_results = {}

        for party_id in self.parties.keys():
            weighted_vote = 0.0
            total_population = sum(r.population for r in self.regions.values())

            for region_id, region in self.regions.items():
                vote_pct = regional_results[region_id].get(party_id, 0.0)
                weight = region.population / total_population
                weighted_vote += vote_pct * weight

            national_results[party_id] = weighted_vote

        # Allocate seats (simplified proportional representation)
        total_seats = 400  # Like SA National Assembly
        seats_won = self._allocate_seats(national_results, total_seats)

        # Determine winner
        winning_party_id = max(seats_won.items(), key=lambda x: x[1])[0]
        majority_achieved = seats_won[winning_party_id] > total_seats / 2
        coalition_needed = not majority_achieved

        # Create results object
        results = ElectionResults(
            election_id=f"election_{turn_number}",
            election_date=datetime.now().strftime("%Y-%m-%d"),
            turn_number=turn_number,
            national_results=national_results,
            seats_won=seats_won,
            regional_results=regional_results,
            winning_party_id=winning_party_id,
            majority_achieved=majority_achieved,
            coalition_needed=coalition_needed,
            total_votes_cast=total_votes,
            turnout_percentage=sum(r.voter_turnout_base for r in self.regions.values()) / len(self.regions),
        )

        # Print national results
        print("=" * 70)
        print("NATIONAL RESULTS / NASIONALE RESULTATE")
        print("=" * 70)
        print()

        sorted_results = sorted(national_results.items(), key=lambda x: x[1], reverse=True)

        for party_id, vote_pct in sorted_results:
            party = self.parties[party_id]
            seats = seats_won.get(party_id, 0)
            print(f"{party.name:30s} {vote_pct:6.2f}%  |  {seats:3d} seats")

        print()
        print(f"Total votes cast: {total_votes:,}")
        print(f"Winner: {self.parties[winning_party_id].name}")

        if majority_achieved:
            print("MAJORITY GOVERNMENT / MEERDERHEIDSREGERING")
        else:
            print("COALITION REQUIRED / KOALISIE VEREIS")

        print()
        print("=" * 70)

        return results

    def _allocate_seats(self, vote_percentages: Dict[str, float], total_seats: int) -> Dict[str, int]:
        """Allocate seats using proportional representation"""

        # Filter parties above threshold (0.5% like in SA)
        threshold = 0.5
        qualified_parties = {
            party_id: pct
            for party_id, pct in vote_percentages.items()
            if pct >= threshold
        }

        if not qualified_parties:
            # Give all seats to top party if no one qualifies
            top_party = max(vote_percentages.items(), key=lambda x: x[1])[0]
            return {top_party: total_seats}

        # Allocate seats proportionally
        total_qualified_votes = sum(qualified_parties.values())

        seats = {}
        seats_allocated = 0

        for party_id, vote_pct in qualified_parties.items():
            proportion = vote_pct / total_qualified_votes
            party_seats = int(proportion * total_seats)
            seats[party_id] = party_seats
            seats_allocated += party_seats

        # Distribute remaining seats to parties with largest remainders
        remaining_seats = total_seats - seats_allocated

        if remaining_seats > 0:
            remainders = []
            for party_id, vote_pct in qualified_parties.items():
                proportion = vote_pct / total_qualified_votes
                exact_seats = proportion * total_seats
                remainder = exact_seats - seats[party_id]
                remainders.append((party_id, remainder))

            # Sort by remainder (largest first)
            remainders.sort(key=lambda x: x[1], reverse=True)

            # Allocate remaining seats
            for i in range(remaining_seats):
                party_id = remainders[i % len(remainders)][0]
                seats[party_id] += 1

        return seats

    def apply_election_results(self, results: ElectionResults) -> None:
        """Apply election results to parties"""

        for party_id, seats in results.seats_won.items():
            party = self.parties[party_id]
            party.seats_held = seats

            # Winner becomes government
            if party_id == results.winning_party_id:
                party.in_government = True
            else:
                party.in_government = False

        # Reset some resources after election
        for party in self.parties.values():
            # Parties get some base funding after election
            party.resources.money += party.seats_held * 5000.0
