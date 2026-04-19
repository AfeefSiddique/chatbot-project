"""
Core Chatbot Engine - Groq Integration
"""

import os
import re
import uuid
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum
from groq import Groq
from dotenv import load_dotenv

# Load .env file automatically
load_dotenv()

class ToneProfile(Enum):
    PROFESSIONAL = "professional"
    FRIENDLY = "friendly"
    CONSULTATIVE = "consultative"
    URGENT = "urgent"
    EMPATHETIC = "empathetic"

@dataclass
class ToneRules:
    name: str
    sentence_max_length: int
    allow_emoji: bool
    formality_level: int
    forbidden_phrases: List[str]
    required_phrases: List[str]
    max_response_length: int

TONE_REGISTRY = {
    ToneProfile.PROFESSIONAL: ToneRules(
        name="Executive Professional",
        sentence_max_length=25,
        allow_emoji=False,
        formality_level=9,
        forbidden_phrases=["hey", "yeah", "nope", "gonna", "wanna", "lol", "btw", "asap"],
        required_phrases=["I understand", "To ensure", "Please let me know"],
        max_response_length=150
    ),
    ToneProfile.FRIENDLY: ToneRules(
        name="Warm Conversationalist",
        sentence_max_length=20,
        allow_emoji=True,
        formality_level=4,
        forbidden_phrases=["regarding", "pursuant", "herein", "aforementioned"],
        required_phrases=["Happy to help", "That sounds exciting", "I'm here for you"],
        max_response_length=120
    ),
    ToneProfile.CONSULTATIVE: ToneRules(
        name="Strategic Advisor",
        sentence_max_length=30,
        allow_emoji=False,
        formality_level=7,
        forbidden_phrases=["just", "simply", "obviously", "clearly"],
        required_phrases=["From my analysis", "One approach to consider", "What are your thoughts on"],
        max_response_length=200
    ),
    ToneProfile.URGENT: ToneRules(
        name="Priority Responder",
        sentence_max_length=15,
        allow_emoji=False,
        formality_level=6,
        forbidden_phrases=["whenever", "at your convenience", "no rush", "take your time"],
        required_phrases=["Immediately", "Within the hour", "Top priority", "Escalating now"],
        max_response_length=80
    ),
    ToneProfile.EMPATHETIC: ToneRules(
        name="Supportive Listener",
        sentence_max_length=18,
        allow_emoji=True,
        formality_level=3,
        forbidden_phrases=["calm down", "it's not that bad", "others have it worse", "just think positive"],
        required_phrases=["I hear you", "That must be challenging", "You're not alone", "Take your time"],
        max_response_length=140
    )
}

@dataclass
class MemoryEntry:
    id: str
    timestamp: str
    role: str
    content: str
    sentiment: str
    topics: List[str]
    importance_score: float

class RAGMemoryStore:
    def __init__(self):
        self.memories: List[MemoryEntry] = []
        self.lead_profiles: Dict[str, Any] = {}

    def add_interaction(self, lead_id: str, role: str, content: str, sentiment: str = "neutral"):
        entry = MemoryEntry(
            id=str(uuid.uuid4()),
            timestamp=datetime.now().isoformat(),
            role=role,
            content=content,
            sentiment=sentiment,
            topics=self._extract_topics(content),
            importance_score=0.7 if role == "user" else 0.5
        )
        self.memories.append(entry)
        return entry

    def get_recent_context(self, max_entries: int = 5) -> str:
        recent = self.memories[-max_entries:]
        return "\n".join([f"[{m.role.upper()}]: {m.content[:80]}" for m in recent])

    def _extract_topics(self, content: str) -> List[str]:
        topics = []
        keywords = {
            'pricing': ['price', 'cost', 'budget', 'quote'],
            'features': ['feature', 'integrate', 'support', 'functionality'],
            'timeline': ['when', 'timeline', 'deadline', 'urgent']
        }
        for topic, words in keywords.items():
            if any(w in content.lower() for w in words):
                topics.append(topic)
        return topics

class ToneEnforcer:
    def __init__(self, tone_profile: ToneProfile):
        self.rules = TONE_REGISTRY[tone_profile]
        self.violations = []

    def enforce(self, response: str) -> Tuple[str, List[str]]:
        violations = []

        for forbidden in self.rules.forbidden_phrases:
            if forbidden.lower() in response.lower():
                violations.append(f"FORBIDDEN: '{forbidden}'")
                response = response.replace(forbidden, self._get_replacement(forbidden))

        for required in self.rules.required_phrases:
            if not any(part.lower() in response.lower() for part in required.split()):
                violations.append(f"MISSING: '{required}'")
                response = f"{required}, {response}"

        sentences = re.split(r'[.!?]+', response)
        for i, sent in enumerate(sentences):
            words = sent.strip().split()
            if len(words) > self.rules.sentence_max_length:
                violations.append(f"LENGTH: {len(words)} words")
                sentences[i] = " ".join(words[:self.rules.sentence_max_length]) + "."
        response = " ".join(sentences)

        if not self.rules.allow_emoji:
            emoji_pattern = re.compile("[\U0001F600-\U0001F64F\U0001F300-\U0001F5FF\U0001F680-\U0001F6FF\U0001F1E0-\U0001F1FF]+", flags=re.UNICODE)
            if emoji_pattern.search(response):
                violations.append("EMOJI")
                response = emoji_pattern.sub('', response)

        words = response.split()
        if len(words) > self.rules.max_response_length:
            violations.append(f"TOO_LONG: {len(words)} words")
            response = " ".join(words[:self.rules.max_response_length]) + "."

        self.violations.extend(violations)
        return response.strip(), violations

    def _get_replacement(self, forbidden: str) -> str:
        replacements = {
            "hey": "Hello", "yeah": "Yes", "nope": "No",
            "gonna": "going to", "wanna": "want to",
            "lol": "", "btw": "Also", "asap": "quickly"
        }
        return replacements.get(forbidden, "")

    def get_compliance_report(self) -> Dict[str, Any]:
        return {
            'violations': len(self.violations),
            'compliance_score': max(0, 100 - len(self.violations) * 10)
        }

class LeadChatbotAgent:
    def __init__(self, tone_profile: ToneProfile = ToneProfile.CONSULTATIVE):
        self.memory = RAGMemoryStore()
        self.tone_enforcer = ToneEnforcer(tone_profile)
        self.tone_profile = tone_profile

        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise ValueError("GROQ_API_KEY not found. Create .env file with: GROQ_API_KEY=your_key")

        self.groq_client = Groq(api_key=api_key)

    def process_message(self, lead_id: str, message: str, lead_context: Dict = None) -> Dict[str, Any]:
        self.memory.add_interaction(lead_id, "user", message)

        system_prompt = self._build_system_prompt(lead_context)
        user_prompt = f"Lead: {message}\nRespond following ALL rules above."

        raw_response = self._generate_with_groq(system_prompt, user_prompt)
        enforced, violations = self.tone_enforcer.enforce(raw_response)

        self.memory.add_interaction(lead_id, "assistant", enforced)

        return {
            'response': enforced,
            'violations': len(violations),
            'compliance': self.tone_enforcer.get_compliance_report()['compliance_score'],
            'tone': self.tone_profile.value
        }

    def _build_system_prompt(self, lead_context: Dict = None) -> str:
        rules = self.tone_enforcer.rules
        ctx = lead_context or {}

        return f"""You are a {rules.name}. STRICT RULES:
- NEVER USE: {', '.join(rules.forbidden_phrases)}
- MUST USE: {', '.join(rules.required_phrases)}
- Max {rules.sentence_max_length} words per sentence
- Max {rules.max_response_length} words total
- Formality: {rules.formality_level}/10
- Emojis: {'YES' if rules.allow_emoji else 'NO'}

Lead: {ctx.get('name', 'Prospect')} from {ctx.get('company', 'Company')}
Context: {self.memory.get_recent_context()}

Respond naturally but follow EVERY rule."""

    def _generate_with_groq(self, system_prompt: str, user_prompt: str) -> str:
        response = self.groq_client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.7,
            max_tokens=300
        )
        return response.choices[0].message.content

    def switch_tone(self, new_tone: ToneProfile):
        self.tone_profile = new_tone
        self.tone_enforcer = ToneEnforcer(new_tone)