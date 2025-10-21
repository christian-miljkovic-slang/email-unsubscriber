#!/usr/bin/env python3
"""
Test browser automation with a mock promotional email
This demonstrates what happens when you have a real web-based unsubscribe link
"""
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent))

from src.schemas.email import Email, EmailAddress, UnsubscribeInfo, UnsubscribeMethod
from src.agents.unsubscribe_strategies import UnsubscribeStrategyExecutor

def main():
    print("\n" + "=" * 70)
    print("🧪 Testing Browser Automation")
    print("=" * 70)
    print()
    print("This simulates what happens when you have a promotional email")
    print("with a real web-based unsubscribe link.")
    print()
    
    # Create a test email with a web unsubscribe link
    test_email = Email(
        id="test_browser_123",
        thread_id="test_browser_123",
        subject="🎉 Weekly Newsletter - Special Deals Inside!",
        from_address=EmailAddress(
            email="marketing@example-store.com",
            name="Example Store"
        ),
        to_addresses=[EmailAddress(email="christian.m.miljkovic@gmail.com")],
        date=datetime.now(),
        body_text="Check out our amazing deals this week! Click here to see more.",
        labels=["INBOX"],
        is_read=False,
        unsubscribe_info=UnsubscribeInfo(
            method=UnsubscribeMethod.LINK,
            value="https://httpbin.org/get"  # Safe test URL that won't actually unsubscribe
        )
    )
    
    print("📧 Test Email:")
    print(f"   From: {test_email.from_address.email}")
    print(f"   Subject: {test_email.subject}")
    print(f"   Unsubscribe Link: {test_email.unsubscribe_info.value}")
    print()
    
    # Initialize executor
    executor = UnsubscribeStrategyExecutor()
    
    print("🤖 What the agent will do:")
    print("   1. Open browser to the unsubscribe link")
    print("   2. Take screenshot to see the page")
    print("   3. Use Claude to understand the page")
    print("   4. Find and click unsubscribe button")
    print("   5. Fill any forms if needed")
    print("   6. Click confirmation button")
    print("   7. Take final screenshot")
    print()
    
    response = input("Run browser automation test? (yes/no): ").lower().strip()
    
    if response != 'yes':
        print("Test cancelled")
        return
    
    print("\n" + "=" * 70)
    print("🚀 Executing Unsubscribe...")
    print("=" * 70)
    print()
    print("NOTE: This will open a browser window on your screen!")
    print("The agent (Claude) will control it using Anthropic Computer Use.")
    print()
    
    # Execute unsubscribe
    result = executor.execute(test_email, dry_run=False)
    
    print("\n" + "=" * 70)
    print("📊 Results:")
    print("=" * 70)
    print(f"\nStatus: {result.status.value}")
    print(f"Strategy: {result.strategy.value}")
    
    if result.error_message:
        print(f"Error: {result.error_message}")
    
    if result.requires_human_intervention:
        print(f"\n⚠️  Requires Human: {result.human_intervention_reason}")
    
    print(f"\n📝 Steps Taken: {len(result.steps)}")
    for i, step in enumerate(result.steps, 1):
        status = "✅" if step.success else "❌"
        print(f"\n{status} Step {step.step_number}: {step.action}")
        if step.result and len(step.result) < 200:
            print(f"   Result: {step.result}")
    
    if result.screenshot_paths:
        print(f"\n📸 Screenshots: {len(result.screenshot_paths)}")
    
    print("\n" + "=" * 70)
    print()
    
    if result.status.value == 'success':
        print("✅ Browser automation completed successfully!")
    elif result.status.value == 'captcha_detected':
        print("🤖 CAPTCHA detected - this would need manual intervention")
    else:
        print("⚠️  Process completed but may need review")
    
    print()
    print("This is what happens when you:")
    print("  1. Run: python src/main.py review")
    print("  2. See an email with a web unsubscribe link")
    print("  3. Type 'u' to unsubscribe")
    print("  4. Confirm with 'yes'")
    print()
    print("The agent opens the browser and does everything for you!")
    print("=" * 70)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 Test cancelled")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()

