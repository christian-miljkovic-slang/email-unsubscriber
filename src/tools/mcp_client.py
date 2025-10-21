import json
import subprocess
import asyncio
from typing import List, Dict, Any, Optional
from datetime import datetime
import time

from src.utils.config import settings
from src.utils.logging import get_logger, log_errors, track_performance
from src.schemas.base import ToolResult
from src.schemas.email import Email, EmailAddress, EmailHeader, EmailAttachment, EmailFilter, EmailBatch
from src.utils.email_parser import (
    parse_html_to_text,
    identify_unsubscribe_mechanism,
    clean_email_body
)


logger = get_logger(__name__)


class MCPClient:
    def __init__(self):
        self.server_type = settings.mcp.mcp_server_type
        self.command = settings.mcp.mcp_server_command
        self.args = settings.mcp.server_args_list
        self.process: Optional[subprocess.Popen] = None
    
    @log_errors
    def start_server(self) -> bool:
        if self.server_type == "stdio":
            try:
                cmd = [self.command] + self.args
                self.process = subprocess.Popen(
                    cmd,
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True
                )
                logger.info("mcp_server_started", command=cmd)
                return True
            except Exception as e:
                logger.error("mcp_server_start_failed", error=str(e))
                return False
        return False
    
    def stop_server(self) -> None:
        if self.process:
            self.process.terminate()
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
            logger.info("mcp_server_stopped")
    
    @track_performance
    @log_errors
    def send_request(self, method: str, params: Dict[str, Any]) -> Dict[str, Any]:
        if not self.process or self.process.poll() is not None:
            if not self.start_server():
                raise RuntimeError("Failed to start MCP server")
        
        request = {
            "jsonrpc": "2.0",
            "id": str(int(time.time() * 1000)),
            "method": "tools/call",
            "params": {
                "name": method,
                "arguments": params
            }
        }
        
        try:
            request_json = json.dumps(request) + "\n"
            self.process.stdin.write(request_json)
            self.process.stdin.flush()
            
            response_line = self.process.stdout.readline()
            response = json.loads(response_line)
            
            if "error" in response:
                logger.error("mcp_request_error", method=method, error=response["error"])
                raise RuntimeError(f"MCP error: {response['error']}")
            
            return response.get("result", {})
        
        except Exception as e:
            logger.error("mcp_request_failed", method=method, error=str(e))
            raise
    
    @track_performance
    @log_errors
    def list_emails(self, filter: EmailFilter) -> EmailBatch:
        # Build Gmail search query
        query_parts = []
        
        if filter.query:
            query_parts.append(filter.query)
        elif filter.unread_only:
            query_parts.append("is:unread")
        
        if filter.label_ids:
            for label in filter.label_ids:
                query_parts.append(f"label:{label}")
        
        query = " ".join(query_parts) if query_parts else "in:inbox"
        
        params = {
            "query": query,
            "maxResults": filter.max_results
        }
        
        result = self.send_request("search_emails", params)
        
        # Parse the search results
        emails = []
        
        # Handle different response formats
        if "messages" in result:
            # Standard Gmail API format
            for msg in result["messages"]:
                try:
                    email = self.get_email(msg["id"])
                    if email:
                        emails.append(email)
                except Exception as e:
                    logger.error("get_email_failed", email_id=msg["id"], error=str(e))
        
        elif "content" in result and isinstance(result["content"], list):
            # MCP server format - parse text content to extract email IDs
            content_text = ""
            for item in result["content"]:
                if item.get("type") == "text":
                    content_text += item.get("text", "")
            
            # Extract email IDs from the text
            import re
            email_ids = re.findall(r'ID: ([a-f0-9]+)', content_text)
            
            for email_id in email_ids:
                try:
                    email = self.get_email(email_id)
                    if email:
                        emails.append(email)
                except Exception as e:
                    logger.error("get_email_failed", email_id=email_id, error=str(e))
        
        return EmailBatch(
            emails=emails,
            next_page_token=result.get("nextPageToken"),
            result_size_estimate=result.get("resultSizeEstimate", 0),
            total_processed=len(emails)
        )
    
    @log_errors
    def get_email(self, email_id: str) -> Optional[Email]:
        result = self.send_request("read_email", {"messageId": email_id})
        return self._parse_email_response(result)
    
    def _parse_email_response(self, response: Dict[str, Any]) -> Optional[Email]:
        try:
            # Handle MCP server format (text content)
            if "content" in response and isinstance(response["content"], list):
                content_text = ""
                for item in response["content"]:
                    if item.get("type") == "text":
                        content_text += item.get("text", "")
                
                return self._parse_text_email(content_text)
            
            # Handle standard Gmail API format
            headers_dict = {}
            headers_list = []
            
            for header in response.get("payload", {}).get("headers", []):
                name = header["name"]
                value = header["value"]
                headers_dict[name] = value
                headers_list.append(EmailHeader(name=name, value=value))
            
            from_addr = self._parse_email_address(headers_dict.get("From", ""))
            to_addrs = self._parse_email_addresses(headers_dict.get("To", ""))
            cc_addrs = self._parse_email_addresses(headers_dict.get("Cc", ""))
            reply_to = self._parse_email_address(headers_dict.get("Reply-To", "")) if headers_dict.get("Reply-To") else None
            
            body_text, body_html = self._extract_body(response.get("payload", {}))
            
            if not body_text and body_html:
                body_text = parse_html_to_text(body_html)
            
            body_text = clean_email_body(body_text)
            
            unsubscribe_info = identify_unsubscribe_mechanism(
                headers_dict,
                body_html,
                body_text
            )
            
            date_str = headers_dict.get("Date", "")
            try:
                from email.utils import parsedate_to_datetime
                email_date = parsedate_to_datetime(date_str)
            except:
                email_date = datetime.utcnow()
            
            label_ids = response.get("labelIds", [])
            
            email = Email(
                id=response["id"],
                thread_id=response.get("threadId"),
                subject=headers_dict.get("Subject", "(No Subject)"),
                from_address=from_addr,
                to_addresses=to_addrs,
                cc_addresses=cc_addrs,
                reply_to=reply_to,
                date=email_date,
                body_text=body_text,
                body_html=body_html,
                snippet=response.get("snippet", ""),
                labels=label_ids,
                is_read="UNREAD" not in label_ids,
                is_starred="STARRED" in label_ids,
                is_important="IMPORTANT" in label_ids,
                headers=headers_list,
                unsubscribe_info=unsubscribe_info,
                size_estimate=response.get("sizeEstimate", 0)
            )
            
            return email
        
        except Exception as e:
            logger.error("parse_email_failed", error=str(e), email_id=response.get("id"))
            return None
    
    def _extract_unsubscribe_url_from_text(self, text: str) -> Optional[str]:
        """Extract unsubscribe URL from plain text by looking for URLs near unsubscribe keywords"""
        import re
        
        # Look for "UNSUBSCRIBE" followed by URL or URL followed by "UNSUBSCRIBE"
        # Common patterns in plain text emails
        patterns = [
            r'UNSUBSCRIBE.*?(https?://[^\s<>\)]+)',  # UNSUBSCRIBE ... http://url
            r'(https?://[^\s<>\)]+).*?UNSUBSCRIBE',  # http://url ... UNSUBSCRIBE  
            r'unsubscribe.*?(https?://[^\s<>\)]+)',  # unsubscribe ... http://url
            r'(https?://[^\s<>\)]+).*?unsubscribe',  # http://url ... unsubscribe
            r'opt[\s-]?out.*?(https?://[^\s<>\)]+)',  # opt-out ... http://url
        ]
        
        for pattern in patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE | re.DOTALL)
            for match in matches:
                url = match.group(1)
                # Verify it's a valid URL
                if url.startswith('http'):
                    # Clean up common trailing characters
                    url = url.rstrip('.,;:)\'"')
                    return url
        
        return None
    
    def _parse_text_email(self, content_text: str) -> Optional[Email]:
        """Parse email from MCP server text format"""
        try:
            import re
            from email.utils import parsedate_to_datetime
            
            # Extract basic fields from text
            thread_id_match = re.search(r'Thread ID: ([a-f0-9]+)', content_text)
            subject_match = re.search(r'Subject: (.+)', content_text)
            from_match = re.search(r'From: (.+)', content_text)
            to_match = re.search(r'To: (.+)', content_text)
            date_match = re.search(r'Date: (.+)', content_text)
            
            if not all([thread_id_match, subject_match, from_match, to_match, date_match]):
                logger.error("parse_text_email_failed", error="Missing required fields")
                return None
            
            email_id = thread_id_match.group(1)
            subject = subject_match.group(1)
            from_str = from_match.group(1)
            to_str = to_match.group(1)
            date_str = date_match.group(1)
            
            # Parse email addresses
            from_addr = self._parse_email_address(from_str)
            to_addrs = self._parse_email_addresses(to_str)
            
            # Parse date
            try:
                email_date = parsedate_to_datetime(date_str)
            except:
                email_date = datetime.utcnow()
            
            # Extract body (everything after the headers)
            body_start = content_text.find('\n\n') + 2
            body_text = content_text[body_start:].strip() if body_start > 1 else ""
            
            # Clean body text
            body_text = clean_email_body(body_text)
            
            # Try to extract unsubscribe links from plain text
            # Look for URLs near "unsubscribe" keyword
            unsubscribe_link = self._extract_unsubscribe_url_from_text(body_text)
            
            if unsubscribe_link:
                from src.schemas.email import UnsubscribeInfo, UnsubscribeMethod
                unsubscribe_info = UnsubscribeInfo(
                    method=UnsubscribeMethod.LINK,
                    value=unsubscribe_link,
                    confidence=0.7
                )
            else:
                # Fallback to standard mechanism detection
                unsubscribe_info = identify_unsubscribe_mechanism(
                    {},  # No headers available in text format
                    None,  # No HTML available
                    body_text
                )
            
            # Create headers list
            headers_list = [
                EmailHeader(name="From", value=from_str),
                EmailHeader(name="To", value=to_str),
                EmailHeader(name="Subject", value=subject),
                EmailHeader(name="Date", value=date_str)
            ]
            
            email = Email(
                id=email_id,
                thread_id=email_id,
                subject=subject,
                from_address=from_addr,
                to_addresses=to_addrs,
                cc_addresses=[],
                reply_to=None,
                date=email_date,
                body_text=body_text,
                body_html=None,
                snippet=body_text[:200] if body_text else "",
                labels=["INBOX"],  # Assume inbox for now
                is_read=True,  # Assume read for now
                is_starred=False,
                is_important=False,
                headers=headers_list,
                unsubscribe_info=unsubscribe_info,
                size_estimate=len(content_text)
            )
            
            return email
            
        except Exception as e:
            logger.error("parse_text_email_failed", error=str(e))
            return None
    
    def _parse_email_address(self, addr_string: str) -> EmailAddress:
        import re
        match = re.match(r'"?([^"<]*)"?\s*<([^>]+)>', addr_string)
        if match:
            return EmailAddress(name=match.group(1).strip(), email=match.group(2).strip())
        return EmailAddress(email=addr_string.strip())
    
    def _parse_email_addresses(self, addrs_string: str) -> List[EmailAddress]:
        if not addrs_string:
            return []
        addresses = addrs_string.split(',')
        return [self._parse_email_address(addr.strip()) for addr in addresses]
    
    def _extract_body(self, payload: Dict[str, Any]) -> tuple[str, Optional[str]]:
        text_body = ""
        html_body = None
        
        def extract_parts(part: Dict[str, Any]) -> None:
            nonlocal text_body, html_body
            
            mime_type = part.get("mimeType", "")
            
            if mime_type == "text/plain":
                body_data = part.get("body", {}).get("data", "")
                if body_data:
                    import base64
                    text_body = base64.urlsafe_b64decode(body_data).decode('utf-8', errors='ignore')
            
            elif mime_type == "text/html":
                body_data = part.get("body", {}).get("data", "")
                if body_data:
                    import base64
                    html_body = base64.urlsafe_b64decode(body_data).decode('utf-8', errors='ignore')
            
            elif mime_type.startswith("multipart/"):
                for sub_part in part.get("parts", []):
                    extract_parts(sub_part)
        
        extract_parts(payload)
        return text_body, html_body
    
    def mark_as_read(self, email_id: str) -> bool:
        try:
            self.send_request("modify_email", {
                "messageId": email_id,
                "removeLabelIds": ["UNREAD"]
            })
            return True
        except Exception as e:
            logger.error("mark_as_read_failed", email_id=email_id, error=str(e))
            return False
    
    def add_label(self, email_id: str, label_id: str) -> bool:
        try:
            self.send_request("modify_email", {
                "messageId": email_id,
                "addLabelIds": [label_id]
            })
            return True
        except Exception as e:
            logger.error("add_label_failed", email_id=email_id, error=str(e))
            return False

