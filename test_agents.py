#!/usr/bin/env python3
from src.agents.email_reader import EmailReaderAgent
from src.agents.classifier import ClassifierAgent
from src.schemas.email import Email, EmailAddress
from datetime import datetime

print("🧪 Testing individual agents...\n")

# Test 1: Email Reader Agent
print("1️⃣ Testing EmailReaderAgent...")
try:
    reader = EmailReaderAgent()
    batch = reader.fetch_emails(unread_only=False, max_results=3)
    print(f"   ✅ Fetched {len(batch.emails)} emails")
    
    if batch.emails:
        print(f"   📧 First email: {batch.emails[0].subject[:50]}...")
        
except Exception as e:
    print(f"   ❌ Error: {e}")

# Test 2: Classifier Agent
print("\n2️⃣ Testing ClassifierAgent...")
try:
    classifier = ClassifierAgent()
    
    test_email = Email(
        id="test123",
        subject="Weekly Newsletter - Special Offer Inside!",
        from_address=EmailAddress(email="marketing@store.com", name="Store Marketing"),
        to_addresses=[EmailAddress(email="you@gmail.com")],
        date=datetime.now(),
        body_text="Get 50% off this week only! Subscribe to our newsletter for exclusive deals."
    )
    
    result = classifier.run({"email": test_email})
    if result["success"] and result["result"]:
        classification = result["result"]
        print(f"   ✅ Classification: {classification['category']}")
        print(f"   ✅ Confidence: {classification['confidence']:.2f}")
        print(f"   ✅ Is Marketing: {classification['is_marketing']}")
        print(f"   ✅ Has Unsubscribe: {classification['has_unsubscribe']}")
    else:
        print(f"   ❌ Classification failed")
        
except Exception as e:
    print(f"   ❌ Error: {e}")
    import traceback
    traceback.print_exc()

print("\n✅ Agent tests complete!")

