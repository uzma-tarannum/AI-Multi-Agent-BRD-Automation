import os
import re
from typing import List, Dict, Tuple
from pathlib import Path

try:
    import fitz  # PyMuPDF
    PYMUPDF_AVAILABLE = True
except ImportError:
    PYMUPDF_AVAILABLE = False

try:
    import PyPDF2
    PYPDF2_AVAILABLE = True
except ImportError:
    PYPDF2_AVAILABLE = False

from rich.console import Console

console = Console()


class BRDParser:
    """
    Intelligent BRD Parser
    Handles PDF, Text, and structured documents
    """

    def __init__(self):
        self.supported_formats = ['.pdf', '.txt', '.md']

    def parse(self, file_path: str) -> Dict:
        """Parse BRD from file path"""
        path = Path(file_path)

        if not path.exists():
            raise FileNotFoundError(f"BRD file not found: {file_path}")

        console.print(f"[green]Parsing BRD: {path.name}[/green]")

        if path.suffix.lower() == '.pdf':
            return self._parse_pdf(file_path)
        elif path.suffix.lower() in ['.txt', '.md']:
            return self._parse_text(file_path)
        else:
            raise ValueError(f"Unsupported format: {path.suffix}")

    def _parse_pdf(self, file_path: str) -> Dict:
        """Parse PDF using PyMuPDF (preferred) or PyPDF2"""
        content = ""
        metadata = {}
        pages = []

        if PYMUPDF_AVAILABLE:
            doc = fitz.open(file_path)
            metadata = doc.metadata
            for page_num, page in enumerate(doc):
                page_text = page.get_text("text")
                pages.append({
                    "page_num": page_num + 1,
                    "content": page_text
                })
                content += f"\n--- PAGE {page_num + 1} ---\n{page_text}"
            doc.close()
            console.print(
                f"[green]Parsed {len(pages)} pages using PyMuPDF[/green]"
            )

        elif PYPDF2_AVAILABLE:
            with open(file_path, 'rb') as f:
                reader = PyPDF2.PdfReader(f)
                for page_num, page in enumerate(reader.pages):
                    page_text = page.extract_text()
                    pages.append({
                        "page_num": page_num + 1,
                        "content": page_text
                    })
                    content += f"\n--- PAGE {page_num + 1} ---\n{page_text}"
            console.print(
                f"[green]Parsed {len(pages)} pages using PyPDF2[/green]"
            )
        else:
            raise ImportError(
                "No PDF parser available. Install: pip install pymupdf"
            )

        return {
            "content": content,
            "pages": pages,
            "total_pages": len(pages),
            "metadata": metadata,
            "file_path": file_path,
            "file_name": Path(file_path).name
        }

    def _parse_text(self, file_path: str) -> Dict:
        """Parse text/markdown file"""
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        return {
            "content": content,
            "pages": [{"page_num": 1, "content": content}],
            "total_pages": 1,
            "metadata": {},
            "file_path": file_path,
            "file_name": Path(file_path).name
        }

    def chunk_content(
        self,
        content: str,
        chunk_size: int = 4000,
        overlap: int = 400
    ) -> List[str]:
        """Split content into overlapping chunks for LLM processing"""
        if len(content) <= chunk_size:
            return [content]

        chunks = []
        start = 0
        while start < len(content):
            end = start + chunk_size

            # Try to split at paragraph boundary
            if end < len(content):
                split_pos = content.rfind('\n\n', start, end)
                if split_pos > start + chunk_size // 2:
                    end = split_pos

            chunks.append(content[start:end])
            start = end - overlap

        console.print(
            f"[yellow]Content chunked into {len(chunks)} segments[/yellow]"
        )
        return chunks

    def extract_sections(self, content: str) -> Dict[str, str]:
        """Extract named sections from BRD"""
        sections = {}

        # Common BRD section patterns
        section_patterns = [
            r'(?i)(executive\s+summary|overview)',
            r'(?i)(business\s+objectives?|goals?)',
            r'(?i)(scope|project\s+scope)',
            r'(?i)(stakeholders?)',
            r'(?i)(functional\s+requirements?)',
            r'(?i)(non[- ]functional\s+requirements?)',
            r'(?i)(technical\s+(?:architecture|requirements?|stack))',
            r'(?i)(integration\s+(?:requirements?|points?))',
            r'(?i)(data\s+(?:requirements?|model|entities))',
            r'(?i)(security\s+requirements?)',
            r'(?i)(user\s+roles?|actors?)',
            r'(?i)(business\s+rules?)',
            r'(?i)(assumptions?)',
            r'(?i)(constraints?)',
            r'(?i)(timeline|milestones?|schedule)',
            r'(?i)(glossary|definitions?)',
        ]

        # Split by section headers
        lines = content.split('\n')
        current_section = "General"
        current_content = []

        for line in lines:
            matched = False
            for pattern in section_patterns:
                if re.search(pattern, line) and len(line.strip()) < 100:
                    if current_content:
                        sections[current_section] = '\n'.join(current_content)
                    current_section = line.strip()
                    current_content = []
                    matched = True
                    break

            if not matched:
                current_content.append(line)

        if current_content:
            sections[current_section] = '\n'.join(current_content)

        console.print(
            f"[green]Extracted {len(sections)} sections from BRD[/green]"
        )
        return sections
