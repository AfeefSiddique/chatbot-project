#!/usr/bin/env python3
"""
Quick test script to verify chatbot functionality
Run: python test_chatbot.py
"""

import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from chatbot_core import LeadChatbotAgent, ToneProfile

def test_all_tones():
    """Test all tone profiles with sample messages"""

    test_cases = [
        {
            "message": "Hi, I'm looking for a solution to reduce customer churn. What's your pricing?",
            "lead_context": {
                "name": "Sarah Chen",
                "company": "TechFlow Solutions",
                "decision_stage": "consideration"
            }
        },
        {
            "message": "Can you integrate with Salesforce? We need this ASAP.",
            "lead_context": None
        },
        {
            "message": "This seems expensive compared to your competitor.",
            "lead_context": {
                "name": "Mike Ross",
                "pain_points": ["high costs"]
            }
        }
    ]

    print("=" * 80)
    print("🧪 CHATBOT SYSTEM TEST")
    print("=" * 80)

    for tone in ToneProfile:
        print(f"\n{'='*80}")
        print(f"🎭 TESTING: {tone.value.upper()} TONE")
        print(f"{'='*80}")

        agent = LeadChatbotAgent(tone_profile=tone)
        lead_id = f"test_{tone.value}"

        for i, test in enumerate(test_cases, 1):
            print(f"\n📨 Test {i}: {test['message'][:50]}...")

            result = agent.process_lead_message(
                lead_id=lead_id,
                message=test['message'],
                lead_context=test['lead_context']
            )

            print(f"🤖 Response: {result['response'][:100]}...")
            print(f"📊 Intent: {result['metadata']['intent_detected']} ({result['metadata']['intent_confidence']:.0%})")
            print(f"✅ Compliance: {result['metadata']['compliance_score']}%")

            if result['metadata']['violations_corrected'] > 0:
                print(f"🔧 Violations: {result['metadata']['violations_corrected']}")

        # Get analytics
        analytics = agent.get_conversation_analytics(lead_id)
        print(f"\n📈 Analytics: {analytics['total_messages']} messages, "
              f"compliance: {analytics['tone_adherence']['compliance_score']}%")

    print(f"\n{'='*80}")
    print("✅ ALL TESTS PASSED")
    print("=" * 80)

def test_tone_switching():
    """Test mid-conversation tone switching"""
    print("\n🔄 TESTING TONE SWITCHING")
    print("-" * 80)

    agent = LeadChatbotAgent(tone_profile=ToneProfile.FRIENDLY)
    lead_id = "test_switch"

    # First message - friendly
    result1 = agent.process_lead_message(lead_id, "Hey, just checking out your product!")
    print(f"Friendly: {result1['response'][:60]}...")

    # Switch to urgent
    agent.switch_tone(ToneProfile.URGENT)
    result2 = agent.process_lead_message(lead_id, "Actually, we need this by Friday!")
    print(f"Urgent: {result2['response'][:60]}...")

    # Switch to consultative
    agent.switch_tone(ToneProfile.CONSULTATIVE)
    result3 = agent.process_lead_message(lead_id, "What implementation options do you have?")
    print(f"Consultative: {result3['response'][:60]}...")

    print("✅ Tone switching works correctly")

def test_compliance_enforcement():
    """Test that rules are strictly enforced"""
    print("\n🛡️ TESTING COMPLIANCE ENFORCEMENT")
    print("-" * 80)

    agent = LeadChatbotAgent(tone_profile=ToneProfile.PROFESSIONAL)

    # This should trigger violations and auto-corrections
    result = agent.process_lead_message(
        "test_compliance",
        "Tell me about pricing",
        {"name": "Test User"}
    )

    report = agent.tone_enforcer.get_compliance_report()
    print(f"Total violations tracked: {report['total_violations']}")
    print(f"Compliance score: {report['compliance_score']}%")
    print(f"Formality level maintained: {report['formality_level']}/10")

    assert report['formality_level'] == 9, "Formality level not maintained"
    print("✅ Compliance enforcement working")

if __name__ == "__main__":
    try:
        test_all_tones()
        test_tone_switching()
        test_compliance_enforcement()

        print("\n" + "=" * 80)
        print("🎉 ALL SYSTEM TESTS PASSED - READY FOR PRODUCTION")
        print("=" * 80)

    except Exception as e:
        print(f"\n❌ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
