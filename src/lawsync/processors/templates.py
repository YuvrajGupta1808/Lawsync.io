"""Jinja2 template helpers for report generation."""
from jinja2 import Environment, BaseLoader

MARKDOWN_REPORT_TEMPLATE = """
# {{ title }}

Generated: {{ generated_at }}
Counties: {{ counties | join(', ') }}
Total Documents: {{ document_count }}

{% for section in sections %}
## {{ section.title }}

{% for item in section.items %}
### {{ item.county }}

{% for doc in item.documents %}
**{{ doc.title }}** — {{ doc.date or 'Date unknown' }}
[Source]({{ doc.source_url }})

{{ doc.preview }}

---
{% endfor %}
{% endfor %}
{% endfor %}
""".strip()


def render_report_template(context: dict) -> str:
    """Render the Markdown report template with the given context."""
    env = Environment(loader=BaseLoader())
    template = env.from_string(MARKDOWN_REPORT_TEMPLATE)
    return template.render(**context)
