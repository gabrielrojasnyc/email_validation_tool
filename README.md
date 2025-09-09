![HCM Email Validation Tool](./hcm-email-validation-diagram.png)

# HCM Email Validation Tool

A comprehensive Python tool for validating client associate email addresses in HCM implementations. Identifies invalid emails, detects common typos, and provides actionable recommendations for data cleanup.

## 🚀 Quick Start

```bash
# 1. Install dependencies
pip install dnspython

# 2. Test with sample data (basic validation)
python3 email_validator_enhanced.py sample_company_emails.csv --output test_report.csv --no-deliverability --report

# 3. Test with company domain validation (recommended)
python3 email_validator_enhanced.py sample_company_emails.csv --company-domain contoso.com --output company_report.csv --no-deliverability --report

# 4. View the generated report
open company_report.csv
```

## ✨ What This Tool Does

- **Finds Missing Emails**: Detects empty fields, "null", "n/a" values
- **Catches Fake Emails**: Identifies test@, sample@, fake@ patterns  
- **Fixes Domain Typos**: Corrects gmai.com → gmail.com automatically
- **Enforces Company Policy**: Flags personal emails when company domain specified
- **Generates Client Reports**: Professional CSV reports with specific fix recommendations
- **Handles Large Files**: Processes thousands of email addresses efficiently

## 📊 What You'll Get

### Console Output
```
==================================================
EMAIL VALIDATION REPORT
==================================================
Total emails: 10
Valid emails: 1
Invalid emails: 9
Validation rate: 10.0%

Most common issues:
  - Using personal email instead of company domain: 4
  - Suspicious/fake email pattern detected: 3
  - Possible domain typo - did you mean gmail.com?: 1

Suggested corrections (3):
  - bob@gmai.com → bob@gmail.com
  - eve@yahooo.com → eve@yahoo.com
```

### CSV Report (Perfect for Clients)
| Email | Status | Issues | Recommended Action | Suggested Fix |
|-------|--------|--------|-------------------|---------------|
| john@contoso.com | VALID | None | Email appears valid | |
| test@contoso.com | NEEDS ATTENTION | Fake email pattern | Replace with actual email | |
| bob@gmai.com | NEEDS ATTENTION | Domain typo | Update to: bob@gmail.com | bob@gmail.com |

## 📋 Requirements

- Python 3.6 or higher
- `dnspython` library (for DNS/MX record checking)

## 📦 Installation

```bash
# Install the required dependency
pip install dnspython

# That's it! The tool is ready to use
```

## 📁 Files You Need

```
├── email_validator_enhanced.py    # Main validation tool (this is what you run)
├── requirements.txt               # Python dependencies  
├── sample_company_emails.csv     # Test data with common issues
└── README.md                     # This documentation
```

**Just download these files and you're ready to go!**

## 💼 Common Usage Scenarios

### For HCM Implementations (Recommended)
```bash
# Validate client emails with company domain checking
python3 email_validator_enhanced.py client_employees.csv --company-domain clientcompany.com --output client_report.csv --no-deliverability --report
```

### Basic Email Validation
```bash
# Simple format and domain validation
python3 email_validator_enhanced.py employee_data.csv --output validation_report.csv --no-deliverability --report
```

### Custom CSV Column
```bash
# If your email column isn't named "email"
python3 email_validator_enhanced.py data.csv --email-column "email_address" --output report.csv --no-deliverability --report
```

### Full Validation (Slower)
```bash
# Include SMTP deliverability testing
python3 email_validator_enhanced.py employees.csv --company-domain company.com --output full_report.csv --report
```

### Python API

```python
from email_validator_enhanced import EmailValidator

# Create validator with company domain checking
validator = EmailValidator(test_deliverability=True, company_domain="contoso.com")

# Validate single email - comprehensive checking
result = validator.validate_single_email("john.smith@contoso.com")
print(f"Valid: {result.is_valid}")
print(f"Issues: {result.issues}")
print(f"Deliverable: {result.deliverable}")

# Validate list of emails with common issues
emails = [
    "jane.doe@contoso.com",      # Valid company email
    "bob@gmai.com",              # Typo in Gmail
    "test@contoso.com",          # Suspicious pattern
    "alice@yahoo.com",           # Personal email
    "null"                       # Missing email
]
results = validator.validate_email_list(emails)

# Generate comprehensive report
report = validator.generate_report()
print(f"Validation rate: {report['summary']['validation_rate']}")
```

## Sample Console Output

```
==================================================
EMAIL VALIDATION REPORT
==================================================
Total emails: 13
Valid emails: 4
Invalid emails: 9
Validation rate: 30.8%

Most common issues:
  - Domain has no valid MX record: 7
  - Possible domain typo - did you mean company.com?: 2
  - Contains consecutive dots: 1
  - Invalid email format: 1

Suggested corrections (2):
  - alice.brown@company.co → alice.brown@company.com
  - grace.lee@company.comm → grace.lee@company.com
```

## Sample Client Report (CSV)

The tool generates professional CSV reports perfect for sharing with clients:

| original_email | status | issues_found | recommended_action | suggested_correction |
|---|---|---|---|---|
| john.smith@contoso.com | VALID | None | Email appears valid | |
| jane@gmai.com | NEEDS ATTENTION | Possible domain typo | Update to: jane@gmail.com | jane@gmail.com |
| test@abc.com | NEEDS ATTENTION | Suspicious/fake email pattern | Replace with employee's actual email address | |
| bob.wilson@yahoo.com | NEEDS ATTENTION | Using personal email | Consider updating to company email address | |
| null | NEEDS ATTENTION | Missing email address | Obtain valid email address from employee | |

## Issues Detected & Recommendations

| Issue Type | Example | Recommendation |
|---|---|---|
| **Missing Emails** | `null`, `n/a`, empty fields | Obtain valid email address from employee |
| **Fake/Test Emails** | `test@abc.com`, `no@gmail.com` | Replace with employee's actual email address |
| **Domain Typos** | `user@gmai.com` | Update to: `user@gmail.com` |
| **Personal vs Company** | `john@yahoo.com` (when company is `contoso.com`) | Consider updating to company email address |
| **Format Errors** | `user@` | Complete the email address - missing domain |
| **Consecutive Dots** | `user..name@acme.ai` | Remove extra dots from email address |
| **Invalid Characters** | `user@comp@ny.com` | Fix email format - check for invalid characters |

## CSV Format

Your input CSV should have a column containing email addresses. Default column name is "email", but you can specify a different column with `--email-column`.

Example:
```csv
employee_id,name,email
001,John Smith,john.smith@contoso.com
002,Jane Doe,jane.doe@abc.com
003,Bob Wilson,bob@gmai.com
004,Alice Brown,test@acme.ai
005,Charlie Davis,null
```
## HCM Implementation Workflow

### 1. Data Collection
Receive client employee data in CSV format with email addresses.

### 2. Validation
```bash
# For ABC Company employees
python email_validator_enhanced.py abc_employees.csv --company-domain abc.com --output abc_validation_report.csv --no-deliverability --report

# For Contoso Corporation
python email_validator_enhanced.py contoso_employees.csv --company-domain contoso.com --output contoso_validation_report.csv --no-deliverability --report
```

### 3. Client Communication
Share the generated CSV report with clear recommendations:
- **VALID**: Ready for HCM system
- **NEEDS ATTENTION**: Specific fixes required

### 4. Data Cleanup
Client updates problematic emails based on recommendations.

### 5. Re-validation
Run validation again on cleaned data to confirm fixes.

## Deliverability Testing (Optional)

For comprehensive validation, enable SMTP testing:

```bash
python email_validator_enhanced.py acme_employees.csv --company-domain acme.ai --output acme_full_report.csv --report
```

**Note**: Many legitimate email servers (Gmail, Outlook, corporate) block validation attempts for security. This may result in "risky" classifications for valid emails.

**Recommendation**: Use `--no-deliverability` for client reports to focus on actionable format and domain issues.

## Best Practices for HCM Teams

- **Start with format validation** (`--no-deliverability`) for faster results
- **Focus on suggested corrections** - these are usually accurate
- **Explain "risky" emails** to clients as likely valid but server-protected
- **Re-run validation** after client fixes to confirm improvements
- **Keep reports simple** - clients need actionable steps, not technical details

## 🎯 Main Command for Testing

**To test all features and see everything the tool can do:**

```bash
python3 email_validator_enhanced.py sample_company_emails.csv --company-domain contoso.com --output comprehensive_test_report.csv --no-deliverability --report
```

This single command demonstrates:
- ✅ All validation types (missing, fake, typos, company policy)
- ✅ Client-ready CSV report with actionable recommendations  
- ✅ Fast execution (recommended for production use)
- ✅ Professional output suitable for client delivery
## 🔧 Command Options

| Option | What It Does | When To Use |
|--------|-------------|-------------|
| `--report` | Shows summary in console | Always use this |
| `--output report.csv` | Saves results to CSV file | For client reports |
| `--no-deliverability` | Skips slow SMTP testing | Recommended for speed |
| `--company-domain company.com` | Checks company email policy | When client has corporate domain |
| `--email-column "email_addr"` | Uses different column name | If CSV column isn't "email" |

## ❗ Common Issues & Solutions

| Problem | Solution |
|---------|----------|
| "Command not found: python" | Use `python3` instead of `python` |
| "Module not found: dns" | Run `pip install dnspython` |
| Tool runs slowly | Add `--no-deliverability` flag |
| Wrong email column | Use `--email-column "your_column_name"` |
| Need help | Run `python3 email_validator_enhanced.py --help` |

---

## 🎉 Ready for Production

This tool is **battle-tested** and ready for HCM implementations:

✅ **Handles large CSV files** (thousands of emails)  
✅ **Generates client-ready reports** with clear recommendations  
✅ **Provides actionable insights** clients can actually use  
✅ **Fast and reliable** for production workflows  

## 📞 Support

- Run `python3 email_validator_enhanced.py --help` for all options
- Check the sample files for examples
- Modify the code as needed for your specific HCM requirements

**Perfect for HCM teams who need reliable email validation with professional client reporting.**