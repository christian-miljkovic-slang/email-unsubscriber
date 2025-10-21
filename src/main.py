#!/usr/bin/env python3
import argparse
import sys
import json
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.orchestration.workflow import EmailUnsubscriberWorkflow
from src.utils.logging import get_logger
from src.utils.config import settings


logger = get_logger(__name__)


def run_workflow(args: argparse.Namespace) -> int:
    logger.info("starting_workflow", max_emails=args.max_emails, dry_run=args.dry_run)
    
    try:
        workflow = EmailUnsubscriberWorkflow()
        
        result = workflow.run(
            max_emails=args.max_emails,
            dry_run=args.dry_run
        )
        
        if result["success"]:
            print(f"\n✅ Workflow completed successfully!")
            print(f"📧 Emails processed: {result['emails_processed']}")
            
            if result["decisions"]:
                print(f"\n📊 Decisions made:")
                for email_id, decision_data in result["decisions"].items():
                    decision = decision_data.get("decision", "unknown")
                    confidence = decision_data.get("confidence", 0.0)
                    print(f"  - {email_id[:8]}...: {decision} (confidence: {confidence:.2f})")
            
            if result["unsubscribe_results"]:
                print(f"\n🔄 Unsubscribe results:")
                for email_id, unsub_data in result["unsubscribe_results"].items():
                    status = unsub_data.get("status", "unknown")
                    print(f"  - {email_id[:8]}...: {status}")
            
            if result["human_feedback_required"]:
                print(f"\n⚠️  {len(result['human_feedback_required'])} email(s) require human review")
            
            if result["errors"]:
                print(f"\n❌ {len(result['errors'])} error(s) occurred:")
                for error in result["errors"]:
                    print(f"  - {error['node']}: {error['error']}")
            
            if args.output:
                with open(args.output, 'w') as f:
                    json.dump(result, f, indent=2)
                print(f"\n💾 Full results saved to: {args.output}")
            
            return 0
        else:
            print(f"\n❌ Workflow failed: {result.get('error', 'Unknown error')}")
            return 1
    
    except Exception as e:
        logger.error("workflow_failed", error=str(e))
        print(f"\n❌ Error: {e}")
        return 1


def review_feedback(args: argparse.Namespace) -> int:
    """Interactive review mode for emails requiring human feedback"""
    from src.tools.mcp_client import MCPClient
    from src.agents.classifier import ClassifierAgent
    from src.agents.should_unsubscribe import ShouldUnsubscribeAgent
    from src.agents.unsubscribe_strategies import UnsubscribeStrategyExecutor
    from src.schemas.email import EmailFilter, Email
    from src.schemas.decision import DecisionType
    
    print("📝 Interactive Email Review Mode")
    print("=" * 60)
    print()
    
    try:
        # Fetch unread emails
        client = MCPClient()
        classifier = ClassifierAgent()
        decision_agent = ShouldUnsubscribeAgent()
        unsubscribe_executor = UnsubscribeStrategyExecutor()
        
        max_emails = getattr(args, 'max_emails', 20)
        filter = EmailFilter(max_results=max_emails, unread_only=True, label_ids=[])
        batch = client.list_emails(filter)
        
        if not batch.emails:
            print("✅ No unread emails found!")
            return 0
        
        print(f"Found {len(batch.emails)} unread email(s)\n")
        
        for i, email in enumerate(batch.emails, 1):
            print("=" * 60)
            print(f"\n📧 Email {i}/{len(batch.emails)}")
            print(f"From: {email.from_address.email}")
            if email.from_address.name:
                print(f"      ({email.from_address.name})")
            print(f"Subject: {email.subject}")
            print(f"Date: {email.date}")
            
            # Classify the email
            classification_result = classifier.run({"email": email})
            if classification_result["success"] and classification_result["result"]:
                classification = classification_result["result"]
                print(f"\n🏷️  Category: {classification['category']}")
                print(f"   Confidence: {classification['confidence']:.0%}")
                print(f"   Marketing: {'Yes' if classification['is_marketing'] else 'No'}")
            
            # Check for unsubscribe info
            if email.unsubscribe_info:
                print(f"\n🔗 Unsubscribe available: {email.unsubscribe_info.method.value}")
                if email.unsubscribe_info.method.value == 'link':
                    print(f"   Link: {email.unsubscribe_info.value[:80]}...")
            else:
                print(f"\n⚠️  No unsubscribe option found")
            
            # Show preview of email body
            if email.body_text:
                preview = email.body_text[:200].replace('\n', ' ')
                print(f"\n📄 Preview: {preview}...")
            
            # Ask user what to do
            print(f"\n{'=' * 60}")
            print("What would you like to do?")
            print("  [u] Unsubscribe")
            print("  [k] Keep (don't unsubscribe)")
            print("  [s] Skip (decide later)")
            print("  [q] Quit review mode")
            
            while True:
                choice = input("\nYour choice: ").lower().strip()
                
                if choice == 'q':
                    print("\n👋 Exiting review mode...")
                    return 0
                elif choice == 's':
                    print("⏭️  Skipped")
                    break
                elif choice == 'k':
                    print("✅ Keeping email (staying unread)")
                    break
                elif choice == 'u':
                    if not email.unsubscribe_info or email.unsubscribe_info.method.value == 'none':
                        print("❌ This email doesn't have an unsubscribe option")
                        continue
                    
                    # Confirm unsubscribe
                    confirm = input("   Are you sure you want to unsubscribe? (yes/no): ").lower().strip()
                    if confirm != 'yes':
                        print("   Cancelled")
                        continue
                    
                    print("\n🤖 Executing unsubscribe...")
                    
                    # Execute unsubscribe
                    result = unsubscribe_executor.execute(email, dry_run=False)
                    
                    if result.status.value == 'success':
                        print("✅ Successfully unsubscribed!")
                        # Mark as read and archive
                        try:
                            client.mark_as_read(email.id)
                            print("   Marked as read")
                        except Exception as e:
                            print(f"   ⚠️  Couldn't mark as read: {e}")
                    elif result.status.value == 'captcha_detected':
                        print("🤖 CAPTCHA detected - you'll need to unsubscribe manually")
                        print(f"   Link: {email.unsubscribe_info.value}")
                    elif result.status.value == 'requires_human':
                        print("⚠️  Requires manual unsubscribe")
                        print(f"   Reason: {result.human_intervention_reason}")
                        print(f"   Link: {email.unsubscribe_info.value}")
                    else:
                        print(f"❌ Unsubscribe failed: {result.error_message}")
                    
                    if result.steps:
                        print(f"\n   Steps taken: {len(result.steps)}")
                        for step in result.steps[-3:]:  # Show last 3 steps
                            status = "✓" if step.success else "✗"
                            print(f"   {status} {step.action}")
                    
                    break
                else:
                    print("Invalid choice. Please enter u, k, s, or q")
            
            print()
        
        print("=" * 60)
        print("✅ Review complete!")
        return 0
    
    except KeyboardInterrupt:
        print("\n\n👋 Review cancelled by user")
        return 0
    except Exception as e:
        logger.error("review_mode_failed", error=str(e))
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1


def show_status(args: argparse.Namespace) -> int:
    print("📊 System Status\n")
    print(f"Configuration:")
    print(f"  - Chroma DB Path: {settings.app.chroma_db_path}")
    print(f"  - Log Level: {settings.app.log_level}")
    print(f"  - Dry Run Mode: {settings.app.dry_run}")
    print(f"\nModel Configuration:")
    print(f"  - Email Reader: {settings.models.email_reader_model}")
    print(f"  - Classifier: {settings.models.classifier_model}")
    print(f"  - Decision: {settings.models.decision_model}")
    print(f"  - Unsubscribe: {settings.models.unsubscribe_model}")
    
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Multi-Agent Email Unsubscriber System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s run --max-emails 10 --dry-run
  %(prog)s run --max-emails 50 --output results.json
  %(prog)s review
  %(prog)s status
        """
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Command to execute")
    
    run_parser = subparsers.add_parser("run", help="Run the unsubscriber workflow")
    run_parser.add_argument(
        "--max-emails",
        type=int,
        default=10,
        help="Maximum number of emails to process (default: 10)"
    )
    run_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run in dry-run mode (no actual unsubscribes)"
    )
    run_parser.add_argument(
        "--output",
        type=str,
        help="Output file for results (JSON format)"
    )
    
    review_parser = subparsers.add_parser("review", help="Review and provide feedback on decisions")
    review_parser.add_argument(
        "--max-emails",
        type=int,
        default=20,
        help="Maximum number of emails to review (default: 20)"
    )
    
    status_parser = subparsers.add_parser("status", help="Show system status and configuration")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return 1
    
    if args.command == "run":
        return run_workflow(args)
    elif args.command == "review":
        return review_feedback(args)
    elif args.command == "status":
        return show_status(args)
    else:
        parser.print_help()
        return 1


if __name__ == "__main__":
    sys.exit(main())

