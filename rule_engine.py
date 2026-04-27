from typing import List, Dict, Any
from models import Rule, RuleEvaluation


class RuleEngine:
    """
    Evaluates loan applications against credit policy rules.
    """
    
    def __init__(self, rules: List[Rule]):
        self.rules = rules
    
    def evaluate(self, application: Dict[str, Any]) -> Dict[str, Any]:
        """
        Evaluate an application against all rules.
        
        Returns a structured decision with all rule evaluations.
        """
        application_id = application.get('application_id')
        applicant = application.get('applicant', {})
        loan_request = application.get('loan_request', {})
        
        # Compute derived fields
        derived = self._compute_derived_fields(applicant, loan_request)
        
        # Evaluate each rule
        evaluations = []
        failed_rules = []
        
        for rule in self.rules:
            evaluation = self._evaluate_rule(rule, applicant, loan_request, derived)
            evaluations.append(evaluation)
            
            if evaluation.result == "FAIL":
                failed_rules.append(evaluation.rule_id)
        
        # Determine overall decision
        decision, confidence, summary = self._make_decision(evaluations, failed_rules)
        
        return {
            "application_id": application_id,
            "decision": decision,
            "confidence": confidence,
            "rules_evaluated": [e.to_dict() for e in evaluations],
            "summary": summary,
            "failed_rule_ids": failed_rules
        }
    
    def _compute_derived_fields(self, applicant: Dict, loan_request: Dict) -> Dict[str, Any]:
        """
        Compute derived fields needed for rule evaluation.
        """
        derived = {}
        
        # FOIR (Fixed Obligation to Income Ratio)
        monthly_income = applicant.get('monthly_income', 0)
        existing_emi = applicant.get('existing_emi_obligations', 0)
        loan_amount = loan_request.get('amount', 0)
        tenure_months = loan_request.get('tenure_months', 12)
        
        # Calculate EMI (simplified - using reducing balance at 12% annual rate)
        monthly_rate = 0.12 / 12  # Assuming 12% annual interest
        if tenure_months > 0:
            emi = loan_amount * monthly_rate * (1 + monthly_rate) ** tenure_months / \
                  ((1 + monthly_rate) ** tenure_months - 1) if loan_amount > 0 else 0
        else:
            emi = 0
        
        total_emi = existing_emi + emi
        derived['foir'] = total_emi / monthly_income if monthly_income > 0 else 0
        derived['emi'] = emi
        
        # Age at loan maturity
        age = applicant.get('age', 0)
        derived['age_at_maturity'] = age + (tenure_months / 12)
        
        # LTV (Loan to Value) - would need property value, using placeholder
        derived['ltv'] = 0.8  # Placeholder
        
        return derived
    
    def _evaluate_rule(self, rule: Rule, applicant: Dict, loan_request: Dict, 
                      derived: Dict) -> RuleEvaluation:
        """
        Evaluate a single rule against the application.
        """
        # Get the value to check
        applicant_value = self._get_field_value(rule.field, applicant, loan_request, derived)
        
        # Check if rule has a condition that must be met first
        if rule.condition:
            if not self._check_condition(rule.condition, applicant, loan_request, derived):
                # Condition not met, rule doesn't apply - mark as PASS
                return RuleEvaluation(
                    rule_id=rule.rule_id,
                    rule_text=rule.rule_text,
                    field_checked=rule.field,
                    applicant_value=applicant_value,
                    threshold=rule.threshold,
                    result="PASS",
                    severity=rule.severity
                )
        
        # Evaluate the rule
        result = self._check_rule(applicant_value, rule.operator, rule.threshold)
        
        return RuleEvaluation(
            rule_id=rule.rule_id,
            rule_text=rule.rule_text,
            field_checked=rule.field,
            applicant_value=applicant_value,
            threshold=rule.threshold,
            result="PASS" if result else "FAIL",
            severity=rule.severity
        )
    
    def _get_field_value(self, field: str, applicant: Dict, loan_request: Dict, 
                        derived: Dict) -> Any:
        """
        Get the value of a field from applicant, loan_request, or derived fields.
        """
        # Check derived fields first
        if field in derived:
            return derived[field]
        
        # Check applicant fields
        if field in applicant:
            return applicant[field]
        
        # Check loan request fields (map some field names)
        field_mapping = {
            'loan_amount': 'amount',
            'loan_tenure': 'tenure_months',
            'loan_purpose': 'purpose'
        }
        
        mapped_field = field_mapping.get(field, field)
        if mapped_field in loan_request:
            return loan_request[mapped_field]
        
        # Special handling for specific fields
        if field == 'employment_years':
            # Would need to be in applicant data
            return applicant.get('employment_years', 0)
        
        return None
    
    def _check_condition(self, condition: str, applicant: Dict, loan_request: Dict, 
                        derived: Dict) -> bool:
        """
        Check if a conditional clause is satisfied.
        """
        try:
            # Parse simple conditions like "loan_amount > 250000"
            if '>' in condition:
                parts = condition.split('>')
                field = parts[0].strip()
                threshold = float(parts[1].strip())
                value = self._get_field_value(field, applicant, loan_request, derived)
                return value is not None and value > threshold
            elif '<' in condition:
                parts = condition.split('<')
                field = parts[0].strip()
                threshold = float(parts[1].strip())
                value = self._get_field_value(field, applicant, loan_request, derived)
                return value is not None and value < threshold
            elif '=' in condition:
                parts = condition.split('=')
                field = parts[0].strip()
                expected = parts[1].strip().strip('"\'')
                value = self._get_field_value(field, applicant, loan_request, derived)
                return value is not None and str(value) == expected
        except:
            pass
        
        return True  # If we can't parse, assume condition is met
    
    def _check_rule(self, value: Any, operator: str, threshold: Any) -> bool:
        """
        Check if a value passes the rule based on operator and threshold.
        """
        if value is None:
            return False
        
        try:
            if operator == ">=":
                return float(value) >= float(threshold)
            elif operator == "<=":
                return float(value) <= float(threshold)
            elif operator == ">":
                return float(value) > float(threshold)
            elif operator == "<":
                return float(value) < float(threshold)
            elif operator == "==":
                return value == threshold
            elif operator == "!=":
                return value != threshold
            elif operator == "BETWEEN":
                if isinstance(threshold, dict):
                    min_val = threshold.get('min')
                    max_val = threshold.get('max')
                    return min_val <= float(value) <= max_val
                return False
            elif operator == "IN":
                if isinstance(threshold, list):
                    return value in threshold
                return False
            elif operator == "CONDITION":
                # For conditional rules, we evaluate the full text
                return True
            elif operator == "BENEFIT":
                # Benefits always pass
                return True
            else:
                return False
        except (ValueError, TypeError):
            return False
    
    def _make_decision(self, evaluations: List[RuleEvaluation], 
                      failed_rules: List[str]) -> tuple:
        """
        Make the final decision based on rule evaluations.
        
        Logic:
        - APPROVED: Zero failures
        - NEEDS_REVIEW: Any MEDIUM failure
        - REJECTED: Any HIGH failure
        """
        if not failed_rules:
            return "APPROVED", 1.0, "Application passes all policy rules."
        
        # Check severity of failed rules
        high_failures = []
        medium_failures = []
        low_failures = []
        
        for evaluation in evaluations:
            if evaluation.result == "FAIL":
                if evaluation.severity == "HIGH":
                    high_failures.append(evaluation.rule_id)
                elif evaluation.severity == "MEDIUM":
                    medium_failures.append(evaluation.rule_id)
                else:
                    low_failures.append(evaluation.rule_id)
        
        # Calculate confidence (inverse of failure ratio)
        total_rules = len(evaluations)
        failed_count = len(failed_rules)
        confidence = round(1 - (failed_count / total_rules), 2) if total_rules > 0 else 0
        
        # Determine decision
        if high_failures:
            count = len(high_failures)
            summary = f"Application fails {count} high-severity rule{'s' if count > 1 else ''}. Rejected."
            return "REJECTED", confidence, summary
        elif medium_failures:
            count = len(medium_failures)
            summary = f"Application fails {count} medium-severity rule{'s' if count > 1 else ''}. Manual review recommended."
            return "NEEDS_REVIEW", confidence, summary
        else:
            count = len(low_failures)
            summary = f"Application fails {count} low-severity rule{'s' if count > 1 else ''}. Manual review recommended."
            return "NEEDS_REVIEW", confidence, summary
