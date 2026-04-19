#!/usr/bin/env python3
"""
Test client for your chatbot API
Run this in a NEW terminal while your server is running
"""

import requests
import json

BASE_URL = "http://127.0.0.1:8000"

def test_health():
    """Check if server is running"""
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=5)
        print(f"✅ Server is running! Status: {response.status_code}")
        print(f"   Response: {response.json()}")
        return True
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to server")
        print("   Make sure you ran: uvicorn app:app --reload")
        print("   And the server shows: Application startup complete")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_chat():
    """Test chat endpoint"""
    print("\n📝 Testing /chat endpoint...")

    payload = {
        "lead_id": "test_lead_001",
        "message": "Hi, what is your pricing for enterprise?",
        "tone": "consultative",
        "lead_context": {
            "name": "John Smith",
            "company": "Acme Corp",
            "decision_stage": "consideration"
        }
    }

    try:
        response = requests.post(
            f"{BASE_URL}/chat",
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=30
        )

        if response.status_code == 200:
            data = response.json()
            print(f"✅ Chat successful!")
            print(f"   🤖 Bot: {data['response']}")
            print(f"   🎭 Tone: {data['tone']}")
            print(f"   ✅ Compliance: {data['compliance']}%")
            print(f"   🔧 Violations fixed: {data['violations']}")
        else:
            print(f"❌ Error {response.status_code}: {response.text}")

    except Exception as e:
        print(f"❌ Request failed: {e}")

def test_all_tones():
    """Test all tone profiles"""
    print("\n🎭 Testing all tone profiles...")

    tones = ["professional", "friendly", "consultative", "urgent", "empathetic"]
    message = "Tell me about your product"

    for tone in tones:
        payload = {
            "lead_id": f"test_{tone}",
            "message": message,
            "tone": tone
        }

        try:
            response = requests.post(f"{BASE_URL}/chat", json=payload, timeout=30)
            if response.status_code == 200:
                data = response.json()
                print(f"\n   {tone.upper()}:")
                print(f"   🤖 {data['response'][:100]}...")
                print(f"   ✅ Compliance: {data['compliance']}%")
            else:
                print(f"   ❌ {tone}: Error {response.status_code}")
        except Exception as e:
            print(f"   ❌ {tone}: {e}")

def test_browser_links():
    """Show browser links"""
    print("\n🌐 Open these in your browser:")
    print(f"   API Docs (interactive): http://127.0.0.1:8000/docs")
    print(f"   Alternative Docs:       http://127.0.0.1:8000/redoc")
    print(f"   Health Check:           http://127.0.0.1:8000/health")

if __name__ == "__main__":
    print("=" * 60)
    print("🧪 CHATBOT API TEST CLIENT")
    print("=" * 60)
    print("\nMake sure your server is running first!")
    print("Command: uvicorn app:app --reload")
    print("-" * 60)

    if test_health():
        test_chat()
        test_all_tones()
        test_browser_links()

    print("\n" + "=" * 60)