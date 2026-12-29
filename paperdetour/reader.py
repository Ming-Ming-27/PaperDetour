"""Render a portable reading list. Only explicit reader actions become feedback."""

from __future__ import annotations

import re
from hashlib import sha256
from html import escape
from urllib.parse import urlsplit

_LABELS = {
    "zh": {
        "title": "每日一读", "headline": "今天，精读一篇就好。",
        "intro": "先看作者怎么做，留一点时间给自己的联想。需要提示时，再展开与研究问题的联系。",
        "lanes": "阅读方向", "all": "全部", "focus": "主业精读",
        "learn": "同行学习", "wander": "轻松杂谈", "empty": "暂无入选论文。",
        "open": "读原文", "untitled": "未命名论文", "problem": "研究问题",
        "method": "方法与发现", "abstract": "查看摘要", "cue": "想一想",
        "prompt": "哪一步值得借用？在哪种条件下可能失效？",
        "hints": "展开研究联系与边界", "question": "关联问题",
        "bridge": "迁移猜想 · 待验证", "limit": "适用边界",
        "feedback": "联想与反馈", "feedback_saved": "已有记录",
        "read": "标为已读", "done": "已读", "interest": "我感兴趣吗？",
        "expected": "预计能学到东西吗？", "learned": "读后真有收获吗？",
        "yes": "是", "no": "否", "null": "暂不答", "note": "记一句话",
        "placeholder": "以后遇到什么问题，我会再想起这篇？",
        "progress": "已读", "save": "导出反馈", "saved": "已在本机暂存",
        "storage": "反馈仅在此浏览器暂存。请导出 JSON 再导入论文池，已读记录才会用于后续去重。",
        "error": "浏览器无法保存，请在关闭页面前导出反馈。",
        "failed": "下载无法启动。请在浏览器中打开文件后重试。",
        "js": "请在浏览器中启用 JavaScript，使用筛选、记录和导出。",
    },
    "en": {
        "title": "Daily reading", "headline": "Take one paper slowly.",
        "intro": "Start with what the authors did. Look for a connection of your own before opening the suggested links.",
        "lanes": "Reading paths", "all": "All", "focus": "Deep read",
        "learn": "Learn from peers", "wander": "Curiosities", "empty": "No papers to show.",
        "open": "Read paper", "untitled": "Untitled paper", "problem": "Research question",
        "method": "Method and findings", "abstract": "Read abstract", "cue": "Reflect",
        "prompt": "Which step could you borrow? When might it fail?",
        "hints": "Explore connections and limits", "question": "Related question",
        "bridge": "Possible transfer · unverified", "limit": "Limits",
        "feedback": "Notes and feedback", "feedback_saved": "Recorded",
        "read": "Mark as read", "done": "Read", "interest": "Am I interested?",
        "expected": "Do I expect to learn?", "learned": "Did I learn something?",
        "yes": "Yes", "no": "No", "null": "Skip", "note": "One thought",
        "placeholder": "When would I want to remember this paper?",
        "progress": "Read", "save": "Export feedback", "saved": "Saved in this browser",
        "storage": "Feedback stays in this browser. Export the JSON and import it into your pool to exclude read papers in future runs.",
        "error": "Storage unavailable. Export feedback before closing.",
        "failed": "Download blocked. Open the file in a browser and try again.",
        "js": "Enable JavaScript in your browser to filter papers, record notes and export feedback.",
    },
}

_LANES = ("focus", "learn", "wander")


def _paper_url(value: str) -> str:
    """Allow regular HTTPS links only. No automatic link fetching."""
    if not value or re.search(r"[\s\\\x00-\x1f\x7f]", value):
        return ""
    try:
        parsed = urlsplit(value)
        host = parsed.hostname or ""
        if (parsed.scheme != "https" or parsed.username is not None
                or parsed.port not in (443, None) or len(host) > 253):
            return ""
    except ValueError:
        return ""
    if host.endswith((".local", ".internal", ".localhost", ".lan", ".home", ".onion")):
        return ""
    # Reject IP literals, single-label names and browser-specific numeric hosts.
    label = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
    return escape(value) if re.fullmatch(rf"({label}\.)+[a-z]{{2,63}}", host) else ""


def _paragraph(label: str, value: str) -> str:
    return f"<p><b>{label}</b>{value}</p>" if value else ""


def _card(card: dict, number: int, labels: dict) -> str:
    def field(name: str) -> str:
        return escape(str(card.get(name) or "").strip())

    lane = card["lane"]
    url = _paper_url(str(card.get("url") or ""))
    title = field("title") or labels["untitled"]
    source = " · ".join(filter(None, [field("venue"), field("year")]))
    link = (f'<a href="{url}" target="_blank" rel="noopener noreferrer">'
            f'{labels["open"]} <span aria-hidden="true">↗</span></a>') if url else ""
    abstract = ""
    if field("abstract"):
        abstract = (f'<details><summary>{labels["abstract"]}</summary>'
                    f'<p class="abstract">{field("abstract")}</p></details>')
    hints = "".join(_paragraph(labels[key], field(key))
                    for key in ("question", "bridge"))
    hints += _paragraph(labels["limit"], field("boundary"))
    if hints:
        hints = f'<details><summary>{labels["hints"]}</summary>{hints}</details>'

    inputs = []
    for key in ("interest", "expected", "learned"):
        options = "".join(f'<option value="{v}">{labels[v]}</option>'
                          for v in ("null", "yes", "no"))
        inputs.append(f'<label>{labels[key]}<select data-field="{key}">{options}</select></label>')
    return f"""
    <article data-lane="{lane}" data-id="{escape(card['id'])}" aria-labelledby="p{number}">
      <div class="meta">
        <span class="lane">{number:02d}　{labels[lane]}</span>
        <span dir="auto">{source}</span>{link}
      </div>
      <h2 id="p{number}" dir="auto">{title}</h2>
      {_paragraph(labels['problem'], field('problem'))}
      {_paragraph(labels['method'], field('mechanism'))}
      <div class="origin" dir="auto">{field('origin')}</div>
      {abstract}
      <p class="cue"><b>{labels['cue']}</b>{field('cue') or labels['prompt']}</p>
      {hints}
      <div class="actions interactive">
        <details>
          <summary>{labels['feedback']} <small hidden>{labels['feedback_saved']}</small></summary>
          <div class="ratings">{''.join(inputs)}</div>
          <label>{labels['note']}<textarea rows="2" maxlength="3000"
            placeholder="{labels['placeholder']}"></textarea></label>
        </details>
        <button class="read" type="button" aria-pressed="false"
          data-done="{labels['done']}" data-default="{labels['read']}">{labels['read']}</button>
      </div>
    </article>"""


def render(cards: list[dict], lang: str = "zh") -> str:
    """Produce UTF-8 HTML without translating or uploading supplied evidence."""
    if lang not in _LABELS:
        raise ValueError("lang must be 'zh' or 'en'")
    labels = _LABELS[lang]
    seen = set()
    counts = dict.fromkeys(_LANES, 0)
    articles = []
    for number, card in enumerate(cards, start=1):
        if not isinstance(card.get("id"), str) or not card["id"].strip() or card["id"] in seen:
            raise ValueError("Each card requires a unique nonempty string id")
        seen.add(card["id"])
        if card.get("lane") not in _LANES:
            raise ValueError(f"Unknown lane at card {number}")
        counts[card["lane"]] += 1
        articles.append(_card(card, number, labels))

    filters = "".join(
        f'<button type="button" data-filter="{lane}" aria-pressed="{str(lane == "all").lower()}"'
        f'{" disabled" if count == 0 else ""}>{labels[lane]} <span>{count}</span></button>'
        for lane, count in {"all": len(cards), **counts}.items()
    )
    # Scope drafts to one reading list. Reordering the same set keeps notes.
    issue = sha256(repr(sorted(seen)).encode()).hexdigest()[:24]
    return f"""<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; base-uri 'none'; form-action 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
<title>PaperDetour · {labels['title']}</title><style>{_STYLE}</style></head>
<body data-issue="{issue}"><main>
<header>
  <div class="brand"><span class="mark" aria-hidden="true"></span>PaperDetour</div>
  <span>{labels['title']}</span>
</header>
<div class="layout">
  <aside><h1>{labels['headline']}</h1><p>{labels['intro']}</p>
    <nav class="interactive" aria-label="{labels['lanes']}">{filters}</nav>
    <div class="interactive">
      <div class="progress">{labels['progress']} <strong id="count">0 / {len(cards)}</strong></div>
      <progress aria-label="{labels['progress']}" value="0" max="{max(1, len(cards))}"></progress>
      <button id="export" type="button" disabled>{labels['save']} ↓</button>
      <div id="status" role="status" data-saved="{labels['saved']}" data-failed="{labels['failed']}"
        data-error="{labels['error']}"></div>
      <p class="fine">{labels['storage']}</p>
    </div>
    <noscript>{labels['js']}</noscript>
  </aside>
  <div class="stack">{''.join(articles) or labels['empty']}</div>
</div></main>
<script>{_SCRIPT}</script></body></html>"""

_STYLE = """
:root{color-scheme:light;--ink:#1c3135;--dim:#526567;--rule:#dae2de;--teal:#045f54}
*{box-sizing:border-box}
body{margin:0;font:16px/1.65 system-ui,"PingFang SC","Microsoft YaHei",sans-serif;color:var(--ink);background:#f5f6f1}
main{max-width:1200px;margin:auto;padding:0 4vw 60px}
header,.brand,.meta,.progress,nav button{display:flex;align-items:center;gap:10px}
header,.progress,nav button{justify-content:space-between}
header{border-bottom:1px solid #b9c9c0;padding:22px 0;margin-bottom:30px;color:var(--dim);font-size:14px}
.brand{font-size:22px;line-height:1.2;font-weight:800;letter-spacing:-.8px;color:var(--ink)}
.mark{width:24px;height:25px;transform:skew(-16deg);border:3px solid var(--teal);border-radius:3px;box-shadow:4px 4px 0 #e79b57;margin:0 5px 4px 3px}
.layout{display:grid;grid-template-columns:minmax(210px,1fr) minmax(0,2.7fr);gap:clamp(22px,4vw,54px)}
aside{position:sticky;align-self:start;top:16px;max-height:calc(100vh - 32px);overflow:auto;padding:5px}
h1,h2,p{margin:0}
h1{font-size:clamp(25px,2.6vw,33px);line-height:1.33;letter-spacing:-.025em;text-wrap:balance}
aside>p{font-size:15px;color:var(--dim);margin:15px 0 24px}
button,textarea,select{font:inherit;color:inherit;background:#fff;border:1px solid #b8cbc2;border-radius:9px}
button{cursor:pointer;padding:8px 14px;font-size:14px;font-weight:650;min-height:42px}
button:disabled{opacity:.55;cursor:default}
button:not(:disabled):hover,summary:hover{color:var(--teal);background:#edf4f0}
button[aria-pressed=true],#export{color:white;background:var(--teal);border-color:var(--teal)}
:focus-visible{outline:3px solid #c04b16;outline-offset:2px}
nav{display:grid;gap:5px;margin-bottom:28px}
nav button{border-color:transparent;background:none;width:100%;text-align:left}
nav span,.progress{font-variant-numeric:tabular-nums}
nav span{font-weight:500}.progress{font-size:14px}
progress{width:100%;height:7px;accent-color:var(--teal);display:block;margin:9px 0 18px}
#export{width:100%}#export:not(:disabled):hover,button[aria-pressed=true]:not(:disabled):hover{color:white;background:#08483f}
.fine,#status{color:var(--dim);font-size:13px;line-height:1.55;margin-top:10px}
#status{color:var(--teal);font-weight:650}#status:empty,.origin:empty{display:none}
article{--accent:#08685a;--wash:#e6f4ee;background:white;padding:clamp(18px,3vw,34px);border:1px solid var(--rule);border-radius:18px;box-shadow:0 4px 12px #0e292905;margin-bottom:22px;overflow-wrap:anywhere}
[data-lane=learn]{--accent:#414e94;--wash:#eff0fd}
[data-lane=wander]{--accent:#934521;--wash:#fff1e4}
.meta{flex-wrap:wrap;gap:8px 14px;font-size:13px;font-weight:550;color:var(--dim)}
.lane,.cue{color:var(--accent);background:var(--wash)}
.lane{font-weight:700;border-radius:6px;padding:4px 10px}
a{color:var(--accent);margin-left:auto;text-underline-offset:4px}
h2{font:650 clamp(22px,2.2vw,29px)/1.26 Georgia,"Songti SC",serif;letter-spacing:-.015em;margin:18px 0 16px;text-wrap:pretty}
article p{margin-bottom:11px;white-space:pre-line}
article b{margin-right:9px;color:var(--accent);font-size:14px}
.abstract{line-height:1.74}
.origin{font-size:13px;color:var(--dim);margin:10px 0}
.cue{font-size:15px;border-radius:9px;padding:14px 16px;margin:16px 0 12px}
details{border-top:1px solid var(--rule)}
summary{color:var(--accent);font-size:14px;font-weight:650;cursor:pointer;padding:11px 2px}
details[open]>summary{margin-bottom:5px}
.actions{position:relative}
.actions summary{padding:16px 114px 16px 2px}
.read{position:absolute;right:1px;top:7px}
.ratings{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin-bottom:12px}
label{font-size:14px;display:flex;flex-direction:column;justify-content:space-between;gap:5px}
textarea,select{min-width:0;width:100%;padding:7px;font-size:16px}
textarea{resize:vertical}small{color:var(--dim);font-size:12px}
body:not(.ready) .interactive,[hidden]{display:none!important}
@media(max-width:790px){
  main{max-width:720px}
  .layout{display:block}
  aside{position:static;max-height:none;margin-bottom:20px}
  header{margin-bottom:15px;padding:16px 0}
  aside>p{margin:7px 0 12px}
  nav{display:flex;flex-wrap:wrap;gap:4px;margin-bottom:13px}
  nav button{width:auto;font-size:13px;gap:6px;padding:6px 9px}
  .progress,progress{width:51%}
  #export{width:44%;float:right;margin-top:-52px}
  .fine,#status{clear:both}
}
@media(max-width:540px){
  .ratings{grid-template-columns:1fr;gap:7px}
  .ratings label{display:grid;grid-template-columns:1.5fr 1fr;align-items:center}
  .actions summary{padding-right:105px}
  small{display:block}
}
@media print{
  body{background:white}main{padding:0}.layout{display:block}
  aside,.interactive,article[hidden]{display:none}
  article{box-shadow:none;break-inside:avoid;border:0;border-bottom:1px solid #555}
}
"""

_SCRIPT = """
'use strict';
const cards = Array.from(document.querySelectorAll('article'));
const filters = document.querySelectorAll('[data-filter]');
const count = document.getElementById('count');
const progress = document.querySelector('progress');
const exporter = document.getElementById('export');
const notice = document.getElementById('status');
const key = 'PaperDetour:1:' + document.body.dataset.issue + ':';
const edits = new Map();
const tri = value => typeof value === 'boolean' ? value : null;

function update() {
  const total = [...edits.values()].filter(row => row.read === true).length;
  count.textContent = total + ' / ' + cards.length;
  progress.value = total;
  exporter.disabled = edits.size === 0;
}
for (const filter of filters) {
  filter.addEventListener('click', () => {
    for (const button of filters) button.setAttribute('aria-pressed', String(button === filter));
    for (const card of cards) {
      card.hidden = filter.dataset.filter !== 'all' && card.dataset.lane !== filter.dataset.filter;
    }
  });
}
for (const card of cards) {
  const id = card.dataset.id;
  const btn = card.querySelector('.read');
  const note = card.querySelector('textarea');
  const badge = card.querySelector('small');
  const record = {id, interest:null, expected:null, learned:null, read:null, note:''};
  try {
    const raw = JSON.parse(localStorage.getItem(key + id));
    if (raw && raw.id === id) {
      for (const field of ['interest','expected','learned','read']) record[field] = tri(raw[field]);
      if (typeof raw.note === 'string') record.note = raw.note.slice(0,3000);
      edits.set(id, record);
    }
  } catch (_) { notice.textContent = notice.dataset.error; }
  function paint() {
    btn.textContent = record.read ? '✓ ' + btn.dataset.done : btn.dataset.default;
    btn.setAttribute('aria-pressed', String(record.read === true));
    badge.hidden = !edits.has(id);
  }
  function save() {
    edits.set(id, record);
    paint();
    update();
    try {
      localStorage.setItem(key + id, JSON.stringify(record));
      notice.textContent = notice.dataset.saved;
    } catch (_) { notice.textContent = notice.dataset.error; }
  }
  for (const input of card.querySelectorAll('select')) {
    const field = input.dataset.field;
    input.value = record[field] === null ? 'null' : record[field] ? 'yes' : 'no';
    input.addEventListener('change', () => {
      record[field] = input.value === 'null' ? null : input.value === 'yes';
      save();
    });
  }
  note.value = record.note;
  note.addEventListener('input', () => {record.note = note.value; save();});
  btn.addEventListener('click', () => {record.read = !record.read; save();});
  paint();
}
exporter.addEventListener('click', () => {
  try {
    const data = JSON.stringify([...edits.values()], null, 2);
    const blob = new Blob([data], {type:'application/json;charset=utf-8'});
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'feedback.json';
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000);
  } catch (_) {notice.textContent = notice.dataset.failed;}
});
update();
document.body.classList.add('ready');
"""
