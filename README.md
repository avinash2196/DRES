# Decision Rules Evaluation Service (DRES)

## Overview

DRES is a deterministic rule-based backend system for evaluating structured input data using configurable, versioned rules. It produces computed decision outcomes and inline execution traces without storing debug information in the database.

## Architecture Overview

DRES consists of the following components:

- **API Layer** (`api/`): FastAPI endpoints for evaluation, record retrieval, and rule management.
- **Database Layer** (`db/`): SQLAlchemy models for data persistence.
- **Rules Engine** (`rules/`): Deterministic rule evaluation logic.
- **Services** (`services/`): Business logic services.
- **Scripts** (`scripts/`): Database initialization and seeding scripts.

The system evaluates rules in priority order, applying actions and classifications based on condition evaluations, with support for overrides.

## Database Schema Explanation

### Tables

1. **input_records**: Stores input data payloads.
   - `id` (Primary Key)
   - `data` (JSONB): The input payload
   - `created_at` (Timestamp)

2. **rule_sets**: Groups of rules.
   - `id` (Primary Key)
   - `name`
   - `description`

3. **rule_versions**: Versioned sets of rules.
   - `id` (Primary Key)
   - `rule_set_id` (Foreign Key to rule_sets)
   - `version` (e.g., "1.0.0")
   - `is_active` (Boolean: only one active version)
   - `created_at`

4. **rules**: Individual rules.
   - `id` (Primary Key)
   - `rule_version_id` (Foreign Key)
   - `rule_id` (Unique identifier, e.g., "REQ_001")
   - `name`
   - `type` (VALIDATION, THRESHOLD, CLASSIFICATION, OVERRIDE)
   - `priority` (Integer: lower number = higher priority)
   - `action` (APPROVE, REJECT, NONE)
   - `classification` (NONE, LEVEL_1, LEVEL_2, LEVEL_3)
   - `override` (Boolean)

5. **rule_conditions**: Conditions for rules.
   - `id` (Primary Key)
   - `rule_id` (Foreign Key to rules)
   - `field` (JSON path in input data)
   - `operator` (EXISTS, NOT_EXISTS, >, <, >=, <=, ==, !=)
   - `value` (String value for comparison)

6. **evaluations**: Stores final outcomes (no traces).
   - `id` (Primary Key)
   - `record_id` (Foreign Key to input_records)
   - `rule_version_id` (Foreign Key)
   - `decision_status` (APPROVED, REJECTED)
   - `classification` (NONE, LEVEL_1, LEVEL_2, LEVEL_3)
   - `created_at`

### Indexes
- rule_versions.is_active
- rules.rule_version_id, priority
- rule_conditions.rule_id

### Rule Version Activation
Only one rule version can be active at a time. The `is_active` flag controls which version is used for evaluations.

## SQL DDL

```sql
CREATE TABLE input_records (
    id SERIAL PRIMARY KEY,
    data JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE rule_sets (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255),
    description TEXT
);

CREATE TABLE rule_versions (
    id SERIAL PRIMARY KEY,
    rule_set_id INTEGER REFERENCES rule_sets(id),
    version VARCHAR(50),
    is_active BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE rules (
    id SERIAL PRIMARY KEY,
    rule_version_id INTEGER REFERENCES rule_versions(id),
    rule_id VARCHAR(50) UNIQUE,
    name VARCHAR(255),
    type VARCHAR(50),
    priority INTEGER,
    action VARCHAR(50),
    classification VARCHAR(50),
    override BOOLEAN DEFAULT FALSE
);

CREATE TABLE rule_conditions (
    id SERIAL PRIMARY KEY,
    rule_id INTEGER REFERENCES rules(id),
    field VARCHAR(255),
    operator VARCHAR(50),
    value VARCHAR(255)
);

CREATE TABLE evaluations (
    id SERIAL PRIMARY KEY,
    record_id INTEGER REFERENCES input_records(id),
    rule_version_id INTEGER REFERENCES rule_versions(id),
    decision_status VARCHAR(50),
    classification VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_rule_versions_active ON rule_versions(is_active);
CREATE INDEX idx_rules_version_priority ON rules(rule_version_id, priority);
CREATE INDEX idx_rule_conditions_rule ON rule_conditions(rule_id);
```

## SQL Seed Scripts

```sql
-- Insert rule set
INSERT INTO rule_sets (name, description) VALUES ('Default Rules', 'Default rule set');

-- Insert active rule version
INSERT INTO rule_versions (rule_set_id, version, is_active) VALUES (1, '1.0.0', TRUE);

-- Insert rules
INSERT INTO rules (rule_version_id, rule_id, name, type, priority, action, classification, override) VALUES
(1, 'REQ_001', 'Required Field Check', 'VALIDATION', 1, 'REJECT', 'NONE', FALSE),
(1, 'THR_001', 'Age Threshold', 'THRESHOLD', 2, 'REJECT', 'NONE', FALSE),
(1, 'CLS_001', 'High Score Classification', 'CLASSIFICATION', 3, 'NONE', 'LEVEL_3', FALSE),
(1, 'CLS_002', 'Medium Score Classification', 'CLASSIFICATION', 4, 'NONE', 'LEVEL_2', FALSE),
(1, 'CLS_003', 'Low Score Classification', 'CLASSIFICATION', 5, 'NONE', 'LEVEL_1', FALSE),
(1, 'OVR_001', 'High Risk Override', 'OVERRIDE', 6, 'REJECT', 'NONE', TRUE);

-- Insert conditions
INSERT INTO rule_conditions (rule_id, field, operator, value) VALUES
(1, 'name', 'EXISTS', ''),
(2, 'age', '>', '18'),
(3, 'score', '>', '80'),
(4, 'score', '>', '60'),
(5, 'score', '>', '40'),
(6, 'risk', '==', 'high');

-- Insert sample input records
INSERT INTO input_records (data) VALUES
('{"age": 20, "score": 50}'),  -- Missing name -> REJECT
('{"name": "John", "age": 16, "score": 50}'),  -- Age < 18 -> REJECT
('{"name": "Jane", "age": 25, "score": 85}'),  -- Score > 80 -> APPROVED LEVEL_3
('{"name": "Bob", "age": 30, "score": 70}'),  -- Score > 60 -> APPROVED LEVEL_2
('{"name": "Alice", "age": 22, "score": 45}'),  -- Score > 40 -> APPROVED LEVEL_1
('{"name": "Eve", "age": 28, "score": 90, "risk": "high"}');  -- High risk -> REJECT
```

## Setup

1. Install Python 3.11+
2. Install dependencies: `pip install -r requirements.txt`
3. Set up PostgreSQL database
4. Copy `.env.example` to `.env` and update `DATABASE_URL`
5. Run database migrations: `python scripts/init_db.py`
6. Seed data: `python scripts/seed_db.py`
7. Run the server: `uvicorn api.main:app --reload`

## API Endpoints

### POST /evaluate
Evaluates input data using active rules.

**Request Body:**
```json
{
  "record_id": 1
}
```
or
```json
{
  "data": {"name": "Test", "age": 25, "score": 75}
}
```

**Response:**
```json
{
  "evaluation_id": 1,
  "decision_status": "APPROVED",
  "classification": "LEVEL_2",
  "rule_version": "1.0.0",
  "debug_notes": [
    {
      "rule_id": "REQ_001",
      "rule_name": "Required Field Check",
      "rule_type": "VALIDATION",
      "rule_version": "1.0.0",
      "priority": 1,
      "evaluation_expression": "name EXISTS ",
      "input_values_used": ["name"],
      "evaluation_result": "PASS",
      "intermediate_values": {"name EXISTS": true},
      "outcome_effect": null,
      "message_code": null,
      "execution_order": 1
    }
  ]
}
```

### GET /records/{record_id}
Retrieves input record data.

### GET /rules
Returns active rules with conditions.

### GET /health
Health check endpoint.

## Example curl Commands

```bash
# Evaluate existing record
curl -X POST http://localhost:8000/evaluate \
  -H "Content-Type: application/json" \
  -d '{"record_id": 1}'

# Evaluate new data
curl -X POST http://localhost:8000/evaluate \
  -H "Content-Type: application/json" \
  -d '{"data": {"name": "Test", "age": 25, "score": 75}}'

# Get record
curl http://localhost:8000/records/1

# Get rules
curl http://localhost:8000/rules

# Health check
curl http://localhost:8000/health
```

## Sample Data Scenarios

1. **Rejected due to missing required field**: Record 1 (missing "name")
2. **Rejected due to threshold violation**: Record 2 (age 16 < 18)
3. **Approved with LEVEL_3 classification**: Record 3 (score 85 > 80)
4. **Approved with LEVEL_2 classification**: Record 4 (score 70 > 60)
5. **Approved with LEVEL_1 classification**: Record 5 (score 45 > 40)
6. **Override rule forces rejection**: Record 6 (high risk overrides high score)

For different rule versions, create a new rule_version with modified rules and set is_active accordingly.