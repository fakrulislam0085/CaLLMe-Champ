"""SafePlate visual design: one calm, high-contrast theme layer for older users and carers.

Principles: large type (19 px base, user-selectable), generous spacing, one strong action per step, very few colours,
every state has a text label and a shape (colour is never the only signal), AA+ contrast on every text/background pair,
big click targets (>= 56 px), visible keyboard focus, no animation that matters, system fonts only (works offline).
This file is CSS + two small HTML snippets. It changes no behaviour.
"""
from __future__ import annotations

LOGO_SVG = (
    '<svg width="56" height="56" viewBox="0 0 56 56" role="img" aria-label="SafePlate logo" xmlns="http://www.w3.org/2000/svg">'
    '<circle cx="28" cy="28" r="27" fill="#0b6b6e"/><circle cx="28" cy="28" r="17" fill="none" stroke="#ffffff" stroke-width="3"/>'
    '<polyline points="14,29 21,29 25,20 30,37 34,29 42,29" fill="none" stroke="#ffffff" stroke-width="3.2" '
    'stroke-linecap="round" stroke-linejoin="round"/></svg>')


def hero_html() -> str:
    return (f'<header class="sp-hero"><div class="sp-hero-mark">{LOGO_SVG}</div>'
            '<div class="sp-hero-text"><h1>SafePlate</h1>'
            '<p>A calm mealtime companion for people with swallowing difficulties and the people who care for them.</p></div>'
            '<div class="sp-hero-badge" role="note"><span aria-hidden="true">●</span> Runs on this computer</div></header>')


def note_html() -> str:
    return ('<div class="sp-note-card" role="note"><b>Please note.</b> SafePlate shows what a camera can observe. '
            'It cannot see swallowing, cannot tell whether food was eaten, and does not decide whether food is suitable. '
            'Counts are estimates. It does not replace your care plan or your clinician.</div>')


THEME_CSS = """
:root,.gradio-container{--color-accent:#0b6b6e;--color-accent-soft:#e4f2f2;--checkbox-background-color-selected:#0b6b6e;
--checkbox-border-color-selected:#0b6b6e;--checkbox-border-color:#4b5f66;--checkbox-background-color:#ffffff;--checkbox-label-background-fill:#ffffff;
--checkbox-label-background-fill-selected:#e4f2f2;--checkbox-label-border-color:#cfd9dc;--checkbox-label-border-color-selected:#0b6b6e;
--checkbox-label-text-color:#12292f;--checkbox-label-text-color-selected:#074a4d;--block-label-background-fill:transparent;
--block-label-text-color:#3f545b;--block-label-border-color:transparent;--input-border-color:#8a9ba1;--body-text-color:#12292f}
/* header/notice HTML should not get a second Gradio card around it */
.block:has(.sp-hero),.block:has(.sp-note-card){border:none!important;box-shadow:none!important;background:transparent!important;padding:0!important}
.block:has(.sp-banner),.block:has(.rh-banner),.block:has(.rh-counters){border:none!important;box-shadow:none!important;background:transparent!important;padding:0!important}
.gradio-container input[type=radio],.gradio-container input[type=checkbox]{border:3px solid #4b5f66!important}
.gradio-container input[type=radio]:checked,.gradio-container input[type=checkbox]:checked{border-color:#0b6b6e!important}
:root{--sp-bg:#f3f6f6;--sp-card:#ffffff;--sp-ink:#12292f;--sp-muted:#3f545b;--sp-line:#cfd9dc;
--sp-teal:#0b6b6e;--sp-teal-dark:#074a4d;--sp-teal-tint:#e4f2f2;--sp-radius:20px}
html{font-size:19px}
body,.gradio-container{background:var(--sp-bg)!important;color:var(--sp-ink)!important;
 font-family:"Avenir Next","Segoe UI","SF Pro Text",system-ui,-apple-system,Roboto,sans-serif!important;line-height:1.55}
.gradio-container{max-width:1120px!important;margin:0 auto!important;padding:20px 18px 48px!important}
.gradio-container *{letter-spacing:0}
@media (prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}}

/* header */
.sp-hero{display:flex;align-items:center;gap:20px;flex-wrap:wrap;background:var(--sp-card);border:1px solid var(--sp-line);
 border-radius:var(--sp-radius);padding:22px 28px;box-shadow:0 2px 10px rgba(18,41,47,.06);margin-bottom:14px}
.sp-hero-text{flex:1;min-width:260px}
.sp-hero h1{margin:0;font-size:2.4rem;line-height:1.1;font-weight:800;color:var(--sp-ink)}
.sp-hero p{margin:6px 0 0;font-size:1.12rem;color:var(--sp-muted)}
.sp-hero-badge{font-size:1rem;font-weight:700;color:var(--sp-teal-dark);background:var(--sp-teal-tint);border:2px solid var(--sp-teal);
 border-radius:999px;padding:6px 16px;white-space:nowrap}
.sp-note-card{background:#fff;border:1px solid var(--sp-line);border-left:8px solid #5b6b72;border-radius:14px;padding:14px 20px;
 font-size:1.02rem;color:var(--sp-muted);margin-bottom:18px}
.sp-note-card b{color:var(--sp-ink)}

/* tabs = three big steps */
.tab-wrapper,.tab-container,[role=tablist]{border-bottom:3px solid var(--sp-line)!important}
[role=tab],button[role=tab]{font-size:1.25rem!important;font-weight:700!important;padding:16px 26px!important;color:var(--sp-muted)!important;
 min-height:60px!important;border:none!important;background:transparent!important}
[role=tab][aria-selected=true],button[role=tab].selected{color:var(--sp-teal-dark)!important;box-shadow:inset 0 -6px 0 var(--sp-teal)!important;text-decoration:underline!important;text-decoration-thickness:4px!important;text-underline-offset:9px!important;text-decoration-color:#0b6b6e!important}
[role=tab]:hover{color:var(--sp-ink)!important}

/* cards: Gradio blocks */
.block,.form,.gr-group{border-radius:var(--sp-radius)!important}
.block{background:var(--sp-card)!important;border:1px solid var(--sp-line)!important;box-shadow:0 1px 6px rgba(18,41,47,.05)!important}
.gradio-container label span,span[data-testid=block-info],.block-title,.block-label{font-size:1.05rem!important;color:var(--sp-muted)!important;font-weight:600!important}
.gradio-container input[type=radio]+span,.gradio-container .wrap label{font-size:1.1rem!important}
.gradio-container input[type=checkbox]{width:24px!important;height:24px!important}

/* buttons: one strong action per step */
button.primary,.primary{background:var(--sp-teal)!important;color:#fff!important;border:none!important;border-radius:16px!important;
 min-height:64px!important;font-size:1.3rem!important;font-weight:800!important;padding:0 28px!important;box-shadow:0 3px 0 var(--sp-teal-dark)!important}
button.primary:hover{background:var(--sp-teal-dark)!important}
button.secondary,.secondary{background:#fff!important;color:var(--sp-teal-dark)!important;border:3px solid var(--sp-teal)!important;
 border-radius:16px!important;min-height:64px!important;font-size:1.2rem!important;font-weight:800!important}
button.secondary:hover{background:var(--sp-teal-tint)!important}
button:focus-visible,input:focus-visible,select:focus-visible,textarea:focus-visible,[role=tab]:focus-visible,summary:focus-visible{
 outline:5px solid #1d4ed8!important;outline-offset:3px!important}

/* state cards (plate + live): tinted background, thick colour bar, big text */
.sp-banner,.rh-banner{border-style:solid!important;border-width:1px 1px 1px 12px!important;border-color:#cfd9dc #cfd9dc #cfd9dc #0b6b6e!important;border-radius:18px!important;
 padding:22px 28px!important;margin:0 0 14px!important;box-shadow:0 2px 8px rgba(18,41,47,.06);font-size:1.7rem!important;font-weight:800!important;line-height:1.25}
.sp-banner small,.rh-banner small{display:block;font-size:1.12rem!important;font-weight:500!important;margin-top:8px;line-height:1.5}
.rh-banner b{font-size:2.1rem!important;font-weight:800}
.sp-info,.rh-info{background:#e4f2f2!important;color:#083d40!important;border-left-color:#0b6b6e!important}
.sp-warn,.rh-warn{background:#fff3d6!important;color:#4d3200!important;border-left-color:#b26a00!important}
.sp-alert,.rh-alert{background:#fdecea!important;color:#5e1212!important;border-left-color:#b3261e!important}
.sp-muted,.rh-muted{background:#eef1f2!important;color:#1d2d33!important;border-left-color:#5b6b72!important}
.rh-sim{background:#1f2937!important;color:#fde68a!important;border:3px dashed #fde68a!important;border-radius:14px!important;
 padding:12px 20px!important;font-size:1.3rem!important}

/* counters */
.rh-counters{gap:14px!important;margin:14px 0!important}
.rh-counter{border-style:solid!important;border-width:6px 1px 1px 1px!important;border-color:#0b6b6e #cfd9dc #cfd9dc #cfd9dc!important;border-radius:16px!important;
 padding:14px 18px!important;box-shadow:0 1px 6px rgba(18,41,47,.05)}
.rh-counter span{font-size:2.8rem!important;font-weight:800!important;font-variant-numeric:tabular-nums;color:var(--sp-ink)}
.rh-counter small{font-size:1.02rem!important;color:var(--sp-muted)!important;font-weight:600}
@media (max-width:760px){.rh-counters{grid-template-columns:repeat(2,1fr)!important}}

/* tables */
.sp-table{border:1px solid var(--sp-line);border-radius:16px;overflow:hidden;border-collapse:separate!important;border-spacing:0;background:#fff;font-size:1.12rem!important}
.sp-table th,.sp-table td{border:none!important;border-bottom:1px solid var(--sp-line)!important;padding:14px 18px!important}
.sp-table tr:last-child td,.sp-table tr:last-child th{border-bottom:none!important}
.sp-table th{background:#f0f5f5!important;color:var(--sp-ink)!important;font-weight:700}
.sp-table caption{caption-side:top;text-align:left;font-weight:700;padding:0 0 10px;color:var(--sp-muted)}
.sp-table td:first-child{font-weight:700;width:22%}.sp-table th:nth-child(2){width:27%}
.sp-tag{border-radius:999px!important;padding:5px 14px!important;font-size:1rem}
.sp-note{font-size:1.02rem!important;color:var(--sp-muted)!important}

/* timeline */
.rh-legend{font-size:1rem!important;color:var(--sp-ink)!important}
.rh-local{font-size:.98rem!important;color:var(--sp-teal-dark)!important;border-color:var(--sp-teal)!important;background:var(--sp-teal-tint);font-weight:700}
details.rh-recent summary{font-size:1.05rem;font-weight:700;color:var(--sp-teal-dark);cursor:pointer;padding:8px 0}

/* quiet developer area */
.gradio-container .label-wrap,.gradio-container .label-wrap span,.gradio-container button.label-wrap *{font-size:1.2rem!important;font-weight:700!important;color:#074a4d!important;min-height:0!important}
"""

TEXT_SIZE_JS = """
(v) => {
  const pct = {"Normal": 100, "Large": 116, "Extra large": 132}[v] || 100;
  document.documentElement.style.fontSize = pct + "%";
  return v;
}
"""
