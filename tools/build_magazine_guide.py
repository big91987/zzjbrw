#!/usr/bin/env python3
"""Build a 100% self-contained, offline-shareable magazine walkthrough HTML.

Outputs:
  docs/红狼历险记_杂志图文攻略.html

All screenshots are optimized and base64-embedded so the single HTML file can be
dropped directly into WeChat / Feishu / QQ / Slack group chats and opened in any
desktop or mobile browser with zero server and zero broken images.
"""

from __future__ import annotations

import base64
import io
import os
import re
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
GUIDE_IMG_DIR = ROOT / "docs" / "media" / "guide"
OUT_HTML = ROOT / "docs" / "guide.html"

IMAGES = [
    "intro_3d.jpg",
    "field_drive.jpg",
    "quest_map.jpg",
    "hunter_smile.jpg",
    "anime_jack.jpg",
    "anime_buck.jpg",
    "anime_mary.jpg",
    "anime_salvor.jpg",
    "anime_smith.jpg",
    "rangefinder.jpg",
    "fin.jpg",
    "inspect_gate.jpg",
    "plough.jpg",
    "mane.jpg",
    "ready_to_ride.jpg",
    "petrel.jpg",
    "red_thread.jpg",
]

# Sizing presets keep the standalone HTML crisp on Retina screens while staying ~2.5-3.2 MB
PORTRAITS = {
    "hunter_smile.jpg",
    "anime_jack.jpg",
    "anime_buck.jpg",
    "anime_mary.jpg",
    "anime_salvor.jpg",
    "anime_smith.jpg",
}


def encode_image(filename: str) -> str:
    src = GUIDE_IMG_DIR / filename
    if not src.exists():
        raise FileNotFoundError(f"Missing guide image: {src}")
    max_w = 720 if filename in PORTRAITS else 1120
    quality = 80 if filename in PORTRAITS else 78
    with Image.open(src) as im:
        im = im.convert("RGB")
        if im.width > max_w:
            h = round(im.height * (max_w / im.width))
            im = im.resize((max_w, h), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=quality, optimize=True, progressive=True)
        b64 = base64.b64encode(buf.getvalue()).decode("ascii")
        return f"data:image/jpeg;base64,{b64}"


TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN" data-theme="paper">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>《荒原游戏软件 · 特刊》红狼历险记：铁门以东 完全图文攻略</title>
<style>
  :root,
  html[data-theme="paper"] {
    --desk: #e9e2d2;
    --page: #fbf9f3;
    --panel: #f2ede2;
    --ink: #1b1d20;
    --ink-muted: #58554e;
    --border: #d5ccb8;
    --border-strong: #232528;
    --red: #c2331b;
    --red-soft: rgba(194, 51, 27, 0.10);
    --amber: #b36b09;
    --amber-soft: rgba(212, 137, 28, 0.12);
    --blue: #1e649c;
    --blue-soft: rgba(30, 100, 156, 0.09);
    --purple: #6f35a6;
    --purple-soft: rgba(111, 53, 166, 0.12);
    --kbd-bg: #ebe5d8;
    --shadow: 0 10px 30px rgba(32, 26, 16, 0.09);
    --radius: 8px;
    --font-sans: "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", "Noto Sans CJK SC", -apple-system, BlinkMacSystemFont, sans-serif;
    --font-mono: ui-monospace, "SF Mono", Menlo, Monaco, Consolas, monospace;
  }

  html[data-theme="dark"] {
    --desk: #0e1013;
    --page: #181b20;
    --panel: #21252c;
    --ink: #eceae4;
    --ink-muted: #a6a39a;
    --border: #303540;
    --border-strong: #d8d4c8;
    --red: #e5533a;
    --red-soft: rgba(229, 83, 58, 0.16);
    --amber: #f0ab44;
    --amber-soft: rgba(240, 171, 68, 0.14);
    --blue: #64b2f0;
    --blue-soft: rgba(100, 178, 240, 0.12);
    --purple: #c592f7;
    --purple-soft: rgba(197, 146, 247, 0.16);
    --kbd-bg: #2a2f38;
    --shadow: 0 12px 34px rgba(0, 0, 0, 0.45);
  }

  *, *::before, *::after { box-sizing: border-box; }
  html, body {
    margin: 0;
    padding: 0;
    background: var(--desk);
    color: var(--ink);
    font-family: var(--font-sans);
    line-height: 1.68;
    font-size: 14px;
    -webkit-font-smoothing: antialiased;
    transition: background 0.2s ease, color 0.2s ease;
  }

  .mag-shell {
    max-width: 860px;
    margin: 0 auto;
    padding: 18px 14px 42px 14px;
  }

  /* Sticky Magazine Top Bar */
  .mag-nav {
    position: sticky;
    top: 10px;
    z-index: 50;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 8px 12px;
    padding: 10px 14px;
    margin-bottom: 18px;
    background: var(--page);
    border: 1px solid var(--border);
    border-top: 4px solid var(--red);
    border-radius: var(--radius);
    box-shadow: var(--shadow);
  }
  .mag-brand {
    display: flex;
    align-items: baseline;
    gap: 8px;
    flex-wrap: wrap;
  }
  .mag-brand-title {
    font-weight: 900;
    font-size: 15.5px;
    letter-spacing: 0.08em;
    color: var(--red);
  }
  .mag-brand-issue {
    font-family: var(--font-mono);
    font-size: 11px;
    color: var(--ink-muted);
    letter-spacing: 0.04em;
  }
  .nav-controls {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 6px;
  }
  .mag-tabs {
    display: flex;
    flex-wrap: wrap;
    gap: 5px;
  }
  .mag-tab, .util-btn {
    appearance: none;
    border: 1px solid var(--border);
    background: var(--panel);
    color: var(--ink);
    font-family: inherit;
    font-size: 12px;
    font-weight: 700;
    padding: 5px 10px;
    border-radius: 5px;
    cursor: pointer;
    transition: all 0.15s ease;
  }
  .mag-tab:hover, .util-btn:hover {
    border-color: var(--red);
  }
  .mag-tab.active {
    background: var(--ink);
    color: var(--page);
    border-color: var(--ink);
    box-shadow: inset 3px 0 0 var(--red);
  }
  .util-btn {
    font-size: 11.5px;
    padding: 5px 8px;
    color: var(--ink-muted);
  }
  .util-btn:hover { color: var(--ink); }

  /* Magazine Page Spread */
  .mag-page {
    background: var(--page);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 24px 26px;
    margin-bottom: 22px;
    box-shadow: var(--shadow);
    position: relative;
  }
  .mag-page.hidden { display: none; }

  .page-folio {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 6px;
    border-bottom: 2px solid var(--border-strong);
    padding-bottom: 7px;
    margin-bottom: 16px;
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 0.1em;
    text-transform: uppercase;
  }
  .folio-tag {
    background: var(--ink);
    color: var(--page);
    border-left: 4px solid var(--red);
    padding: 3px 10px;
    border-radius: 3px;
    letter-spacing: 0.12em;
  }
  .folio-num {
    font-family: var(--font-mono);
    color: var(--ink-muted);
  }

  /* Cover Hero */
  .cover-hero {
    position: relative;
    border-radius: 7px;
    overflow: hidden;
    border: 1px solid var(--border);
    margin-bottom: 16px;
    cursor: zoom-in;
  }
  .cover-hero img {
    display: block;
    width: 100%;
    height: 340px;
    object-fit: cover;
    object-position: center 54%;
    transition: transform 0.35s ease;
  }
  .cover-hero:hover img { transform: scale(1.015); }
  .cover-overlay {
    position: absolute;
    inset: 0;
    background: linear-gradient(180deg, rgba(12,11,10,0.14) 0%, rgba(12,11,10,0.28) 46%, rgba(12,11,10,0.89) 100%);
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    padding: 16px 20px;
    color: #f8f3e8;
    pointer-events: none;
  }
  .cover-kicker-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
  }
  .cover-ribbon {
    display: inline-block;
    background: #c83720;
    color: #fff;
    font-weight: 900;
    font-size: 11.5px;
    letter-spacing: 0.14em;
    padding: 4px 11px;
    border-radius: 3px;
    box-shadow: 0 2px 10px rgba(0,0,0,0.4);
  }
  .cover-ver {
    background: rgba(15,15,16,0.76);
    border: 1px solid rgba(255,255,255,0.25);
    color: #ffd06b;
    font-family: var(--font-mono);
    font-size: 11px;
    font-weight: 700;
    padding: 3px 9px;
    border-radius: 3px;
  }
  .cover-headline h1 {
    margin: 0 0 5px 0;
    font-size: 30px;
    line-height: 1.18;
    font-weight: 900;
    letter-spacing: 0.04em;
    text-shadow: 0 2px 14px rgba(0,0,0,0.75);
  }
  .cover-headline .sub {
    margin: 0;
    font-size: 13.5px;
    color: #f0dec0;
    font-weight: 600;
    letter-spacing: 0.03em;
  }

  /* Multi-column layouts */
  .cols-2 {
    display: grid;
    grid-template-columns: 1.38fr 1fr;
    gap: 16px;
    align-items: start;
  }
  .cols-even {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 14px;
    align-items: start;
  }

  /* Dropcap Editorial Lead */
  .lead-essay {
    font-size: 14px;
    text-align: justify;
    margin: 0 0 12px 0;
  }
  .lead-essay::first-letter {
    float: left;
    font-size: 40px;
    line-height: 0.9;
    font-weight: 900;
    padding: 3px 9px 2px 0;
    color: var(--red);
  }
  .byline {
    font-size: 12px;
    color: var(--ink-muted);
    border-top: 1px dashed var(--border);
    padding-top: 8px;
    margin-top: 10px;
  }

  /* Game File Dossier Card */
  .data-card {
    background: var(--panel);
    border: 1px solid var(--border);
    border-left: 4px solid var(--amber);
    border-radius: 6px;
    padding: 13px 15px;
  }
  .data-card-title {
    font-size: 12px;
    font-weight: 900;
    letter-spacing: 0.08em;
    color: var(--amber);
    margin: 0 0 9px 0;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
  .rating-stars {
    color: var(--red);
    font-size: 13.5px;
    letter-spacing: 0.06em;
  }
  .kv-list {
    margin: 0;
    padding: 0;
    list-style: none;
    font-size: 12.5px;
  }
  .kv-list li {
    display: flex;
    justify-content: space-between;
    gap: 8px;
    padding: 4px 0;
    border-bottom: 1px dotted var(--border);
  }
  .kv-list li:last-child { border-bottom: none; }
  .kv-k { color: var(--ink-muted); font-weight: 600; white-space: nowrap; }
  .kv-v { font-weight: 700; text-align: right; }

  /* Section Headings */
  .sec-head {
    display: flex;
    align-items: center;
    gap: 9px;
    margin: 20px 0 12px 0;
    padding-bottom: 6px;
    border-bottom: 2px solid var(--border);
  }
  .sec-badge {
    background: var(--ink);
    color: var(--page);
    font-family: var(--font-mono);
    font-size: 11px;
    font-weight: 900;
    padding: 2px 8px;
    border-radius: 3px;
  }
  .sec-head h2 {
    margin: 0;
    font-size: 17px;
    font-weight: 900;
    letter-spacing: 0.03em;
  }
  .sec-head .sec-sub {
    margin-left: auto;
    font-size: 11px;
    color: var(--ink-muted);
    font-weight: 700;
    letter-spacing: 0.05em;
  }

  /* Photo Figure */
  .mag-fig {
    margin: 0 0 12px 0;
    border: 1px solid var(--border);
    border-radius: 6px;
    overflow: hidden;
    background: var(--panel);
  }
  .mag-fig img {
    display: block;
    width: 100%;
    height: auto;
    cursor: zoom-in;
    transition: opacity 0.15s ease;
  }
  .mag-fig img:hover { opacity: 0.94; }
  .mag-fig figcaption {
    padding: 8px 11px;
    font-size: 12px;
    line-height: 1.48;
    color: var(--ink-muted);
    border-top: 1px solid var(--border);
  }
  .fig-no {
    display: inline-block;
    background: var(--ink);
    color: var(--page);
    border-left: 3px solid var(--red);
    font-weight: 800;
    font-size: 10.5px;
    padding: 1px 6px;
    border-radius: 2px;
    margin-right: 6px;
    vertical-align: 1px;
  }

  /* Character Portrait Strip */
  .cast-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 12px;
    margin-top: 10px;
  }
  .cast-card {
    border: 1px solid var(--border);
    border-radius: 6px;
    overflow: hidden;
    background: var(--panel);
  }
  .cast-img-wrap {
    overflow: hidden;
    height: 148px;
  }
  .cast-card img {
    display: block;
    width: 100%;
    height: 148px;
    object-fit: cover;
    object-position: center 15%;
    cursor: zoom-in;
    transition: transform 0.25s ease;
  }
  .cast-card img.crop-wolf { object-position: center 22%; }
  .cast-card img:hover { transform: scale(1.04); }
  .cast-body { padding: 8px 10px; }
  .cast-name {
    font-weight: 900;
    font-size: 13px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 3px;
    gap: 4px;
  }
  .cast-role {
    font-size: 10.5px;
    font-weight: 700;
    padding: 1px 6px;
    border-radius: 3px;
    background: var(--page);
    border: 1px solid var(--border);
    color: var(--ink-muted);
    white-space: nowrap;
  }
  .cast-desc {
    margin: 0;
    font-size: 11.5px;
    line-height: 1.45;
    color: var(--ink-muted);
  }

  /* Chapter Step Cards */
  .stage-box {
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 13px 16px;
    margin-bottom: 14px;
    background: var(--panel);
  }
  .stage-header {
    display: flex;
    align-items: center;
    gap: 9px;
    margin-bottom: 7px;
    flex-wrap: wrap;
  }
  .stage-num {
    background: var(--ink);
    color: var(--page);
    border-left: 3px solid var(--red);
    font-family: var(--font-mono);
    font-weight: 900;
    font-size: 11px;
    padding: 2px 8px;
    border-radius: 3px;
  }
  .stage-title { font-size: 15px; font-weight: 900; margin: 0; }
  .stage-meta {
    margin-left: auto;
    font-size: 11.5px;
    font-weight: 800;
    color: var(--amber);
  }
  .stage-box p { margin: 5px 0; font-size: 13.5px; }

  /* Boss Anatomy Card */
  .boss-card {
    border: 2px solid var(--red);
    border-radius: 7px;
    overflow: hidden;
    margin: 14px 0 16px 0;
    background: var(--page);
  }
  .boss-top {
    background: var(--ink);
    color: var(--page);
    border-bottom: 3px solid var(--red);
    padding: 9px 14px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    flex-wrap: wrap;
  }
  .boss-name { font-weight: 900; font-size: 14.5px; letter-spacing: 0.05em; }
  .boss-stats {
    font-family: var(--font-mono);
    font-size: 11.5px;
    font-weight: 700;
    opacity: 0.92;
  }
  .boss-body {
    display: grid;
    grid-template-columns: 270px 1fr;
    gap: 14px;
    padding: 14px;
    align-items: start;
  }
  .boss-body img {
    width: 100%;
    height: 175px;
    object-fit: cover;
    border-radius: 5px;
    border: 1px solid var(--border);
    display: block;
    cursor: zoom-in;
  }
  .boss-tactics { font-size: 13px; }
  .boss-tactics p { margin: 0 0 7px 0; }
  .boss-tactics p:last-child { margin-bottom: 0; }
  .mantra {
    display: inline-block;
    margin-top: 5px;
    padding: 5px 10px;
    border-radius: 4px;
    background: var(--amber-soft);
    border-left: 3px solid var(--amber);
    font-weight: 800;
    font-size: 12.5px;
  }

  /* Hit-zone multiplier bars */
  .zone-bars {
    margin-top: 8px;
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 6px 12px;
    font-size: 11.5px;
  }
  .zbar-row { display: flex; align-items: center; gap: 6px; }
  .zbar-label { width: 82px; flex-shrink: 0; font-weight: 700; }
  .zbar-track {
    flex: 1;
    height: 9px;
    background: var(--panel);
    border-radius: 99px;
    overflow: hidden;
  }
  .zbar-fill { height: 100%; border-radius: 99px; }
  .zbar-val {
    width: 38px;
    text-align: right;
    font-family: var(--font-mono);
    font-weight: 800;
  }

  /* Callout Boxes */
  .tip-box {
    background: var(--blue-soft);
    border: 1px solid var(--border);
    border-left: 4px solid var(--blue);
    border-radius: 6px;
    padding: 12px 15px;
    margin: 12px 0;
    font-size: 13px;
  }
  .tip-box.secret {
    background: var(--amber-soft);
    border-left-color: var(--amber);
  }
  .tip-title {
    font-weight: 900;
    font-size: 13px;
    margin-bottom: 5px;
    letter-spacing: 0.04em;
  }
  .tip-box ul { margin: 5px 0 0 0; padding-left: 18px; }
  .tip-box li { margin-bottom: 4px; }

  /* Tables */
  .tbl-wrap {
    width: 100%;
    overflow-x: auto;
    margin: 10px 0 14px 0;
    border: 1px solid var(--border);
    border-radius: 6px;
  }
  table {
    width: 100%;
    border-collapse: collapse;
    font-size: 12.5px;
    min-width: 560px;
  }
  th {
    background: var(--panel);
    text-align: left;
    padding: 8px 10px;
    font-weight: 800;
    border-bottom: 2px solid var(--border);
    white-space: nowrap;
  }
  td {
    padding: 7.5px 10px;
    border-bottom: 1px solid var(--border);
    vertical-align: top;
  }
  tr:last-child td { border-bottom: none; }
  .num { font-family: var(--font-mono); font-weight: 700; text-align: right; white-space: nowrap; }
  .pill {
    display: inline-block;
    font-size: 10.5px;
    font-weight: 800;
    padding: 1px 6px;
    border-radius: 3px;
    white-space: nowrap;
  }
  .pill-gold { background: var(--amber-soft); color: var(--amber); }
  .pill-cyan { background: var(--blue-soft); color: var(--blue); }
  .pill-red  { background: var(--red-soft); color: var(--red); }
  .pill-purp { background: var(--purple-soft); color: var(--purple); }

  /* Keybinds */
  .kbd {
    display: inline-block;
    font-family: var(--font-mono);
    font-size: 11px;
    font-weight: 800;
    padding: 1px 6px;
    border-radius: 3px;
    background: var(--kbd-bg);
    border: 1px solid var(--border);
  }
  .key-grid {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 6px 16px;
    font-size: 12.5px;
  }
  .key-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 5px 0;
    border-bottom: 1px dotted var(--border);
  }

  /* 3-Column Permanent Upgrades */
  .upg-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 12px;
    margin: 10px 0 14px 0;
  }
  .upg-card {
    border: 1px solid var(--border);
    border-top: 3px solid var(--amber);
    border-radius: 6px;
    padding: 11px 13px;
    background: var(--panel);
  }
  .upg-val {
    font-family: var(--font-mono);
    font-size: 18px;
    font-weight: 900;
    color: var(--red);
    margin: 3px 0 5px 0;
  }
  .upg-name { font-weight: 900; font-size: 13px; }
  .upg-how { font-size: 12px; color: var(--ink-muted); margin: 4px 0 0 0; line-height: 1.48; }

  /* Epilogue */
  .epilogue {
    display: grid;
    grid-template-columns: 280px 1fr;
    gap: 16px;
    align-items: center;
    border-top: 2px solid var(--border-strong);
    padding-top: 16px;
    margin-top: 16px;
  }
  .epilogue img {
    width: 100%;
    height: 168px;
    object-fit: cover;
    border-radius: 6px;
    border: 1px solid var(--border);
    cursor: zoom-in;
  }
  .epilogue-quote {
    font-size: 13.5px;
    font-style: italic;
    margin: 0 0 8px 0;
    padding-left: 11px;
    border-left: 3px solid var(--red);
  }
  .mag-footer {
    display: flex;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 6px;
    font-family: var(--font-mono);
    font-size: 11px;
    color: var(--ink-muted);
    margin-top: 14px;
    padding-top: 9px;
    border-top: 1px solid var(--border);
  }

  /* Fullscreen Image Lightbox */
  .lightbox {
    position: fixed;
    inset: 0;
    z-index: 200;
    background: rgba(10, 11, 14, 0.90);
    display: none;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 20px;
    cursor: zoom-out;
  }
  .lightbox.open { display: flex; }
  .lightbox img {
    max-width: 94%;
    max-height: 82%;
    object-fit: contain;
    border-radius: 6px;
    box-shadow: 0 18px 50px rgba(0,0,0,0.65);
    border: 1px solid rgba(255,255,255,0.18);
  }
  .lightbox-cap {
    margin-top: 12px;
    color: #f0ece2;
    font-size: 13px;
    max-width: 720px;
    text-align: center;
  }
  .lightbox-hint {
    margin-top: 4px;
    color: #9e9b94;
    font-size: 11px;
  }

  /* Responsive Mobile */
  @media (max-width: 680px) {
    .mag-shell { padding: 10px 8px 28px 8px; }
    .mag-page { padding: 15px 14px; }
    .cols-2, .cols-even, .boss-body, .upg-grid, .epilogue, .key-grid {
      grid-template-columns: 1fr;
    }
    .cast-grid { grid-template-columns: repeat(2, 1fr); }
    .cover-hero img { height: 220px; }
    .cover-headline h1 { font-size: 22px; }
    .mag-nav { position: static; }
  }

  /* Clean Print / PDF Mode */
  @media print {
    body { background: #fff !important; color: #111 !important; }
    .mag-shell { max-width: none; padding: 0; }
    .mag-nav, .lightbox { display: none !important; }
    .mag-page {
      display: block !important;
      box-shadow: none !important;
      border: none !important;
      padding: 0 !important;
      margin: 0 0 16px 0 !important;
      break-after: page;
    }
    .mag-page:last-of-type { break-after: auto; }
  }
</style>
</head>
<body>
<div class="mag-shell">

  <!-- 顶部杂志刊头、翻页器与实用工具栏 -->
  <nav class="mag-nav" aria-label="杂志章节切换">
    <div class="mag-brand">
      <span class="mag-brand-title">荒原游戏软件 · 特刊</span>
      <span class="mag-brand-issue">NO.0917 / 2026 增刊 · 点击图片可放大</span>
    </div>
    <div class="nav-controls">
      <div class="mag-tabs" id="magTabs">
        <button class="mag-tab active" data-target="all">全篇连读</button>
        <button class="mag-tab" data-target="p1">P.01 卷首·人物</button>
        <button class="mag-tab" data-target="p2">P.02 主线·BOSS</button>
        <button class="mag-tab" data-target="p3">P.03 军火·秘籍</button>
        <button class="mag-tab" data-target="p4">P.04 12支线·彩蛋</button>
      </div>
      <button class="util-btn" id="themeBtn" title="切换纸质/暗夜模式">🌙 暗夜</button>
      <button class="util-btn" id="printBtn" title="打印或另存为 PDF">🖨️ 存PDF</button>
    </div>
  </nav>

  <!-- ==================== PAGE 01 ==================== -->
  <section class="mag-page" data-page="p1">
    <div class="page-folio">
      <span class="folio-tag">特 别 企 划 · 大 作 完 全 攻 略</span>
      <span class="folio-num">P.01 / RED WOLF CHRONICLES</span>
    </div>

    <div class="cover-hero" data-zoom-cap="《红狼历险记 · 第一章：铁门以东》开场实机画面：红狼战车俯瞰拉多镇">
      <img src="__IMG_intro_3d.jpg__" alt="红狼战车俯瞰拉多镇">
      <div class="cover-overlay">
        <div class="cover-kicker-row">
          <span class="cover-ribbon">重装机兵精神续作 · 第一章完全制霸指南</span>
          <span class="cover-ver">VER 0.9.17 · 全员日漫风实装</span>
        </div>
        <div class="cover-headline">
          <h1>铁门以东：红狼战车荒原制霸全书</h1>
          <p class="sub">三声敲窗的录音、三座致命赏金首、十二段荒原回响——从拉多镇废土到东北匪帮粮仓的硬核通关心得</p>
        </div>
      </div>
    </div>

    <div class="cols-2">
      <div>
        <p class="lead-essay">
          水库电台里传出的不过是一段被炮声掐断的电流杂音——三声短促轻响，停顿片刻，又是三声。老猎人或许听不出名堂，但坐在铁锈红战车里的男人瞬间握紧了操纵杆：那是妮娜每天早晨敲醒他的暗号。在《红狼历险记》第一章《铁门以东》里，制作组没有塞给玩家冗长的说教过场，而是把当年 FC《重装机兵》最迷人的“冷峻浪漫”装进了一片 640×640 米、无缝相连的 3D 沙海与旧世界遗迹之中。
        </p>
        <p style="margin:0 0 6px 0; font-size:13.5px;">
          你可以一脚油门直奔东山口硬撼巨炮，也可以先在拉多镇听完老巴克的无线电、顺手骑上车库旁的旧邮运摩托兜风，甚至悄悄摸进矿井与坠机残骸，把战车装甲与特装弹仓强化到极致再回去吊打 Boss。本期别册由编辑部通宵拆解源码级数值与实机跑图整理而成，助你少走弯路，一炮轰开戈麦斯的铁门！
        </p>
        <div class="byline">文 / 编辑部·铁锈老猫 &nbsp;|&nbsp; 实机采图 / 0.9.17 Metal 版 &nbsp;|&nbsp; 推荐指数：极力推荐</div>
      </div>

      <aside class="data-card">
        <div class="data-card-title">
          <span>GAME FILE · 作品档案</span>
          <span class="rating-stars">★★★★★</span>
        </div>
        <ul class="kv-list">
          <li><span class="kv-k">中文名称</span><span class="kv-v">红狼历险记 · 铁门以东</span></li>
          <li><span class="kv-k">游戏类型</span><span class="kv-v">开放世界战车 RPG / TPS</span></li>
          <li><span class="kv-k">主线 / 支线</span><span class="kv-v">5 段主线 + 12 个委托</span></li>
          <li><span class="kv-k">首玩参考时长</span><span class="kv-v">主线 15-25分 / 全清 ~1.2小时</span></li>
          <li><span class="kv-k">三大赏金总额</span><span class="kv-v">19,800 G（支线另计 2,290 G）</span></li>
          <li><span class="kv-k">战车初始配置</span><span class="kv-v">SP 400 · 88mm炮 · 三联火箭</span></li>
          <li><span class="kv-k">编辑部短评</span><span class="kv-v">钢与沙的浪漫，满屏机兵魂！</span></li>
        </ul>
      </aside>
    </div>

    <div class="sec-head">
      <span class="sec-badge">01</span>
      <h2>新手上路 · 战车与徒步核心操作速查</h2>
      <span class="sec-sub">SYSTEM PRIMER</span>
    </div>

    <div class="cols-even">
      <figure class="mag-fig">
        <img src="__IMG_field_drive.jpg__" alt="战车行驶与经典界面布局">
        <figcaption><span class="fig-no">图1</span>左上血条/装甲、右上雷达与任务追踪——0.9.17 版界面一目了然，远处是北岸电厂冷却塔。</figcaption>
      </figure>
      <figure class="mag-fig">
        <img src="__IMG_quest_map.jpg__" alt="拉多镇全屏俯瞰地图">
        <figcaption><span class="fig-no">图2</span>按 <span class="kbd">M</span> 呼出全屏地图！拉多镇 01-11 号功能建筑全标清，金色 <b>!</b> 为主线，青色 <b>!</b> 为可接支线。</figcaption>
      </figure>
    </div>

    <div class="key-grid">
      <div class="key-row"><span>战车巡航 / 倒车 / 转向</span><span><span class="kbd">W</span> <span class="kbd">S</span> <span class="kbd">A</span> <span class="kbd">D</span></span></div>
      <div class="key-row"><span>引擎加速（长按防过热）/ 刹车</span><span><span class="kbd">Shift</span> / <span class="kbd">Space</span></span></div>
      <div class="key-row"><span>主炮 / 航向机枪 / SE 特装武器</span><span><span class="kbd">左键</span> / <span class="kbd">Q</span> / <span class="kbd">R</span></span></div>
      <div class="key-row"><span>切换炮镜 / 车长位露头观察</span><span><span class="kbd">V</span> / <span class="kbd">H</span></span></div>
      <div class="key-row"><span>上下车 / 快速乘降（老手必用）</span><span><span class="kbd">F</span> / <span class="kbd">Shift+F</span></span></div>
      <div class="key-row"><span>徒步拔枪 / 瞄准 / 换肩</span><span><span class="kbd">Z</span> / <span class="kbd">右键</span> / <span class="kbd">Q</span></span></div>
      <div class="key-row"><span>回复胶囊 / 战车装甲包</span><span><span class="kbd">3</span> / <span class="kbd">4</span></span></div>
      <div class="key-row"><span>装备库 / 任务日志 / 随车手册</span><span><span class="kbd">Tab</span> / <span class="kbd">O</span> / <span class="kbd">F1</span></span></div>
      <div class="key-row"><span>手动存档 / 随时读档（S/L大法）</span><span><span class="kbd">F5</span> / <span class="kbd">F9</span></span></div>
      <div class="key-row"><span>切换天气 / 调整时间 / 车灯</span><span><span class="kbd">1</span> / <span class="kbd">2</span> / <span class="kbd">L</span></span></div>
    </div>

    <div class="sec-head">
      <span class="sec-badge">02</span>
      <h2>荒原人物志 · 全员日漫风档案内览</h2>
      <span class="sec-sub">CHARACTER DOSSIER</span>
    </div>

    <div class="cast-grid">
      <div class="cast-card">
        <div class="cast-img-wrap"><img class="crop-wolf" src="__IMG_hunter_smile.jpg__" alt="红狼 — 沉默寡言的传奇战车赏金猎人"></div>
        <div class="cast-body">
          <div class="cast-name">红狼 <span class="cast-role">主角 · Lv.18</span></div>
          <p class="cast-desc">沉默寡言的传奇战车赏金猎人。为了寻找失踪的恋人妮娜，孤身驶入东部的钢铁荒原。</p>
        </div>
      </div>
      <div class="cast-card">
        <div class="cast-img-wrap"><img src="__IMG_anime_jack.jpg__" alt="猎人杰克 — 拉多镇赏金猎人公会老手"></div>
        <div class="cast-body">
          <div class="cast-name">猎人杰克 <span class="cast-role">主线引路人</span></div>
          <p class="cast-desc">拉多镇赏金猎人公会老手。从杂音里听出了山口货车换挡声，为你揭开第一章序幕。</p>
        </div>
      </div>
      <div class="cast-card">
        <div class="cast-img-wrap"><img src="__IMG_anime_buck.jpg__" alt="老巴克 — 拉多镇车库硬汉机械师"></div>
        <div class="cast-body">
          <div class="cast-name">老巴克 <span class="cast-role">车库机械师</span></div>
          <p class="cast-desc">守着旧车库的硬汉老技师。总在等徒弟“两短一长”的车喇叭，藏着失联母亲的心事。</p>
        </div>
      </div>
      <div class="cast-card">
        <div class="cast-img-wrap"><img src="__IMG_anime_mary.jpg__" alt="玛丽 — 拉多镇居民"></div>
        <div class="cast-body">
          <div class="cast-name">玛丽 <span class="cast-role">拉多镇居民</span></div>
          <p class="cast-desc">牵挂波布镇孩子的温柔大姐。她的“一口井的路程”能直接带出 800 G 现场丰厚外快！</p>
        </div>
      </div>
      <div class="cast-card">
        <div class="cast-img-wrap"><img src="__IMG_anime_salvor.jpg__" alt="打捞员老吴 — 断潮港老水手"></div>
        <div class="cast-body">
          <div class="cast-name">打捞员老吴 <span class="cast-role">断潮港老水手</span></div>
          <p class="cast-desc">驻守西海岸的倔强老水手。总说少了一盏航道灯，指引你走向听潮台与西岬客轮。</p>
        </div>
      </div>
      <div class="cast-card">
        <div class="cast-img-wrap"><img src="__IMG_anime_smith.jpg__" alt="枪械店老板 — 拉多镇军火台柱"></div>
        <div class="cast-body">
          <div class="cast-name">枪械店老板 <span class="cast-role">军火商</span></div>
          <p class="cast-desc">拉多镇军火台柱。从霰弹枪到单兵电磁步枪应有尽有，打赏金前记得来找他补货。</p>
        </div>
      </div>
    </div>
  </section>

  <!-- ==================== PAGE 02 ==================== -->
  <section class="mag-page" data-page="p2">
    <div class="page-folio">
      <span class="folio-tag">主 线 全 流 程 · 赏 金 首 弱 点 解 剖</span>
      <span class="folio-num">P.02 / MAIN WALKTHROUGH</span>
    </div>

    <div class="sec-head" style="margin-top:0;">
      <span class="sec-badge">STAGE 1</span>
      <h2>山口的三声短响 · 首战赏金首「巨炮」</h2>
      <span class="sec-sub">拉多镇 → 东山口</span>
    </div>

    <div class="stage-box">
      <div class="stage-header">
        <span class="stage-num">主线 01</span>
        <h3 class="stage-title">先听录音再出征：别忘了车库外顺手接首单！</h3>
        <span class="stage-meta">预计 3-5 分钟 · 赏金 3,000 G</span>
      </div>
      <p>开局沿南路驶入<strong>拉多镇</strong>，按 <span class="kbd">F</span> 下车找头顶金色 <b>!</b> 的<strong>杰克</strong>。从录音背景里的货车换挡声判断，劫持妮娜的车队穿过东山口往波布方向去了。</p>
      <p><strong>★ 小编顺路建议：</strong>出发前先在车库外找<strong>老巴克</strong>接「先听见的人」（花 1 分钟上北门铁梯开警戒电台，不仅拿 70 G，还<strong>永久解锁战车推进回充 +25%</strong>！），再去拉多镇战车装备店看看——打完巨炮有钱第一时间换炮！</p>
    </div>

    <div class="boss-card">
      <div class="boss-top">
        <span class="boss-name">⚔ 赏金首 ①：巨炮（东山口要塞）</span>
        <span class="boss-stats">HP 2,200 · ATK 68 · 赏金 3,000 G + 150mm榴弹</span>
      </div>
      <div class="boss-body">
        <img src="__IMG_rangefinder.jpg__" alt="赏金首① 巨炮（东山口要塞）实机画面">
        <div class="boss-tactics">
          <p><strong>攻击规律：</strong>射程长达 <strong>92 米</strong>，双联装重炮交替射击（间隔 3.2 秒）。每次开火前会发出清脆的测距雷达蜂鸣，且炮塔正中<strong>红灯狂闪 1.04 秒</strong>。</p>
          <p><strong>制胜打法：</strong>巨炮炮塔旋转有角速度上限，且弹道会被山壁/石掩体挡住！切忌站桩对射：探头打一发主炮+三联火箭，听见测距声或见红灯立刻按 <span class="kbd">Shift</span> 缩回掩体或横向拉车，等炮弹落空再探头循环，零伤可过！</p>
          <p><strong>战利品：</strong>门锁标定图（破铁门必备）、免费缴获 <strong>150mm 巨炮榴弹</strong>（攻击 540，超大 9.5m 溅射！）。</p>
          <span class="mantra">破敌口诀：听音见红灯就躲，三联火箭贴脸灌伤！</span>
        </div>
      </div>
    </div>

    <div class="sec-head">
      <span class="sec-badge">STAGE 2</span>
      <h2>盐壳下的车队 · 决战红沙大荒漠「沙鲨」</h2>
      <span class="sec-sub">波布镇 → 南部盐滩</span>
    </div>

    <div class="stage-box">
      <div class="stage-header">
        <span class="stage-num">主线 02</span>
        <h3 class="stage-title">波布镇寻访西蒙，直面沙海死神</h3>
        <span class="stage-meta">预计 4-7 分钟 · 赏金 4,800 G</span>
      </div>
      <p>穿过东山口抵达东部商旅据点<strong>波布镇</strong>，找<strong>西蒙</strong>打听押车人刻在车板上的「粮仓」二字。要想轰开匪帮的复合装甲铁门，必须找回被南部盐滩巨兽吞掉的<strong>特制铁头弹</strong>。</p>
      <p><strong>★ 战前必做：</strong>此时兜里已有巨炮的 3,000 G 赏金，强烈推荐直接购入 <strong>125mm 滑膛炮（3,200 G，弹速 192！）</strong>——缴获的 150mm 榴弹虽然单发猛，但初速仅 72，极难命中高速冲刺的沙鲨，125mm 滑膛炮才是猎鲨神兵！</p>
    </div>

    <div class="boss-card">
      <div class="boss-top">
        <span class="boss-name">⚔ 赏金首 ②：沙鲨（红沙大荒漠盐滩）</span>
        <span class="boss-stats">HP 3,000 · ATK 110 · 赏金 4,800 G + 铁头弹</span>
      </div>
      <div class="boss-body">
        <img src="__IMG_fin.jpg__" alt="赏金首② 沙鲨潜沙冲刺实机图">
        <div class="boss-tactics">
          <p><strong>五段循环拆解：</strong>潜沙 2.86s → <strong>沙浪尾迹(WAKE)</strong> → <strong>破沙张颚(BREACH)</strong> → <strong>21.8m/s 直线猛扑(RUSH)</strong> → 潜回。咬中一下高达 110 伤害！</p>
          <p><strong>核心破绽（源码级秘密！）：</strong>沙鲨一旦从沙面跃出张开巨颚，它的冲锋方向就会<strong>彻底锁死为直线、无法再转向</strong>！看见前方炸起双股沙柱，立刻将车头摆成 90° 垂直侧移，躲过扑咬后紧跟其后轰出 125mm 炮 + 追踪导弹！</p>
          <span class="mantra">破敌口诀：见沙浪垂直横移，千万别倒车硬吃直扑！</span>
        </div>
      </div>
    </div>

    <div class="sec-head">
      <span class="sec-badge">STAGE 3 - 5</span>
      <h2>敲门的人 · 最终决战「黑鬃」与铁门以东</h2>
      <span class="sec-sub">灰谷东站北上 → 东北匪帮据点</span>
    </div>

    <div class="cols-even">
      <figure class="mag-fig">
        <img src="__IMG_inspect_gate.jpg__" alt="炮镜瞄准戈麦斯的铁门">
        <figcaption><span class="fig-no">图3</span>备齐「门锁标定图」与「铁头弹」后，在两座筒仓间对准门心戈麦斯徽记，待装填提示出现一炮轰穿！</figcaption>
      </figure>
      <figure class="mag-fig">
        <img src="__IMG_plough.jpg__" alt="黑鬃正面铁链铲板特写">
        <figcaption><span class="fig-no">图4</span>警告！图中这道挂满铁链的正面推土铲板减伤高达 53%（仅 0.47×），新手最容易在这吃大亏！</figcaption>
      </figure>
    </div>

    <div class="boss-card">
      <div class="boss-top">
        <span class="boss-name">⚔ 赏金首 ③：黑鬃（东北匪帮粮仓院内）</span>
        <span class="boss-stats">HP 3,600 · ATK 120 · 赏金 12,000 G</span>
      </div>
      <div class="boss-body">
        <img src="__IMG_mane.jpg__" alt="最终Boss 赏金首③ 黑鬃重甲战车">
        <div class="boss-tactics">
          <p><strong>决战要领：</strong>炸开铁门整车驶入院内即开战！黑鬃是钢厂巨型拖拉机改装的重甲战车，炮塔开火前会<strong>停步并亮红灯 1.63 秒</strong>。血量低于 <strong>50%</strong> 后进入狂暴（转向提速 43%），且会触发一次<strong>原地冒烟抢修</strong>——那正是你绕后终结它的黄金窗口！</p>
          <div class="zone-bars" aria-label="黑鬃各部位伤害倍率">
            <div class="zbar-row"><span class="zbar-label">车尾黄箍油箱</span><div class="zbar-track"><div class="zbar-fill" style="width:100%;background:var(--red);"></div></div><span class="zbar-val" style="color:var(--red);">1.81×</span></div>
            <div class="zbar-row"><span class="zbar-label">车尾后装甲</span><div class="zbar-track"><div class="zbar-fill" style="width:76%;background:var(--amber);"></div></div><span class="zbar-val">1.38×</span></div>
            <div class="zbar-row"><span class="zbar-label">炮塔顶盖</span><div class="zbar-track"><div class="zbar-fill" style="width:68%;background:var(--blue);"></div></div><span class="zbar-val">1.24×</span></div>
            <div class="zbar-row"><span class="zbar-label">车身侧面</span><div class="zbar-track"><div class="zbar-fill" style="width:55%;background:var(--ink-muted);"></div></div><span class="zbar-val">1.00×</span></div>
            <div class="zbar-row"><span class="zbar-label">炮塔正盾</span><div class="zbar-track"><div class="zbar-fill" style="width:45%;background:var(--ink-muted);opacity:0.8;"></div></div><span class="zbar-val">0.81×</span></div>
            <div class="zbar-row"><span class="zbar-label">正面铲板</span><div class="zbar-track"><div class="zbar-fill" style="width:26%;background:var(--ink-muted);opacity:0.55;"></div></div><span class="zbar-val">0.47×</span></div>
          </div>
          <span class="mantra">破敌口诀：贴着院墙顺时针绕背，红灯停步时专轰车尾黄箍油箱（1.81× 暴击）！</span>
        </div>
      </div>
    </div>

    <div class="stage-box" style="margin-bottom:0;">
      <div class="stage-header">
        <span class="stage-num">主线 05 · 终章</span>
        <h3 class="stage-title">铁门以东：旧浴室后的那根红发带</h3>
        <span class="stage-meta">第一章收束 · 自由探索继续</span>
      </div>
      <p>黑鬃倒下前只留下一句冰冷的「晚了三天」。北侧牢门随即打开，下车穿过双烟囱下的旧浴室，别忘了顺手摸走据点里藏着的 <strong>3 支强效回复剂（ampoules）</strong>！走进牢房检查靠窗床铺，窗外再次响起那熟悉的三声敲窗录音……解下妮娜留下的红发带，走出院子亲手系上红狼战车的天线。戈麦斯的车队已向东去了三天，而你的旅程才刚刚驶出第一章。</p>
    </div>
  </section>

  <!-- ==================== PAGE 03 ==================== -->
  <section class="mag-page" data-page="p3">
    <div class="page-folio">
      <span class="folio-tag">秘 籍 专 栏 · 战 车 改 装 与 军 火 库</span>
      <span class="folio-num">P.03 / ARSENAL &amp; SECRETS</span>
    </div>

    <div class="sec-head" style="margin-top:0;">
      <span class="sec-badge">SECRET</span>
      <h2>小编私房秘籍 · 荒原三大永久隐藏强化！</h2>
      <span class="sec-sub">PERMANENT UPGRADES</span>
    </div>

    <p style="margin:0 0 8px 0; font-size:13px;">很多玩家一口气冲完主线，却不知道地图上藏着<strong>三项直接改写战车底子</strong>的永久强化——而且全都可以在挑战黑鬃之前拿到手！</p>

    <div class="upg-grid">
      <div class="upg-card">
        <div class="upg-name">① 装甲上限永久飙升</div>
        <div class="upg-val">400 → 550 SP</div>
        <p class="upg-how">完成拉多镇田叔的<strong>「最后一斗矿」</strong>：下南井通电 → 坐索道到选矿厂取精矿 → 下山浇铸。带着精矿在铸造间免费换装甲包，<strong>SP 上限永久 +150</strong>！</p>
      </div>
      <div class="upg-card">
        <div class="upg-name">② SE 特装弹仓永久扩容</div>
        <div class="upg-val">全 SE +2 发</div>
        <p class="upg-how">打完沙鲨后接波布西蒙的<strong>「四副担架」</strong>，穿过东门双油罐登上迫降货机尾舱合闸。三联火箭 4→6 发，蜂群导弹 5→7 发，<strong>战术核弹直接 2→4 发翻倍！</strong></p>
      </div>
      <div class="upg-card">
        <div class="upg-name">③ 引擎推进永久提速</div>
        <div class="upg-val">回充 +25%</div>
        <p class="upg-how">开局在拉多镇接老巴克<strong>「先听见的人」</strong>，爬北门岗楼接通警戒接收器。此后战车 <span class="kbd">Shift</span> 推进槽回复永久快四分之一，绕黑鬃背轻松写意！</p>
      </div>
    </div>

    <div class="tip-box secret">
      <div class="tip-title">💰 老猎人省钱经（物价差与免费补给全攻略）</div>
      <ul>
        <li><strong>装甲包立省 40%：</strong>拉多镇道具店卖 <b>150 G</b>，去矿山<strong>铸造间</strong>买只要 <b>90 G</b>（带精矿第一次更是 <b>0 G 白嫖</b>）！</li>
        <li><strong>回复胶囊差价：</strong>拉多镇道具店卖 <b>25 G</b>，集市（Souk）只要 <b>18 G</b>，大采购认准集市。</li>
        <li><strong>30 G 满血神技：</strong>打完大战千万别傻傻狂嗑装甲包！花 <strong>30 G</strong> 进旅店睡一觉，<strong>HP、SP、全主炮/SE/随身弹药、推进槽一次性全满</strong>，还帮你把天色重置到清晨 7:00！</li>
        <li><strong>免费领 800 G 启动资金：</strong>初期手头紧？接玛丽的「一口井的路程」，去断潮港拿铜叶轮装上波布风车井，现场立刻入账 <b>800 G</b>（交付小芹再拿 120 G），前期直接买齐 105mm 炮或霰弹枪！</li>
      </ul>
    </div>

    <div class="sec-head">
      <span class="sec-badge">ARSENAL</span>
      <h2>红狼战车 &amp; 单兵全武器数据速查表</h2>
      <span class="sec-sub">按 Tab 进装备库可 360° 赏鉴</span>
    </div>

    <div class="tbl-wrap">
      <table>
        <thead>
          <tr>
            <th>类别</th>
            <th>武器名称</th>
            <th style="text-align:right;">攻击力</th>
            <th style="text-align:right;">弹仓 / 初速</th>
            <th style="text-align:right;">价格</th>
            <th>编辑部实测点评</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><span class="pill pill-red">主炮</span></td>
            <td><strong>88mm 战车炮</strong></td>
            <td class="num">180</td>
            <td class="num">16发 / 125</td>
            <td class="num">初始</td>
            <td>均衡原装炮，打杂兵和巨炮够用</td>
          </tr>
          <tr>
            <td><span class="pill pill-red">主炮</span></td>
            <td><strong>105mm 加农炮</strong></td>
            <td class="num">320</td>
            <td class="num">18发 / 156</td>
            <td class="num">1,200 G</td>
            <td>性价比过渡炮，拉多镇入手即战力</td>
          </tr>
          <tr>
            <td><span class="pill pill-red">主炮</span></td>
            <td><strong>150mm 巨炮榴弹</strong></td>
            <td class="num">540</td>
            <td class="num">14发 / 72</td>
            <td class="num">巨炮掉落</td>
            <td>9.5m 恐怖溅射，轰固定目标/群怪极爽</td>
          </tr>
          <tr>
            <td><span class="pill pill-red">主炮</span></td>
            <td><strong>125mm 滑膛炮 ★推荐</strong></td>
            <td class="num">520</td>
            <td class="num">20发 / 192</td>
            <td class="num">3,200 G</td>
            <td>高初速高射速，<strong>猎沙鲨 &amp; 绕黑鬃最优解</strong></td>
          </tr>
          <tr>
            <td><span class="pill pill-gold">主炮</span></td>
            <td><strong>电磁轨道炮（毕业）</strong></td>
            <td class="num">1,050</td>
            <td class="num">16发 / 310</td>
            <td class="num">8,500 G</td>
            <td>弹速 310 几乎瞬至，黑鬃赏金入手直接圆梦</td>
          </tr>
          <tr>
            <td><span class="pill pill-cyan">副炮</span></td>
            <td>7.7mm 机枪 / 火神 / 双联重炮</td>
            <td class="num">14 / 22 / 34</td>
            <td class="num">无限弹</td>
            <td class="num">0 / 900 / 2.6k</td>
            <td>弹药无限！清巨蚁、无人机绝不浪费主炮弹</td>
          </tr>
          <tr>
            <td><span class="pill pill-purp">SE</span></td>
            <td><strong>三联火箭 / 蜂群导弹</strong></td>
            <td class="num">185×3 / 175×5</td>
            <td class="num">4 / 5 (+2)</td>
            <td class="num">0 / 3,800 G</td>
            <td><strong>自动追踪锁定</strong>，打高速沙鲨神器</td>
          </tr>
          <tr>
            <td><span class="pill pill-gold">SE</span></td>
            <td><strong>战术核弹头（毕业）</strong></td>
            <td class="num">1,800</td>
            <td class="num">2 (+2) 发</td>
            <td class="num">9,500 G</td>
            <td>14m 毁天灭地半径，做完四副担架变 4 发！</td>
          </tr>
          <tr>
            <td><span class="pill pill-cyan">随身</span></td>
            <td>左轮 / 霰弹 / 突击步枪 / 电磁步枪</td>
            <td class="num">28/78/52/260</td>
            <td class="num">6/5/24/8发</td>
            <td class="num">0/450/1.6k/6.8k</td>
            <td>徒步下车防身；步枪支持全速高举战术冲刺</td>
          </tr>
        </tbody>
      </table>
    </div>

    <div class="tip-box">
      <div class="tip-title">🎯 黄金配装成长路线（最省钱不卡关）</div>
      开局原装 <b>88mm + 三联火箭</b> 打巨炮（0花费）→ 用 3,000 G 赏金+风车井外快买 <b>125mm 滑膛炮（3,200 G）</b> 猎杀沙鲨 → 做完「最后一斗矿」升级 <b>550 SP</b> +「四副担架」解锁 <b>SE +2 发</b> → 轻松绕背斩杀黑鬃拿 <b>12,000 G</b> → 终局直接抱走 <b>电磁轨道炮（8,500 G）</b> 或 <b>战术核弹头（9,500 G）</b> 称霸荒原！
    </div>
  </section>

  <!-- ==================== PAGE 04 ==================== -->
  <section class="mag-page" data-page="p4">
    <div class="page-folio">
      <span class="folio-tag">全 12 条 荒 原 委 托 速 查 · 隐 藏 彩 蛋 揭 秘</span>
      <span class="folio-num">P.04 / SIDE QUESTS &amp; EASTER EGGS</span>
    </div>

    <div class="sec-head" style="margin-top:0;">
      <span class="sec-badge">QUESTS</span>
      <h2>十二条荒原支线全收录（黄金顺路攻略）</h2>
      <span class="sec-sub">全清 17/17 成就</span>
    </div>

    <div class="tip-box secret" style="margin-top:0;">
      <div class="tip-title">🧭 一趟电厂办两件大事！老猎人顺路规划</div>
      <strong>北岸变电所送电</strong>同时关联老巴克的「末班车的最后一格」与小芹的「七秒一次」！建议先修好波布风车井（交付小芹拿到「七秒一次」），同时交完老巴克的「先听见的人」（接「末班车的最后一格」），再一次开车北上送电，往返立省一半路程！
    </div>

    <div class="tbl-wrap">
      <table>
        <thead>
          <tr>
            <th>委托名称</th>
            <th>发布人 · 触发条件</th>
            <th>核心路线与关键交互</th>
            <th style="text-align:right;">报酬 / 隐藏收益</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><strong>1. 先听见的人</strong></td>
            <td>拉多镇 · 老巴克<br><span class="pill pill-cyan">初始可接</span></td>
            <td>绕枪械店东巷 → 北门长铁梯 → 值班室开警戒接收器</td>
            <td class="num">70 G<br><span class="pill pill-gold">推进回充+25%</span></td>
          </tr>
          <tr>
            <td><strong>2. 末班车的最后一格</strong></td>
            <td>拉多镇 · 老巴克<br><span class="pill pill-purp">完成 #1 后</span></td>
            <td>北岸变电所送电 → 家属楼二楼西屋放磁带 → 灰港旧城班车补打月票</td>
            <td class="num">160 G<br>回复胶囊 ×2</td>
          </tr>
          <tr>
            <td><strong>3. 一口井的路程</strong></td>
            <td>拉多镇 · 玛丽<br><span class="pill pill-cyan">初始可接</span></td>
            <td>断潮港绞盘下拿铜叶轮 → 安装波布风车井 → <strong>交波布小芹</strong></td>
            <td class="num">120 G + <b>800 G</b><br>(修井现场付)</td>
          </tr>
          <tr>
            <td><strong>4. 七秒一次</strong></td>
            <td>波布镇 · 小芹<br><span class="pill pill-purp">完成 #3 后</span></td>
            <td>北岸变电所送电 → 绿洲湖东岸沿取水管栈桥进塔点亮航标</td>
            <td class="num">140 G<br>绿洲航标恢复</td>
          </tr>
          <tr>
            <td><strong>5. 迟到的挂号信</strong></td>
            <td>拉多镇 · 柳婶<br><span class="pill pill-cyan">初始可接</span></td>
            <td>灰港旧城邮局二楼摇分拣机 → 铃响后回一楼柜台取信签收</td>
            <td class="num">90 G<br>回复胶囊 ×2</td>
          </tr>
          <tr>
            <td><strong>6. 靠过道的两个座位</strong></td>
            <td>拉多镇 · 柳婶<br><span class="pill pill-purp">完成 #5 后</span></td>
            <td>去拉多镇水塔西侧老放映厅开动放映机（隔街银幕列车彩蛋）</td>
            <td class="num">60 G</td>
          </tr>
          <tr>
            <td><strong>7. 十三盏灯</strong></td>
            <td>断潮港 · 老伍<br><span class="pill pill-cyan">初始可接</span></td>
            <td>沿岸北上至西海听潮台 → 游泳至朝岸黄梯登台合闸</td>
            <td class="num">160 G<br>解锁海图航线</td>
          </tr>
          <tr>
            <td><strong>8. 归航钟</strong></td>
            <td>断潮港 · 老伍<br><span class="pill pill-purp">完成 #7 后</span></td>
            <td>先读灰港海景饭店夜班交接簿 → 登西岬渡口客轮驾驶台鸣钟</td>
            <td class="num">160 G</td>
          </tr>
          <tr>
            <td><strong>9. 最后一斗矿</strong></td>
            <td>拉多镇 · 田叔<br><span class="pill pill-cyan">初始可接</span></td>
            <td>乘升降笼下南井通电 → 坐索道到选矿厂取精矿 → 下山浇铸冷却取件</td>
            <td class="num">180 G + 装甲包<br><span class="pill pill-gold">SP上限 550!</span></td>
          </tr>
          <tr>
            <td><strong>10. 正午的蓝布</strong></td>
            <td>波布镇 · 阿岚<br><span class="pill pill-cyan">初始可接</span></td>
            <td>盐滩东南循反光碎镜到赤沙镜场 → 白塔二楼西门合闸追日</td>
            <td class="num">130 G</td>
          </tr>
          <tr>
            <td><strong>11. 铜钥匙上的手提箱</strong></td>
            <td>拉多镇 · 杰克<br><span class="pill pill-red">击毁巨炮后</span></td>
            <td>灰谷东站拉汽笛 → 找铜钥匙 → 开寄存柜取回检修班遗留手提箱</td>
            <td class="num">110 G<br>装甲包 ×2</td>
          </tr>
          <tr>
            <td><strong>12. 四副担架</strong></td>
            <td>波布镇 · 西蒙<br><span class="pill pill-red">击破沙鲨后</span></td>
            <td>出波布东门双油罐至折岩迫降场 → 登货机尾舱跳板接通备用电源</td>
            <td class="num">110 G<br><span class="pill pill-gold">全SE弹仓 +2!</span></td>
          </tr>
        </tbody>
      </table>
    </div>

    <div class="sec-head">
      <span class="sec-badge">BONUS</span>
      <h2>荒原漫游彩蛋 · 老玩家才知道的 4 处趣闻</h2>
      <span class="sec-sub">EASTER EGGS</span>
    </div>

    <div class="cols-even">
      <figure class="mag-fig">
        <img src="__IMG_ready_to_ride.jpg__" alt="拉多镇车库旁的旧邮运摩托">
        <figcaption><span class="fig-no">图5</span><strong>拉多车库旧邮运摩托：</strong>靠近按 <span class="kbd">E</span> 即可骑行兜风！支持压弯、车把第一人称与车灯，跑城镇支线比开重型战车轻快得多。</figcaption>
      </figure>
      <figure class="mag-fig">
        <img src="__IMG_petrel.jpg__" alt="黑石湾搁浅潜艇海燕号">
        <figcaption><span class="fig-no">图6</span><strong>黑石湾·海燕号搁浅潜艇：</strong>沿北岸干河道往西北驶入玄武岩海湾，攀黄梯登艇可<strong>亲自转动潜望镜</strong>远眺听潮台、冷却塔与灰港转轮！</figcaption>
      </figure>
    </div>

    <div class="tip-box">
      <div class="tip-title">🎨 别忘了给战车换新皮肤 &amp; 听原声彩蛋</div>
      <ul>
        <li><strong>6 套战车涂装（车库喷漆台）：</strong>原厂铁锈红、北岸松林迷彩、盐海沙丘条带、灰港船坞舰艇折线、矿山石灰越冬白、夜班列车黑钢红边——随时回拉多车库免费换涂装！</li>
        <li><strong>细节音效彩蛋：</strong>北门岗楼通电后会真实响起徒弟“两短一长”的卡车喇叭；东北牢房后窗会再次回响杰克录音里“三声、停顿、三声”的敲窗声；灰港旧照相馆还能给红狼留一张肖像照。</li>
        <li><strong>拾荒者营地热饭：</strong>路过拉多镇与东山口之间的旧加油站食堂，绕过红色加油机进门还能歇脚吃顿热的！</li>
      </ul>
    </div>

    <!-- 经典杂志编后记 -->
    <div class="epilogue">
      <img src="__IMG_red_thread.jpg__" alt="暮色绿洲湖畔，系在红狼战车天线上的妮娜红发带">
      <div>
        <div class="data-card-title" style="margin-bottom:6px;">
          <span>EDITOR'S NOTE · 编后记</span>
          <span style="color:var(--ink-muted);font-weight:700;">全 17 项任务制霸纪念</span>
        </div>
        <p class="epilogue-quote">
          “当暮色漫过绿洲湖面，那根红发带在红狼战车的天线顶端猎猎作响。没有华丽煽情的过场演说，只有引擎的低鸣和向东延伸的沙路——这或许正是二十多年前，我们在小霸王前爱上《重装机兵》的全部理由。”
        </p>
        <p style="margin:0; font-size:12.5px; color:var(--ink-muted);">
          完成主线后世界依然完全开放，随时可回拉多、波布与灰港补全 12 条支线。当日志亮起「全章完成 17/17」，记得停在海湾边按 <span class="kbd">2</span> 调出金色落霞，给陪你一路走来的铁锈红战车拍张合影吧！
        </p>
      </div>
    </div>

    <div class="mag-footer">
      <span>荒原游戏软件 · 攻略编辑部出品（离线单文件收藏版）</span>
      <span>适用版本：红狼历险记 v0.9.17 (macOS)</span>
      <span>下期预告：装备换装系统 &amp; 铁门以东深处</span>
    </div>
  </section>

</div>

<!-- 全屏看图灯箱 -->
<div class="lightbox" id="lightbox" role="dialog" aria-modal="true" aria-label="图片放大预览">
  <img id="lbImg" src="" alt="">
  <div class="lightbox-cap" id="lbCap"></div>
  <div class="lightbox-hint">点击任意处或按 Esc 关闭</div>
</div>

<script>
(function () {
  // 1. Page tabs
  const tabs = document.querySelectorAll('#magTabs .mag-tab');
  const pages = document.querySelectorAll('.mag-page');
  tabs.forEach(btn => {
    btn.addEventListener('click', () => {
      tabs.forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      const target = btn.getAttribute('data-target');
      pages.forEach(p => {
        if (target === 'all' || p.getAttribute('data-page') === target) {
          p.classList.remove('hidden');
        } else {
          p.classList.add('hidden');
        }
      });
      window.scrollTo({ top: 0, behavior: 'smooth' });
    });
  });

  // 2. Paper / Dark theme toggle
  const html = document.documentElement;
  const themeBtn = document.getElementById('themeBtn');
  themeBtn.addEventListener('click', () => {
    const next = html.getAttribute('data-theme') === 'dark' ? 'paper' : 'dark';
    html.setAttribute('data-theme', next);
    themeBtn.textContent = next === 'dark' ? '☀️ 纸质' : '🌙 暗夜';
  });

  // 3. Print / Save PDF
  document.getElementById('printBtn').addEventListener('click', () => {
    window.print();
  });

  // 4. Click-to-zoom lightbox for all magazine images
  const lb = document.getElementById('lightbox');
  const lbImg = document.getElementById('lbImg');
  const lbCap = document.getElementById('lbCap');
  function openLightbox(src, cap) {
    lbImg.src = src;
    lbCap.textContent = cap || '';
    lb.classList.add('open');
  }
  function closeLightbox() {
    lb.classList.remove('open');
  }
  document.querySelectorAll('.cover-hero').forEach(hero => {
    hero.addEventListener('click', () => {
      const img = hero.querySelector('img');
      openLightbox(img.src, hero.getAttribute('data-zoom-cap') || img.alt);
    });
  });
  document.querySelectorAll('.mag-page img').forEach(img => {
    if (img.closest('.cover-hero')) return;
    img.addEventListener('click', () => {
      const fig = img.closest('figure');
      const cap = fig ? fig.querySelector('figcaption').textContent.trim() : img.alt;
      openLightbox(img.src, cap);
    });
  });
  lb.addEventListener('click', closeLightbox);
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape') closeLightbox();
  });
})();
</script>
</body>
</html>
"""


def main() -> None:
    html = TEMPLATE
    total_b64 = 0
    for name in IMAGES:
        placeholder = f"__IMG_{name}__"
        assert placeholder in html, f"Unused image placeholder: {placeholder}"
        uri = encode_image(name)
        total_b64 += len(uri)
        html = html.replace(placeholder, uri)

    leftover = re.findall(r"__IMG_[^_]+__", html)
    assert not leftover, f"Unresolved placeholders: {leftover}"
    assert "/Users/" not in html, "Found hardcoded local filesystem path in output HTML!"

    OUT_HTML.write_text(html, encoding="utf-8")
    size_mb = OUT_HTML.stat().st_size / (1024 * 1024)
    print(f"Built {OUT_HTML} ({size_mb:.2f} MiB, {len(IMAGES)} embedded images, 0 external deps)")


if __name__ == "__main__":
    main()
