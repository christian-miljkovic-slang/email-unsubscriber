#!/usr/bin/env python3
from src.tools.mcp_client import MCPClient
from src.schemas.email import EmailFilter

print("🔍 Testing Gmail MCP connection...")

try:
    client = MCPClient()
    print("✅ MCP Client initialized")
    
    client.start_server()
    print("✅ MCP Server started")
    
    email_filter = EmailFilter(
        max_results=5,
        unread_only=False,
        label_ids=["INBOX"]
    )
    
    batch = client.list_emails(email_filter)
    print(f"✅ Successfully fetched {len(batch.emails)} emails")
    
    if batch.emails:
        print(f"\n📧 Sample Emails:")
        for i, email in enumerate(batch.emails[:3], 1):
            print(f"\n{i}. From: {email.sender_email}")
            print(f"   Subject: {email.subject[:60]}...")
            print(f"   Date: {email.date}")
            if email.unsubscribe_info:
                print(f"   Unsubscribe: {email.unsubscribe_info.method.value}")
    
    client.stop_server()
    print("\n✅ MCP test successful!")
    
except Exception as e:
    print(f"\n❌ Error: {e}")
    import traceback
    traceback.print_exc()

