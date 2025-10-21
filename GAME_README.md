  # Political Process: Afrikaans Law Edition

A political campaign simulation game inspired by "Political Process" where you manage a political party in South Africa, competing in elections while respecting constitutional boundaries.

## Game Overview

Campaign for election, manage resources, make strategic decisions, and compete against AI opponents - all while the Constitution serves as immutable game rules!

### Key Features

- **Resource Management**: Manage campaign funds, volunteers, and popularity
- **Strategic Campaigning**: Choose from 12+ different campaign actions
- **Regional Politics**: Campaign across 5 South African provinces
- **Random Events**: Respond to economic crises, scandals, and opportunities
- **Constitutional Boundaries**: Your actions are validated against the Bill of Rights
- **Election System**: Compete in proportional representation elections
- **Multiple Difficulty Levels**: Easy, Normal, and Hard modes
- **Bilingual**: English and Afrikaans throughout

## How to Play

### Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Make game executable
chmod +x play_game.py
```

### Start Playing

```bash
# Interactive game
python play_game.py

# Quick demo (automated playthrough)
python examples/quick_game.py
```

### Game Flow

1. **Setup Phase**
   - Choose difficulty level
   - Create your political party
   - Select your ideology (Far Left to Right)

2. **Campaign Phase** (20 turns per election)
   - Take 3 actions per turn
   - Manage your resources
   - Respond to random events
   - Build support in regions

3. **Election Day**
   - Votes are counted
   - Seats are allocated
   - Winner determined

4. **Victory/Defeat**
   - Win a majority of seats to form government
   - Or form coalitions to govern

## Campaign Actions

### Outreach & Campaigning

- **Hold Rally** (R25,000, 20 volunteers)
  - Energize supporters in a specific region
  - Gain +5% regional support

- **Run Ad Campaign** (R50,000, 5 volunteers)
  - Television and radio advertisements
  - Gain +8% regional support

- **Door-to-Door Canvassing** (R5,000, 50 volunteers)
  - Personal voter contact
  - Gain +4% regional support

- **Social Media Campaign** (R10,000, 10 volunteers)
  - Targeted online campaigning
  - Gain +6% national support

### Resource Building

- **Fundraise** (R5,000, 10 volunteers)
  - Hold fundraising events
  - Gain R30,000-50,000

- **Recruit Volunteers** (R8,000, 5 volunteers)
  - Build your volunteer base
  - Gain 25-35 new volunteers

### Political Actions

- **Announce Policy** (R15,000, 10 volunteers)
  - Make major policy announcement
  - **WARNING**: Checked against Constitution!
  - Can backfire badly if unconstitutional

- **Debate** (Free, 15 volunteers)
  - Participate in televised debate
  - High risk, high reward
  - Can gain or lose support

- **Press Conference** (R5,000, 8 volunteers)
  - Address the media
  - Gain +5% support

## Constitutional Boundaries

The Constitution serves as the game's rule system. Violating it has serious consequences:

### Protected Rights (Cannot Violate)

- **Equality** (Section 9): No discrimination
- **Human Dignity** (Section 10): Respect for all
- **Privacy** (Section 14): Requires justification for intrusions
- **Freedom of Expression** (Section 16): Cannot restrict speech (except hate speech)

### Penalties for Violations

- Immediate popularity loss (-10 to -20%)
- Negative media coverage
- Loss of support in regions
- Reputation damage (tracked permanently)

### Examples

❌ **Bad Policy**: "Ban all immigration from certain countries"
- Violates equality and non-discrimination
- Major popularity penalty

✅ **Good Policy**: "Strengthen renewable energy infrastructure"
- Constitutional, popular, effective

## Random Events

The game features 10+ random events:

### Economic Events
- Economic boom/recession
- Load shedding crisis
- Investment opportunities

### Social Events
- Service delivery protests
- Labor strikes
- Community movements

### Political Events
- Coalition opportunities
- Opponent scandals
- Corruption allegations

### Constitutional Events
- Court judgments
- Rights challenges
- Constitutional crises

Each event offers **2-4 choice options** with different consequences!

## Regions

Campaign across 5 major regions:

1. **Gauteng** (15M people, 68% turnout)
   - Economic hub, swing region
   - Center ideology

2. **Western Cape** (7M people, 72% turnout)
   - High turnout, swing region
   - Center-right ideology

3. **KwaZulu-Natal** (11.5M people, 65% turnout)
   - Large population, swing region
   - Center-left ideology

4. **Eastern Cape** (6.7M people, 61% turnout)
   - Rural, loyal voters
   - Left ideology

5. **Limpopo** (6M people, 59% turnout)
   - Rural, loyal voters
   - Left ideology

## AI Opponents

Compete against 4 AI parties:

- **ANC** (Center-Left, Moderate aggression)
- **DA** (Center-Right, Balanced strategy)
- **EFF** (Far-Left, Aggressive)
- **FF+** (Right, Defensive)

## Winning the Game

### Victory Conditions

1. **Majority Win**: Get 201+ seats (50%+)
   - Form government alone
   - **ULTIMATE VICTORY**

2. **Plurality Win**: Get most seats but <50%
   - Must form coalition
   - Partial victory

3. **Coalition Partner**: Join winning coalition
   - Influence government
   - Minor victory

### Defeat Conditions

- Finish below 5% vote threshold
- No seats won
- Constitutional violations scandal

## Tips & Strategy

### Early Game (Turns 1-7)
- **Focus on fundraising** to build war chest
- **Recruit volunteers** for later campaigns
- **Build regional presence** in swing regions

### Mid Game (Turns 8-14)
- **Heavy campaigning** in target regions
- **Announce popular policies** (but check Constitution!)
- **Respond to events** wisely

### Late Game (Turns 15-20)
- **All-in on advertising** with accumulated funds
- **Focus on swing regions** for maximum impact
- **Debates** for last-minute boosts

### Constitutional Strategy
- **ALWAYS** check if policy is constitutional
- **NEVER** announce discriminatory policies
- **RESPECT** privacy rights (unless emergency)
- **DEFEND** freedom of expression

### Resource Management
- Keep R50,000+ reserve for emergencies
- Maintain 50+ volunteers for flexibility
- Balance spending vs. popularity gains

## Difficulty Levels

### Easy / Maklik
- Start: R200,000, 100 volunteers, 55% popularity
- Weaker AI opponents
- More frequent positive events

### Normal / Normaal
- Start: R100,000, 50 volunteers, 50% popularity
- Balanced challenge
- Mixed events

### Hard / Moeilik
- Start: R50,000, 30 volunteers, 45% popularity
- Strong AI opponents
- More frequent crises
- Higher constitutional scrutiny

## Technical Details

Built on the Afrikaans Law Simulation framework with:
- Constitutional validator
- Event management system
- Campaign mechanics engine
- Election calculator (proportional representation)
- Turn-based game loop

## Credits

Inspired by:
- Political Process (the game)
- Democracy series
- South African Constitution & electoral system

## License

MIT License - See LICENSE file

---

**Enjoy the game! Geniet die spel!**

*Remember: In democracy, the Constitution is not just a document - it's the rules of the game!*
