"""
Simple template engine supporting {{variable}} substitution
and {% if field %} ... {% else %} ... {% endif %} conditionals.

Limitation: nested {% if %} blocks are not supported — the regex matches
the first {% endif %} it encounters.
"""

import re
from typing import Dict, List

MAX_DEPTH = 50

IF_PATTERN = re.compile(
    r'{%\s*if\s+([^%]+)%}(.*?)(?:{%\s*else\s*%}(.*?))?{%\s*endif\s*%}',
    re.DOTALL
)

_TOKEN_PATTERN = re.compile(IF_PATTERN.pattern + r'|{{([^\n]*?)}}', re.DOTALL)

_BLOCK_TOKEN_PATTERN = re.compile(r'{%\s*(if\b[^%]*?|else|endif)\s*%}')

_REF_PATTERN = re.compile(r'{{([^\n]*?)}}|{%\s*if\s+([^%]+)%}')


def referenced_fields(template: str) -> set:
    """Field names a template reads through {{field}} or {% if field %}."""
    return {(a or b).strip() for a, b in _REF_PATTERN.findall(template)}


def template_structure_problems(template: str) -> List[str]:
    """Return human-readable problems with {% if %} block structure (empty = OK)."""
    problems: List[str] = []
    depth = 0
    else_seen = False

    for match in _BLOCK_TOKEN_PATTERN.finditer(template):
        token = match.group(1).strip()
        if token.startswith("if"):
            if not token[2:].strip():
                problems.append("{% if %} bez nazwy pola.")
            if depth >= 1:
                problems.append("Zagnieżdżone {% if %} nie są obsługiwane przez silnik szablonów.")
            depth += 1
            else_seen = False
        elif token == "else":
            if depth == 0:
                problems.append("{% else %} bez otwartego {% if %}.")
            elif else_seen:
                problems.append("Podwójny {% else %} w jednym bloku {% if %}.")
            else:
                else_seen = True
        else:  # endif
            if depth == 0:
                problems.append("{% endif %} bez otwartego {% if %}.")
            else:
                depth -= 1
                else_seen = False

    if depth > 0:
        problems.append("Niedomknięty {% if %} — brakuje {% endif %}.")

    return list(dict.fromkeys(problems))


def render_template(template: str, fields: Dict[str, str], _depth: int = 0,
                    missing: List[str] | None = None) -> str:
    """Render a template string by substituting fields and evaluating conditionals.

    `missing` collects fields substituted empty in the branch that rendered —
    a `{{field}}` guarded by `{% if field %}` never lands there.
    """
    if _depth > MAX_DEPTH:
        return template

    def replace(match):
        if match.group(4) is not None:
            name = match.group(4).strip()
            if name in fields and not fields[name].strip() and missing is not None:
                missing.append(name)
            return fields.get(name, match.group(0))
        field_name = match.group(1).strip()
        if_content = match.group(2)
        else_content = match.group(3) if match.group(3) else ""

        if fields.get(field_name) and fields.get(field_name).strip():
            return render_template(if_content, fields, _depth + 1, missing)
        else:
            return render_template(else_content, fields, _depth + 1, missing)

    # One pass: a substituted field value is never scanned for {{...}} again.
    return _TOKEN_PATTERN.sub(replace, template)
