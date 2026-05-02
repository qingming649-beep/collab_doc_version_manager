import difflib
from typing import List, Optional, Tuple

from src.models.document import Version


class DiffUtils:
    @staticmethod
    def _split_lines(content: str) -> List[str]:
        if not content:
            return []
        return content.splitlines()

    @staticmethod
    def compare_unified(
        old_content: str,
        new_content: str,
        old_label: str = "旧版本",
        new_label: str = "新版本",
        context_lines: int = 3,
    ) -> str:
        old_lines = DiffUtils._split_lines(old_content)
        new_lines = DiffUtils._split_lines(new_content)

        diff = difflib.unified_diff(
            old_lines,
            new_lines,
            fromfile=old_label,
            tofile=new_label,
            lineterm="",
            n=context_lines,
        )

        return "\n".join(diff)

    @staticmethod
    def compare_side_by_side(
        old_content: str,
        new_content: str,
        width: int = 80,
    ) -> str:
        old_lines = DiffUtils._split_lines(old_content)
        new_lines = DiffUtils._split_lines(new_content)

        d = difflib.Differ()
        diff = list(d.compare(old_lines, new_lines))
        return "\n".join(diff)

    @staticmethod
    def compare_ndiff(
        old_content: str,
        new_content: str,
    ) -> str:
        old_lines = DiffUtils._split_lines(old_content)
        new_lines = DiffUtils._split_lines(new_content)

        diff = difflib.ndiff(old_lines, new_lines)
        return "\n".join(diff)

    @staticmethod
    def compare_html(
        old_content: str,
        new_content: str,
        old_label: str = "旧版本",
        new_label: str = "新版本",
    ) -> str:
        old_lines = DiffUtils._split_lines(old_content)
        new_lines = DiffUtils._split_lines(new_content)

        htmldiff = difflib.HtmlDiff()
        return htmldiff.make_file(
            old_lines,
            new_lines,
            fromdesc=old_label,
            todesc=new_label,
            context=True,
            numlines=3,
        )

    @staticmethod
    def compare_versions(
        old_version: Version,
        new_version: Version,
        format_type: str = "unified",
        context_lines: int = 3,
    ) -> str:
        old_content = old_version.content if old_version else ""
        new_content = new_version.content if new_version else ""

        old_label = f"版本 {old_version.version_id[:8]} ({old_version.author})" if old_version else "(空)"
        new_label = f"版本 {new_version.version_id[:8]} ({new_version.author})" if new_version else "(空)"

        if format_type == "unified":
            return DiffUtils.compare_unified(
                old_content, new_content, old_label, new_label, context_lines
            )
        elif format_type == "ndiff":
            return DiffUtils.compare_ndiff(old_content, new_content)
        elif format_type == "side-by-side":
            return DiffUtils.compare_side_by_side(old_content, new_content)
        elif format_type == "html":
            return DiffUtils.compare_html(old_content, new_content, old_label, new_label)
        else:
            return DiffUtils.compare_unified(
                old_content, new_content, old_label, new_label, context_lines
            )

    @staticmethod
    def get_change_summary(
        old_content: str,
        new_content: str,
    ) -> Tuple[int, int, int]:
        old_lines = DiffUtils._split_lines(old_content)
        new_lines = DiffUtils._split_lines(new_content)

        added = 0
        removed = 0
        changed = 0

        matcher = difflib.SequenceMatcher(None, old_lines, new_lines)

        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag == "replace":
                changed += 1
            elif tag == "delete":
                removed += (i2 - i1)
            elif tag == "insert":
                added += (j2 - j1)

        return added, removed, changed
