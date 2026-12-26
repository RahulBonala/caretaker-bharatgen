| Measure | Target | Caretaker BharatGen |{{ " One plain prompt |" if plain }}
| --- | --- | --- |{{ " --- |" if plain }}
{% for r in rows %}
| {{ r.label }} | {{ r.target }} | {{ r.result }}{{ " (" ~ r.met|lower ~ ")" if r.met }} |{{ (" " ~ r.baseline ~ " |") if plain }}
{% endfor %}
