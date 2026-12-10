---
layout: archive
title: "Citations (debug)"
permalink: /citations-debug/
author_profile: true
sitemap: false
---

{% assign c = site.data.citations %}

<p class="cite-note">Citations = max(Google Scholar, Semantic Scholar) per paper, updated daily. Last update: {{ c.updated }}.<br>
Sources: Google Scholar {{ c.sources.google_scholar }}, Semantic Scholar {{ c.sources.semantic_scholar }}.</p>

<table class="cite-stats">
  <thead><tr><th></th><th>Citations</th><th>h-index</th><th>i10-index</th></tr></thead>
  <tbody>
    <tr><th>max(GS, S2)</th><td>{{ c.stats.citations }}</td><td>{{ c.stats.h_index }}</td><td>{{ c.stats.i10_index }}</td></tr>
    {% if c.google_scholar_stats %}
    <tr><th>Google Scholar</th><td>{{ c.google_scholar_stats.citations }}</td><td>{{ c.google_scholar_stats.h_index }}</td><td>{{ c.google_scholar_stats.i10_index }}</td></tr>
    {% endif %}
  </tbody>
</table>

<table class="cite-table">
  <thead>
    <tr><th>Paper</th><th>GS</th><th>S2</th><th>Cited</th><th>S2 match</th></tr>
  </thead>
  <tbody>
  {% for p in c.papers %}
    <tr>
      <td>
        <strong>{{ p.title }}</strong><br>
        <small>{{ p.authors }}</small><br>
        <small><em>{{ p.venue }}</em></small>
      </td>
      <td class="num">{% if p.gs_url %}<a href="{{ p.gs_url }}">{{ p.gs_count }}</a>{% else %}{{ p.gs_count }}{% endif %}</td>
      <td class="num">{% if p.s2_url %}<a href="{{ p.s2_url }}">{{ p.s2_count }}</a>{% elsif p.s2_count %}{{ p.s2_count }}{% else %}–{% endif %}</td>
      <td class="num cited">{% if p.url %}<a href="{{ p.url }}" title="{% if p.source == 'gs' %}Google Scholar{% else %}Semantic Scholar{% endif %}">{{ p.count }}</a>{% else %}{{ p.count }}{% endif %}<sup>{{ p.source | upcase }}</sup></td>
      <td><small>{{ p.s2_match }}{% if p.s2_title and p.s2_match != 'cached' and p.s2_match != 'author list' %}<br>{{ p.s2_title }}{% endif %}</small></td>
    </tr>
  {% endfor %}
  </tbody>
</table>

<style>
  .cite-note { font-size: 0.85em; color: #777; }
  .cite-stats { width: auto; margin-bottom: 2em; }
  .cite-stats td, .cite-stats th { text-align: center; padding: 0.4em 1em; }
  .cite-table td { vertical-align: top; }
  .cite-table .num { text-align: right; white-space: nowrap; }
  .cite-table .cited { font-weight: bold; }
  .cite-table sup { font-weight: normal; color: #999; margin-left: 2px; }
</style>
