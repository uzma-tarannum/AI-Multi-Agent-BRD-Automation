
from typing import List, Dict
from tools.brd_parser import BRDParser
from rich.console import Console

console = Console()


class PDFProcessor:
    """
    Processes large PDF BRDs with intelligent chunking
    """

    def __init__(self, chunk_size: int = 4000, overlap: int = 400):
        self.parser = BRDParser()
        self.chunk_size = chunk_size
        self.overlap = overlap

    def process(self, file_path: str) -> Dict:
        """Process BRD file and return structured content"""
        parsed = self.parser.parse(file_path)

        content = parsed["content"]
        sections = self.parser.extract_sections(content)
        chunks = self.parser.chunk_content(content, self.chunk_size, self.overlap)

        console.print(
            f"[bold green]BRD Processing Complete:[/bold green]"
        )
        console.print(
            f"  📄 Pages: {parsed['total_pages']}"
        )
        console.print(
            f"  📦 Sections: {len(sections)}"
        )
        console.print(
            f"  🔲 Chunks: {len(chunks)}"
        )
        console.print(
            f"  📝 Total Characters: {len(content):,}"
        )

        return {
            "full_content": content,
            "sections": sections,
            "chunks": chunks,
            "metadata": parsed["metadata"],
            "total_pages": parsed["total_pages"],
            "file_name": parsed["file_name"]
        }