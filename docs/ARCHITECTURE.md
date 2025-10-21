# Architecture Documentation

## System Overview

The Afrikaans Law Simulation System is a rule-based framework designed to model legal scenarios within constitutional boundaries.

## Core Components

### 1. Models Layer (`src/models/`)

Defines the core data structures:

- **LegalEntity**: Base class for all legal entities
  - Person: Natural persons with rights and obligations
  - Organization: Legal entities (companies, NPOs, etc.)
  - GovernmentBody: State institutions and agencies

- **Constitutional Law**: Models constitutional principles and rules
  - Bill of Rights
  - Constitutional constraints
  - Fundamental freedoms

- **Legal Action**: Represents actions that can be validated
  - Civil actions
  - Administrative actions
  - Judicial proceedings

### 2. Engine Layer (`src/engine/`)

The simulation execution engine:

- **SimulationEngine**: Main orchestrator
  - Validates actions against constitutional boundaries
  - Enforces legal constraints
  - Tracks simulation state

- **RuleValidator**: Constitutional compliance checker
  - Evaluates actions against Bill of Rights
  - Checks for constitutional violations
  - Provides reasoning for decisions

- **StateManager**: Maintains simulation state
  - Tracks entities and their states
  - Records events and outcomes
  - Generates audit trails

### 3. Simulations Layer (`src/simulations/afrikaans_law/`)

Pre-built scenarios and templates:

- **LegalScenario**: Base scenario framework
- **ConstitutionalCases**: Constitutional law cases
- **CivilMatters**: Civil law simulations
- **AdministrativeActions**: Government action simulations

### 4. Configuration Layer (`config/`)

YAML/JSON files defining:

- Constitutional rules and principles
- Legal constraints and boundaries
- Validation rules
- Simulation parameters

## Data Flow

```
User Input
    ↓
LegalScenario
    ↓
SimulationEngine
    ↓
RuleValidator ←→ Constitutional Rules (config/)
    ↓
StateManager
    ↓
Simulation Result
```

## Constitutional Boundary Enforcement

The system enforces boundaries through:

1. **Pre-validation**: Check actions before execution
2. **Constitutional Constraints**: Hard limits from Bill of Rights
3. **Legal Principles**: Application of rule of law
4. **Audit Trail**: Track all validations and decisions

## Design Principles

- **Constitutional Supremacy**: Constitution is the supreme law
- **Immutability**: Constitutional rules cannot be overridden
- **Transparency**: All decisions must be explainable
- **Extensibility**: Easy to add new scenarios and rules
- **Type Safety**: Use Pydantic for validation

## Extension Points

- Add new legal entities by extending `LegalEntity`
- Create custom scenarios by extending `LegalScenario`
- Add validation rules in config files
- Implement new validators for specific legal domains
