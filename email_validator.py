import requests
import re
import dns.resolver
from config_loader import get_config

class EmailValidator:
    """
    Email validation with multiple methods:
    1. Format validation (regex)
    2. Domain validation (DNS check)
    3. API validation (Hunter.io or similar) - optional
    
    Provides confidence score for each email.
    """
    
    def __init__(self):
        self.config = get_config()
        self.hunter_api_key = self.config.get('api_keys', 'hunter_io')
    
    def validate_format(self, email):
        """
        Check if email format is valid.
        Returns: True/False
        """
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return bool(re.match(pattern, email))
    
    def validate_domain(self, email):
        """
        Check if email domain has valid MX records.
        Returns: True/False
        """
        try:
            domain = email.split('@')[1]
            mx_records = dns.resolver.resolve(domain, 'MX')
            return len(mx_records) > 0
        except:
            return False
    
    def check_disposable(self, email):
        """
        Check if email is from a disposable email service.
        Returns: True if disposable (bad), False if legit
        """
        disposable_domains = [
            'tempmail.com', 'throwaway.email', 'guerrillamail.com',
            'mailinator.com', '10minutemail.com', 'temp-mail.org',
            'fakeinbox.com', 'maildrop.cc'
        ]
        
        domain = email.split('@')[1].lower()
        return domain in disposable_domains
    
    def check_role_based(self, email):
        """
        Check if email is role-based (info@, support@, etc.)
        Role-based emails are less valuable for personal outreach.
        Returns: True if role-based
        """
        role_prefixes = [
            'info', 'contact', 'support', 'admin', 'sales',
            'help', 'service', 'noreply', 'no-reply',
            'webmaster', 'postmaster', 'office', 'general',
            'kontakt', 'faktura', 'order', 'offert'
        ]
        
        prefix = email.split('@')[0].lower()
        return prefix in role_prefixes
    
    def validate_with_hunter(self, email):
        """
        Validate email using Hunter.io API.
        Requires API key in config.
        Returns: dict with validation results or None
        """
        if not self.hunter_api_key:
            return None
        
        try:
            url = f"https://api.hunter.io/v2/email-verifier"
            params = {
                'email': email,
                'api_key': self.hunter_api_key
            }
            
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if 'data' in data:
                    return {
                        'status': data['data'].get('status'),  # valid, invalid, accept_all, unknown
                        'score': data['data'].get('score', 0),  # 0-100
                        'deliverable': data['data'].get('result') == 'deliverable',
                        'sources': data['data'].get('sources', [])
                    }
            
            return None
        
        except Exception as e:
            print(f"   ⚠️ Hunter.io validation error: {e}")
            return None
    
    def get_confidence_score(self, email):
        """
        Calculate confidence score (0-100) for an email address.
        Higher score = more likely to be valid and valuable.
        """
        score = 0
        reasons = []
        
        # Format validation (20 points)
        if self.validate_format(email):
            score += 20
            reasons.append("Valid format")
        else:
            reasons.append("Invalid format")
            return score, reasons  # Stop if format is bad
        
        # Domain validation (30 points)
        if self.validate_domain(email):
            score += 30
            reasons.append("Valid MX records")
        else:
            reasons.append("No MX records")
        
        # Not disposable (10 points)
        if not self.check_disposable(email):
            score += 10
        else:
            reasons.append("Disposable domain")
            score -= 20  # Penalty
        
        # Personal vs role-based (20 points bonus for personal)
        if not self.check_role_based(email):
            score += 20
            reasons.append("Personal email")
        else:
            reasons.append("Role-based email")
        
        # Try Hunter.io validation if available (20 points)
        if self.config.get('sources', 'enable_email_validation'):
            hunter_result = self.validate_with_hunter(email)
            if hunter_result:
                if hunter_result['deliverable']:
                    score += 20
                    reasons.append(f"Hunter: {hunter_result['status']}")
                else:
                    reasons.append(f"Hunter: {hunter_result['status']}")
        
        return max(0, min(100, score)), reasons
    
    def validate_email(self, email):
        """
        Full email validation.
        Returns: dict with all validation results
        """
        score, reasons = self.get_confidence_score(email)
        
        return {
            'email': email,
            'valid': score >= 50,
            'score': score,
            'is_personal': not self.check_role_based(email),
            'is_disposable': self.check_disposable(email),
            'has_mx_records': self.validate_domain(email),
            'reasons': reasons
        }
    
    def validate_batch(self, emails):
        """
        Validate multiple emails.
        Returns: list of validation results, sorted by score (best first)
        """
        results = []
        
        for email in emails:
            result = self.validate_email(email)
            results.append(result)
        
        # Sort by score (highest first)
        results.sort(key=lambda x: x['score'], reverse=True)
        
        return results
    
    def filter_best_emails(self, emails, min_score=50, prefer_personal=True):
        """
        Filter and return best emails from a list.
        """
        validated = self.validate_batch(emails)
        
        # Filter by minimum score
        good_emails = [v for v in validated if v['score'] >= min_score]
        
        # Prefer personal emails if flag is set
        if prefer_personal:
            personal = [v for v in good_emails if v['is_personal']]
            if personal:
                return personal
        
        return good_emails


def test_validator():
    """Test the email validator."""
    validator = EmailValidator()
    
    print("🧪 Testing Email Validator\n")
    
    test_emails = [
        'fredrik@hb-bygg.se',
        'info@hb-bygg.se',
        'faktura@hb-bygg.se',
        'invalid.email@',
        'test@tempmail.com',
        'annelie@hb-bygg.se'
    ]
    
    results = validator.validate_batch(test_emails)
    
    print("📧 Validation Results (sorted by score):\n")
    for result in results:
        print(f"   Email: {result['email']}")
        print(f"   Score: {result['score']}/100")
        print(f"   Valid: {'✅' if result['valid'] else '❌'}")
        print(f"   Personal: {'✅' if result['is_personal'] else '❌'}")
        print(f"   Reasons: {', '.join(result['reasons'])}")
        print()
    
    # Test filtering
    print("\n🎯 Best emails (score >= 60, personal only):")
    best = validator.filter_best_emails(test_emails, min_score=60, prefer_personal=True)
    for email_data in best:
        print(f"   {email_data['email']} (score: {email_data['score']})")


if __name__ == "__main__":
    test_validator()

