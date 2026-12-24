| Measure | Target | Going Home Check | One plain prompt |
| --- | --- | --- | --- |
{% for r in rows %}
| {{ r.label }} | {{ r.target }} | {{ r.result }}{{ " (" ~ r.met|lower ~ ")" if r.met }} | {{ r.baseline }} |
{% endfor %}
