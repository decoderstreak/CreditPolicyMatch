import re
from typing import List
from models import Rule


class PolicyParser:
    """
    Parses credit policy documents and extracts structured rules.
    """
    
    def __init__(self, policy_file_path: str):
        self.policy_file_path = policy_file_path
    
    def parse(self) -> List[Rule]:
        """
        Parse the policy file and extract all rules.
        Returns a list of Rule objects.
        """
        rules = []
        
        try:
            with open(self.policy_file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Extract rules using regex pattern
            # Pattern: Rule R-XX [SEVERITY]: rule description
            pattern = r'Rule\s+(R-\d+)\s+\[(\w+)\]:\s+(.+?)(?=Rule\s+R-|\Z)'
            matches = re.findall(pattern, content, re.DOTALL)
            
            for match in matches:
                rule_id = match[0]
                severity = match[1]
                rule_text = match[2].strip()
                
                # Parse the rule to extract field, operator, and threshold
                rule = self._parse_rule_details(rule_id, severity, rule_text)
                if rule:
                    rules.append(rule)
        
        except FileNotFoundError:
            raise Exception(f"Policy file not found at {self.policy_file_path}")
        except Exception as e:
            raise Exception(f"Error parsing policy file: {str(e)}")
        
        return rules
    
    def _parse_rule_details(self, rule_id: str, severity: str, rule_text: str) -> Rule:
        """
        Extract structured details from a rule's text description.
        """
        # Normalize the text
        text_lower = rule_text.lower()
        
        # Rule patterns and their field mappings
        if 'credit score' in text_lower:
            return self._parse_credit_score_rule(rule_id, severity, rule_text, text_lower)
        elif 'foir' in text_lower or 'fixed obligation to income ratio' in text_lower:
            return self._parse_foir_rule(rule_id, severity, rule_text, text_lower)
        elif 'age' in text_lower and 'maturity' in text_lower:
            return self._parse_age_maturity_rule(rule_id, severity, rule_text, text_lower)
        elif 'salaried' in text_lower and 'tier-1' in text_lower:
            return self._parse_rate_benefit_rule(rule_id, severity, rule_text, text_lower)
        elif 'age' in text_lower:
            return self._parse_age_rule(rule_id, severity, rule_text, text_lower)
        elif 'income' in text_lower and 'minimum' in text_lower:
            return self._parse_income_rule(rule_id, severity, rule_text, text_lower)
        elif 'employment' in text_lower or 'work experience' in text_lower:
            return self._parse_employment_rule(rule_id, severity, rule_text, text_lower)
        elif 'loan amount' in text_lower or 'loan tenure' in text_lower:
            return self._parse_loan_rule(rule_id, severity, rule_text, text_lower)
        else:
            # Generic rule - try to extract any numerical thresholds
            return Rule(rule_id, rule_text, "unknown", "CONDITION", None, severity, rule_text)
    
    def _parse_credit_score_rule(self, rule_id: str, severity: str, rule_text: str, text_lower: str) -> Rule:
        """Parse credit score related rules."""
        # Extract threshold
        score_match = re.search(r'(\d+)', rule_text)
        threshold = int(score_match.group(1)) if score_match else 700
        
        # Check for conditional rules (e.g., loan amount > X)
        condition = None
        if 'loan amount' in text_lower:
            amount_match = re.search(r'(\d[\d,]+)', rule_text)
            if amount_match:
                condition = f"loan_amount > {amount_match.group(1).replace(',', '')}"
        
        operator = ">="
        if "at least" in text_lower or "minimum" in text_lower or ">=" in rule_text:
            operator = ">="
        elif "must be" in text_lower and "or higher" not in text_lower:
            operator = ">="
        
        return Rule(rule_id, rule_text, "credit_score", operator, threshold, severity, condition)
    
    def _parse_foir_rule(self, rule_id: str, severity: str, rule_text: str, text_lower: str) -> Rule:
        """Parse FOIR (Fixed Obligation to Income Ratio) rules."""
        # Extract percentage
        percent_match = re.search(r'(\d+)%', rule_text)
        threshold = int(percent_match.group(1)) / 100 if percent_match else 0.5
        
        operator = "<="
        if "not exceed" in text_lower or "must not" in text_lower:
            operator = "<="
        
        return Rule(rule_id, rule_text, "foir", operator, threshold, severity)
    
    def _parse_age_maturity_rule(self, rule_id: str, severity: str, rule_text: str, text_lower: str) -> Rule:
        """Parse age at loan maturity rules."""
        # Extract age range
        ages = re.findall(r'(\d+)', rule_text)
        if len(ages) >= 2:
            min_age = int(ages[0])
            max_age = int(ages[1])
            threshold = {"min": min_age, "max": max_age}
        else:
            threshold = {"min": 21, "max": 60}
        
        return Rule(rule_id, rule_text, "age_at_maturity", "BETWEEN", threshold, severity)
    
    def _parse_age_rule(self, rule_id: str, severity: str, rule_text: str, text_lower: str) -> Rule:
        """Parse general age rules."""
        # Extract age range or threshold
        ages = re.findall(r'(\d+)', rule_text)
        
        if "between" in text_lower and len(ages) >= 2:
            threshold = {"min": int(ages[0]), "max": int(ages[1])}
            operator = "BETWEEN"
        elif "at least" in text_lower or "minimum" in text_lower:
            threshold = int(ages[0]) if ages else 21
            operator = ">="
        elif "not exceed" in text_lower or "maximum" in text_lower:
            threshold = int(ages[0]) if ages else 65
            operator = "<="
        else:
            threshold = {"min": int(ages[0]), "max": int(ages[1])} if len(ages) >= 2 else 18
            operator = "BETWEEN"
        
        return Rule(rule_id, rule_text, "age", operator, threshold, severity)
    
    def _parse_income_rule(self, rule_id: str, severity: str, rule_text: str, text_lower: str) -> Rule:
        """Parse income-related rules."""
        # Extract income amount
        income_match = re.search(r'(\d[\d,]+)', rule_text)
        threshold = int(income_match.group(1).replace(',', '')) if income_match else 25000
        
        operator = ">="
        return Rule(rule_id, rule_text, "monthly_income", operator, threshold, severity)
    
    def _parse_employment_rule(self, rule_id: str, severity: str, rule_text: str, text_lower: str) -> Rule:
        """Parse employment-related rules."""
        # Extract years/months of experience
        duration_match = re.search(r'(\d+)\s+(year|month)', rule_text, re.IGNORECASE)
        
        if duration_match:
            value = int(duration_match.group(1))
            unit = duration_match.group(2).lower()
            threshold = value if unit == 'year' else value / 12
            operator = ">="
            field = "employment_years"
        else:
            threshold = None
            operator = "CONDITION"
            field = "employment_type"
        
        return Rule(rule_id, rule_text, field, operator, threshold, severity, rule_text)
    
    def _parse_loan_rule(self, rule_id: str, severity: str, rule_text: str, text_lower: str) -> Rule:
        """Parse loan amount or tenure rules."""
        # Determine if it's about amount or tenure
        if 'tenure' in text_lower:
            field = "loan_tenure"
            # Extract months/years
            duration_match = re.search(r'(\d+)\s+(month|year)', rule_text, re.IGNORECASE)
            if duration_match:
                value = int(duration_match.group(1))
                unit = duration_match.group(2).lower()
                threshold = value if unit == 'month' else value * 12
            else:
                threshold = 12
        else:
            field = "loan_amount"
            # Extract amount
            amount_match = re.search(r'(\d[\d,]+)', rule_text)
            threshold = int(amount_match.group(1).replace(',', '')) if amount_match else 100000
        
        # Determine operator
        if "not exceed" in text_lower or "maximum" in text_lower or "<" in rule_text:
            operator = "<="
        elif "at least" in text_lower or "minimum" in text_lower or ">" in rule_text:
            operator = ">="
        else:
            operator = ">="
        
        return Rule(rule_id, rule_text, field, operator, threshold, severity)
    
    def _parse_rate_benefit_rule(self, rule_id: str, severity: str, rule_text: str, text_lower: str) -> Rule:
        """Parse rate benefit rules."""
        # Extract percentage benefit
        percent_match = re.search(r'(\d+\.?\d*)%', rule_text)
        threshold = float(percent_match.group(1)) / 100 if percent_match else 0.0025
        
        return Rule(rule_id, rule_text, "rate_benefit", "BENEFIT", threshold, severity, rule_text)
