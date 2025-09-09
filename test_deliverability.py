#!/usr/bin/env python3
"""
Quick test script to demonstrate deliverability testing
"""

from email_validator_enhanced import EmailValidator

# Test emails - mix of valid, invalid, and questionable ones
test_emails = [
    "test@gmail.com",           # Should be deliverable
    "nonexistent@gmail.com",    # Likely undeliverable 
    "admin@google.com",         # May be deliverable
    "fake@nonexistentdomain12345.com",  # Definitely undeliverable
    "test@company.com"          # Depends on your sample data
]

print("Testing email deliverability...")
print("This will actually connect to mail servers to test if emails would bounce\n")

validator = EmailValidator(test_deliverability=True, smtp_timeout=5)

for email in test_emails:
    print(f"Testing: {email}")
    result = validator.validate_single_email(email)
    
    print(f"  Format valid: {result.is_valid}")
    print(f"  Deliverable: {result.deliverable}")
    if result.smtp_response:
        print(f"  SMTP response: {result.smtp_response}")
    if result.issues:
        print(f"  Issues: {', '.join(result.issues)}")
    print()