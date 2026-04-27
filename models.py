from dataclasses import dataclass
from typing import Any, Optional


@dataclass
class Rule:
    """
    Represents a single credit policy rule.
    """
    rule_id: str
    rule_text: str
    field: str
    operator: str
    threshold: Any
    severity: str
    condition: Optional[str] = None
    
    def __repr__(self):
        return f"Rule({self.rule_id}, {self.field} {self.operator} {self.threshold}, severity={self.severity})"


@dataclass
class RuleEvaluation:
    """
    Result of evaluating a single rule against an application.
    """
    rule_id: str
    rule_text: str
    field_checked: str
    applicant_value: Any
    threshold: Any
    result: str  # PASS or FAIL
    severity: str
    
    def to_dict(self):
        return {
            "rule_id": self.rule_id,
            "rule_text": self.rule_text,
            "field_checked": self.field_checked,
            "applicant_value": self.applicant_value,
            "threshold": self.threshold,
            "result": self.result,
            "severity": self.severity
        }
