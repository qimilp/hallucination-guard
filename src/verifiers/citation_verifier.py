"""
引用验证器
验证引用、URL、学术引用等
"""

import re
import logging
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


@dataclass
class CitationVerificationResult:
    """引用验证结果数据类"""
    citation_type: str
    is_valid_format: bool
    is_accessible: Optional[bool]
    confidence: float
    issues: List[str]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "citation_type": self.citation_type,
            "is_valid_format": self.is_valid_format,
            "is_accessible": self.is_accessible,
            "confidence": self.confidence,
            "issues": self.issues
        }


class CitationVerifier:
    """
    引用验证器
    验证URL、学术引用、DOI等
    """
    
    def __init__(self, verify_urls: bool = True, timeout: int = 5):
        """
        初始化验证器
        
        Args:
            verify_urls: 是否验证URL可访问性
            timeout: 请求超时时间
        """
        self.verify_urls = verify_urls
        self.timeout = timeout
        logger.info("CitationVerifier initialized")
    
    def verify(self, citation: str) -> CitationVerificationResult:
        """
        验证引用
        
        Args:
            citation: 引用文本
            
        Returns:
            验证结果
        """
        # 识别引用类型
        citation_type = self._classify_citation(citation)
        
        if citation_type == "url":
            return self._verify_url(citation)
        elif citation_type == "doi":
            return self._verify_doi(citation)
        elif citation_type == "pmid":
            return self._verify_pmid(citation)
        elif citation_type == "arxiv":
            return self._verify_arxiv(citation)
        elif citation_type == "book":
            return self._verify_book(citation)
        elif citation_type == "academic":
            return self._verify_academic(citation)
        else:
            return CitationVerificationResult(
                citation_type="unknown",
                is_valid_format=False,
                is_accessible=None,
                confidence=0.0,
                issues=["无法识别引用类型"]
            )
    
    def _classify_citation(self, citation: str) -> str:
        """
        分类引用类型
        
        Returns:
            引用类型：url/doi/pmid/arxiv/book/academic/unknown
        """
        citation = citation.strip()
        
        # URL
        if re.match(r'^https?://', citation, re.IGNORECASE):
            return "url"
        
        # DOI
        if re.match(r'^doi:\s*10\.', citation, re.IGNORECASE) or \
           re.match(r'^10\.\d{4,}/', citation):
            return "doi"
        
        # PMID
        if re.match(r'^PMID:\s*\d+', citation, re.IGNORECASE):
            return "pmid"
        
        # arXiv
        if re.match(r'^arxiv:\d+\.\d+', citation, re.IGNORECASE) or \
           re.match(r'^arXiv:\d+\.\d+', citation):
            return "arxiv"
        
        # 书籍引用（书名号）
        if re.match(r'《[^》]+》', citation):
            return "book"
        
        # 学术引用格式
        if re.search(r'et\s+al\.', citation) or \
           re.search(r'\d{4}[;:]', citation):
            return "academic"
        
        return "unknown"
    
    def _verify_url(self, url: str) -> CitationVerificationResult:
        """验证URL"""
        issues = []
        
        # 格式验证
        try:
            parsed = urlparse(url)
            if not parsed.scheme or not parsed.netloc:
                issues.append("URL格式不完整")
                return CitationVerificationResult(
                    citation_type="url",
                    is_valid_format=False,
                    is_accessible=None,
                    confidence=0.0,
                    issues=issues
                )
        except Exception as e:
            issues.append(f"URL解析错误: {e}")
            return CitationVerificationResult(
                citation_type="url",
                is_valid_format=False,
                is_accessible=None,
                confidence=0.0,
                issues=issues
            )
        
        # 可访问性验证（可选）
        is_accessible = None
        if self.verify_urls:
            is_accessible = self._check_url_accessible(url)
            if not is_accessible:
                issues.append("URL可能无法访问")
        
        confidence = 0.7 if is_accessible is None else (0.9 if is_accessible else 0.4)
        
        return CitationVerificationResult(
            citation_type="url",
            is_valid_format=True,
            is_accessible=is_accessible,
            confidence=confidence,
            issues=issues
        )
    
    def _check_url_accessible(self, url: str) -> bool:
        """
        检查URL是否可访问
        
        注意：这是一个基础实现，实际应用中可以发送HTTP请求
        """
        try:
            # 这里可以接入实际的HTTP请求
            # 为了示例，我们只是检查格式
            parsed = urlparse(url)
            
            # 检查常见的不可信域名
            suspicious_domains = ['localhost', '127.0.0.1', '0.0.0.0']
            if any(domain in parsed.netloc for domain in suspicious_domains):
                return False
            
            # 标记为未验证（需要实际HTTP请求）
            return None  # None 表示未实际检查
            
        except Exception as e:
            logger.warning(f"URL accessibility check failed: {e}")
            return False
    
    def _verify_doi(self, doi: str) -> CitationVerificationResult:
        """验证DOI"""
        issues = []
        
        # 提取DOI
        doi_match = re.search(r'10\.\d{4,}/[^\s]+', doi)
        
        if not doi_match:
            issues.append("DOI格式不正确")
            return CitationVerificationResult(
                citation_type="doi",
                is_valid_format=False,
                is_accessible=None,
                confidence=0.0,
                issues=issues
            )
        
        doi_value = doi_match.group()
        
        # 基本格式验证
        if len(doi_value) < 10:
            issues.append("DOI长度过短")
        
        is_valid = len(issues) == 0
        
        return CitationVerificationResult(
            citation_type="doi",
            is_valid_format=is_valid,
            is_accessible=None,  # 需要外部API验证
            confidence=0.8 if is_valid else 0.3,
            issues=issues
        )
    
    def _verify_pmid(self, pmid: str) -> CitationVerificationResult:
        """验证PMID"""
        issues = []
        
        # 提取PMID数字
        pmid_match = re.search(r'PMID:\s*(\d+)', pmid, re.IGNORECASE)
        
        if not pmid_match:
            issues.append("PMID格式不正确")
            return CitationVerificationResult(
                citation_type="pmid",
                is_valid_format=False,
                is_accessible=None,
                confidence=0.0,
                issues=issues
            )
        
        pmid_number = pmid_match.group(1)
        
        # 验证数字范围
        if len(pmid_number) < 5 or len(pmid_number) > 10:
            issues.append("PMID数字长度异常")
        
        is_valid = len(issues) == 0
        
        return CitationVerificationResult(
            citation_type="pmid",
            is_valid_format=is_valid,
            is_accessible=None,
            confidence=0.8 if is_valid else 0.4,
            issues=issues
        )
    
    def _verify_arxiv(self, arxiv: str) -> CitationVerificationResult:
        """验证arXiv引用"""
        issues = []
        
        # 提取arXiv ID
        arxiv_match = re.search(r'arxiv:(\d+\.\d+)', arxiv, re.IGNORECASE)
        
        if not arxiv_match:
            issues.append("arXiv格式不正确")
            return CitationVerificationResult(
                citation_type="arxiv",
                is_valid_format=False,
                is_accessible=None,
                confidence=0.0,
                issues=issues
            )
        
        arxiv_id = arxiv_match.group(1)
        
        # 基本格式验证
        parts = arxiv_id.split('.')
        if len(parts) != 2:
            issues.append("arXiv ID格式异常")
        
        is_valid = len(issues) == 0
        
        return CitationVerificationResult(
            citation_type="arxiv",
            is_valid_format=is_valid,
            is_accessible=None,
            confidence=0.8 if is_valid else 0.4,
            issues=issues
        )
    
    def _verify_book(self, book: str) -> CitationVerificationResult:
        """验证书籍引用"""
        issues = []
        
        # 提取书名
        book_match = re.search(r'《([^》]+)》', book)
        
        if not book_match:
            issues.append("书名格式不正确")
            return CitationVerificationResult(
                citation_type="book",
                is_valid_format=False,
                is_accessible=None,
                confidence=0.0,
                issues=issues
            )
        
        book_title = book_match.group(1)
        
        # 基本验证
        if len(book_title) < 2:
            issues.append("书名过短")
        
        is_valid = len(issues) == 0
        
        return CitationVerificationResult(
            citation_type="book",
            is_valid_format=is_valid,
            is_accessible=None,
            confidence=0.6 if is_valid else 0.3,
            issues=issues
        )
    
    def _verify_academic(self, citation: str) -> CitationVerificationResult:
        """验证学术引用格式"""
        issues = []
        
        # 检查et al.格式
        if "et al." in citation or "et al" in citation:
            if not re.search(r'[A-Z][a-z]+\s+et\s+al', citation):
                issues.append("et al.格式可能不正确")
        
        # 检查年份格式
        if re.search(r'\d{4}[;:]', citation):
            year_match = re.search(r'(\d{4})[;:]', citation)
            if year_match:
                year = int(year_match.group(1))
                if year < 1900 or year > 2030:
                    issues.append(f"年份 {year} 超出合理范围")
        
        is_valid = len(issues) == 0
        
        return CitationVerificationResult(
            citation_type="academic",
            is_valid_format=is_valid,
            is_accessible=None,
            confidence=0.7 if is_valid else 0.4,
            issues=issues
        )
    
    def extract_citations(self, text: str) -> List[str]:
        """
        从文本中提取引用
        
        Args:
            text: 输入文本
            
        Returns:
            引用列表
        """
        citations = []
        
        # URL
        urls = re.findall(r'https?://[^\s\)\]\>]+', text)
        citations.extend(urls)
        
        # DOI
        dois = re.findall(r'doi:\s*10\.\d{4,}/[^\s\)\]\>]+', text, re.IGNORECASE)
        citations.extend(dois)
        
        # PMID
        pmids = re.findall(r'PMID:\s*\d+', text, re.IGNORECASE)
        citations.extend(pmids)
        
        # arXiv
        arxivs = re.findall(r'arxiv:\d+\.\d+', text, re.IGNORECASE)
        citations.extend(arxivs)
        
        # 书籍引用
        books = re.findall(r'《[^》]+》', text)
        citations.extend(books)
        
        # 学术引用
        academic = re.findall(r'[A-Z][a-z]+\s+et\s+al\.[^，。]*\d{4}', text)
        citations.extend(academic)
        
        return list(set(citations))  # 去重
