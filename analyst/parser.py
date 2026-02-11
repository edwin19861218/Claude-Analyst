"""Response parser for structuring Claude Code outputs into research outlines.

This module provides intelligent content management:
- Extracts research outlines and key points
- Generates meaningful topic-based filenames
- Supports intelligent merging/updating of existing research files
- Fills ANALYST.md according to the predefined template structure
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path
from typing import NamedTuple


class ParsedSection(NamedTuple):
    """A parsed section from Claude's response."""

    title: str
    content: str
    level: int  # 1 for #, 2 for ##, etc.


class ParsedResponse(NamedTuple):
    """Parsed and structured response from Claude Code."""

    summary: str  # Brief summary of the response
    key_points: list[str]  # Key findings/points
    outline: str  # Structured outline in markdown
    has_code: bool  # Whether response contains code blocks
    has_long_content: bool  # Whether content is long enough for separate file
    raw: str  # Original response
    topic_keywords: list[str]  # Extracted topic keywords for categorization


class AnalystMdTemplate:
    """Manage ANALYST.md with proper template structure."""

    # Template sections in order
    SECTIONS = ["Goals", "Context", "Findings", "Questions Asked", "Recommendations", "Next Steps"]

    def __init__(self, analyst_md: Path):
        """Initialize from existing ANALYST.md or create new."""
        self.analyst_md = analyst_md
        self.existing_content = ""
        self.sections: dict[str, ParsedSection] = {}

        if analyst_md.exists():
            with open(analyst_md) as f:
                self.existing_content = f.read()
            self._parse_sections()

    def _parse_sections(self) -> None:
        """Parse existing sections from ANALYST.md."""
        lines = self.existing_content.split('\n')

        current_title = ""
        current_content: list[str] = []
        current_level = 0

        for line in lines:
            header_match = re.match(r'^(#{1,6})\s+(.+)$', line)
            if header_match:
                # Save previous section
                if current_title:
                    self.sections[current_title] = ParsedSection(
                        title=current_title,
                        content='\n'.join(current_content).strip(),
                        level=current_level
                    )

                # Start new section
                current_level = len(header_match.group(1))
                current_title = header_match.group(2).strip()
                current_content = []
            else:
                current_content.append(line)

        # Save last section
        if current_title:
            self.sections[current_title] = ParsedSection(
                title=current_title,
                content='\n'.join(current_content).strip(),
                level=current_level
            )

    def get_section_content(self, section_name: str) -> str:
        """Get content of a section, returns empty string if not found."""
        section = self.sections.get(section_name)
        return section.content if section else ""

    def is_placeholder_content(self, content: str) -> bool:
        """Check if content is still a placeholder."""
        if not content:
            return True
        # Check for common placeholder patterns
        placeholder_patterns = [
            r'\[.*\]',  # [Describe...]
            r'^<.*>$',  # <Date>
        ]
        content_stripped = content.strip()
        for pattern in placeholder_patterns:
            if re.search(pattern, content_stripped, re.MULTILINE):
                return True
        # Check if content is very short (likely placeholder)
        if len(content_stripped) < 50:
            return True
        return False

    def add_finding(self, title: str, investigation: str, conclusion: str, evidence: str, detail_file: str | None = None) -> str:
        """Add a finding to the Findings section.

        Args:
            title: Finding title
            investigation: What was explored
            conclusion: Result or decision
            evidence: Evidence/references
            detail_file: Optional link to detailed file

        Returns:
            Updated full ANALYST.md content
        """
        # Get current Findings content
        findings_content = self.get_section_content("Findings")

        # Build new finding entry
        timestamp = datetime.now(timezone.utc).strftime('%Y-%m-%d')
        finding_entry = f"\n### {timestamp} - {title}\n"
        finding_entry += f"- **Investigation**: {investigation}\n"
        finding_entry += f"- **Conclusion**: {conclusion}\n"

        if evidence:
            finding_entry += f"- **Evidence**: {evidence}\n"

        if detail_file:
            finding_entry += f"- **Details**: See [`{detail_file}`]({detail_file})\n"

        # Check if Findings is still placeholder
        if self.is_placeholder_content(findings_content):
            # Replace placeholder with first finding
            new_findings_content = finding_entry
        else:
            # Append to existing findings
            new_findings_content = findings_content + finding_entry

        # Update the section
        self.sections["Findings"] = ParsedSection(
            title="Findings",
            content=new_findings_content,
            level=2
        )

        return self._rebuild_markdown()

    def add_question(self, question: str, answer_summary: str, detail_file: str | None = None) -> str:
        """Add a question to the Questions Asked section.

        Args:
            question: The question asked
            answer_summary: Brief summary of the answer
            detail_file: Optional link to detailed file

        Returns:
            Updated full ANALYST.md content
        """
        # Get current Questions Asked content
        questions_content = self.get_section_content("Questions Asked")

        # Build new question entry
        timestamp = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M')
        question_entry = f"\n1. {timestamp} - {question}\n"
        question_entry += f"   Answer: {answer_summary}"

        if detail_file:
            question_entry += f" (see [`{detail_file}`]({detail_file}))"

        question_entry += "\n"

        # Check if Questions Asked is still placeholder
        if self.is_placeholder_content(questions_content):
            # Replace placeholder with first question
            new_questions_content = question_entry
        else:
            # Append to existing questions
            # Renumber existing entries
            existing_lines = questions_content.split('\n')
            renumbered_lines = []
            counter = 1

            for line in existing_lines:
                numbered_match = re.match(r'^(\d+)\.\s+', line)
                if numbered_match:
                    renumbered_lines.append(f"{counter}. {line[numbered_match.end():]}")
                    counter += 1
                else:
                    renumbered_lines.append(line)

            new_questions_content = '\n'.join(renumbered_lines) + question_entry

        # Update the section
        self.sections["Questions Asked"] = ParsedSection(
            title="Questions Asked",
            content=new_questions_content,
            level=2
        )

        return self._rebuild_markdown()

    def _rebuild_markdown(self) -> str:
        """Rebuild markdown from sections."""
        lines: list[str] = []

        # Preserve main title if exists
        if self.existing_content.strip().startswith('# '):
            first_line = self.existing_content.split('\n')[0]
            lines.append(first_line)

        # Add sections in template order
        for section_name in self.SECTIONS:
            if section_name in self.sections:
                section = self.sections[section_name]
                prefix = '#' * section.level
                lines.append(f"\n{prefix} {section.title}")
                if section.content:
                    lines.append(section.content)

        return '\n'.join(lines)

    def save(self, content: str) -> None:
        """Save content to ANALYST.md."""
        self.analyst_md.parent.mkdir(parents=True, exist_ok=True)
        with open(self.analyst_md, "w") as f:
            f.write(content)


def extract_topic_from_content(question: str, response: str) -> tuple[str, str, list[str]]:
    """Extract topic information from question and response.

    Args:
        question: The research question
        response: Claude's response

    Returns:
        tuple: (topic_slug, topic_description, keywords)
    """
    # Topic mapping patterns - Chinese to English
    topic_patterns = {
        # User/Market research
        r'(用户|user|customer|target)': 'user-groups',
        r'(场景|scenario|use.?case|application)': 'scenarios',
        r'(市场|market|竞争|competitor|landscape)': 'market-analysis',
        r'(画像|persona|profile)': 'user-personas',

        # Technical research
        r'(技术|technical|architecture|design)': 'technical-analysis',
        r'(实现|implementation|code|开发)': 'implementation',
        r'(性能|performance|optimization)': 'performance',
        r'(安全|security)': 'security-analysis',

        # Product/Features
        r'(功能|feature|capability|function)': 'features',
        r'(产品|product|offering)': 'product-overview',
        r'(定价|pricing|价格|cost)': 'pricing-model',

        # Business
        r'(商业|business|revenue|monetiz)': 'business-model',
        r'(策略|strategy|roadmap)': 'strategy',
    }

    question_lower = question.lower()

    # Detect topic from patterns
    detected_topics = []
    for pattern, slug in topic_patterns.items():
        if re.search(pattern, question_lower, re.IGNORECASE):
            detected_topics.append(slug)

    # Extract keywords from question
    stop_words = {'的', '是', '在', '和', '与', '或', '分析', '研究', '详细', '请',
                  'the', 'is', 'of', 'and', 'or', 'analyze', 'research', 'detailed', 'please'}

    words = re.findall(r'[\w-]+', question_lower)
    keywords = [w for w in words if w not in stop_words and len(w) > 1]

    # Generate topic slug
    if detected_topics:
        topic_slug = '-'.join(detected_topics[:2])
    else:
        topic_slug = '-'.join(keywords[:3]) if keywords else 'research'

    # Ensure slug is safe for filename
    topic_slug = re.sub(r'[^\w-]', '-', topic_slug)
    topic_slug = topic_slug.strip('-')[:50]

    # Generate description
    topic_desc = question[:80] + ('...' if len(question) > 80 else '')

    return topic_slug, topic_desc, keywords[:5]


def parse_claude_response(response: str) -> ParsedResponse:
    """Parse Claude's response into structured components.

    Args:
        response: Raw text response from Claude Code

    Returns:
        ParsedResponse with summary, key points, outline, and metadata
    """
    if not response:
        return ParsedResponse(
            summary="(No content)",
            key_points=[],
            outline="",
            has_code=False,
            has_long_content=False,
            raw="",
            topic_keywords=[]
        )

    lines = response.split('\n')

    # Extract summary (first non-empty paragraph or first few lines)
    summary_lines: list[str] = []
    for line in lines:
        line = line.strip()
        if line and not line.startswith('#'):
            summary_lines.append(line)
            if len(summary_lines) >= 3:
                break
    summary = ' '.join(summary_lines)[:200]

    # Extract key points
    key_points: list[str] = []
    for line in lines:
        line = line.strip()
        if line.startswith(('- ', '* ', '• ')):
            key_points.append(line[2:])
        elif re.match(r'^\d+\.\s+', line):
            key_points.append(re.sub(r'^\d+\.\s+', '', line))
        elif line.startswith('**') and line.endswith('**'):
            key_points.append(line.strip('*').strip())

    key_points = key_points[:10]

    # Detect code blocks
    has_code = '```' in response

    # Detect long content
    word_count = len(re.findall(r'\b\w+\b', response))
    has_long_content = word_count > 500

    # Extract topic keywords from headings
    topic_keywords: list[str] = []
    for line in lines:
        if line.startswith('#'):
            heading = re.sub(r'^#+\s+', '', line).strip()
            words = re.findall(r'[\w-]+', heading.lower())
            topic_keywords.extend(words)

    topic_keywords = list(dict.fromkeys(topic_keywords))[:10]

    return ParsedResponse(
        summary=summary,
        key_points=key_points,
        outline=response,
        has_code=has_code,
        has_long_content=has_long_content,
        raw=response,
        topic_keywords=topic_keywords
    )


def find_research_file(project_dir: Path, topic_slug: str) -> Path | None:
    """Find existing research file by topic slug."""
    for md_file in project_dir.glob("*.md"):
        if md_file.name.lower() in ['analyst.md', 'readme.md']:
            continue
        if topic_slug.lower() in md_file.stem.lower():
            return md_file
        slug_parts = topic_slug.split('-')
        if any(part in md_file.stem.lower() for part in slug_parts if len(part) > 2):
            return md_file
    return None


def merge_research_content(existing_content: str, new_content: str, timestamp: str) -> str:
    """Intelligently merge new content into existing research file."""
    existing_lines = existing_content.split('\n')
    new_lines = new_content.split('\n')

    # Check if new content has a main heading
    new_heading = None
    for line in new_lines[:20]:
        if line.startswith('# '):
            new_heading = line[2:].strip()
            break

    # Build merged content
    result_lines = list(existing_lines)
    result_lines.append("\n---")
    result_lines.append(f"*Last updated: {timestamp}*\n")

    if new_heading:
        result_lines.append(f"\n## {new_heading}\n")
        heading_found = False
        for line in new_lines:
            if line.startswith('# ') and not heading_found:
                heading_found = True
                continue
            if heading_found or not line.startswith('#'):
                result_lines.append(line)
    else:
        result_lines.extend(new_lines)

    return '\n'.join(result_lines)


def create_research_file(project_dir: Path, question: str, parsed: ParsedResponse, topic_slug: str, topic_desc: str, timestamp: str) -> Path:
    """Create a new research file with meaningful structure."""
    filename = f"{topic_slug}.md"
    filepath = project_dir / filename

    content_parts = [
        f"# {topic_desc}",
        f"",
        f"*Research initiated: {timestamp}*",
        f"",
        f"## Research Question",
        f"{question}",
        f"",
    ]

    if parsed.summary:
        content_parts.extend([
            f"## Summary",
            f"{parsed.summary}",
            f"",
        ])

    if parsed.key_points:
        content_parts.extend([
            f"## Key Findings",
        ])
        for point in parsed.key_points:
            content_parts.append(f"- {point}")
        content_parts.append("")

    content_parts.extend([
        f"## Detailed Content",
        f"",
        f"{parsed.raw}",
    ])

    with open(filepath, "w") as f:
        f.write('\n'.join(content_parts))

    return filepath


def save_or_update_research_file(project_dir: Path, question: str, parsed: ParsedResponse, timestamp: str) -> tuple[Path | None, str]:
    """Save or update research file with intelligent merging."""
    topic_slug, topic_desc, _ = extract_topic_from_content(question, parsed.raw)
    existing_file = find_research_file(project_dir, topic_slug)

    if existing_file:
        with open(existing_file) as f:
            existing_content = f.read()

        new_content = f"## Update: {question}\n\n{parsed.raw}"
        merged_content = merge_research_content(existing_content, new_content, timestamp)

        with open(existing_file, "w") as f:
            f.write(merged_content)

        return existing_file, topic_desc
    else:
        filepath = create_research_file(project_dir, question, parsed, topic_slug, topic_desc, timestamp)
        return filepath, topic_desc


def update_analyst_md(analyst_md: Path, question: str, response: str) -> tuple[bool, str]:
    """Update ANALYST.md according to template structure.

    This fills in the predefined template sections instead of blindly appending.

    Args:
        analyst_md: Path to ANALYST.md
        question: The research question
        response: Claude's response text

    Returns:
        tuple: (success, message)
    """
    # Parse response
    parsed = parse_claude_response(response)

    # Get timestamp
    timestamp = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')

    # Initialize template manager
    template = AnalystMdTemplate(analyst_md)
    project_dir = analyst_md.parent

    # Determine if content warrants a separate file
    should_save_separately = (
        parsed.has_code or
        parsed.has_long_content or
        len(parsed.key_points) >= 3
    )

    detail_file = None
    if should_save_separately:
        detail_file, _ = save_or_update_research_file(
            project_dir, question, parsed, timestamp
        )

    # Generate finding title from question (first 60 chars)
    finding_title = question[:60] + ('...' if len(question) > 60 else '')

    # Generate investigation/conclusion from response
    investigation = question[:100]
    conclusion = parsed.summary

    # Generate evidence from key points
    evidence = '; '.join(parsed.key_points[:3]) if parsed.key_points else ""

    # Build answer summary for Questions Asked
    answer_summary = parsed.summary

    # Update ANALYST.md
    content = template.add_finding(
        title=finding_title,
        investigation=investigation,
        conclusion=conclusion,
        evidence=evidence,
        detail_file=detail_file.name if detail_file else None
    )

    # Also add to Questions Asked
    content = template.add_question(
        question=question,
        answer_summary=answer_summary,
        detail_file=detail_file.name if detail_file else None
    )

    # Save updated ANALYST.md
    template.save(content)

    if detail_file:
        msg = f"Updated ANALYST.md and [{detail_file.name}]({detail_file.name})"
    else:
        msg = "Updated ANALYST.md"

    return True, msg
