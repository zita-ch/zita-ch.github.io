---
layout: archive
title: "Citations"
permalink: /citations-debug/
author_profile: true
sitemap: false
---

{% assign c = site.data.citations %}

<div class="cite-stats">
  <div><span class="cite-stats__num">{{ c.stats.citations }}</span><span class="cite-stats__label">Citations</span></div>
  <div><span class="cite-stats__num">{{ c.stats.h_index }}</span><span class="cite-stats__label">h-index</span></div>
  <div><span class="cite-stats__num">{{ c.stats.i10_index }}</span><span class="cite-stats__label">i10-index</span></div>
</div>

<div class="cite-sort" role="group" aria-label="Sort papers">
  Sort by
  <button type="button" data-sort="count" aria-pressed="true">Citations</button>
  <button type="button" data-sort="year" aria-pressed="false">Year</button>
</div>

<ol class="cite-list">
{% for p in c.papers %}
  <li data-rank="{{ forloop.index0 }}" data-year="{{ p.year | default: 0 }}">
    <div class="cite-list__body">
      <div class="cite-list__title">{{ p.title }}</div>
      <div class="cite-list__meta">{{ p.authors | replace: "C Zhang", "<strong>C Zhang</strong>" }}</div>
      <div class="cite-list__meta"><em>{{ p.venue }}</em></div>
    </div>
    <div class="cite-list__count">
      {% if p.url %}<a href="{{ p.url }}" title="Who cited this">{{ p.count }}</a>{% else %}<span>{{ p.count }}</span>{% endif %}
    </div>
  </li>
{% endfor %}
</ol>

<script>
  (function () {
    var list = document.querySelector('.cite-list');
    var buttons = document.querySelectorAll('.cite-sort button');
    /* papers arrive in citation order; year order breaks ties by citations
       (block comment: the production build joins lines, so // would eat the code) */
    var byKey = {
      count: function (a, b) { return a.dataset.rank - b.dataset.rank; },
      year: function (a, b) { return (b.dataset.year - a.dataset.year) || (a.dataset.rank - b.dataset.rank); }
    };
    buttons.forEach(function (btn) {
      btn.addEventListener('click', function () {
        Array.prototype.slice.call(list.children)
          .sort(byKey[btn.dataset.sort])
          .forEach(function (li) { list.appendChild(li); });
        buttons.forEach(function (b) { b.setAttribute('aria-pressed', b === btn); });
      });
    });
  })();
</script>

<p class="cite-note">Each count is the higher of Google Scholar and Semantic Scholar; click it to see the citing papers. Updated daily, last on {{ c.updated | slice: 0, 10 }}.</p>

<style>
  .cite-stats {
    display: flex;
    gap: 1em;
    margin: 0.5em 0 2em;
  }
  .cite-stats > div {
    flex: 1;
    max-width: 11em;
    padding: 0.8em 1em;
    border: 1px solid #e5e7e8;
    border-radius: 6px;
    background: rgba(255, 255, 255, 0.85);
    text-align: center;
  }
  .cite-stats__num {
    display: block;
    font-size: 1.8em;
    font-weight: bold;
    line-height: 1.2;
  }
  .cite-stats__label {
    font-size: 0.75em;
    color: #7a8288;
  }
  .cite-sort {
    margin-bottom: 0.5em;
    font-size: 0.8em;
    color: #7a8288;
  }
  .cite-sort button {
    margin-left: 0.3em;
    padding: 0.25em 0.8em;
    border: 1px solid #e5e7e8;
    border-radius: 999px;
    background: #fff;
    color: #7a8288;
    font: inherit;
    cursor: pointer;
  }
  .cite-sort button[aria-pressed="true"] {
    border-color: #494e52;
    background: #494e52;
    color: #fff;
  }
  .cite-list {
    list-style: none;
    margin: 0;
    padding: 0;
  }
  .cite-list li {
    display: flex;
    align-items: flex-start;
    gap: 1em;
    padding: 0.8em 0;
    border-bottom: 1px solid #f0f1f2;
  }
  .cite-list__body {
    flex: 1;
    min-width: 0;
  }
  .cite-list__title {
    font-weight: bold;
    line-height: 1.35;
  }
  .cite-list__meta {
    font-size: 0.8em;
    color: #7a8288;
    line-height: 1.4;
  }
  .cite-list__meta strong {
    color: #494e52;
  }
  .cite-list__count {
    flex: none;
    min-width: 3.2em;
    text-align: right;
    font-size: 1.15em;
    font-weight: bold;
  }
  .cite-list__count a {
    text-decoration: none;
  }
  .cite-list__count a:hover {
    text-decoration: underline;
  }
  .cite-list__count span {
    color: #b0b5b8;
  }
  .cite-note {
    margin-top: 1.5em;
    font-size: 0.75em;
    color: #9aa0a4;
  }
</style>
