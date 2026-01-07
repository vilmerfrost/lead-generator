import json
from config_loader import get_config

class AILeadValidator:
    """
    AI-powered lead validation supporting multiple providers:
    - OpenAI (GPT-4o-mini)
    - Google Gemini (cheaper)
    - Groq (faster)
    """
    
    def __init__(self):
        self.config = get_config()
        self.provider = self.config.get('ai', 'provider', 'gemini').lower()
        
        # Initialize client based on provider
        self.client = None
        self.model = self.config.get('ai', 'model', 'gemini-pro')
        self.temperature = self.config.get('ai', 'temperature', 0.3)
        
        if self.provider == 'openai':
            from openai import OpenAI
            api_key = self.config.get('api_keys', 'openai')
            if api_key:
                self.client = OpenAI(api_key=api_key)
            else:
                print("⚠️ Warning: No OpenAI API key found.")
        
        elif self.provider == 'gemini':
            try:
                import google.generativeai as genai
                api_key = self.config.get('api_keys', 'gemini')
                if api_key:
                    genai.configure(api_key=api_key)
                    self.client = genai
                else:
                    print("⚠️ Warning: No Gemini API key found.")
                    print("   Get your free API key at: https://makersuite.google.com/app/apikey")
            except ImportError:
                print("⚠️ Warning: google-generativeai not installed. Run: pip install google-generativeai")
        
        elif self.provider == 'groq':
            try:
                from groq import Groq
                api_key = self.config.get('api_keys', 'groq')
                if api_key:
                    self.client = Groq(api_key=api_key)
                else:
                    print("⚠️ Warning: No Groq API key found.")
            except ImportError:
                print("⚠️ Warning: groq not installed. Run: pip install groq")
        
        else:
            print(f"⚠️ Warning: Unknown provider '{self.provider}'. Using fallback scoring.")
    
    def is_enabled(self):
        """Check if AI validation is enabled and configured."""
        return self.client is not None and self.config.get('ai', 'validation_enabled', True)
    
    def validate_lead(self, lead_data):
        """Validate a single lead using AI."""
        if not self.is_enabled():
            return self._default_score(lead_data)
        
        try:
            lead_summary = self._format_lead_for_ai(lead_data)
            prompt = self._build_prompt(lead_summary)
            
            # Call appropriate API based on provider
            if self.provider == 'openai':
                result = self._call_openai(prompt)
            elif self.provider == 'gemini':
                result = self._call_gemini(prompt)
            elif self.provider == 'groq':
                result = self._call_groq(prompt)
            else:
                return self._default_score(lead_data)
            
            result['validated_by'] = 'ai'
            result['model'] = self.model
            result['provider'] = self.provider
            
            return result
        
        except Exception as e:
            print(f"   ⚠️ AI validation error ({self.provider}): {e}")
            return self._default_score(lead_data)
    
    def _build_prompt(self, lead_summary):
        """Build the validation prompt."""
        return f"""You are a lead qualification expert for a B2B SaaS product targeting Swedish construction companies (byggföretag).

The product is "Frost Bygg" - an AI-powered admin automation system that:
- Automates ROT (tax deduction) applications
- Simplifies time tracking
- Handles invoicing and project management
- Target market: Small to medium construction companies (3-50 employees)
- Ideal customer: Company owners, CEOs, or finance managers dealing with admin burden

Analyze this lead and provide a quality score:

{lead_summary}

Evaluate based on:
1. Is this person a decision maker? (VD, CEO, owner, ekonomichef = good)
2. Company size fit (3-50 employees = perfect, 1-2 too small, 50+ less relevant)
3. Industry match (bygg, entreprenad, ROT-relevant = good)
4. Contact quality (personal email > generic info@ email)
5. Likelihood to respond (based on role, company maturity)

Respond ONLY with valid JSON (no markdown, no code blocks):
{{
    "score": <0-100>,
    "reasoning": "<2-3 sentence explanation in Swedish>",
    "is_decision_maker": <true/false>,
    "fit_score": <0-100>,
    "response_likelihood": "<low/medium/high>",
    "key_strengths": ["<strength 1>", "<strength 2>"],
    "concerns": ["<concern 1>", "<concern 2>"]
}}"""
    
    def _call_openai(self, prompt):
        """Call OpenAI API."""
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "You are a B2B lead qualification expert. Respond only with valid JSON."},
                {"role": "user", "content": prompt}
            ],
            temperature=self.temperature,
            response_format={"type": "json_object"}
        )
        return json.loads(response.choices[0].message.content)
    
    def _call_gemini(self, prompt):
        """Call Google Gemini API."""
        model = self.client.GenerativeModel(self.model)
        response = model.generate_content(
            prompt + "\n\nRemember: Respond ONLY with valid JSON, no markdown formatting.",
            generation_config={
                "temperature": self.temperature,
            }
        )
        # Extract JSON from response (Gemini sometimes wraps it)
        content = response.text.strip()
        # Remove markdown code blocks if present
        if content.startswith("```json"):
            content = content[7:]
        if content.startswith("```"):
            content = content[3:]
        if content.endswith("```"):
            content = content[:-3]
        content = content.strip()
        
        # Try to parse JSON
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            # Sometimes Gemini returns text before/after JSON, try to extract it
            import re
            json_match = re.search(r'\{[^{}]*"score"[^{}]*\}', content, re.DOTALL)
            if json_match:
                return json.loads(json_match.group(0))
            raise
    
    def _call_groq(self, prompt):
        """Call Groq API (very fast!)."""
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "You are a B2B lead qualification expert. Respond only with valid JSON."},
                {"role": "user", "content": prompt}
            ],
            temperature=self.temperature,
            response_format={"type": "json_object"}
        )
        return json.loads(response.choices[0].message.content)
    
    def _format_lead_for_ai(self, lead_data):
        """Format lead data into a readable summary for AI."""
        lines = []
        
        if lead_data.get('name'):
            lines.append(f"Name: {lead_data['name']}")
        if lead_data.get('title'):
            lines.append(f"Title: {lead_data['title']}")
        if lead_data.get('company'):
            lines.append(f"Company: {lead_data['company']}")
        if lead_data.get('company_size'):
            lines.append(f"Employees: {lead_data['company_size']}")
        if lead_data.get('revenue'):
            lines.append(f"Revenue: {lead_data['revenue']}")
        if lead_data.get('industry'):
            lines.append(f"Industry: {lead_data['industry']}")
        if lead_data.get('email'):
            email_type = "personal" if not self._is_generic_email(lead_data['email']) else "generic"
            lines.append(f"Email: {lead_data['email']} ({email_type})")
        if lead_data.get('website'):
            lines.append(f"Website: {lead_data['website']}")
        if lead_data.get('founded'):
            lines.append(f"Founded: {lead_data['founded']}")
        
        return '\n'.join(lines) if lines else "Limited information available"
    
    def _is_generic_email(self, email):
        """Check if email is generic (info@, etc.)"""
        generic_prefixes = ['info', 'kontakt', 'admin', 'support', 'office', 'hello', 'hej']
        prefix = email.split('@')[0].lower()
        return prefix in generic_prefixes
    
    def _default_score(self, lead_data):
        """Fallback scoring when AI is not available."""
        score = 50
        reasoning_parts = []
        
        is_decision_maker = False
        if lead_data.get('title'):
            title_lower = lead_data['title'].lower()
            dm_keywords = ['vd', 'ceo', 'chef', 'owner', 'ägare', 'direktör', 'ansvarig']
            if any(kw in title_lower for kw in dm_keywords):
                is_decision_maker = True
                score += 20
                reasoning_parts.append("Likely decision maker based on title")
        
        if lead_data.get('company_size'):
            size = lead_data['company_size']
            if 3 <= size <= 50:
                score += 20
                reasoning_parts.append("Perfect company size (3-50 employees)")
            elif size < 3:
                score -= 10
                reasoning_parts.append("Company too small")
            else:
                score -= 5
                reasoning_parts.append("Company larger than ideal")
        
        if lead_data.get('email'):
            if not self._is_generic_email(lead_data['email']):
                score += 10
                reasoning_parts.append("Personal email address")
            else:
                reasoning_parts.append("Generic email address")
        
        if lead_data.get('industry'):
            industry_lower = lead_data['industry'].lower()
            if any(kw in industry_lower for kw in ['bygg', 'entreprenad', 'rot']):
                score += 10
                reasoning_parts.append("Industry match")
        
        reasoning = "Fallback scoring (AI disabled). " + ". ".join(reasoning_parts)
        
        return {
            'score': max(0, min(100, score)),
            'reasoning': reasoning,
            'is_decision_maker': is_decision_maker,
            'fit_score': score,
            'response_likelihood': 'medium',
            'key_strengths': reasoning_parts[:2],
            'concerns': [],
            'validated_by': 'heuristic'
        }
    
    def validate_batch(self, leads):
        """Validate multiple leads."""
        validated_leads = []
        
        for i, lead in enumerate(leads):
            print(f"   🤖 AI validating lead {i+1}/{len(leads)} ({self.provider})...")
            
            validation = self.validate_lead(lead)
            lead_with_validation = {**lead, **validation}
            validated_leads.append(lead_with_validation)
        
        validated_leads.sort(key=lambda x: x.get('score', 0), reverse=True)
        return validated_leads
    
    def filter_quality_leads(self, leads, min_score=None):
        """Filter leads by minimum quality score."""
        if min_score is None:
            min_score = self.config.get('ai', 'min_lead_score', 60)
        
        validated = self.validate_batch(leads)
        quality_leads = [lead for lead in validated if lead.get('score', 0) >= min_score]
        
        print(f"\n   ✅ {len(quality_leads)}/{len(leads)} leads passed quality threshold (>={min_score})")
        
        return quality_leads


def test_validator():
    """Test the AI lead validator."""
    validator = AILeadValidator()
    
    if not validator.is_enabled():
        print(f"⚠️ AI validation is disabled. Add {validator.provider} API key to test.")
        print(f"   Get Gemini API key: https://makersuite.google.com/app/apikey")
        return
    
    print(f"🧪 Testing AI Lead Validator ({validator.provider.upper()})\n")
    
    test_leads = [
        {
            'name': 'Annelie',
            'title': 'VD',
            'company': 'HB Bygg',
            'company_size': 15,
            'industry': 'Byggentreprenad',
            'email': 'annelie@hb-bygg.se',
            'website': 'https://hb-bygg.se'
        },
        {
            'name': '',
            'title': '',
            'company': 'NBI Bygg',
            'company_size': 8,
            'industry': 'Bygg',
            'email': 'info@nbibygg.se',
            'website': 'https://www.nbibygg.se'
        },
        {
            'name': 'Anders Johansson',
            'title': 'Platschef',
            'company': 'JK Bygg',
            'company_size': 45,
            'industry': 'Byggverksamhet',
            'email': 'anders.johansson@jkbygg.se',
            'website': 'https://www.jkbygg.se'
        }
    ]
    
    results = validator.validate_batch(test_leads)
    
    print("\n📊 Validation Results:\n")
    for lead in results:
        print(f"   {'='*50}")
        print(f"   Name: {lead.get('name', 'Unknown')}")
        print(f"   Company: {lead.get('company', 'Unknown')}")
        print(f"   Score: {lead.get('score', 0)}/100")
        print(f"   Provider: {lead.get('provider', 'unknown')}")
        print(f"   Decision Maker: {'✅' if lead.get('is_decision_maker') else '❌'}")
        print(f"   Response Likelihood: {lead.get('response_likelihood', 'unknown')}")
        print(f"   Reasoning: {lead.get('reasoning', 'N/A')}")
        if lead.get('key_strengths'):
            print(f"   Strengths: {', '.join(lead['key_strengths'])}")
        if lead.get('concerns'):
            print(f"   Concerns: {', '.join(lead['concerns'])}")
        print()


if __name__ == "__main__":
    test_validator()
