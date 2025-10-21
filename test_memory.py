#!/usr/bin/env python3
from src.memory.preference_repository import PreferenceRepository
from src.memory.sender_repository import SenderRepository

print("🧠 Testing ChromaDB memory...\n")

# Test 1: Preference Repository
print("1️⃣ Testing PreferenceRepository...")
try:
    repo = PreferenceRepository()
    
    pref = repo.add_preference(
        description="Don't like promotional emails",
        topics=["sales", "promotions", "marketing"],
        keywords=["discount", "offer", "sale", "deal"],
        preference_type="unsubscribe",
        strength=0.9
    )
    
    print(f"   ✅ Added preference: {pref.preference_id[:8]}...")
    
    results = repo.find_similar_preferences("emails about discounts", top_k=5)
    print(f"   ✅ Found {len(results)} similar preferences")
    
    print(f"   ✅ Total preferences: {repo.get_preference_count()}")
    print(f"   ✅ Total feedback: {repo.get_feedback_count()}")
    
except Exception as e:
    print(f"   ❌ Error: {e}")
    import traceback
    traceback.print_exc()

# Test 2: Sender Repository
print("\n2️⃣ Testing SenderRepository...")
try:
    from src.schemas.email import Email, EmailAddress
    from datetime import datetime
    
    sender_repo = SenderRepository()
    
    test_email = Email(
        id="test456",
        subject="Newsletter",
        from_address=EmailAddress(email="newsletter@example.com", name="Example News"),
        to_addresses=[EmailAddress(email="you@gmail.com")],
        date=datetime.now(),
        body_text="Weekly newsletter content"
    )
    
    profile = sender_repo.create_profile(test_email)
    print(f"   ✅ Created sender profile: {profile.sender_email}")
    
    retrieved = sender_repo.get_profile("newsletter@example.com")
    if retrieved:
        print(f"   ✅ Retrieved profile: {retrieved.sender_email}")
        print(f"   ✅ Total emails: {retrieved.total_emails}")
    
except Exception as e:
    print(f"   ❌ Error: {e}")
    import traceback
    traceback.print_exc()

print("\n✅ Memory tests complete!")
print("\n💾 Data stored in: ./data/chroma/")

