from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from typing import Optional, List, Any, Dict
import os
from policy_parser import PolicyParser
from rule_engine import RuleEngine

app = FastAPI(
    title="Credit Policy Match Engine",
    description="REST API for evaluating loan applications against NBFC credit policy rules",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize policy parser and load rules
policy_file_path = os.path.join(os.path.dirname(__file__), 'data', 'policy.txt')
policy_parser = PolicyParser(policy_file_path)
rules = policy_parser.parse()
rule_engine = RuleEngine(rules)


# Pydantic Models
class Applicant(BaseModel):
    age: int = Field(..., description="Applicant's age in years")
    monthly_income: float = Field(..., description="Monthly income in currency")
    employment_type: str = Field(..., description="Employment type: salaried or self_employed")
    credit_score: int = Field(..., description="Credit score (300-900)")
    existing_emi_obligations: float = Field(..., description="Existing EMI obligations")
    city_tier: int = Field(..., description="City tier (1, 2, or 3)")
    employment_years: Optional[float] = Field(None, description="Years of employment/business")


class LoanRequest(BaseModel):
    amount: float = Field(..., description="Requested loan amount")
    tenure_months: int = Field(..., description="Loan tenure in months")
    purpose: str = Field(..., description="Purpose of loan")


class Application(BaseModel):
    application_id: str = Field(..., description="Unique application identifier")
    applicant: Applicant
    loan_request: LoanRequest


class RuleEvaluationResponse(BaseModel):
    rule_id: str
    rule_text: str
    field_checked: str
    applicant_value: Any
    threshold: Any
    result: str
    severity: str


class EvaluationResponse(BaseModel):
    application_id: str
    decision: str
    confidence: float
    rules_evaluated: List[RuleEvaluationResponse]
    summary: str
    failed_rule_ids: List[str]


class RuleResponse(BaseModel):
    rule_id: str
    rule_text: str
    field: str
    operator: str
    threshold: Any
    severity: str
    condition: Optional[str] = None


class RulesListResponse(BaseModel):
    total_rules: int
    rules: List[RuleResponse]


class HealthResponse(BaseModel):
    status: str
    total_rules_loaded: int


class ReloadResponse(BaseModel):
    message: str
    total_rules: int


# API Endpoints
@app.get("/")
async def root():
    """
    Serve the web UI for the Credit Policy Match Engine.
    """
    static_file = os.path.join(os.path.dirname(__file__), 'static', 'index.html')
    if os.path.exists(static_file):
        return FileResponse(static_file)
    return {"message": "Credit Policy Match Engine API", "docs": "/docs"}


@app.get("/rules-view")
async def rules_view():
    """
    Serve the rules browser page.
    """
    rules_file = os.path.join(os.path.dirname(__file__), 'static', 'rules.html')
    if os.path.exists(rules_file):
        return FileResponse(rules_file)
    return {"error": "Rules page not found"}


@app.post("/evaluate", response_model=EvaluationResponse)
async def evaluate_application(application: Application):
    """
    Evaluate a loan application against all policy rules.
    
    Returns a structured decision with every rule evaluated, including pass/fail and reason.
    """
    try:
        # Convert Pydantic model to dict for rule engine
        app_dict = application.model_dump()
        
        # Evaluate application
        result = rule_engine.evaluate(app_dict)
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/rules", response_model=RulesListResponse)
async def get_all_rules():
    """
    List all parsed rules from the policy document.
    """
    try:
        rules_list = [
            {
                "rule_id": rule.rule_id,
                "rule_text": rule.rule_text,
                "field": rule.field,
                "operator": rule.operator,
                "threshold": rule.threshold,
                "severity": rule.severity,
                "condition": rule.condition
            }
            for rule in rules
        ]
        
        return {
            "total_rules": len(rules_list),
            "rules": rules_list
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/rules/{rule_id}", response_model=RuleResponse)
async def get_rule_detail(rule_id: str):
    """
    Get details of a specific rule by ID.
    """
    try:
        rule = next((r for r in rules if r.rule_id == rule_id), None)
        
        if not rule:
            raise HTTPException(status_code=404, detail=f"Rule {rule_id} not found")
        
        return {
            "rule_id": rule.rule_id,
            "rule_text": rule.rule_text,
            "field": rule.field,
            "operator": rule.operator,
            "threshold": rule.threshold,
            "severity": rule.severity,
            "condition": rule.condition
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/policy/reload", response_model=ReloadResponse)
async def reload_policy():
    """
    Re-parse the policy document from file.
    """
    try:
        global rules, rule_engine
        
        # Re-parse the policy file
        rules = policy_parser.parse()
        rule_engine = RuleEngine(rules)
        
        return {
            "message": "Policy reloaded successfully",
            "total_rules": len(rules)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Health check endpoint.
    """
    return {
        "status": "healthy",
        "total_rules_loaded": len(rules)
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)
