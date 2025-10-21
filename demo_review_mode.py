#!/usr/bin/env python3
"""
Demo of what the interactive review mode shows you
This simulates the experience without requiring actual user input
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.tools.mcp_client import MCPClient
from src.agents.classifier import ClassifierAgent
from src.schemas.email import EmailFilter

def main():
    print("\n" + "=" * 70)
    print("📝 DEMO: Interactive Email Review Mode")
    print("=" * 70)
    print()
    print("This shows what you'll see when you run:")
    print("  python src/main.py review")
    print()
    print("The actual command will wait for YOUR input to decide:")
    print("  [u] Unsubscribe - Agent will use browser automation")
    print("  [k] Keep - Mark as read, don't unsubscribe")
    print("  [s] Skip - Leave for later")
    print("  [q] Quit")
    print()
    print("=" * 70)
    input("\nPress Enter to see demo of first few emails...")
    print()
    
    # Initialize
    client = MCPClient()
    classifier = ClassifierAgent()
    
    # Fetch emails
    print("📧 Fetching unread emails...")
    filter = EmailFilter(max_results=5, unread_only=True, label_ids=[])
    batch = client.list_emails(filter)
    
    if not batch.emails:
        print("✅ No unread emails found!")
        return
    
    print(f"Found {len(batch.emails)} unread email(s)\n")
    
    # Show first 3 as examples
    for i, email in enumerate(batch.emails[:3], 1):
        print("=" * 70)
        print(f"\n📧 Email {i}/{len(batch.emails)}")
        print(f"From: {email.from_address.email}")
        if email.from_address.name:
            print(f"      ({email.from_address.name})")
        print(f"Subject: {email.subject}")
        print(f"Date: {email.date}")
        
        # Classify
        print("\n🔄 Classifying email...")
        classification_result = classifier.run({"email": email})
        if classification_result["success"] and classification_result["result"]:
            classification = classification_result["result"]
            print(f"\n🏷️  Category: {classification['category']}")
            print(f"   Confidence: {classification['confidence']:.0%}")
            print(f"   Marketing: {'Yes' if classification['is_marketing'] else 'No'}")
        
        # Unsubscribe info
        if email.unsubscribe_info:
            print(f"\n🔗 Unsubscribe available: {email.unsubscribe_info.method.value}")
            if email.unsubscribe_info.method.value == 'link':
                print(f"   Link: {email.unsubscribe_info.value[:60]}...")
            elif email.unsubscribe_info.method.value == 'reply':
                print(f"   ⚠️  Uses 'reply to unsubscribe' (not automated for safety)")
        else:
            print(f"\n⚠️  No unsubscribe option found")
        
        # Preview
        if email.body_text:
            preview = email.body_text[:150].replace('\n', ' ').strip()
            if preview:
                print(f"\n📄 Preview: {preview}...")
        
        # This is where the actual tool will wait for YOUR input
        print(f"\n{'=' * 70}")
        print("What would you like to do?")
        print("  [u] Unsubscribe  ← Agent will open browser and do it for you!")
        print("  [k] Keep (don't unsubscribe)")
        print("  [s] Skip (decide later)")
        print("  [q] Quit review mode")
        print()
        print("⬇️  In the real tool, you type your choice here")
        print("   (This demo just shows you what you'll see)")
        
        input("\nPress Enter to see next email...")
        print()
    
    print("=" * 70)
    print("\n✨ To actually use the interactive review mode:")
    print()
    print("1. Open your terminal")
    print("2. cd /Users/christian2/fun/unsubscriber-agent")
    print("3. source venv/bin/activate")
    print("4. python src/main.py review")
    print()
    print("Then for each email:")
    print("  • Type 'u' and press Enter → Agent unsubscribes using browser automation")
    print("  • Type 'k' and press Enter → Keep the email")
    print("  • Type 's' and press Enter → Skip for now")
    print("  • Type 'q' and press Enter → Exit review mode")
    print()
    print("When you choose 'u' (Unsubscribe):")
    print("  1. Agent asks: 'Are you sure? (yes/no)'")
    print("  2. You type 'yes'")
    print("  3. Agent opens browser (or in Docker, navigates virtually)")
    print("  4. Agent clicks buttons, fills forms, completes unsubscribe")
    print("  5. Agent shows you the steps it took")
    print("  6. Agent tells you if it succeeded or needs your help")
    print()
    print("🎉 That's the conversational experience!")
    print("=" * 70)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 Demo cancelled")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()

