# Credit Policy Match Engine

A FastAPI-based REST API system that evaluates loan applications against NBFC credit policy rules. The system parses natural language policy documents, extracts structured rules, and provides automated application evaluation with full explainability.

## Features

- **Policy Parser**: Automatically extracts structured rules from natural language policy documents
- **Rule Engine**: Evaluates loan applications against 20+ policy rules
- **Decision Logic**: Automatic approval/rejection/review decisions based on rule failures
- **Explainability**: Every rule evaluation includes applicant values, thresholds, and pass/fail status
- **REST API**: Clean FastAPI endpoints with automatic OpenAPI documentation
- **Type Validation**: Pydantic models for request/response validation
- **Auto Documentation**: Interactive API docs at `/docs` and `/redoc`
- **Derived Field Calculation**: Automatically computes FOIR, age at maturity, EMI, etc.

## Architecture

```
CreditPolicyMatch/
├── app.py                 # FastAPI REST API server
├── models.py              # Data models (Rule, RuleEvaluation)
├── policy_parser.py       # Natural language policy parser
├── rule_engine.py         # Application evaluation engine
├── data/
│   └── policy.txt         # Credit policy rules document
├── requirements.txt       # Python dependencies
├── test_api.py           # API test suite
└── sample_request.json   # Sample application
```

## Installation

1. **Clone the repository** (if not already done):
   ```bash
   cd c:\Users\AM35902\Downloads\fullstack proj\CreditPolicyMatch
   ```

2. **Create a virtual environment** (recommended):
   ```bash
   python -m venv venv
   venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

### Start the Server

```bash
uvicorn app:app --reload --host 0.0.0.0 --port 5000
```

Or simply:
```bash
python app.py
```

The server will start on `http://localhost:5000`

**Access Interactive API Documentation:**
- Swagger UI: `http://localhost:5000/docs`
- ReDoc: `http://localhost:5000/redoc`

### API Endpoints

#### 1. Evaluate Application
**POST** `/evaluate`

Evaluate a loan application against all policy rules.

**Request Body**:
```json
{
  "application_id": "APP-2024-00192",
  "applicant": {
    "age": 34,
    "monthly_income": 45000,
    "employment_type": "salaried",
    "credit_score": 680,
    "existing_emi_obligations": 8000,
    "city_tier": 2,
    "employment_years": 5
  },
  "loan_request": {
    "amount": 300000,
    "tenure_months": 36,
    "purpose": "home_renovation"
  }
}
```

**Response**:
```json
{
  "application_id": "APP-2024-00192",
  "decision": "NEEDS_REVIEW",
  "confidence": 0.74,
  "rules_evaluated": [
    {
      "rule_id": "R-04",
      "rule_text": "Applicants with loan amount above 2,50,000 must have a credit score of at least 700",
      "field_checked": "credit_score",
      "applicant_value": 680,
      "threshold": 700,
      "result": "FAIL",
      "severity": "HIGH"
    }
  ],
  "summary": "Application fails 1 high-severity rule. Rejected.",
  "failed_rule_ids": ["R-04"]
}
```

#### 2. List All Rules
**GET** `/rules`

Get all parsed policy rules.

**Response**:
```json
{
  "total_rules": 20,
  "rules": [
    {
      "rule_id": "R-01",
      "rule_text": "Applicant age must be between 21 and 65 years",
      "field": "age",
      "operator": "BETWEEN",
      "threshold": {"min": 21, "max": 65},
      "severity": "HIGH"
    }
  ]
}
```

#### 3. Get Specific Rule
**GET** `/rules/{rule_id}`

Get details of a specific rule.

**Example**: `GET /rules/R-04`

#### 4. Reload Policy
**POST** `/policy/reload`

Re-parse the policy document from file.

#### 5. Health Check
**GET** `/health`

Check API status and rule count.

## Testing

Run the comprehensive test suite:

```bash
python test_api.py
```

Or test with curl:

```bash
curl -X POST http://localhost:5000/evaluate ^
  -H "Content-Type: application/json" ^
  -d @sample_request.json
```

## Decision Logic

The system makes decisions based on rule severity:

- **APPROVED**: Zero rule failures
- **NEEDS_REVIEW**: Any MEDIUM or LOW severity failure
- **REJECTED**: Any HIGH severity failure

## Derived Fields

The engine automatically computes:

- **FOIR** (Fixed Obligation to Income Ratio): `(existing_emi + new_emi) / monthly_income`
- **Age at Maturity**: `current_age + (tenure_months / 12)`
- **EMI**: Calculated using reducing balance method at 12% annual rate

## Policy Rules

The system evaluates 20 rules including:

- **R-01**: Age between 21-65 years [HIGH]
- **R-04**: Credit score >= 700 for loans > 2,50,000 [HIGH]
- **R-07**: FOIR must not exceed 50% [MEDIUM]
- **R-11**: Age at maturity between 21-60 years [HIGH]
- **R-15**: Tier-1 salaried applicants get 0.25% rate benefit [LOW]

See `data/policy.txt` for complete rule list.

## Technical Stack

- **Python 3.8+**
- **FastAPI 0.109**: Modern, high-performance REST API framework
- **Uvicorn**: ASGI server with async support
- **Pydantic 2.5**: Data validation using Python type annotations

## Future Enhancements

- [ ] GenAI integration using Ollama/llama.cpp for rule extraction
- [ ] Support for PDF/Word policy documents
- [ ] Database persistence for applications and decisions
- [ ] Advanced analytics and reporting
- [ ] Multi-language support
- [ ] Rate benefit calculation engine

## License

MIT License

## Author

Built for NBFC credit policy automation challenge.