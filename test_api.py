"""
Test script for the Credit Policy Match Engine API.
"""
import requests
import json


BASE_URL = "http://localhost:5000"


def test_health():
    """Test health check endpoint."""
    print("\n=== Testing Health Check ===")
    response = requests.get(f"{BASE_URL}/health")
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")


def test_get_all_rules():
    """Test get all rules endpoint."""
    print("\n=== Testing GET /rules ===")
    response = requests.get(f"{BASE_URL}/rules")
    print(f"Status Code: {response.status_code}")
    data = response.json()
    print(f"Total Rules: {data.get('total_rules')}")
    print(f"First Rule: {json.dumps(data['rules'][0], indent=2)}" if data.get('rules') else "No rules")


def test_get_specific_rule():
    """Test get specific rule endpoint."""
    print("\n=== Testing GET /rules/R-04 ===")
    response = requests.get(f"{BASE_URL}/rules/R-04")
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")


def test_evaluate_application():
    """Test evaluate application endpoint."""
    print("\n=== Testing POST /evaluate ===")
    
    # Sample application
    application = {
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
    
    response = requests.post(
        f"{BASE_URL}/evaluate",
        json=application,
        headers={"Content-Type": "application/json"}
    )
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")


def test_evaluate_approved():
    """Test with an application that should be approved."""
    print("\n=== Testing APPROVED Application ===")
    
    application = {
        "application_id": "APP-2024-00193",
        "applicant": {
            "age": 30,
            "monthly_income": 80000,
            "employment_type": "salaried",
            "credit_score": 750,
            "existing_emi_obligations": 5000,
            "city_tier": 1,
            "employment_years": 6
        },
        "loan_request": {
            "amount": 200000,
            "tenure_months": 24,
            "purpose": "personal"
        }
    }
    
    response = requests.post(
        f"{BASE_URL}/evaluate",
        json=application,
        headers={"Content-Type": "application/json"}
    )
    
    print(f"Status Code: {response.status_code}")
    data = response.json()
    print(f"Decision: {data.get('decision')}")
    print(f"Confidence: {data.get('confidence')}")
    print(f"Summary: {data.get('summary')}")
    print(f"Failed Rules: {data.get('failed_rule_ids')}")


def test_evaluate_rejected():
    """Test with an application that should be rejected."""
    print("\n=== Testing REJECTED Application ===")
    
    application = {
        "application_id": "APP-2024-00194",
        "applicant": {
            "age": 19,  # Below minimum age
            "monthly_income": 15000,  # Below minimum income
            "employment_type": "salaried",
            "credit_score": 550,  # Low credit score
            "existing_emi_obligations": 2000,
            "city_tier": 3,
            "employment_years": 1
        },
        "loan_request": {
            "amount": 500000,  # High amount for low income
            "tenure_months": 60,
            "purpose": "business"
        }
    }
    
    response = requests.post(
        f"{BASE_URL}/evaluate",
        json=application,
        headers={"Content-Type": "application/json"}
    )
    
    print(f"Status Code: {response.status_code}")
    data = response.json()
    print(f"Decision: {data.get('decision')}")
    print(f"Confidence: {data.get('confidence')}")
    print(f"Summary: {data.get('summary')}")
    print(f"Failed Rules: {data.get('failed_rule_ids')}")


def test_reload_policy():
    """Test policy reload endpoint."""
    print("\n=== Testing POST /policy/reload ===")
    response = requests.post(f"{BASE_URL}/policy/reload")
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")


if __name__ == "__main__":
    try:
        print("Starting API Tests...")
        print("=" * 60)
        
        test_health()
        test_get_all_rules()
        test_get_specific_rule()
        test_evaluate_application()
        test_evaluate_approved()
        test_evaluate_rejected()
        test_reload_policy()
        
        print("\n" + "=" * 60)
        print("All tests completed!")
        
    except requests.exceptions.ConnectionError:
        print("\nError: Could not connect to the API server.")
        print("Make sure the Flask server is running on http://localhost:5000")
    except Exception as e:
        print(f"\nError during testing: {str(e)}")
