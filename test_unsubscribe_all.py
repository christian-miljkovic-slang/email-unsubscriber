#!/usr/bin/env python3
"""
Test script to unsubscribe from all emails with web-based unsubscribe links
"""
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.tools.mcp_client import MCPClient
from src.agents.classifier import ClassifierAgent
from src.agents.unsubscribe_strategies import UnsubscribeStrategyExecutor
from src.schemas.email import EmailFilter

def main():
    print("🤖 Automated Unsubscribe Test")
    print("=" * 60)
    print("This will attempt to unsubscribe from all emails with web links")
    print()
    
    # Initialize components
    client = MCPClient()
    classifier = ClassifierAgent()
    executor = UnsubscribeStrategyExecutor()
    
    # Fetch unread emails
    print("📧 Fetching unread emails...")
    filter = EmailFilter(max_results=20, unread_only=True, label_ids=[])
    batch = client.list_emails(filter)
    
    if not batch.emails:
        print("✅ No unread emails found!")
        return
    
    print(f"Found {len(batch.emails)} unread email(s)\n")
    
    # Track results
    total = 0
    successful = 0
    skipped = 0
    failed = 0
    
    for i, email in enumerate(batch.emails, 1):
        print("=" * 60)
        print(f"\n📧 Email {i}/{len(batch.emails)}")
        print(f"From: {email.from_address.email}")
        print(f"Subject: {email.subject}")
        
        # Check if it has an unsubscribe link
        if not email.unsubscribe_info:
            print("⏭️  No unsubscribe info - skipping")
            skipped += 1
            continue
        
        method = email.unsubscribe_info.method.value
        print(f"Unsubscribe method: {method}")
        
        # Skip if not a web link
        if method not in ['link', 'list_unsubscribe']:
            print(f"⏭️  Method '{method}' is not automated - skipping")
            skipped += 1
            continue
        
        # Classify first
        classification_result = classifier.run({"email": email})
        if classification_result["success"] and classification_result["result"]:
            classification = classification_result["result"]
            print(f"Category: {classification['category']} ({classification['confidence']:.0%})")
            print(f"Marketing: {'Yes' if classification['is_marketing'] else 'No'}")
        
        # Ask if we should proceed
        print(f"\n🔗 Unsubscribe link: {email.unsubscribe_info.value[:80]}...")
        
        # For safety, only unsubscribe from marketing/promotional emails
        if classification_result["success"] and classification_result["result"]:
            category = classification_result["result"]["category"]
            is_marketing = classification_result["result"]["is_marketing"]
            
            if category in ["personal", "transactional"] and not is_marketing:
                print(f"⏭️  Skipping {category} email (not marketing)")
                skipped += 1
                continue
        
        print("\n🤖 Attempting to unsubscribe...")
        total += 1
        
        # Execute unsubscribe
        try:
            result = executor.execute(email, dry_run=False)
            
            print(f"\nStatus: {result.status.value}")
            
            if result.status.value == 'success':
                print("✅ Successfully unsubscribed!")
                successful += 1
                # Mark as read
                try:
                    client.mark_as_read(email.id)
                except:
                    pass
            elif result.status.value == 'captcha_detected':
                print("🤖 CAPTCHA detected - needs manual intervention")
                skipped += 1
            elif result.status.value in ['requires_human', 'pending']:
                print(f"⚠️  Requires manual action: {result.human_intervention_reason}")
                skipped += 1
            else:
                print(f"❌ Failed: {result.error_message}")
                failed += 1
            
            # Show steps taken
            if result.steps:
                print(f"\nSteps taken: {len(result.steps)}")
                for step in result.steps[:5]:  # Show first 5 steps
                    status = "✓" if step.success else "✗"
                    print(f"  {status} Step {step.step_number}: {step.action}")
                if len(result.steps) > 5:
                    print(f"  ... and {len(result.steps) - 5} more steps")
        
        except Exception as e:
            print(f"❌ Error executing unsubscribe: {e}")
            failed += 1
        
        print()
    
    # Summary
    print("=" * 60)
    print("\n📊 Summary:")
    print(f"  Total processed: {total}")
    print(f"  ✅ Successful: {successful}")
    print(f"  ⏭️  Skipped: {skipped}")
    print(f"  ❌ Failed: {failed}")
    print()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 Cancelled by user")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()

