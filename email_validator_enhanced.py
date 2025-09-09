#!/usr/bin/env python3
"""
HCM Email Validation Tool with Deliverability Testing
Validates client associate email addresses and tests actual deliverability
"""

import re
import csv
import json
import smtplib
import socket
from collections import Counter, defaultdict
from typing import List, Dict, Tuple, Set
from dataclasses import dataclass
from email.utils import parseaddr
import dns.resolver
import time

@dataclass
class EmailValidationResult:
    email: str
    is_valid: bool
    issues: List[str]
    domain: str
    local_part: str
    deliverable: str = "unknown"  # "deliverable", "undeliverable", "risky", "unknown"
    smtp_response: str = None
    suggested_correction: str = None

class EmailValidator:
    def __init__(self, test_deliverability: bool = True, smtp_timeout: int = 10, company_domain: str = None):
        self.domain_patterns = defaultdict(int)
        self.common_domains = set()
        self.results = []
        self.test_deliverability = test_deliverability
        self.smtp_timeout = smtp_timeout
        self.company_domain = company_domain.lower() if company_domain else None
        
        # Common legitimate domains and their typos
        self.legitimate_domains = {
            'gmail.com': ['gmai.com', 'gmial.com', 'gmail.co', 'gmaill.com', 'gmil.com'],
            'yahoo.com': ['yaho.com', 'yahoo.co', 'yahooo.com', 'yhoo.com'],
            'hotmail.com': ['hotmai.com', 'hotmail.co', 'hotmial.com', 'hotmil.com'],
            'outlook.com': ['outlok.com', 'outlook.co', 'outloo.com'],
            'aol.com': ['ao.com', 'aol.co'],
            'icloud.com': ['iclod.com', 'icloud.co'],
            'comcast.net': ['comcast.com', 'comast.net'],
            'verizon.net': ['verizon.com', 'verison.net']
        }
        
        # Generic/fake email patterns to flag
        self.suspicious_patterns = [
            r'^test\d*@',
            r'^fake\d*@',
            r'^temp\d*@',
            r'^dummy\d*@',
            r'^sample\d*@',
            r'^example\d*@',
            r'^noemail\d*@',
            r'^no\d*@gmail\.com$',
            r'^none\d*@',
            r'^null\d*@',
            r'^admin\d*@test\.',
            r'^user\d*@test\.'
        ]
        
    def validate_email_format(self, email: str) -> Tuple[bool, List[str]]:
        """Comprehensive email format validation"""
        issues = []
        
        # Check for missing/empty email
        if not email or not isinstance(email, str) or email.strip() == "":
            return False, ["Missing email address"]
            
        email = email.strip().lower()
        
        # Check for placeholder/null values
        null_values = ['null', 'none', 'n/a', 'na', 'blank', 'empty', 'tbd', 'pending']
        if email in null_values:
            return False, ["Missing email address - placeholder value found"]
        
        # Basic regex pattern
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(pattern, email):
            issues.append("Invalid email format")
            
        # Check for common format issues
        if '..' in email:
            issues.append("Contains consecutive dots")
        if email.startswith('.') or email.startswith('@'):
            issues.append("Invalid start character")
        if email.endswith('.') or email.endswith('@'):
            issues.append("Invalid end character")
        if email.count('@') != 1:
            issues.append("Invalid number of @ symbols")
            
        # Check for suspicious/fake email patterns
        for pattern in self.suspicious_patterns:
            if re.match(pattern, email):
                issues.append("Suspicious/fake email pattern detected")
                break
                
        return len(issues) == 0, issues
        
    def check_domain_typos(self, domain: str) -> str:
        """Check for common domain typos and suggest corrections"""
        for correct_domain, typos in self.legitimate_domains.items():
            if domain in typos:
                return correct_domain
        return None
        
    def validate_company_email_pattern(self, email: str) -> List[str]:
        """Validate company email pattern if company domain is specified"""
        issues = []
        
        if not self.company_domain or '@' not in email:
            return issues
            
        domain = email.split('@')[1].lower()
        local_part = email.split('@')[0].lower()
        
        # Check if using company domain
        if domain == self.company_domain:
            # Check for proper company email format (firstname.lastname pattern)
            if '.' not in local_part and len(local_part) > 8:  # Likely full name without dot
                issues.append(f"Company email should follow firstname.lastname format")
        else:
            # Using personal email - flag for review
            issues.append(f"Using personal email instead of company domain ({self.company_domain})")
            
        return issues

    def check_domain_mx(self, domain: str) -> Tuple[bool, List[str]]:
        """Check if domain has valid MX record and return MX servers"""
        try:
            mx_records = dns.resolver.resolve(domain, 'MX')
            mx_servers = [(str(mx.exchange).rstrip('.'), mx.preference) for mx in mx_records]
            # Sort by preference (lower number = higher priority)
            mx_servers.sort(key=lambda x: x[1])
            return True, [server[0] for server in mx_servers]
        except:
            return False, []
            
    def test_smtp_deliverability(self, email: str) -> Tuple[str, str]:
        """Test if email is deliverable via SMTP without sending"""
        try:
            domain = email.split('@')[1]
            has_mx, mx_servers = self.check_domain_mx(domain)
            
            if not has_mx or not mx_servers:
                return "undeliverable", "No MX records found"
                
            # Try primary MX server
            mx_server = mx_servers[0]
            
            # Connect to SMTP server
            server = smtplib.SMTP(timeout=self.smtp_timeout)
            try:
                server.connect(mx_server, 25)
                code, response = server.helo("validator.local")
                if code != 250:
                    return "risky", f"HELO failed: {response.decode() if isinstance(response, bytes) else response}"
                
                # Test sender (use a generic sender)
                code, response = server.mail("validator@example.com")
                if code != 250:
                    return "risky", f"MAIL FROM failed: {response.decode() if isinstance(response, bytes) else response}"
                
                # Test recipient - this is where we check deliverability
                code, response = server.rcpt(email)
                response_str = response.decode() if isinstance(response, bytes) else str(response)
                
                if code == 250:
                    return "deliverable", f"Accepted: {response_str}"
                elif code == 550:
                    return "undeliverable", f"Rejected: {response_str}"
                elif code in [451, 452, 421]:
                    return "risky", f"Temporary issue: {response_str}"
                else:
                    return "risky", f"Uncertain (code {code}): {response_str}"
                    
            finally:
                try:
                    server.quit()
                except:
                    pass
                    
        except socket.timeout:
            return "risky", "SMTP timeout - server may be slow or blocking"
        except ConnectionRefusedError:
            return "risky", "SMTP connection refused - server may block validation"
        except Exception as e:
            return "unknown", f"SMTP test failed: {str(e)}" 
           
    def analyze_domain_patterns(self, emails: List[str]) -> Dict[str, int]:
        """Analyze domain patterns to identify common company domains"""
        domains = []
        for email in emails:
            if '@' in email:
                domain = email.split('@')[1].lower()
                domains.append(domain)
                
        domain_counts = Counter(domains)
        self.domain_patterns = domain_counts
        
        # Identify likely company domains (appear multiple times)
        self.common_domains = {domain for domain, count in domain_counts.items() if count > 1}
        
        return dict(domain_counts)
        
    def suggest_domain_correction(self, domain: str) -> str:
        """Suggest domain correction based on common patterns and known typos"""
        # First check known typos for legitimate domains
        typo_correction = self.check_domain_typos(domain)
        if typo_correction:
            return typo_correction
            
        # Then check against common domains in dataset
        if not self.common_domains:
            return None
            
        # Simple similarity check for common typos
        for common_domain in self.common_domains:
            # Check for simple character substitutions
            if len(domain) == len(common_domain):
                diff_count = sum(c1 != c2 for c1, c2 in zip(domain, common_domain))
                if diff_count == 1:  # Single character difference
                    return common_domain
                    
            # Check for missing/extra characters
            if abs(len(domain) - len(common_domain)) == 1:
                shorter, longer = (domain, common_domain) if len(domain) < len(common_domain) else (common_domain, domain)
                for i in range(len(longer)):
                    if longer[:i] + longer[i+1:] == shorter:
                        return common_domain
                        
        return None
        
    def validate_single_email(self, email: str) -> EmailValidationResult:
        """Validate a single email address with deliverability testing"""
        if not email:
            return EmailValidationResult(
                email="", is_valid=False, issues=["Empty email"], 
                domain="", local_part="", deliverable="undeliverable"
            )
            
        email = email.strip().lower()
        issues = []
        
        # Format validation
        is_format_valid, format_issues = self.validate_email_format(email)
        issues.extend(format_issues)
        
        # Parse email parts
        try:
            local_part, domain = email.split('@', 1)
        except ValueError:
            return EmailValidationResult(
                email=email, is_valid=False, issues=issues + ["Cannot parse email"],
                domain="", local_part="", deliverable="undeliverable"
            )
            
        # Domain validation
        deliverable = "unknown"
        smtp_response = None
        suggested_domain = None
        
        if domain:
            has_mx, mx_servers = self.check_domain_mx(domain)
            if not has_mx:
                issues.append("Domain has no valid MX record")
                deliverable = "undeliverable"
            elif self.test_deliverability and is_format_valid:
                # Only test deliverability if format is valid
                print(f"Testing deliverability for {email}...")
                deliverable, smtp_response = self.test_smtp_deliverability(email)
                
                if deliverable == "undeliverable":
                    issues.append("Email address rejected by mail server")
                # Don't add issues for "risky" - many legitimate servers block validation
                    
                # Add small delay to avoid being blocked
                time.sleep(0.5)
                
            # Check against common patterns and known typos
            suggested_domain = self.suggest_domain_correction(domain)
            if suggested_domain and suggested_domain != domain:
                issues.append(f"Possible domain typo - did you mean {suggested_domain}?")
                
        # Company email pattern validation
        if is_format_valid:
            company_issues = self.validate_company_email_pattern(email)
            issues.extend(company_issues)
                
        # Email is valid if format is good and not explicitly undeliverable
        is_valid = len(issues) == 0 and deliverable != "undeliverable"
        
        return EmailValidationResult(
            email=email,
            is_valid=is_valid,
            issues=issues,
            domain=domain,
            local_part=local_part,
            deliverable=deliverable,
            smtp_response=smtp_response,
            suggested_correction=f"{local_part}@{suggested_domain}" if suggested_domain else None
        )
        
    def validate_email_list(self, emails: List[str]) -> List[EmailValidationResult]:
        """Validate a list of email addresses"""
        # First pass: analyze domain patterns
        self.analyze_domain_patterns(emails)
        
        # Second pass: validate each email
        results = []
        total = len(emails)
        
        for i, email in enumerate(emails, 1):
            print(f"Validating {i}/{total}: {email}")
            result = self.validate_single_email(email)
            results.append(result)
            
        self.results = results
        return results
        
    def generate_report(self) -> Dict:
        """Generate a summary report of validation results"""
        if not self.results:
            return {"error": "No validation results available"}
            
        total_emails = len(self.results)
        valid_emails = sum(1 for r in self.results if r.is_valid)
        invalid_emails = total_emails - valid_emails
        
        # Deliverability stats
        deliverable_count = sum(1 for r in self.results if r.deliverable == "deliverable")
        undeliverable_count = sum(1 for r in self.results if r.deliverable == "undeliverable")
        risky_count = sum(1 for r in self.results if r.deliverable == "risky")
        unknown_count = sum(1 for r in self.results if r.deliverable == "unknown")
        
        # Group issues
        issue_counts = Counter()
        for result in self.results:
            for issue in result.issues:
                issue_counts[issue] += 1
                
        # Domain analysis
        domain_stats = dict(self.domain_patterns)
        
        return {
            "summary": {
                "total_emails": total_emails,
                "valid_emails": valid_emails,
                "invalid_emails": invalid_emails,
                "validation_rate": f"{(valid_emails/total_emails)*100:.1f}%" if total_emails > 0 else "0%"
            },
            "deliverability": {
                "deliverable": deliverable_count,
                "undeliverable": undeliverable_count,
                "risky": risky_count,
                "unknown": unknown_count,
                "deliverable_rate": f"{(deliverable_count/total_emails)*100:.1f}%" if total_emails > 0 else "0%"
            },
            "common_issues": dict(issue_counts.most_common(10)),
            "domain_distribution": domain_stats,
            "suggested_corrections": [
                {"original": r.email, "suggested": r.suggested_correction}
                for r in self.results if r.suggested_correction
            ]
        }  
      
    def export_results(self, filename: str, format: str = 'csv'):
        """Export validation results to file"""
        if format.lower() == 'csv':
            with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
                fieldnames = ['original_email', 'status', 'issues_found', 'recommended_action', 'suggested_correction', 'deliverable_status', 'technical_details']
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()
                
                for result in self.results:
                    # Determine status
                    if result.is_valid:
                        status = "VALID"
                    else:
                        status = "NEEDS ATTENTION"
                    
                    # Create recommended action
                    if result.suggested_correction:
                        action = f"Update to: {result.suggested_correction}"
                    elif result.issues:
                        if "Missing email address" in result.issues:
                            action = "Obtain valid email address from employee"
                        elif "Suspicious/fake email pattern detected" in result.issues:
                            action = "Replace with employee's actual email address"
                        elif "Invalid email format" in result.issues:
                            action = "Fix email format - check for missing @ or invalid characters"
                        elif "Contains consecutive dots" in result.issues:
                            action = "Remove extra dots from email address"
                        elif "Invalid end character" in result.issues:
                            action = "Complete the email address - missing domain"
                        elif "Domain has no valid MX record" in result.issues:
                            action = "Verify domain name is correct - may be typo or inactive domain"
                        elif "Company email should follow firstname.lastname format" in result.issues:
                            action = "Update to proper company email format (firstname.lastname@company.com)"
                        elif "Using personal email instead of company domain" in result.issues:
                            action = "Consider updating to company email address"
                        else:
                            action = "Review and correct email address"
                    else:
                        # Handle SMTP connection refused case
                        if result.smtp_response and "connection refused" in result.smtp_response.lower():
                            action = "Email appears valid - server blocks validation for security (normal for Gmail, Outlook, corporate emails)"
                        else:
                            action = "Email appears valid"
                    
                    # Issues summary
                    issues_summary = '; '.join(result.issues) if result.issues else "None"
                    
                    writer.writerow({
                        'original_email': result.email,
                        'status': status,
                        'issues_found': issues_summary,
                        'recommended_action': action,
                        'suggested_correction': result.suggested_correction or '',
                        'deliverable_status': result.deliverable,
                        'technical_details': result.smtp_response or ''
                    })
                    
        elif format.lower() == 'json':
            with open(filename, 'w', encoding='utf-8') as jsonfile:
                json.dump([
                    {
                        'email': r.email,
                        'is_valid': r.is_valid,
                        'deliverable': r.deliverable,
                        'issues': r.issues,
                        'domain': r.domain,
                        'local_part': r.local_part,
                        'smtp_response': r.smtp_response,
                        'suggested_correction': r.suggested_correction
                    } for r in self.results
                ], jsonfile, indent=2)


def load_emails_from_csv(filename: str, email_column: str = 'email') -> List[str]:
    """Load emails from CSV file"""
    emails = []
    try:
        with open(filename, 'r', encoding='utf-8') as csvfile:
            reader = csv.DictReader(csvfile)
            for row in reader:
                if email_column in row and row[email_column]:
                    emails.append(row[email_column].strip())
    except Exception as e:
        print(f"Error loading CSV: {e}")
    return emails


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='HCM Email Validation Tool with Deliverability Testing')
    parser.add_argument('input_file', help='CSV file containing email addresses')
    parser.add_argument('--email-column', default='email', help='Name of email column in CSV')
    parser.add_argument('--output', '-o', help='Output file for results')
    parser.add_argument('--format', choices=['csv', 'json'], default='csv', help='Output format')
    parser.add_argument('--report', action='store_true', help='Show summary report')
    parser.add_argument('--no-deliverability', action='store_true', help='Skip SMTP deliverability testing')
    parser.add_argument('--timeout', type=int, default=10, help='SMTP timeout in seconds')
    parser.add_argument('--company-domain', help='Company domain for pattern validation (e.g., company.com)')
    
    args = parser.parse_args()
    
    # Load emails
    print(f"Loading emails from {args.input_file}...")
    emails = load_emails_from_csv(args.input_file, args.email_column)
    print(f"Loaded {len(emails)} email addresses")
    
    # Create validator
    test_deliverability = not args.no_deliverability
    validator = EmailValidator(
        test_deliverability=test_deliverability, 
        smtp_timeout=args.timeout,
        company_domain=args.company_domain
    )
    
    # Validate emails
    print("Validating emails...")
    if test_deliverability:
        print("⚠️  SMTP deliverability testing enabled - this may take longer and some servers may block validation attempts")
    
    results = validator.validate_email_list(emails)
    
    # Show report
    if args.report:
        report = validator.generate_report()
        print("\n" + "="*50)
        print("EMAIL VALIDATION REPORT")
        print("="*50)
        print(f"Total emails: {report['summary']['total_emails']}")
        print(f"Valid emails: {report['summary']['valid_emails']}")
        print(f"Invalid emails: {report['summary']['invalid_emails']}")
        print(f"Validation rate: {report['summary']['validation_rate']}")
        
        if test_deliverability:
            print(f"\nDeliverability Results:")
            print(f"  Deliverable: {report['deliverability']['deliverable']}")
            print(f"  Undeliverable: {report['deliverability']['undeliverable']}")
            print(f"  Risky/Uncertain: {report['deliverability']['risky']}")
            print(f"  Unknown: {report['deliverability']['unknown']}")
            print(f"  Deliverable rate: {report['deliverability']['deliverable_rate']}")
        
        if report['common_issues']:
            print("\nMost common issues:")
            for issue, count in report['common_issues'].items():
                print(f"  - {issue}: {count}")
                
        if report['suggested_corrections']:
            print(f"\nSuggested corrections ({len(report['suggested_corrections'])}):")
            for correction in report['suggested_corrections'][:10]:  # Show first 10
                print(f"  - {correction['original']} → {correction['suggested']}")
    
    # Export results
    if args.output:
        validator.export_results(args.output, args.format)
        print(f"\nResults exported to {args.output}")
    
    print("\nValidation complete!")