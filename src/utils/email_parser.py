import re
from typing import List, Optional, Tuple
from bs4 import BeautifulSoup
import html2text
from src.schemas.email import UnsubscribeInfo, UnsubscribeMethod
from src.utils.logging import get_logger


logger = get_logger(__name__)


UNSUBSCRIBE_PATTERNS = [
    r'unsubscribe',
    r'opt[\s-]?out',
    r'remove[\s-]?me',
    r'manage[\s-]?preferences',
    r'email[\s-]?preferences',
    r'subscription[\s-]?settings',
    r'update[\s-]?preferences',
    r'notification[\s-]?settings'
]


def parse_html_to_text(html_content: str) -> str:
    try:
        h = html2text.HTML2Text()
        h.ignore_links = False
        h.ignore_images = True
        h.ignore_emphasis = False
        return h.handle(html_content)
    except Exception as e:
        logger.error("html_to_text_failed", error=str(e))
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            return soup.get_text()
        except:
            return html_content


def extract_links(html_content: str) -> List[str]:
    try:
        soup = BeautifulSoup(html_content, 'html.parser')
        links = []
        for link in soup.find_all('a', href=True):
            links.append(link['href'])
        return links
    except Exception as e:
        logger.error("extract_links_failed", error=str(e))
        return []


def extract_mailto_links(text: str) -> List[str]:
    mailto_pattern = r'mailto:([^\s<>"\'\)]+)'
    return re.findall(mailto_pattern, text, re.IGNORECASE)


def find_unsubscribe_links(html_content: str, text_content: str) -> List[str]:
    unsubscribe_links = []
    
    try:
        soup = BeautifulSoup(html_content, 'html.parser')
        
        for pattern in UNSUBSCRIBE_PATTERNS:
            for link in soup.find_all('a', href=True):
                link_text = link.get_text().lower()
                link_href = link['href'].lower()
                
                if re.search(pattern, link_text, re.IGNORECASE) or re.search(pattern, link_href, re.IGNORECASE):
                    if link['href'] not in unsubscribe_links:
                        unsubscribe_links.append(link['href'])
        
    except Exception as e:
        logger.error("find_unsubscribe_links_failed", error=str(e))
    
    return unsubscribe_links


def parse_list_unsubscribe_header(header_value: str) -> Tuple[Optional[str], UnsubscribeMethod]:
    if not header_value:
        return None, UnsubscribeMethod.NONE
    
    mailto_match = re.search(r'<mailto:([^>]+)>', header_value)
    if mailto_match:
        return mailto_match.group(1), UnsubscribeMethod.MAILTO
    
    http_match = re.search(r'<(https?://[^>]+)>', header_value)
    if http_match:
        return http_match.group(1), UnsubscribeMethod.LIST_UNSUBSCRIBE
    
    return None, UnsubscribeMethod.NONE


def identify_unsubscribe_mechanism(
    headers: dict,
    html_content: Optional[str],
    text_content: str
) -> UnsubscribeInfo:
    list_unsubscribe = headers.get('List-Unsubscribe', '')
    list_unsubscribe_post = headers.get('List-Unsubscribe-Post', '')
    
    if list_unsubscribe:
        value, method = parse_list_unsubscribe_header(list_unsubscribe)
        if value:
            return UnsubscribeInfo(
                method=method,
                value=value,
                headers={'List-Unsubscribe': list_unsubscribe, 'List-Unsubscribe-Post': list_unsubscribe_post},
                confidence=0.95
            )
    
    if html_content:
        unsubscribe_links = find_unsubscribe_links(html_content, text_content)
        if unsubscribe_links:
            return UnsubscribeInfo(
                method=UnsubscribeMethod.LINK,
                value=unsubscribe_links[0],
                links_found=unsubscribe_links,
                confidence=0.8
            )
    
    mailto_links = extract_mailto_links(text_content)
    if mailto_links:
        for mailto in mailto_links:
            if any(re.search(pattern, mailto, re.IGNORECASE) for pattern in UNSUBSCRIBE_PATTERNS):
                return UnsubscribeInfo(
                    method=UnsubscribeMethod.MAILTO,
                    value=mailto,
                    confidence=0.7
                )
    
    for pattern in UNSUBSCRIBE_PATTERNS:
        if re.search(pattern, text_content, re.IGNORECASE):
            return UnsubscribeInfo(
                method=UnsubscribeMethod.REPLY,
                value="",
                confidence=0.5
            )
    
    return UnsubscribeInfo(
        method=UnsubscribeMethod.NONE,
        value="",
        confidence=0.0
    )


def clean_email_body(body: str, max_length: int = 10000) -> str:
    cleaned = re.sub(r'\n\s*\n', '\n\n', body)
    cleaned = cleaned.strip()
    
    if len(cleaned) > max_length:
        cleaned = cleaned[:max_length] + "... [truncated]"
    
    return cleaned


def extract_email_domain(email: str) -> str:
    match = re.search(r'@([a-zA-Z0-9.-]+)', email)
    return match.group(1) if match else ""

