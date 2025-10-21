import pytest
from src.utils.email_parser import (
    parse_html_to_text,
    extract_links,
    find_unsubscribe_links,
    parse_list_unsubscribe_header,
    identify_unsubscribe_mechanism,
    extract_email_domain
)
from src.schemas.email import UnsubscribeMethod


class TestEmailParser:
    def test_parse_html_to_text(self):
        html = "<html><body><h1>Hello</h1><p>World</p></body></html>"
        text = parse_html_to_text(html)
        assert "Hello" in text
        assert "World" in text
    
    def test_extract_links(self):
        html = '<html><a href="http://example.com">Link1</a><a href="http://test.com">Link2</a></html>'
        links = extract_links(html)
        assert len(links) == 2
        assert "http://example.com" in links
        assert "http://test.com" in links
    
    def test_find_unsubscribe_links(self):
        html = '''
        <html>
            <a href="http://example.com/unsubscribe">Unsubscribe here</a>
            <a href="http://example.com/other">Other link</a>
        </html>
        '''
        links = find_unsubscribe_links(html, "")
        assert len(links) >= 1
        assert any("unsubscribe" in link.lower() for link in links)
    
    def test_parse_list_unsubscribe_header_mailto(self):
        header = '<mailto:unsubscribe@example.com>'
        value, method = parse_list_unsubscribe_header(header)
        assert value == "unsubscribe@example.com"
        assert method == UnsubscribeMethod.MAILTO
    
    def test_parse_list_unsubscribe_header_http(self):
        header = '<https://example.com/unsubscribe>'
        value, method = parse_list_unsubscribe_header(header)
        assert value == "https://example.com/unsubscribe"
        assert method == UnsubscribeMethod.LIST_UNSUBSCRIBE
    
    def test_identify_unsubscribe_mechanism_list_header(self):
        headers = {"List-Unsubscribe": '<mailto:unsubscribe@example.com>'}
        info = identify_unsubscribe_mechanism(headers, None, "")
        assert info.method == UnsubscribeMethod.MAILTO
        assert info.value == "unsubscribe@example.com"
        assert info.confidence >= 0.9
    
    def test_identify_unsubscribe_mechanism_html_link(self):
        html = '<a href="http://example.com/unsubscribe">Unsubscribe</a>'
        info = identify_unsubscribe_mechanism({}, html, "")
        assert info.method == UnsubscribeMethod.LINK
        assert "unsubscribe" in info.value.lower()
    
    def test_identify_unsubscribe_mechanism_none(self):
        info = identify_unsubscribe_mechanism({}, "", "Just a regular email")
        assert info.method == UnsubscribeMethod.NONE
        assert info.confidence == 0.0
    
    def test_extract_email_domain(self):
        domain = extract_email_domain("user@example.com")
        assert domain == "example.com"
        
        domain = extract_email_domain("test@subdomain.example.org")
        assert domain == "subdomain.example.org"

