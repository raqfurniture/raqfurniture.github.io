#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build.py — مولّد صفحات موقع RAQ Furniture

بيقرا data/products.json ويطلّع:
  • صفحة لكل قسم   →  section/<slug>/index.html
  • صفحة لكل قطعة  →  item/<CODE>/index.html
  • sitemap.xml
  • robots.txt
وكمان بيحدّث بلوكات «اختياراتنا» و«أحدث الإضافات» جوه index.html بين الماركرز:
  <!-- AUTO:featured --> ... <!-- /AUTO:featured -->
  <!-- AUTO:latest -->   ... <!-- /AUTO:latest -->

التشغيل:
  python3 build.py            → نسخة النشر: بتتبني في _site/ من غير أي صورة تجريبية
  python3 build.py --review   → نسخة المراجعة الداخلية: بتتبني في مكانها وبالصور التجريبية

مكتبة بايثون القياسية بس — مفيش أي تبعيات.
"""

import html
import hashlib
import json
import os
import shutil
import sys
from datetime import date
from urllib.parse import quote

# QR: مكتبة segno (BSD) متضمّنة في _vendor عشان مفيش تبعيات تتعمل install
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "_vendor"))
try:
    import segno
except Exception:
    segno = None

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(ROOT, "data", "products.json")

# الموقع بينشر على GitHub Pages من ريبو اسمه raqfurniture.github.io، يعني بيخدم من
# جذر الدومين — عشان كده مفيش /REPO في آخر الرابط.
# الرابط ده بيتكتب في og:url و sitemap.xml وكروت الـQR.
SITE_URL = "https://raqfurniture.github.io"
SITE_NAME = "RAQ Furniture"

# ---------------------------------------------------------------- وضع البناء
# publish (الافتراضي): البناء بيتكتب في _site/ ومش بياخد ولا صورة من صور التجربة.
# review: البناء بيتكتب في مكانه في الريبو وبالصور التجريبية — للمراجعة الداخلية بس.
MODE = "publish"
PUBLISH = True
OUT = os.path.join(ROOT, "_site")
OG_FALLBACK = "/assets/images/brand/og-default.png"

# صور التجربة (مش شغل المعرض) — ممنوع تظهر في نسخة النشر.
# المفتاح: اسم الملف جوه assets/images/<section>/ — والقيمة: الصورة الأصلية اللي اتقصّت منها.
TRIAL_IMAGES = {
    "BED-001-cover.jpg": "112089-83840e16-265bb386.jpg",
    "BED-002-cover.jpg": "112090-4dc224ed-78b4b92e.jpg",
    "BED-003-cover.jpg": "112091-039c8ac6-f42c5781.jpg",
    "BED-004-cover.jpg": "112094-08d986ea-9c10a46f.jpg",
    "BED-005-cover.jpg": "112096-cdf24139-27c979d1.jpg",
    "BED-006-cover.jpg": "112097-9312a148-830e5ef2.jpg",
    "BED-007-cover.jpg": "112098-58d11df8-3c22fdf0.jpg",
    "BED-008-cover.jpg": "112099-4d533526-75ce3277.jpg",
    "BED-009-cover.jpg": "112100-ff5eee62-f98cf3b5.jpg",
    "_section-bedrooms.jpg": "قصّة من نفس صور التجربة",
    "_section-kids.jpg": "قصّة من نفس صور التجربة",
    "_section-antres.jpg": "قصّة من نفس صور التجربة",
    "_section-corner.jpg": "قصّة من نفس صور التجربة",
    "_section-dining.jpg": "قصّة من نفس صور التجربة",
    "_section-niches.jpg": "قصّة من نفس صور التجربة",
}
WA_NUMBER = "201034457774"
WA_TEXT_HOME = "السلام عليكم، عايز أستفسر عن الأثاث"
WA_TEXT_VISIT = "السلام عليكم، عايز أعرف مواعيد زيارة المعرض"

# السوشيال: الهاندل الأساسي @raqfurniture، والبدائل محفوظة هنا لو اتغيّر.
# الصفحات لسه مش موجودة — الروابط بتشتغل أوتوماتيك أول ما الصفحة تتعمل.
SOCIAL = [
    # صفحة الفيسبوك الحقيقية — اتظبطت على اللينك اللي المعرض بعته
    {"key": "facebook", "label": "فيسبوك", "handle": "raqfurniture1",
     "url": "https://www.facebook.com/raqfurniture1",
     "fallbacks": ["raqfurniture", "raq.furniture"]},
    {"key": "instagram", "label": "إنستجرام", "handle": "raqfurniture",
     "url": "https://www.instagram.com/raqfurniture/",
     "fallbacks": ["raq.furniture", "raqfurniture.eg"]},
    {"key": "tiktok", "label": "تيك توك", "handle": "raqfurniture",
     "url": "https://www.tiktok.com/@raqfurniture",
     "fallbacks": ["raq.furniture", "raqfurniture.eg"]},
]

SOCIAL_ICONS = {
    "facebook": ('<path d="M14.9 8.1h-1.5c-1.2 0-1.9.7-1.9 1.9v1.9H9.6v2.4h1.9V21h2.6v-6.7h2.1l.3-2.4h-2.4v-1.5'
                 'c0-.4.2-.6.6-.6h1.7V8.1z"/>'
                 '<circle class="st" cx="12" cy="12" r="9.2"/>'),
    "instagram": ('<rect class="st" x="3.2" y="3.2" width="17.6" height="17.6" rx="5"/>'
                  '<circle class="st" cx="12" cy="12" r="4.1"/>'
                  '<circle cx="17.1" cy="6.9" r="1.25"/>'),
    "tiktok": ('<path d="M12.525.02c1.31-.02 2.61-.01 3.91-.02.08 1.53.63 3.09 1.75 4.17 1.12 1.11 2.7 1.62 4.24 1.79v4.03'
               'c-1.44-.05-2.89-.35-4.2-.97-.57-.26-1.1-.59-1.62-.93-.01 2.92.01 5.84-.02 8.75-.08 1.4-.54 2.79-1.35 '
               '3.94-1.31 1.92-3.58 3.17-5.91 3.21-1.43.08-2.86-.31-4.08-1.03-2.02-1.19-3.44-3.37-3.65-5.71-.02-.5-.03-1'
               '-.01-1.49.18-1.9 1.12-3.72 2.58-4.96 1.66-1.44 3.98-2.13 6.15-1.72.02 1.48-.04 2.96-.04 4.44-.99-.32-2.15-.23'
               '-3.02.37-.63.41-1.11 1.04-1.36 1.75-.21.51-.15 1.07-.14 1.61.24 1.64 1.82 3.02 3.5 2.87 1.12-.01 2.19-.66 '
               '2.77-1.61.19-.33.4-.67.41-1.06.1-1.79.06-3.57.07-5.36.01-4.03-.01-8.05.02-12.07z"/>'),
}


def social_icon(key, cls="ico-soc"):
    return ('<svg class="%s" viewBox="0 0 24 24" aria-hidden="true" focusable="false">%s</svg>'
            % (cls, SOCIAL_ICONS[key]))


def render_social(style="row"):
    """style=row  → أيقونات + اسم في الفوتر
       style=cards → أزرار كبيرة في صفحة تواصل"""
    if style == "cards":
        items = []
        for s in SOCIAL:
            items.append('<a class="social-card" href="%s" target="_blank" rel="noopener" '
                         'aria-label="%s — @%s">%s<span>%s</span><small>@%s</small></a>'
                         % (s["url"], s["label"], s["handle"], social_icon(s["key"], "ico-soc ico-soc--lg"),
                            s["label"], s["handle"]))
        return '<div class="social-cards">%s</div>' % "".join(items)
    items = []
    for s in SOCIAL:
        items.append('<a class="social-link" href="%s" target="_blank" rel="noopener" '
                     'aria-label="%s — @%s">%s<span>%s</span></a>'
                     % (s["url"], s["label"], s["handle"], social_icon(s["key"]), s["label"]))
    return '<div class="social-row">%s</div>' % "".join(items)

SECTIONS = [
    {"slug": "bedrooms", "name": "غرف نوم", "prefix": "BED",
     "blurb": "غرف نوم كاملة بتتعمل بمقاس مساحة الغرفة، والدولاب والتسريحة بيتظبطوا على نفس الطراز."},
    {"slug": "kids", "name": "غرف أطفال", "prefix": "KID",
     "blurb": "غرف أطفال بمقاسات عملية وتشطيبات تتحمل الاستخدام اليومي."},
    {"slug": "antres", "name": "أنتريهات", "prefix": "ANT",
     "blurb": "أنتريهات استقبال بمقاسات تناسب مساحة الصالة وعدد الأفراد."},
    {"slug": "corner", "name": "ركنة", "prefix": "RKN",
     "blurb": "ركن بزوايا بيتظبط على شكل المكان، وتنجيد بيتنفّذ عندنا."},
    {"slug": "dining", "name": "سفرة كاملة", "prefix": "DIN",
     "blurb": "سفرة كاملة بعدد كراسي ومقاس بيتحددوا على حسب مساحة السفرة."},
    {"slug": "niches", "name": "نيش", "prefix": "NSH",
     "blurb": "نيش ووحدات عرض بتتعمل بمقاس الحائط، وبتتظبط على الارتفاع المطلوب."},
]

SECTION_BY_SLUG = {s["slug"]: s for s in SECTIONS}

TIER_LABEL = {"economy": "اقتصادي", "mid": "متوسط", "luxury": "فاخر"}
AVAIL_LABEL = {"in_stock": "متوفر", "made_to_order": "صناعة حسب الطلب", "sold": "اتباعت"}

WA_ICON = ('<svg class="ico" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">'
           '<path d="M12.04 2C6.6 2 2.2 6.4 2.2 11.84c0 1.74.46 3.44 1.32 4.94L2 22l5.36-1.4a9.9 9.9 0 0 0 '
           '4.68 1.2c5.43 0 9.84-4.4 9.84-9.84C21.89 6.4 17.48 2 12.04 2zm5.76 14.03c-.24.68-1.4 1.3-1.93 '
           '1.35-.5.05-.97.24-3.3-.7-2.8-1.1-4.55-3.98-4.69-4.17-.14-.19-1.1-1.47-1.1-2.8 0-1.33.7-1.98.94-2.25.'
           '24-.27.53-.34.7-.34l.5.01c.16 0 .38-.06.58.44.2.5.7 1.72.76 1.84.06.12.1.27.02.43-.08.16-.12.27-.24.4l-.36.'
           '42c-.12.12-.24.25-.1.49.14.24.62 1.03 1.34 1.67.92.82 1.7 1.07 1.94 1.19.24.12.38.1.52-.06.14-.16.6-.7.'
           '76-.94.16-.24.32-.2.54-.12.22.08 1.4.66 1.64.78.24.12.4.18.46.28.06.1.06.6-.18 1.28z"/></svg>')


# ---------------------------------------------------------------- أدوات مساعدة
def esc(value):
    return html.escape(str(value), quote=True)


def wa_link(text):
    return "https://wa.me/%s?text=%s" % (WA_NUMBER, quote(text, safe=""))


def pieces_count(n):
    """عدد القطع بالعربي: من ٣ لـ١٠ جمع، وأكتر من كده مفرد."""
    if n == 0:
        return "مفيش قطع"
    if n == 1:
        return "قطعة واحدة"
    if n == 2:
        return "قطعتين"
    if 3 <= n <= 10:
        return "%d قطع" % n
    return "%d قطعة" % n


def section_name(slug):
    return SECTION_BY_SLUG.get(slug, {}).get("name", slug)


def load_items():
    with open(DATA_FILE, encoding="utf-8") as fh:
        items = json.load(fh)
    for item in items:
        item.setdefault("images", [])
        item.setdefault("materials", [])
        item.setdefault("tags", [])
        item.setdefault("featured", False)
    return items


def cover(item):
    return item["images"][0] if item["images"] else ""


def image_src(root, item, filename):
    # حارس: قطعة placeholder في نسخة النشر ممنوع توصل لملف صورة حقيقي.
    if PUBLISH and item.get("placeholder"):
        raise SystemExit(
            "\n\u26d4 البناء اتوقف: القطعة %s معلّمة placeholder:true والكود بيحاول "
            "يستخدم صورة حقيقية (%s).\n   نسخة النشر مبتشيلش صور تجربة — "
            "صلّح data/products.json وأعد البناء.\n" % (item.get("code"), filename))
    return "%sassets/images/%s/%s" % (root, item["section"], filename)


SECTION_ICONS = {
    "bedrooms": '<rect x="14" y="44" width="72" height="18" rx="3"/><path d="M14 62v14M86 62v14M14 34h72v10"/>'
                '<rect x="22" y="36" width="26" height="8" rx="3"/><rect x="54" y="36" width="22" height="8" rx="3"/>',
    "kids": '<rect x="16" y="50" width="68" height="16" rx="3"/><path d="M16 66v12M84 66v12M16 42h68v8"/>'
            '<rect x="24" y="44" width="24" height="6" rx="3"/>'
            '<path d="M70 26l3 7 7 .7-5.3 4.6 1.6 7-6.3-3.6-6.3 3.6 1.6-7L60 33.7l7-.7z"/>',
    "antres": '<rect x="16" y="34" width="68" height="10" rx="3"/><rect x="10" y="44" width="80" height="18" rx="4"/>'
              '<path d="M10 44h8v24h-8zM82 44h8v24h-8z"/><path d="M16 68v10M84 68v10"/><path d="M26 52h48"/>',
    "corner": '<path d="M14 26h32v20h40v30H14z"/><path d="M22 34h16M54 54h24"/><path d="M14 26v50M86 46v30"/>',
    "dining": '<rect x="12" y="48" width="76" height="8" rx="3"/><path d="M24 56v22M76 56v22M18 78h12M70 78h12"/>'
              '<path d="M20 30h16v18H20zM64 30h16v18H64zM20 40h16M64 40h16"/>',
    "niches": '<rect x="18" y="18" width="64" height="64" rx="3"/><path d="M18 40h64M18 60h64M50 18v64"/>'
              '<rect x="26" y="26" width="10" height="10"/><rect x="60" y="46" width="12" height="8"/>',
}


PH_FONT = PH_FONT = "Cairo, 'Noto Sans Arabic', 'Segoe UI', Tahoma, sans-serif"


def ph_svg(kind, big, small="", note="الصورة الحقيقية في الطريق"):
    """رسم مؤقت بنفس مقاس الصورة الحقيقية 1200×900، SVG مضمّن في الصفحة نفسها.
    مفيش ملف صورة خالص، فالنسخة المنشورة مبتشيلش ولا صورة مش بتاعت المعرض.
    kind=item    → big=الكود، small=اسم القسم
    kind=section → big=بادئة القسم، small=اسم القسم"""
    label = ("%s — %s" % (big, small)) if small else big
    out = [
        '<svg class="ph-svg" viewBox="0 0 1200 900" width="1200" height="900" '
        'preserveAspectRatio="xMidYMid meet" role="img" aria-label="صورة مؤقتة — %s" '
        'xmlns="http://www.w3.org/2000/svg">' % esc(label),
        '<rect width="1200" height="900" fill="#0E0D0B"/>',
        '<rect x="30" y="30" width="1140" height="840" fill="none" stroke="#C9A75E" '
        'stroke-opacity="0.32" stroke-width="2"/>',
    ]
    if kind == "tile":
        # مربّع القسم في الرئيسية: نفس أيقونة القسم المرسومة بلون الهوية (زي نسخة المراجعة)
        # + سطر النوتة، والاسم والبادئة تحت في الـtile-label فمفيش تكرار.
        # اللابل بيبدأ عند 62% من ارتفاع المربع، فكل حاجة فوق 550
        out.append('<g transform="translate(405 55) scale(3.9)" fill="none" stroke="#C9A75E" '
                   'stroke-opacity="0.85" stroke-width="2.4" stroke-linecap="round" '
                   'stroke-linejoin="round">%s</g>' % SECTION_ICONS.get(big, ""))
        note_y = 512
    elif kind == "section":
        out.append('<text x="600" y="346" text-anchor="middle" fill="#C9A75E" font-family="%s" '
                   'font-size="42" font-weight="600" letter-spacing="14" direction="ltr">%s</text>'
                   % (PH_FONT, esc(big)))
        out.append('<text x="600" y="482" text-anchor="middle" fill="#F2E9D6" font-family="%s" '
                   'font-size="100" font-weight="700">%s</text>' % (PH_FONT, esc(small)))
        out.append('<line x1="540" y1="536" x2="660" y2="536" stroke="#C9A75E" '
                   'stroke-opacity="0.6" stroke-width="3"/>')
        note_y = 706
    else:
        out.append('<text x="600" y="418" text-anchor="middle" fill="#C9A75E" font-family="%s" '
                   'font-size="160" font-weight="700" letter-spacing="8" direction="ltr">%s</text>'
                   % (PH_FONT, esc(big)))
        out.append('<line x1="520" y1="466" x2="680" y2="466" stroke="#C9A75E" '
                   'stroke-opacity="0.6" stroke-width="3"/>')
        out.append('<text x="600" y="558" text-anchor="middle" fill="#F2E9D6" font-family="%s" '
                   'font-size="58" font-weight="600">%s</text>' % (PH_FONT, esc(small)))
        note_y = 792
    out.append('<text x="600" y="%d" text-anchor="middle" fill="#F2E9D6" fill-opacity="0.5" '
               'font-family="%s" font-size="32">%s</text>' % (note_y, PH_FONT, esc(note)))
    out.append("</svg>")
    return "".join(out)


def card_media(root, item):
    """صورة الكارت: رسم مؤقت في نسخة النشر لأي قطعة placeholder، وإلا الصورة الحقيقية."""
    if PUBLISH and item.get("placeholder"):
        return ph_svg("item", item["code"], section_name(item["section"]))
    return ('<img src="%s" alt="%s — %s" width="1200" height="900" loading="lazy">'
            % (image_src(root, item, cover(item)), esc(item["name_ar"]), esc(item["code"])))


def card_sub(item):
    bits = [section_name(item["section"])]
    avail = AVAIL_LABEL.get(item.get("availability") or "")
    if avail:
        bits.append(avail)
    return " · ".join(bits)


def search_text(item):
    bits = [item["code"], item["name_ar"], section_name(item["section"])]
    bits += [t for t in item.get("tags", []) if t]
    return " ".join(bits).lower()


HEART_ICON = ('<svg viewBox="0 0 24 24" aria-hidden="true"><path class="st" d="M12 20s-7.2-4.4-7.2-9.4A4.2 4.2 0 0 1 12 7.6a4.2 4.2 0 0 1 7.2 3c0 5-7.2 9.4-7.2 9.4z"/></svg>')


def render_card(item, root):
    code = item["code"]
    name = item["name_ar"]
    url = "%sitem/%s/index.html" % (root, code)
    tier = TIER_LABEL.get(item.get("tier") or "")
    foot = ('<span class="card-tier">%s</span>' % esc(tier)) if tier else "<span></span>"
    fav = ('<button type="button" class="fav" data-fav="%s" aria-pressed="false" '
           'aria-label="أضف %s للمفضلة" title="أضف للمفضلة">%s</button>' % (esc(code), esc(code), HEART_ICON))
    return f"""<article class="card" data-card data-code="{esc(code)}" data-name="{esc(name)}" data-section="{esc(item['section'])}" data-tier="{esc(item.get('tier') or '')}" data-availability="{esc(item.get('availability') or '')}" data-featured="{1 if item.get('featured') else ''}" data-search-text="{esc(search_text(item))}">
          <a class="card-media" href="{url}" aria-label="{esc(code)}">
            <span class="card-code">{esc(code)}</span>
            {card_media(root, item)}
          </a>
          {fav}
          <div class="card-body">
            <h3 class="card-title"><a href="{url}">{esc(name)}</a></h3>
            <p class="card-sub">{esc(card_sub(item))}</p>
            <div class="card-foot">
              {foot}
              <a class="card-ask" href="{url}">التفاصيل <span aria-hidden="true">←</span></a>
            </div>
          </div>
        </article>"""


def render_cards(items, root):
    return "\n        ".join(render_card(i, root) for i in items)


# ---------------------------------------------------------------- الهيدر والفوتر
def render_header(root, wa_text, current=""):
    nav = [
        ("%sindex.html#sections" % root, "الأقسام"),
        ("%scatalog/index.html" % root, "كل القطع"),
        ("%swork/index.html" % root, "شغلنا"),
        ("%svisit/index.html" % root, "زيارة المعرض"),
        ("%sfaq/index.html" % root, "أسئلة شائعة"),
        ("%sabout/index.html" % root, "عن المعرض"),
        ("%scontact/index.html" % root, "تواصل"),
    ]
    nav_html = "\n      ".join('<a href="%s">%s</a>' % (u, t) for u, t in nav)
    mobile_html = "\n      ".join('<li><a href="%s">%s</a></li>' % (u, t) for u, t in nav)
    link = wa_link(wa_text)
    return f"""<header class="site-header">
  <div class="header-inner container">
    <a class="brand" href="{root}index.html" aria-label="{SITE_NAME} — الصفحة الرئيسية">
      <img src="{root}assets/images/brand/logo-dark.png" alt="{SITE_NAME}" width="702" height="653">
    </a>
    <nav class="nav" aria-label="أقسام الموقع">
      {nav_html}
    </nav>
    <a class="header-fav" href="{root}favorites/index.html" aria-label="المفضلة" data-fav-link>{HEART_ICON}<span class="header-fav__n" data-fav-badge hidden>0</span></a>
    <a class="btn btn--wa btn--sm header-cta" href="{link}">
      {WA_ICON}
      واتساب
    </a>
    <button class="nav-toggle" type="button" data-nav-toggle aria-expanded="false" aria-controls="mobile-nav" aria-label="فتح القائمة"><span></span></button>
  </div>
  <div class="mobile-nav" id="mobile-nav" data-nav-panel>
    <ul>
      {mobile_html}
      <li><a class="btn btn--wa" href="{link}">كلّمنا على واتساب</a></li>
    </ul>
  </div>
</header>"""


def render_footer(root):
    social_row = render_social("row")
    sec_links = "\n        ".join(
        '<a href="%ssection/%s/index.html">%s</a>' % (root, s["slug"], s["name"]) for s in SECTIONS)
    return f"""<footer class="site-footer">
  <div class="container">
    <div class="footer-grid">
      <div class="footer-brand">
        <img src="{root}assets/images/brand/logo-dark.png" alt="{SITE_NAME}" width="702" height="653">
        <p>معرض أثاث منزلي وورشة تصنيع خاصة في قنا. فخامة تليق ببيتك.</p>
        {social_row}
      </div>
      <div class="footer-col">
        <h3>الأقسام</h3>
        {sec_links}
      </div>
      <div class="footer-col">
        <h3>الموقع</h3>
        <a href="{root}index.html">الرئيسية</a>
        <a href="{root}catalog/index.html">كل القطع</a>
        <a href="{root}work/index.html">شغلنا في بيوت العملاء</a>
        <a href="{root}visit/index.html">زيارة المعرض</a>
        <a href="{root}faq/index.html">أسئلة شائعة</a>
        <a href="{root}about/index.html">عن المعرض</a>
        <a href="{root}contact/index.html">تواصل</a>
      </div>
      <div class="footer-col">
        <h3>تواصل</h3>
        <a class="footer-phones" href="https://wa.me/{WA_NUMBER}">01034457774</a>
        <a href="{wa_link(WA_TEXT_HOME)}">واتساب</a>
        <span class="muted" style="font-size:14px;display:block;line-height:2.1">قنا، مصر</span>
      </div>
    </div>
    <div class="footer-bottom">
      <span>© 2027 {SITE_NAME} — إدارة رجب عبد القادر</span>
      <span>الأسعار عند التواصل</span>
    </div>
  </div>
</footer>"""


def render_head(title, desc, root, og_type="website", og_image_path="", canonical_path=""):
    head = f"""<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="theme-color" content="#0E0D0B">
<link rel="icon" type="image/png" sizes="32x32" href="{root}assets/images/brand/favicon-32.png">
<link rel="apple-touch-icon" href="{root}assets/images/brand/apple-touch-icon.png">
<link rel="preload" href="{root}assets/fonts/cairo-arabic.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{root}assets/css/style.css">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="{SITE_NAME}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:locale" content="ar_EG">
<meta name="twitter:card" content="summary_large_image">"""
    if PUBLISH:
        og_image_path = OG_FALLBACK  # صورة المشاركة لازم تكون من عندنا، مش صورة تجربة
    if SITE_URL:
        base = SITE_URL.rstrip("/")
        head += '\n<meta property="og:url" content="%s%s">' % (base, canonical_path or "/")
        if og_image_path:
            head += '\n<meta property="og:image" content="%s%s">' % (base, og_image_path)
    return head


def page(title, desc, root, body, body_class="", og_type="website",
         og_image_path="", canonical_path=""):
    cls = ' class="%s"' % body_class if body_class else ""
    return f"""<!DOCTYPE html>
<html dir="rtl" lang="ar">
<head>
{render_head(title, desc, root, og_type, og_image_path, canonical_path)}
</head>
<body{cls} data-root="{root}">
<a class="skip" href="#main">تخطى إلى المحتوى</a>
{body}
<script src="{root}assets/js/app.js" defer></script>
</body>
</html>
"""


ZOOM_ICON = ('<svg viewBox="0 0 24 24" aria-hidden="true"><circle class="st" cx="10.5" cy="10.5" r="6.5"/>'
             '<path class="st" d="M15.4 15.4 20 20"/><path class="st" d="M10.5 7.8v5.4M7.8 10.5h5.4"/></svg>')


# ---------------------------------------------------------------- صفحة القطعة
def build_item_page(item, all_items):
    root = "../../"
    code = item["code"]
    name = item["name_ar"]
    sec = item["section"]
    sec_name = section_name(sec)
    # لينك القطعة في آخر الرسالة على سطر لوحده — واتساب بيبعت نص بس،
    # واللينك بيخلّي اللي بيستلم يفتح القطعة على طول.
    wa_text = "السلام عليكم، عايز أعرف تفاصيل القطعة %s — %s" % (code, name)
    if SITE_URL:
        wa_text += "\n%s/item/%s/" % (SITE_URL.rstrip("/"), code)
    title = "%s · %s | %s" % (code, name, SITE_NAME)
    desc = "%s — %s. الأسعار بتتحدد على حسب المقاس والخامة والتشطيب، كلّمنا على واتساب." % (name, sec_name)

    # المعرض
    imgs = [i for i in item["images"] if i]
    main_img = imgs[0] if imgs else ""
    if PUBLISH and item.get("placeholder"):
        # مفيش صورة حقيقية تتكبّر — الرسم المؤقت بيتعرض في نفس المكان بنفس المقاس
        gallery = f"""<div class="gallery-main">
          {ph_svg("item", code, section_name(sec))}
        </div>"""
        imgs = []
    else:
        gallery = f"""<div class="gallery-main">
          <button type="button" class="gallery-open" data-zoom-open aria-label="كبّر صورة {esc(name)}">
            <img data-gallery-main src="{image_src(root, item, main_img)}" alt="{esc(name)} — {esc(code)}" width="1200" height="900">
            <span class="gallery-zoom" aria-hidden="true">{ZOOM_ICON}</span>
          </button>
        </div>"""
    if len(imgs) > 1:
        thumbs = []
        for n, fn in enumerate(imgs, 1):
            thumbs.append(f"""<button type="button" aria-current="{'true' if n == 1 else 'false'}" data-gallery-thumb data-src="{image_src(root, item, fn)}" data-alt="{esc(name)} — صورة {n}">
            <img src="{image_src(root, item, fn)}" alt="صورة {n} من {esc(name)}" width="400" height="300" loading="lazy">
          </button>""")
        gallery += '\n        <div class="gallery-thumbs">\n          %s\n        </div>' % "\n          ".join(thumbs)

    # جدول المواصفات — السطر بيظهر بس لو فيه قيمة حقيقية
    rows = []
    materials = [m for m in item["materials"] if m]
    if materials:
        rows.append(("الخامات", "، ".join(materials)))
    dims = item.get("dimensions") or {}
    dparts = []
    if dims.get("width_cm"):
        dparts.append("عرض %s" % dims["width_cm"])
    if dims.get("depth_cm"):
        dparts.append("عمق %s" % dims["depth_cm"])
    if dims.get("height_cm"):
        dparts.append("ارتفاع %s" % dims["height_cm"])
    if dparts:
        rows.append(("المقاسات (سم)", " × ".join(dparts)))
    if item.get("pieces"):
        rows.append(("عدد القطع", str(item["pieces"])))
    if TIER_LABEL.get(item.get("tier") or ""):
        rows.append(("الفئة السعرية", TIER_LABEL[item["tier"]]))
    if AVAIL_LABEL.get(item.get("availability") or ""):
        rows.append(("التوفر", AVAIL_LABEL[item["availability"]]))
    specs = ""
    if rows:
        body_rows = "\n            ".join(
            '<tr><th scope="row">%s</th><td>%s</td></tr>' % (esc(k), esc(v)) for k, v in rows)
        specs = f"""<table class="specs">
          <tbody>
            {body_rows}
          </tbody>
        </table>"""

    desc_html = ('<p class="item-desc">%s</p>' % esc(item["description_ar"])) if item.get("description_ar") else ""

    # قطع تانية: نفس القسم الأول، وبعدين باقي المعرض
    others = [i for i in all_items if i["code"] != code and i["section"] == sec]
    rest = [i for i in all_items if i["code"] != code and i["section"] != sec]
    others = (others + rest)[:2]
    more_html = ""
    if others:
        more_html = f"""
    <section class="section section--tight" aria-labelledby="more-title">
      <div class="head">
        <div>
          <span class="kicker">من المعرض</span>
          <h2 id="more-title">قطع تانية</h2>
        </div>
        <span class="rule"></span>
      </div>
      <div class="grid-products grid-products--2">
        {render_cards(others, root)}
      </div>
    </section>"""

    body = f"""{render_header(root, wa_text)}
<main id="main">
  <div class="container">
    <nav class="crumbs" aria-label="مسار التصفح">
      <a href="{root}index.html">الرئيسية</a><span>/</span>
      <a href="{root}section/{sec}/index.html">{esc(sec_name)}</a><span>/</span>
      <span aria-current="page">{esc(code)}</span>
    </nav>

    <div class="item-layout">
      <div class="item-gallery">
        {gallery}
      </div>

      <div class="item-info">
        <div class="item-code">{esc(code)}</div>
        <h1 class="item-title">{esc(name)}</h1>
        <p class="item-section">{esc(sec_name)}</p>
        <button type="button" class="fav fav--wide" data-fav="{esc(code)}" aria-pressed="false" aria-label="ضيف {esc(name)} للمفضلة">
          {HEART_ICON}<span data-fav-label>أضف للمفضلة</span>
        </button>
        {desc_html}
        {specs}

        <p class="price-note"><strong>الأسعار بتتحدد على حسب المقاس والخامة والتشطيب</strong> — كلّمنا على واتساب وابعت المقاس، وهنبعتلك عرض دقيق.</p>

        <div class="item-actions">
          <a class="btn btn--wa" href="{wa_link(wa_text)}">
            {WA_ICON}
            اسأل عن السعر
          </a>
          <a class="btn btn--ghost" href="{root}section/{sec}/index.html">شوف كل القطع في القسم ده</a>
        </div>

        <div class="size-ask">
          <p class="size-title">اطلب مقاس مخصوص</p>
          <form data-size-form data-wa-number="{WA_NUMBER}" data-msg="{esc(wa_text)}">
            <label class="visually-hidden" for="size-{code}">المقاس المطلوب بالسنتيمتر</label>
            <input id="size-{code}" name="size" type="text" inputmode="text" autocomplete="off"
                   placeholder="المقاس اللي محتاجه بالسنتيمتر — مثال 200×160×75">
            <button type="submit" class="btn btn--dark btn--sm">اطلب مقاس مخصوص</button>
          </form>
          <p class="size-hint">اكتب المقاس، والرسالة بتوصل للمعرض بالكود واسم القطعة والمقاس اللي كتبته.</p>
        </div>
      </div>
    </div>
{more_html}
  </div>
</main>

<div class="zoom" data-zoom hidden role="dialog" aria-modal="true" aria-label="صورة مكبّرة">
  <button type="button" class="zoom-close" data-zoom-close aria-label="اقفل الصورة">✕</button>
  <img data-zoom-img src="" alt="">
</div>

<div class="mobile-bar">
  <a class="btn btn--wa" href="{wa_link(wa_text)}">
    {WA_ICON}
    اسأل عن السعر
  </a>
  <a class="btn btn--ghost" href="tel:+{WA_NUMBER}" aria-label="اتصل على 01034457774">اتصال</a>
</div>

{render_footer(root)}"""

    out_dir = os.path.join(OUT, "item", code)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(page(title, desc, root, body, body_class="has-mobile-bar",
                      og_type="product",
                      og_image_path="/assets/images/%s/%s" % (sec, main_img),
                      canonical_path="/item/%s/" % code))
    return "item/%s/index.html" % code


# ---------------------------------------------------------------- صفحة القسم
def build_section_page(section, items):
    root = "../../"
    slug = section["slug"]
    name = section["name"]
    own = [i for i in items if i["section"] == slug]
    wa_text = "السلام عليكم، عايز أستفسر عن %s" % name
    title = "%s | %s — قنا" % (name, SITE_NAME)
    desc = "%s — %s الأسعار عند التواصل." % (name, section["blurb"])

    tiers = [t for t in TIER_LABEL if any(i.get("tier") == t for i in own)]
    avails = [a for a in AVAIL_LABEL if any(i.get("availability") == a for i in own)]

    if own:
        grid = '<div class="grid-products grid-products--3" data-grid>\n        %s\n      </div>' % render_cards(own, root)
    else:
        grid = ('<p class="note-empty">لسه مفيش قطع منشورة في القسم ده. '
                'كلّمنا على واتساب وابعتلنا اللي بتدور عليه.</p>')

    if own:
        groups = []
        fg = featured_group(own, len(own))
        if fg:
            groups.append(fg)
        if tiers:
            cs = [chip("الكل", "", len(own), True)]
            for t in tiers:
                cs.append(chip(TIER_LABEL[t], t, len([i for i in own if i.get("tier") == t])))
            groups.append('<div class="filter-group"><span class="filter-label">الفئة السعرية</span>'
                          '<div class="chips" data-filter-group="tier">%s</div></div>' % "".join(cs))
        if avails:
            cs = [chip("الكل", "", len(own), True)]
            for a in avails:
                cs.append(chip(AVAIL_LABEL[a], a, len([i for i in own if i.get("availability") == a])))
            groups.append('<div class="filter-group"><span class="filter-label">التوفر</span>'
                          '<div class="chips" data-filter-group="availability">%s</div></div>' % "".join(cs))

        filters_html = f"""<form class="catalog-search" role="search" data-search-form>
      {SEARCH_ICON}
      <input type="search" name="q" data-search placeholder="ابحث بالكود أو الاسم" aria-label="ابحث بالكود أو الاسم" autocomplete="off">
      <button type="submit" class="btn btn--dark btn--sm">ابحث</button>
    </form>

    <div class="filters" data-filters>
      {''.join(groups)}
    </div>

    <div class="results-bar">
      <p class="filters-count" data-count>{pieces_count(len(own))}</p>
      <button type="button" class="link-reset" data-reset hidden>مسح الفلتر</button>
    </div>"""
    else:
        filters_html = ""

    body = f"""{render_header(root, wa_text)}
<main id="main">
  <div class="container">
    <nav class="crumbs" aria-label="مسار التصفح">
      <a href="{root}index.html">الرئيسية</a><span>/</span>
      <span aria-current="page">{esc(name)}</span>
    </nav>

    <div class="page-head">
      <span class="kicker">{esc(section['prefix'])}</span>
      <h1>{esc(name)}</h1>
      <p>{esc(section['blurb'])}</p>
    </div>

    {filters_html}

    <p class="catalog-link"><a class="more" href="{root}catalog/index.html">شوف كل القطع في المعرض ←</a></p>

    {grid}

    <p class="note-empty" data-empty hidden>مفيش نتيجة مطابقة للفلتر ده.</p>
  </div>
</main>

{render_footer(root)}"""

    out_dir = os.path.join(OUT, "section", slug)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(page(title, desc, root, body,
                      og_image_path="/assets/images/%s/_section-%s.jpg" % (slug, slug),
                      canonical_path="/section/%s/" % slug))
    return "section/%s/index.html" % slug


# ---------------------------------------------------------------- بلوكات الرئيسية
def replace_block(source, marker, inner):
    start = "<!-- AUTO:%s -->" % marker
    end = "<!-- /AUTO:%s -->" % marker
    if start not in source or end not in source:
        raise SystemExit("ماركر %s مش موجود في index.html" % marker)
    head, rest = source.split(start, 1)
    _, tail = rest.split(end, 1)
    return head + start + "\n        " + inner + "\n        " + end + tail


def render_og(root, path="/"):
    """og:url و og:image للصفحة الرئيسية — بيتولّدوا من SITE_URL.
    صورة المشاركة دايمًا كارت البراند، مش صورة قطعة."""
    if not SITE_URL:
        return ""
    base = SITE_URL.rstrip("/")
    return ('<meta property="og:url" content="%s%s">\n        '
            '<meta property="og:image" content="%s%s">' % (base, path, base, OG_FALLBACK))


def render_tiles(root):
    tiles = []
    for s_ in SECTIONS:
        slug = s_["slug"]
        if PUBLISH:
            media = ph_svg("tile", slug)
        else:
            media = ('<img src="%sassets/images/%s/_section-%s.jpg" alt="%s" '
                     'width="1200" height="900" loading="lazy">'
                     % (root, slug, slug, esc(s_["name"])))
        tiles.append('<a class="tile" href="%ssection/%s/index.html">\n          %s\n          '
                     '<span class="tile-label">%s <small>%s</small></span>\n        </a>'
                     % (root, slug, media, esc(s_["name"]), esc(s_["prefix"])))
    return "\n        ".join(tiles)


def update_index(items):
    path = os.path.join(ROOT, "index.html")
    with open(path, encoding="utf-8") as fh:
        source = fh.read()

    featured = [i for i in items if i.get("featured")][:3]
    if len(featured) < 3:
        featured = (featured + [i for i in items if i not in featured])[:3]
    latest = sorted(items, key=lambda i: (i.get("date_added") or "", i["code"]), reverse=True)[:3]

    source = replace_block(source, "og", render_og("./", "/"))
    source = replace_block(source, "sections", render_tiles("./"))
    source = replace_block(source, "header", render_header("./", WA_TEXT_HOME))
    source = replace_block(source, "footer", render_footer("./"))
    source = replace_block(source, "featured", render_cards(featured, "./"))
    source = replace_block(source, "latest", render_cards(latest, "./"))

    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(source)
    return [i["code"] for i in featured], [i["code"] for i in latest]


# ---------------------------------------------------------------- sitemap / robots
def write_sitemap(items):
    today = date.today().isoformat()
    base = (SITE_URL or "https://USERNAME.github.io").rstrip("/")
    urls = [("/", "1.0"), ("/catalog/", "0.9"), ("/work/", "0.7"), ("/favorites/", "0.4"), ("/visit/", "0.7"), ("/faq/", "0.6"), ("/about/", "0.6"), ("/contact/", "0.7")]
    urls += [("/section/%s/" % s["slug"], "0.8") for s in SECTIONS]
    urls += [("/item/%s/" % i["code"], "0.6") for i in items]
    rows = "\n".join(
        "  <url>\n    <loc>%s%s</loc>\n    <lastmod>%s</lastmod>\n    <priority>%s</priority>\n  </url>"
        % (base, p, today, pr) for p, pr in urls)
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n%s\n</urlset>\n' % rows)
    with open(os.path.join(OUT, "sitemap.xml"), "w", encoding="utf-8") as fh:
        fh.write(xml)
    return len(urls)


def write_robots():
    base = (SITE_URL or "https://USERNAME.github.io").rstrip("/")
    txt = "User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % base
    with open(os.path.join(OUT, "robots.txt"), "w", encoding="utf-8") as fh:
        fh.write(txt)


# ---------------------------------------------------------------- main
# ---------------------------------------------------------------- نسخة النشر
def copy_assets():
    """بينسخ الـCSS والـJS والخطوط والبراند بس — مفيش أي مجلد صور قطع.
    يعني صور التجربة مش بتتحط في _site من الأساس."""
    for sub in ("css", "js", "fonts"):
        src = os.path.join(ROOT, "assets", sub)
        if os.path.isdir(src):
            shutil.copytree(src, os.path.join(OUT, "assets", sub), dirs_exist_ok=True)
    brand = os.path.join(ROOT, "assets", "images", "brand")
    if os.path.isdir(brand):
        shutil.copytree(brand, os.path.join(OUT, "assets", "images", "brand"), dirs_exist_ok=True)
    nojekyll = os.path.join(ROOT, ".nojekyll")
    if os.path.exists(nojekyll):
        shutil.copyfile(nojekyll, os.path.join(OUT, ".nojekyll"))


def verify_publish(items):
    """آخر بوابة قبل النشر: لو أي حاجة في _site بتشاور على صورة تجربة، البناء بيقف."""
    problems = []
    for it in items:
        if it.get("placeholder"):
            continue
        fn = cover(it)
        if not fn:
            problems.append("%s: مفيش غلاف في images والقطعة مش placeholder" % it["code"])
        elif fn in TRIAL_IMAGES:
            problems.append("%s: الغلاف %s صورة تجربة (%s)"
                            % (it["code"], fn, TRIAL_IMAGES[fn]))
        elif not os.path.exists(os.path.join(ROOT, "assets", "images", it["section"], fn)):
            problems.append("%s: ملف الغلاف مش موجود — assets/images/%s/%s"
                            % (it["code"], it["section"], fn))

    if problems:
        # سبب جذري في البيانات: بنوقف هنا برسالة مختصرة بدل ما نعدّد كل صفحة اتأثرت
        shutil.rmtree(OUT, ignore_errors=True)
        raise SystemExit(
            "\n\u26d4 البناء اتوقف — في قطعة مش placeholder وغطاها صورة تجربة:\n"
            + "\n".join("  • " + p for p in problems)
            + "\n\nالحل: بدّل الغلاف بصورة من شغل المعرض، أو رجّع placeholder: true "
              "للقطعة في data/products.json، وبعدين أعد البناء.\n"
              "مفيش أي مخرجات اتنشرت — _site اتشال.\n")

    for section in SECTIONS:
        stray = os.path.join(OUT, "assets", "images", section["slug"])
        if os.path.isdir(stray):
            problems.append("مجلد صور القسم اتنسخ لـ_site: assets/images/%s/" % section["slug"])

    for dirpath, _dirs, filenames in os.walk(OUT):
        for fn in filenames:
            if not fn.endswith((".html", ".js", ".json", ".xml", ".txt", ".css", ".svg")):
                continue
            full = os.path.join(dirpath, fn)
            with open(full, encoding="utf-8", errors="replace") as fh:
                text = fh.read()
            for name, origin in TRIAL_IMAGES.items():
                if name in text:
                    problems.append("%s: بيشاور على صورة تجربة %s (%s)"
                                    % (os.path.relpath(full, OUT), name, origin))

    if problems:
        # بنمسح _site عشان مايفضلش مخرج نص-مبني ممكن يتنشر بالغلط
        shutil.rmtree(OUT, ignore_errors=True)
        raise SystemExit(
            "\n\u26d4 البناء اتوقف — نسخة النشر كانت هتطلع وفيها صور تجربة:\n"
            + "\n".join("  • " + p for p in problems[:12])
            + ("\n  • ... و%d مشكلة كمان" % (len(problems) - 12) if len(problems) > 12 else "")
            + "\n\nالحل: بدّل الصور بصور المعرض، أو رجّع placeholder: true للقطعة "
              "في data/products.json، وبعدين أعد البناء.\n"
              "مفيش أي مخرجات اتنشرت — _site اتشال.\n")


# ---------------------------------------------------------------- main
def main(argv=None):
    global MODE, PUBLISH, OUT
    argv = list(sys.argv[1:] if argv is None else argv)
    unknown = [a for a in argv if a not in ("--review", "--publish", "-h", "--help")]
    if unknown:
        raise SystemExit("خيار مش معروف: %s\nالاستخدام: python3 build.py [--publish | --review]"
                         % " ".join(unknown))
    if "-h" in argv or "--help" in argv:
        print("python3 build.py            نسخة النشر في _site/ — من غير أي صورة تجربة (الافتراضي)\n"
              "python3 build.py --review   نسخة المراجعة في مكانها في الريبو — بالصور التجريبية")
        return 0
    if "--review" in argv and "--publish" in argv:
        raise SystemExit("اختار واحد: --publish أو --review، مش الاتنين.")

    PUBLISH = "--review" not in argv
    MODE = "publish" if PUBLISH else "review"
    OUT = os.path.join(ROOT, "_site") if PUBLISH else ROOT
    if PUBLISH:
        shutil.rmtree(OUT, ignore_errors=True)
        os.makedirs(OUT, exist_ok=True)
        copy_assets()

    items = load_items()
    if not items:
        raise SystemExit("مفيش قطع في data/products.json")

    made = []
    for section in SECTIONS:
        made.append(build_section_page(section, items))
    for item in items:
        made.append(build_item_page(item, items))
    made.append(build_catalog(items))
    made.append(build_work())
    made.append(build_favorites(items))
    made.append(build_visit())
    faq_page, faq_pending = build_faq()
    made.append(faq_page)
    made.append(build_about())
    made.append(build_contact())
    made.append(build_404())
    if not PUBLISH:
        # أدوات داخلية — مبتتنشرش
        made.append(build_local_tool(items))
        made.append(build_qr(items))
    featured, latest = update_index(items)
    # الـservice worker لازم يتولّد بعد ما كل الصفحات تتكتب، عشان قائمة الكاش تبقى كاملة
    made.append(build_sw())
    count = write_sitemap(items)
    write_robots()
    if PUBLISH:
        verify_publish(items)

    where = ("في _site/ (نسخة النشر — من غير صور تجربة)" if PUBLISH
             else "في مكانه (نسخة المراجعة — بالصور التجريبية)")
    print("تم بناء %d صفحة %s:" % (len(made), where))
    for m in made:
        print("  •", m)
    print("  • sitemap.xml (%d رابط)" % count)
    print("  • robots.txt")
    print("  • index.html — اختياراتنا: %s | أحدث: %s" % (", ".join(featured), ", ".join(latest)))
    if PUBLISH:
        print("  • فحص النشر: مفيش أي صورة تجربة في _site ✔")




# ---------------------------------------------------------------- صفحات ثابتة
def build_about():
    root = "../"
    wa_visit = wa_link(WA_TEXT_VISIT)
    wa_ask = wa_link("السلام عليكم، عايز أعرف عنوان المعرض ومواعيد الزيارة")
    body = f"""{render_header(root, WA_TEXT_VISIT)}
<main id="main">
  <div class="container">
    <nav class="crumbs" aria-label="مسار التصفح">
      <a href="{root}index.html">الرئيسية</a><span>/</span>
      <span aria-current="page">عن المعرض</span>
    </nav>

    <div class="page-head">
      <span class="kicker">RAQ</span>
      <h1>عن المعرض</h1>
      <p>{SITE_NAME} معرض أثاث منزلي وورشة تصنيع خاصة في قنا، بإدارة رجب عبد القادر.
      بنصنّع ونعرض غرف نوم، غرف أطفال، أنتريهات، ركن، سفرة كاملة ونيش — والقطعة بتتعمل على مقاس المكان اللي هتتحط فيه.</p>
    </div>

    <div class="about-grid">
      <div class="about-card">
        <h2>الورشة</h2>
        <p>صنعة متوارثة. التصنيع بيتم في ورشتنا بقنا، وده اللي بيخلّينا نظبّط المقاس
        والتشطيب على المساحة بدل ما نلتزم بمقاس جاهز.</p>
      </div>
      <div class="about-card">
        <h2>المقاس والتشطيب</h2>
        <p>بتقولنا مساحة المكان، وإحنا نظبّط المقاس عليها ونختار معاك الخامة والتشطيب.
        السعر بيتحدد بعد ما المقاس والخامة يتوضّحوا، عشان يبقى رقم دقيق مش تقديري.</p>
      </div>
      <div class="about-card">
        <h2>الزيارة</h2>
        <p>المعرض في قنا — عمر افندي، خلف مدرسة أبو الحسن. كلّمنا على واتساب ونتفق على الميعاد قبل ما تيجي.</p>
      </div>
    </div>

    <section class="section section--tight">
      <div class="head">
        <div>
          <span class="kicker">تواصل</span>
          <h2>أرقام المعرض</h2>
        </div>
        <span class="rule"></span>
      </div>
      <ul class="contact-list">
        <li><span>واتساب / أساسي</span><a class="phones" href="{wa_visit}">01034457774</a></li>
        <li><span>رقم إضافي</span><a class="phones" href="tel:+201004527170">01004527170</a></li>
        <li><span>المنطقة</span><strong>قنا، مصر</strong></li>
      </ul>
      <div class="item-actions mt-24">
        <a class="btn btn--wa" href="{wa_visit}">{WA_ICON} كلّمنا على واتساب</a>
        <a class="btn btn--ghost" href="{wa_ask}">اسأل عن العنوان</a>
      </div>
    </section>
  </div>
</main>

{render_footer(root)}"""
    out_dir = os.path.join(OUT, "about")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(page("عن المعرض | %s — قنا" % SITE_NAME,
                      "RAQ Furniture — معرض أثاث منزلي وورشة تصنيع في قنا، بإدارة رجب عبد القادر. "
                      "القطعة بتتعمل على مقاس المكان، والزيارة بعد التواصل.",
                      root, body, canonical_path="/about/"))
    return "about/index.html"


# ---------------------------------------------------------------- شغلنا في بيوت العملاء
def load_json(path, default):
    full = os.path.join(ROOT, path)
    if not os.path.exists(full):
        return default
    with open(full, encoding="utf-8") as fh:
        return json.load(fh)


def build_work():
    root = "../"
    data = load_json("data/work.json", {"items": []})
    items = data.get("items") or []
    wa_work = wa_link("السلام عليكم، عايز أعرف تفاصيل أكتر عن شغل المعرض في بيوت العملاء")

    if items:
        cards = []
        for it in items:
            img = it.get("image") or ""
            title = it.get("title_ar") or "شغل المعرض"
            area = it.get("area_ar") or ""
            note = it.get("note_ar") or ""
            sub = " · ".join([x for x in (area, note) if x])
            cards.append(f"""<article class="work-card">
          <div class="work-media"><img src="{root}{esc(img)}" alt="{esc(title)}" loading="lazy"></div>
          <div class="work-body">
            <h2>{esc(title)}</h2>
            {'<p>%s</p>' % esc(sub) if sub else ''}
          </div>
        </article>""")
        body_html = '<div class="work-grid">%s</div>' % "\n        ".join(cards)
        intro = "صور من شغل المعرض داخل بيوت العملاء في قنا والمراكز اللي حواليها."
    else:
        body_html = f"""<div class="work-empty">
        <span class="work-empty__mark" aria-hidden="true">{SOFA_ICON}</span>
        <h2>الصور بتتجمّع</h2>
        <p>الصفحة دي هتعرض شغل المعرض داخل بيوت العملاء — صور حقيقية بعد التركيب، مش صور كتالوج.
        لسه مفيش صور مرفوعة هنا.</p>
        <a class="btn btn--wa btn--sm" href="{wa_work}">كلّمنا على واتساب</a>
      </div>"""
        intro = "شغل المعرض داخل بيوت العملاء — صور حقيقية بعد التركيب."

    body = f"""{render_header(root, "السلام عليكم، عايز أستفسر عن الأثاث")}
<main id="main">
  <div class="container">
    <nav class="crumbs" aria-label="مسار التصفح">
      <a href="{root}index.html">الرئيسية</a><span>/</span>
      <span aria-current="page">شغلنا</span>
    </nav>

    <div class="page-head">
      <span class="kicker">من الورشة للبيت</span>
      <h1>شغلنا في بيوت العملاء</h1>
      <p>{esc(intro)}</p>
    </div>

    {body_html}

    <p class="catalog-link"><a class="more" href="{root}catalog/index.html">شوف كل القطع في المعرض ←</a></p>
  </div>
</main>

{render_footer(root)}"""

    out_dir = os.path.join(OUT, "work")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(page("شغلنا في بيوت العملاء | %s — قنا" % SITE_NAME,
                      "صور من شغل RAQ Furniture داخل بيوت العملاء في قنا: غرف نوم وأنتريهات وسفر بمقاسات العميل.",
                      root, body, canonical_path="/work/"))
    return "work/index.html"


SOFA_ICON = ('<svg viewBox="0 0 24 24" aria-hidden="true"><path class="st" d="M4 11V8.5A2.5 2.5 0 0 1 6.5 6h11A2.5 2.5 0 0 1 20 8.5V11"/>'
             '<path class="st" d="M3 12.5A1.5 1.5 0 0 1 4.5 11h15A1.5 1.5 0 0 1 21 12.5V17H3z"/>'
             '<path class="st" d="M6 17v2M18 17v2"/></svg>')


# ---------------------------------------------------------------- زيارة المعرض
def build_visit():
    root = "../"
    cfg = load_json("data/visit.json", {"slots": [], "days_ahead": 14, "closed_weekdays": []})
    slots = cfg.get("slots") or []
    wa_visit = wa_link("السلام عليكم، عايز أزور معرض RAQ")
    cfg_json = json.dumps({"slots": slots,
                           "days_ahead": int(cfg.get("days_ahead") or 14),
                           "closed_weekdays": cfg.get("closed_weekdays") or []},
                          ensure_ascii=False)
    note = cfg.get("note_ar") or ""

    body = f"""{render_header(root, "السلام عليكم، عايز أستفسر عن الأثاث")}
<main id="main">
  <div class="container">
    <nav class="crumbs" aria-label="مسار التصفح">
      <a href="{root}index.html">الرئيسية</a><span>/</span>
      <span aria-current="page">زيارة المعرض</span>
    </nav>

    <div class="page-head">
      <span class="kicker">قنا، مصر</span>
      <h1>احجز زيارة للمعرض</h1>
      <p>اختار اليوم والميعاد اللي يناسبك، والصفحة بتجهّز رسالة واتساب فيها الميعاد — تبعتها للمعرض وهو يأكدلك.</p>
    </div>

    <div class="visit" data-visit data-wa-number="{WA_NUMBER}">
      <script type="application/json" data-visit-config>{cfg_json}</script>

      <div class="visit-step">
        <p class="visit-label">1. اختار اليوم</p>
        <div class="chips" data-visit-days></div>
      </div>

      <div class="visit-step">
        <p class="visit-label">2. اختار الميعاد</p>
        <div class="chips" data-visit-slots>
          {''.join('<button type="button" class="chip" data-slot="%s">%s</button>' % (esc(s), esc(s)) for s in slots)}
        </div>
      </div>

      <div class="visit-summary" data-visit-summary hidden>
        <p class="visit-label">3. ابعت الميعاد</p>
        <p class="visit-picked" data-visit-picked></p>
        <a class="btn btn--wa" data-visit-send href="{wa_visit}">{WA_ICON} ابعت الميعاد على واتساب</a>
        <button type="button" class="link-reset" data-visit-reset>اختار من الأول</button>
      </div>

      <p class="visit-note">{esc(note)}</p>
      <p class="visit-note"><a href="{wa_visit}">أو كلّمنا على واتساب على طول ←</a></p>
    </div>

    <section class="section section--tight">
      <div class="head">
        <div>
          <span class="kicker">قبل ما تيجي</span>
          <h2>العنوان والمواعيد</h2>
        </div>
        <span class="rule"></span>
      </div>
      <ul class="tips">
        <li>المعرض في قنا — عمر افندي، خلف مدرسة أبو الحسن.</li>
        <li>مواعيد الزيارة لسه بتتأكد من المعرض، فالميعاد اللي بتختاره بيتأكد على واتساب قبل الزيارة.</li>
        <li>لو عندك مقاس الغرفة، هاته معاك — بنظبط عليه على طول.</li>
        <li>تصوير الغرفة فاضية بيساعدنا نقترح عليك التوزيع.</li>
      </ul>
      <div class="contact-actions mt-24">
        <a class="btn btn--dark" href="tel:+{WA_NUMBER}">اتصل على 01034457774</a>
        <a class="btn btn--ghost" href="{root}contact/index.html">صفحة التواصل</a>
      </div>
    </section>
  </div>
</main>

{render_footer(root)}"""

    out_dir = os.path.join(OUT, "visit")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(page("زيارة المعرض | %s — قنا" % SITE_NAME,
                      "احجز زيارة لمعرض RAQ Furniture في قنا: اختار اليوم والميعاد، والصفحة بتجهّز رسالة واتساب بالميعاد.",
                      root, body, canonical_path="/visit/"))
    return "visit/index.html"


# ---------------------------------------------------------------- أسئلة شائعة
def build_faq():
    root = "../"
    data = load_json("data/faq.json", {"items": []})
    items = data.get("items") or []
    wa_faq = wa_link("السلام عليكم، عندي سؤال عن الأثاث")
    pending = len([i for i in items if i.get("status") != "ready" or not i.get("a_ar")])

    blocks = []
    for it in items:
        q = it.get("q_ar") or ""
        a = (it.get("a_ar") or "").strip()
        ready = it.get("status") == "ready" and a
        if ready:
            ans = '<p>%s</p>' % esc(a)
        else:
            ans = ('<p class="faq-pending">الإجابة دي لسه بتتأكد من المعرض — '
                   '<a href="%s">اسألنا على واتساب</a> وهنقولك بالظبط.</p>'
                   '<span class="tag-pending">بانتظار تأكيد المعرض</span>' % wa_faq)
        blocks.append('<article class="faq-item">\n        <h2>%s</h2>\n        %s\n      </article>' % (esc(q), ans))

    top_note = ""
    if pending:
        top_note = ('<p class="faq-note">%d أسئلة إجاباتها لسه بتتأكد من المعرض، ومتعلّمة تحت.</p>' % pending)

    body = f"""{render_header(root, "السلام عليكم، عايز أستفسر عن الأثاث")}
<main id="main">
  <div class="container">
    <nav class="crumbs" aria-label="مسار التصفح">
      <a href="{root}index.html">الرئيسية</a><span>/</span>
      <span aria-current="page">أسئلة شائعة</span>
    </nav>

    <div class="page-head">
      <span class="kicker">قبل ما تسأل</span>
      <h1>أسئلة شائعة</h1>
      <p>أكتر حاجات بتتسأل عن المعرض والتصنيع.</p>
    </div>

    {top_note}

    <div class="faq-list">
      {''.join(blocks)}
    </div>

    <div class="note-empty mt-24">
      <p>سؤالك مش موجود؟ ابعتلنا على واتساب وهنرد عليك.</p>
      <a class="btn btn--wa btn--sm" href="{wa_faq}">كلّمنا على واتساب</a>
    </div>
  </div>
</main>

{render_footer(root)}"""

    out_dir = os.path.join(OUT, "faq")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(page("أسئلة شائعة | %s — قنا" % SITE_NAME,
                      "أسئلة شائعة عن RAQ Furniture: السعر، المقاسات، زيارة المعرض، والأقسام.",
                      root, body, canonical_path="/faq/"))
    return "faq/index.html", pending


# ---------------------------------------------------------------- أداة محلية: إضافة قطعة
ADD_ITEM_HTML = r"""<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>إضافة قطعة — أداة محلية</title>
<link rel="stylesheet" href="../assets/css/style.css">
<style>
  .tool{{max-width:900px;margin-inline:auto;padding:24px 16px 80px}}
  .tool h1{{font-size:26px;color:var(--black);margin-bottom:6px}}
  .tool .lead{{font-size:14px;color:#3a3128;line-height:1.9;margin-bottom:20px}}
  .tool-note{{background:var(--cream-deep);border:1px solid var(--line);border-radius:var(--r);padding:12px 14px;font-size:13px;color:#3a3128;line-height:1.85;margin-bottom:22px}}
  .field{{margin-bottom:14px}}
  .field label{{display:block;font-size:13px;font-weight:600;color:var(--brown);margin-bottom:6px}}
  .field input[type=text],.field input[type=number],.field select,.field textarea{{
    width:100%;font-family:inherit;font-size:14px;color:var(--ink);background:#fff;
    border:1px solid var(--line);border-radius:var(--r);padding:10px 12px;min-height:44px}}
  .field textarea{{min-height:78px;resize:vertical}}
  .field input:focus,.field select:focus,.field textarea:focus{{outline:2px solid rgba(201,167,94,.55);outline-offset:1px;border-color:var(--gold)}}
  .grid2{{display:grid;gap:12px}}
  @media (min-width:640px){{.grid2{{grid-template-columns:1fr 1fr}}}}
  .grid3{{display:grid;gap:12px}}
  @media (min-width:640px){{.grid3{{grid-template-columns:1fr 1fr 1fr}}}}
  .check{{display:flex;align-items:center;gap:9px;font-size:14px;color:#3a3128;margin-block:6px 16px}}
  .check input{{width:20px;height:20px;accent-color:#C9A75E}}
  .tool h2{{font-size:18px;color:var(--black);margin-block:26px 10px}}
  .out{{border:1px solid var(--line);border-radius:var(--r);background:var(--paper);padding:14px}}
  .out pre{{direction:ltr;text-align:left;font-size:12.5px;line-height:1.7;white-space:pre-wrap;word-break:break-word;margin:0;color:#20180C}}
  .files{{list-style:none;margin:10px 0 0;padding:0}}
  .files li{{display:flex;flex-wrap:wrap;gap:6px 12px;justify-content:space-between;align-items:center;border-bottom:1px solid var(--line-soft);padding:8px 0;font-size:13px}}
  .files a{{font-weight:700;color:var(--black);border-bottom:1px solid var(--gold);direction:ltr}}
  .files small{{color:var(--brown)}}
  .err{{color:#8a2b1e;font-size:13px;margin-top:8px;min-height:18px}}
  .steps{{counter-reset:s;list-style:none;padding:0;margin:10px 0 0}}
  .steps li{{counter-increment:s;position:relative;padding:8px 30px 8px 0;font-size:13.5px;color:#3a3128;line-height:1.8}}
  .steps li::before{{content:counter(s);position:absolute;inset-inline-start:0;top:9px;width:20px;height:20px;border-radius:50%;
    background:var(--black);color:var(--gold);font-size:11px;font-weight:700;display:flex;align-items:center;justify-content:center}}
  .preview{{display:flex;gap:10px;flex-wrap:wrap;margin-top:10px}}
  .preview img{{width:120px;height:90px;object-fit:cover;border-radius:4px;border:1px solid var(--line)}}
  .btn-row{{display:flex;gap:10px;flex-wrap:wrap;margin-top:12px}}
</style>
</head>
<body>
<div class="tool">
  <h1>إضافة قطعة جديدة</h1>
  <p class="lead">أداة محلية للمعرض — بتشتغل من الملف ده على الكمبيوتر مباشرة، مفيش سيرفر ومفيش رفع لأي حتة. املأ البيانات، حمّل الصورة بالاسم الصح، وخد الـJSON وحطه في <code>data/products.json</code>.</p>

  <div class="tool-note">الصفحة دي مش جزء من الموقع المنشور. لو فتحتها من داخل مجلد المشروع، الصور بتتحوّل هنا في المتصفح قبل ما تنزل — مفيش حاجة بتترفع على النت.</div>

  <h2>1. بيانات القطعة</h2>
  <div class="grid2">
    <div class="field">
      <label for="section">القسم</label>
      <select id="section"></select>
    </div>
    <div class="field">
      <label for="code">كود القطعة</label>
      <input id="code" type="text" dir="ltr" placeholder="BED-010" autocomplete="off">
      <div class="err" id="code-err"></div>
    </div>
  </div>

  <div class="field">
    <label for="name">الاسم بالعربي</label>
    <input id="name" type="text" placeholder="غرفة نوم أبيض وذهبي">
  </div>

  <div class="field">
    <label for="desc">الوصف (اختياري)</label>
    <textarea id="desc" placeholder="سطرين عن القطعة والتشطيب"></textarea>
  </div>

  <div class="field">
    <label for="materials">الخامات (اختياري — افصل بفاصلة)</label>
    <input id="materials" type="text" placeholder="خشب زان، قشرة أرو، مفصلات هيدروليك">
  </div>

  <div class="grid3">
    <div class="field"><label for="w">العرض (سم)</label><input id="w" type="number" min="1" inputmode="numeric"></div>
    <div class="field"><label for="d">العمق (سم)</label><input id="d" type="number" min="1" inputmode="numeric"></div>
    <div class="field"><label for="h">الارتفاع (سم)</label><input id="h" type="number" min="1" inputmode="numeric"></div>
  </div>

  <div class="grid3">
    <div class="field"><label for="pieces">عدد القطع</label><input id="pieces" type="number" min="1" inputmode="numeric"></div>
    <div class="field">
      <label for="tier">الفئة السعرية</label>
      <select id="tier"><option value="">— بدون —</option></select>
    </div>
    <div class="field">
      <label for="avail">التوفر</label>
      <select id="avail"><option value="">— بدون —</option></select>
    </div>
  </div>

  <div class="field">
    <label for="tags">وسوم (اختياري — افصل بفاصلة)</label>
    <input id="tags" type="text" placeholder="رمادي، خشب، مودرن">
  </div>

  <label class="check"><input id="featured" type="checkbox"> تظهر في «اختياراتنا» على الرئيسية</label>
  <label class="check"><input id="placeholder" type="checkbox"> دي صور تجريبية (placeholder)</label>

  <h2>2. الصور</h2>
  <div class="field">
    <label for="cover">صورة الغلاف</label>
    <input id="cover" type="file" accept="image/*">
    <div class="preview" id="cover-preview"></div>
  </div>
  <div class="field">
    <label for="extras">صور إضافية (اختياري)</label>
    <input id="extras" type="file" accept="image/*" multiple>
  </div>
  <ul class="files" id="files"></ul>

  <h2>3. الـJSON</h2>
  <div class="out"><pre id="json">— املأ الكود والاسم الأول —</pre></div>
  <div class="btn-row">
    <button type="button" class="btn btn--dark btn--sm" id="copy">انسخ الـJSON</button>
    <button type="button" class="btn btn--ghost btn--sm" id="reset">امسح الفورم</button>
  </div>
  <div class="err" id="msg"></div>

  <h2>4. بعد كده</h2>
  <ol class="steps">
    <li>نزّل صورة الغلاف بالاسم اللي ظاهر فوق، وحطها في <code>assets/images/&lt;القسم&gt;/</code>.</li>
    <li>افتح <code>data/products.json</code>، وحط الـJSON في آخر القائمة قبل القوس <code>]</code>، وحط فاصلة بين القطعة واللي قبلها.</li>
    <li>شغّل <code>python3 build.py</code> — الصفحة بتتولد لوحدها.</li>
    <li>افتح الموقع محليًا وشوف القطعة قبل أي نشر.</li>
  </ol>
</div>

<script>
(function () {{
  "use strict";
  var DATA = __DATA__;

  var $ = function (id) {{ return document.getElementById(id); }};
  var secSel = $("section"), codeIn = $("code"), nameIn = $("name");
  var filesList = $("files"), jsonOut = $("json"), msg = $("msg"), codeErr = $("code-err");

  DATA.sections.forEach(function (s) {{
    var o = document.createElement("option");
    o.value = s.slug; o.textContent = s.name;
    o.setAttribute("data-prefix", s.prefix);
    secSel.appendChild(o);
  }});
  Object.keys(DATA.tiers).forEach(function (k) {{
    var o = document.createElement("option"); o.value = k; o.textContent = DATA.tiers[k]; $("tier").appendChild(o);
  }});
  Object.keys(DATA.avail).forEach(function (k) {{
    var o = document.createElement("option"); o.value = k; o.textContent = DATA.avail[k]; $("avail").appendChild(o);
  }});

  function nextCode() {{
    var opt = secSel.options[secSel.selectedIndex];
    var prefix = opt ? opt.getAttribute("data-prefix") : "BED";
    var max = 0;
    DATA.codes.forEach(function (c) {{
      var m = /^([A-Z]{{3}})-(\d{{3}})$/.exec(c);
      if (m && m[1] === prefix) max = Math.max(max, parseInt(m[2], 10));
    }});
    return prefix + "-" + ("00" + (max + 1)).slice(-3);
  }}

  function refreshCode() {{
    var v = (codeIn.value || "").trim().toUpperCase();
    codeIn.value = v;
    if (!v) {{ codeErr.textContent = ""; return true; }}
    if (!/^[A-Z]{{3}}-\d{{3}}$/.test(v)) {{ codeErr.textContent = "الكود بالشكل ده: BED-010"; return false; }}
    if (DATA.codes.indexOf(v) !== -1) {{ codeErr.textContent = "الكود ده مستخدم بالفعل"; return false; }}
    codeErr.textContent = "";
    return true;
  }}

  secSel.addEventListener("change", function () {{
    codeIn.value = nextCode();
    refreshCode(); render();
  }});
  codeIn.addEventListener("input", function () {{ refreshCode(); render(); }});

  /* ---- تحويل الصور: قص 4:3 وعرض 1200 ---- */
  function processFile(file, filename, cb) {{
    var img = new Image();
    var url = URL.createObjectURL(file);
    img.onload = function () {{
      var W = 1200, H = 900;
      var cv = document.createElement("canvas");
      cv.width = W; cv.height = H;
      var ctx = cv.getContext("2d");
      var sr = img.width / img.height, tr = W / H, sx = 0, sy = 0, sw = img.width, sh = img.height;
      if (sr > tr) {{ sw = img.height * tr; sx = (img.width - sw) / 2; }}
      else {{ sh = img.width / tr; sy = (img.height - sh) / 2; }}
      ctx.drawImage(img, sx, sy, sw, sh, 0, 0, W, H);
      cv.toBlob(function (blob) {{
        URL.revokeObjectURL(url);
        cb(blob, filename, cv.toDataURL("image/jpeg", 0.5));
      }}, "image/jpeg", 0.82);
    }};
    img.onerror = function () {{ URL.revokeObjectURL(url); cb(null, filename, ""); }};
    img.src = url;
  }}

  var made = [];

  function addRow(blob, filename, thumb) {{
    var li = document.createElement("li");
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = filename;
    a.textContent = filename;
    var info = document.createElement("small");
    info.textContent = Math.round(blob.size / 1024) + " كيلو — اضغط للتحميل";
    li.appendChild(a); li.appendChild(info);
    filesList.appendChild(li);
    made.push(filename);
  }}

  $("cover").addEventListener("change", function () {{
    var f = this.files && this.files[0];
    filesList.innerHTML = ""; made = [];
    $("cover-preview").innerHTML = "";
    if (!f) {{ render(); return; }}
    var code = (codeIn.value || "").trim().toUpperCase();
    if (!refreshCode() || !code) {{ msg.textContent = "اكتب الكود الصح الأول عشان اسم الصورة."; this.value = ""; return; }}
    processFile(f, code + "-cover.jpg", function (blob, filename, thumb) {{
      if (!blob) {{ msg.textContent = "الصورة مش مقروءة، جرّب صورة تانية."; return; }}
      addRow(blob, filename, thumb);
      var im = document.createElement("img"); im.src = thumb; im.alt = filename;
      $("cover-preview").appendChild(im);
      render();
    }});
  }});

  $("extras").addEventListener("change", function () {{
    var fs = this.files || [];
    var code = (codeIn.value || "").trim().toUpperCase();
    if (!code) {{ msg.textContent = "اكتب الكود الأول."; return; }}
    var base = made.length ? made.length : 1;
    Array.prototype.forEach.call(fs, function (f, i) {{
      var n = base + i + 1;
      var filename = code + "-" + ("0" + n).slice(-2) + ".jpg";
      processFile(f, filename, function (blob, fn) {{
        if (blob) {{ addRow(blob, fn, ""); render(); }}
      }});
    }});
  }});

  function render() {{
    var code = (codeIn.value || "").trim().toUpperCase();
    var name = (nameIn.value || "").trim();
    if (!code || !name) {{ jsonOut.textContent = "— املأ الكود والاسم الأول —"; return; }}
    var dims = {{
      width_cm: $("w").value ? Number($("w").value) : null,
      depth_cm: $("d").value ? Number($("d").value) : null,
      height_cm: $("h").value ? Number($("h").value) : null
    }};
    var imgs = made.length ? made.slice() : [code + "-cover.jpg"];
    var item = {{
      code: code,
      section: secSel.value,
      name_ar: name,
      name_en: null,
      tier: $("tier").value || null,
      availability: $("avail").value || null,
      materials: $("materials").value ? $("materials").value.split(/[،,]/).map(function (x) {{ return x.trim(); }}).filter(Boolean) : [],
      dimensions: dims,
      pieces: $("pieces").value ? Number($("pieces").value) : null,
      description_ar: $("desc").value ? $("desc").value.trim() : null,
      images: imgs,
      featured: $("featured").checked,
      date_added: new Date().toISOString().slice(0, 10),
      tags: $("tags").value ? $("tags").value.split(/[،,]/).map(function (x) {{ return x.trim(); }}).filter(Boolean) : [],
      placeholder: $("placeholder").checked
    }};
    jsonOut.textContent = JSON.stringify(item, null, 2);
  }}

  ["name", "desc", "materials", "w", "d", "h", "pieces", "tier", "avail", "tags", "featured", "placeholder"].forEach(function (id) {{
    var el = $(id);
    el.addEventListener("input", render);
    el.addEventListener("change", render);
  }});

  $("copy").addEventListener("click", function () {{
    var txt = jsonOut.textContent;
    var done = function () {{ msg.textContent = "اتنسخ. الصقه في data/products.json."; }};
    if (navigator.clipboard && navigator.clipboard.writeText) {{
      navigator.clipboard.writeText(txt).then(done, function () {{ msg.textContent = "النسخ التلقائي مش متاح — حدّد النص وانسخه بإيدك."; }});
    }} else {{
      var r = document.createRange(); r.selectNodeContents(jsonOut);
      var sel = window.getSelection(); sel.removeAllRanges(); sel.addRange(r);
      msg.textContent = "النص متحدد — اضغط Ctrl+C.";
    }}
  }});

  $("reset").addEventListener("click", function () {{
    ["code", "name", "desc", "materials", "w", "d", "h", "pieces", "tags"].forEach(function (id) {{ $(id).value = ""; }});
    $("tier").value = ""; $("avail").value = "";
    $("featured").checked = false; $("placeholder").checked = false;
    $("cover").value = ""; $("extras").value = "";
    filesList.innerHTML = ""; $("cover-preview").innerHTML = ""; made = []; msg.textContent = "";
    codeIn.value = nextCode(); refreshCode(); render();
  }});

  codeIn.value = nextCode();
  refreshCode();
  render();
}})();
</script>
</body>
</html>
"""


def build_local_tool(items):
    data = {
        "sections": [{"slug": s["slug"], "name": s["name"], "prefix": s["prefix"]} for s in SECTIONS],
        "tiers": TIER_LABEL,
        "avail": AVAIL_LABEL,
        "codes": sorted(i["code"] for i in items),
    }
    tpl = ADD_ITEM_HTML.replace("{{", "{").replace("}}", "}")
    html = tpl.replace("__DATA__", json.dumps(data, ensure_ascii=False))
    out_dir = os.path.join(OUT, "local")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "add-item.html"), "w", encoding="utf-8") as fh:
        fh.write(html)
    return "local/add-item.html"


# ---------------------------------------------------------------- المفضلة
def build_favorites(items):
    root = "../"
    wa_fav = wa_link("السلام عليكم، عايز أستفسر عن الأثاث")
    grid = render_cards(items, root)

    body = f"""{render_header(root, WA_TEXT_HOME)}
<main id="main">
  <div class="container">
    <nav class="crumbs" aria-label="مسار التصفح">
      <a href="{root}index.html">الرئيسية</a><span>/</span>
      <span aria-current="page">المفضلة</span>
    </nav>

    <div class="page-head">
      <span class="kicker">محفوظة على جهازك</span>
      <h1>المفضلة</h1>
      <p>القطع اللي علّمت عليها بقلب بتتحفظ على جهازك إنت بس — مفيش حساب ومفيش تسجيل، ولو مسحت بيانات المتصفح بتتمسح معاها.</p>
    </div>

    <div class="results-bar">
      <p class="filters-count" data-fav-total>—</p>
      <button type="button" class="link-reset" data-fav-clear hidden>امسح المفضلة</button>
    </div>

    <div class="grid-products grid-products--3" data-grid data-fav-grid hidden>
      {grid}
    </div>

    <div class="note-empty" data-fav-empty hidden>
      <p>لسه مفيش قطع في المفضلة. اضغط القلب على أي قطعة وهتلاقيها هنا في أي وقت.</p>
      <a class="btn btn--dark btn--sm" href="{root}catalog/index.html">شوف كل القطع</a>
    </div>

    <noscript><p class="note-empty">المفضلة محتاجة JavaScript شغال في المتصفح.</p></noscript>

    <p class="catalog-link mt-24"><a class="more" href="{root}catalog/index.html">شوف كل القطع في المعرض ←</a></p>
  </div>
</main>

{render_footer(root)}"""

    out_dir = os.path.join(OUT, "favorites")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(page("المفضلة | %s — قنا" % SITE_NAME,
                      "القطع اللي علّمت عليها في معرض RAQ Furniture، محفوظة على جهازك.",
                      root, body, canonical_path="/favorites/"))
    return "favorites/index.html"


# ---------------------------------------------------------------- service worker
SW_JS = """/* RAQ Furniture — offline cache (auto-generated by build.py) */
var CACHE = "__CACHE__";
var ASSETS = __ASSETS__;

self.addEventListener("install", function (e) {
  e.waitUntil(caches.open(CACHE).then(function (c) {
    return c.addAll(ASSETS);
  }).then(function () { return self.skipWaiting(); }));
});

self.addEventListener("activate", function (e) {
  e.waitUntil(caches.keys().then(function (keys) {
    return Promise.all(keys.filter(function (k) { return k !== CACHE; }).map(function (k) {
      return caches.delete(k);
    }));
  }).then(function () { return self.clients.claim(); }));
});

self.addEventListener("fetch", function (e) {
  var req = e.request;
  if (req.method !== "GET") return;
  var url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  e.respondWith(caches.match(req, { ignoreSearch: true }).then(function (hit) {
    if (hit) return hit;
    return fetch(req).then(function (res) {
      if (res && res.ok && res.type === "basic") {
        var copy = res.clone();
        caches.open(CACHE).then(function (c) { c.put(req, copy); }).catch(function () {});
      }
      return res;
    }).catch(function () {
      return caches.match(req, { ignoreSearch: true }).then(function (again) {
        if (again) return again;
        if (req.mode === "navigate") return caches.match("404.html");
      });
    });
  }));
});
"""


def build_sw(_pages=None):
    pages = []
    for dirpath, dirnames, filenames in os.walk(OUT):
        dirnames[:] = [d for d in dirnames if d not in (".git", "_tools", "local", ".github", "_site")]
        for fn in filenames:
            if fn.endswith(".html"):
                rel = os.path.relpath(os.path.join(dirpath, fn), OUT).replace(os.sep, "/")
                pages.append(rel)
    assets = sorted(set(pages + [
        "assets/css/style.css", "assets/js/app.js",
        "assets/images/brand/logo-dark.png", "assets/images/brand/logo-light.png",
        "assets/fonts/cairo-arabic.woff2", "assets/fonts/cairo-latin.woff2",
    ]))
    h = hashlib.md5()
    for a in assets:
        full = os.path.join(OUT, a)
        if os.path.exists(full):
            h.update(a.encode("utf-8"))
            with open(full, "rb") as fh:
                h.update(fh.read())
    cache = "raq-" + h.hexdigest()[:10]
    js = SW_JS.replace("__CACHE__", cache).replace(
        "__ASSETS__", json.dumps(assets, ensure_ascii=False, indent=2))
    with open(os.path.join(OUT, "sw.js"), "w", encoding="utf-8") as fh:
        fh.write(js)
    return "sw.js"


# ---------------------------------------------------------------- كروت QR
def build_qr(items):
    """كارت لكل قطعة: QR على رابط القطعة + الكود والاسم، جاهز للطباعة.
    الرابط بيتبني من SITE_URL — غيّره للموقع الحقيقي وأعد البناء."""
    base = SITE_URL.rstrip("/")
    out_dir = os.path.join(OUT, "local", "qr")
    os.makedirs(out_dir, exist_ok=True)
    cards = []
    for it in items:
        code = it["code"]
        url = "%s/item/%s/" % (base, code)
        svg_name = "%s.svg" % code
        if segno is not None:
            qr = segno.make(url, error="m")
            qr.save(os.path.join(out_dir, svg_name), kind="svg", scale=6,
                    dark="#0E0D0B", light="#FFFFFF", border=2, xmldecl=False, svgns=True)
        cards.append((code, it["name_ar"], url, svg_name))

    placeholder_warn = ('<p class="qr-warn">الرابط لسه على المسودة: <code>%s</code> — '
                        'غيّر SITE_URL في build.py للموقع الحقيقي وأعد البناء قبل الطباعة.</p>' % esc(base)) \
        if ("USERNAME" in base or not base.startswith("https://")) else ""

    items_html = "\n      ".join(f"""<article class="qr-card">
        <img src="qr/{svg}" alt="QR {esc(code)}" width="220" height="220">
        <div class="qr-meta">
          <strong>{esc(code)}</strong>
          <span>{esc(name)}</span>
          <small>{esc(url)}</small>
        </div>
      </article>""" for code, name, url, svg in cards)

    html = f"""<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>كروت QR — RAQ Furniture</title>
<style>
  :root{{--ink:#0E0D0B;--gold:#C9A75E;--cream:#F2E9D6;--brown:#6B4A28;--line:#D8C7A5}}
  *{{box-sizing:border-box}}
  body{{margin:0;padding:24px;background:#fff;color:var(--ink);font-family:"Segoe UI",Tahoma,Arial,sans-serif}}
  h1{{font-size:22px;margin:0 0 6px}}
  .lead{{font-size:13px;color:var(--brown);margin:0 0 18px;line-height:1.8}}
  .qr-warn{{font-size:12.5px;background:#FBF3E3;border:1px dashed var(--line);border-radius:6px;padding:10px 12px;margin:0 0 18px;color:#5a4630}}
  .qr-warn code{{direction:ltr;unicode-bidi:isolate}}
  .qr-grid{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}}
  .qr-card{{display:flex;gap:12px;align-items:center;border:1px solid var(--line);border-radius:8px;padding:12px;break-inside:avoid}}
  .qr-card img{{width:110px;height:110px;flex:0 0 auto}}
  .qr-meta{{display:flex;flex-direction:column;gap:3px;min-width:0}}
  .qr-meta strong{{font-size:15px;letter-spacing:.06em;direction:ltr;text-align:right}}
  .qr-meta span{{font-size:13px;color:#3a3128}}
  .qr-meta small{{font-size:10.5px;color:var(--brown);direction:ltr;text-align:right;word-break:break-all}}
  .print-btn{{position:fixed;inset-block-start:16px;inset-inline-end:16px;background:var(--ink);color:var(--gold);
    border:0;border-radius:999px;padding:11px 18px;font-family:inherit;font-size:13px;font-weight:600;cursor:pointer}}
  @media print{{
    .print-btn,.lead,.qr-warn{{display:none}}
    body{{padding:0}}
    .qr-grid{{grid-template-columns:repeat(2,minmax(0,1fr));gap:8mm}}
    .qr-card{{border:1px solid #999}}
  }}
</style>
</head>
<body>
<button class="print-btn" type="button" onclick="window.print()">اطبع الكروت</button>
<h1>كروت QR للقطع</h1>
<p class="lead">كارت لكل قطعة: الكود، الاسم، والرابط. اطبعهم والصقهم على القطعة في المعرض — الزائر يمسح الكود يفتح صفحة القطعة على الموقع.</p>
{placeholder_warn}
<div class="qr-grid">
      {items_html}
</div>
</body>
</html>"""
    with open(os.path.join(ROOT, "local", "qr-cards.html"), "w", encoding="utf-8") as fh:
        fh.write(html)
    return "local/qr-cards.html"


def build_contact():
    root = "../"
    wa_visit = wa_link(WA_TEXT_VISIT)
    wa_ask = wa_link("السلام عليكم، عايز أعرف عنوان المعرض ومواعيد الزيارة")
    body = f"""{render_header(root, WA_TEXT_VISIT)}
<main id="main">
  <div class="container">
    <nav class="crumbs" aria-label="مسار التصفح">
      <a href="{root}index.html">الرئيسية</a><span>/</span>
      <span aria-current="page">تواصل</span>
    </nav>

    <div class="page-head">
      <span class="kicker">تواصل</span>
      <h1>كلّمنا</h1>
      <p>أسرع طريقة إنك تبعتلنا على واتساب: اكتب المقاس اللي محتاجه، أو ابعت صورة المكان،
      وإحنا نرد عليك بالتفاصيل والسعر.</p>
    </div>

    <div class="contact-actions">
      <a class="btn btn--wa" href="{wa_visit}">{WA_ICON} واتساب — 01034457774</a>
      <a class="btn btn--ghost" href="tel:+201034457774">اتصال مباشر</a>
    </div>

    <ul class="contact-list">
      <li><span>واتساب / أساسي</span><a class="phones" href="{wa_visit}">01034457774</a></li>
      <li><span>رقم إضافي</span><a class="phones" href="tel:+201004527170">01004527170</a></li>
      <li><span>المنطقة</span><strong>قنا، مصر</strong></li>
      <li><span>العنوان</span><strong>قنا — عمر افندي، خلف مدرسة أبو الحسن</strong></li>
      <li><span>مواعيد الزيارة</span><a href="{wa_ask}">لسه بتتأكد — اسأل على واتساب</a></li>
      <li><span>الأسعار</span><strong>بتتحدد على حسب المقاس والخامة والتشطيب</strong></li>
    </ul>

    <section class="section section--tight">
      <div class="head">
        <div>
          <span class="kicker">السوشيال</span>
          <h2>تابعنا</h2>
        </div>
        <span class="rule"></span>
      </div>
      {render_social("cards")}
      <p class="social-note">صفحة فيسبوك شغالة — تابعنا عليها. إنستجرام وتيك توك لسه بيتجهّزوا، واللينكات هتشتغل أول ما صفحاتهم تتنشر.</p>
    </section>

    <section class="section section--tight">
      <div class="head">
        <div>
          <span class="kicker">قبل ما تكلّمنا</span>
          <h2>اللي يساعدنا نرد عليك بسرعة</h2>
        </div>
        <span class="rule"></span>
      </div>
      <ul class="tips">
        <li>مقاس المكان بالسنتيمتر (الطول والعرض).</li>
        <li>القسم اللي بتدور عليه، أو كود القطعة اللي عاجبتك.</li>
        <li>صورة المكان لو متاحة.</li>
      </ul>
    </section>
  </div>
</main>

{render_footer(root)}"""
    out_dir = os.path.join(OUT, "contact")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(page("تواصل | %s — قنا" % SITE_NAME,
                      "كلّم RAQ Furniture على واتساب: 01034457774 — أو اتصل مباشرة. "
                      "معرض أثاث منزلي في قنا، والزيارة بعد التواصل.",
                      root, body, canonical_path="/contact/"))
    return "contact/index.html"


def build_404():
    root = "./"
    wa_help = wa_link(WA_TEXT_HOME)
    sec_links = "\n        ".join(
        '<a class="chip" href="%ssection/%s/index.html">%s</a>' % (root, s["slug"], s["name"]) for s in SECTIONS)
    body = f"""{render_header(root, WA_TEXT_HOME)}
<main id="main">
  <div class="container">
    <div class="page-head notfound">
      <span class="kicker">404</span>
      <h1>الصفحة دي مش موجودة</h1>
      <p>يمكن اللينك قديم أو فيه غلطة في الكتابة. جرّب من هنا:</p>
      <div class="item-actions mt-24">
        <a class="btn btn--wa" href="{root}index.html">الرئيسية</a>
        <a class="btn btn--ghost" href="{wa_help}">كلّمنا على واتساب</a>
      </div>
    </div>
    <div class="chips mt-24">
        {sec_links}
    </div>
  </div>
</main>

{render_footer(root)}"""
    with open(os.path.join(OUT, "404.html"), "w", encoding="utf-8") as fh:
        fh.write(page("الصفحة مش موجودة | %s — قنا" % SITE_NAME,
                      "الصفحة المطلوبة مش موجودة على موقع RAQ Furniture.",
                      root, body, canonical_path="/404.html"))
    return "404.html"




# ---------------------------------------------------------------- صفحة كل القطع
SEARCH_ICON = ('<svg class="ico-search" viewBox="0 0 24 24" aria-hidden="true">'
               '<circle class="st" cx="10.5" cy="10.5" r="6.5"/>'
               '<path class="st" d="M15.4 15.4 20 20"/></svg>')


def chip(label, value, count, active=False):
    cls = "chip is-active" if active else "chip"
    pressed = "true" if active else "false"
    n = '<span class="chip-n">%d</span>' % count
    return ('<button type="button" class="%s" data-value="%s" aria-pressed="%s">%s %s</button>'
            % (cls, esc(value), pressed, esc(label), n))


def featured_group(items, total):
    n = len([i for i in items if i.get("featured")])
    if not n or n == total:
        return ""
    cs = [chip("الكل", "", total, True), chip("اختياراتنا", "1", n)]
    return ('<div class="filter-group"><span class="filter-label">المعروض</span>'
            '<div class="chips" data-filter-group="featured">%s</div></div>' % "".join(cs))


def build_catalog(items):
    root = "../"
    total = len(items)
    wa_ask = wa_link(WA_TEXT_HOME)

    # مجموعة القسم
    sec_chips = [chip("كل الأقسام", "", total, True)]
    for sec in SECTIONS:
        n = len([i for i in items if i["section"] == sec["slug"]])
        sec_chips.append(chip(sec["name"], sec["slug"], n))

    groups = ['<div class="filter-group"><span class="filter-label">القسم</span>'
              '<div class="chips" data-filter-group="section">%s</div></div>' % "".join(sec_chips)]

    fg = featured_group(items, total)
    if fg:
        groups.append(fg)

    tiers = [t for t in TIER_LABEL if any(i.get("tier") == t for i in items)]
    if tiers:
        cs = [chip("الكل", "", total, True)]
        for t in tiers:
            cs.append(chip(TIER_LABEL[t], t, len([i for i in items if i.get("tier") == t])))
        groups.append('<div class="filter-group"><span class="filter-label">الفئة السعرية</span>'
                      '<div class="chips" data-filter-group="tier">%s</div></div>' % "".join(cs))

    avails = [a for a in AVAIL_LABEL if any(i.get("availability") == a for i in items)]
    if avails:
        cs = [chip("الكل", "", total, True)]
        for a in avails:
            cs.append(chip(AVAIL_LABEL[a], a, len([i for i in items if i.get("availability") == a])))
        groups.append('<div class="filter-group"><span class="filter-label">التوفر</span>'
                      '<div class="chips" data-filter-group="availability">%s</div></div>' % "".join(cs))

    grid = '<div class="grid-products grid-products--3" data-grid>\n        %s\n      </div>' % render_cards(items, root)

    body = f"""{render_header(root, WA_TEXT_HOME)}
<main id="main">
  <div class="container">
    <nav class="crumbs" aria-label="مسار التصفح">
      <a href="{root}index.html">الرئيسية</a><span>/</span>
      <span aria-current="page">كل القطع</span>
    </nav>

    <div class="page-head">
      <span class="kicker">RAQ</span>
      <h1>كل القطع</h1>
      <p>ابحث بكود القطعة (زي BED-003) أو باسمها، أو نزّل على القسم اللي بتدور فيه.
      الفلتر والبحث بيشتغلوا على كل القطع المنشورة في المعرض.</p>
    </div>

    <form class="catalog-search" role="search" action="index.html" method="get" data-search-form>
      {SEARCH_ICON}
      <input type="search" name="q" data-search placeholder="ابحث بالكود أو الاسم" aria-label="ابحث بكود القطعة أو اسمها" autocomplete="off">
      <button type="submit" class="btn btn--dark btn--sm">ابحث</button>
    </form>

    <div class="filters" data-filters>
      {''.join(groups)}
    </div>

    <div class="results-bar">
      <p class="filters-count" data-count>{pieces_count(total)}</p>
      <button type="button" class="link-reset" data-reset hidden>مسح الفلتر</button>
    </div>

    {grid}

    <div class="note-empty" data-empty hidden>
      <p>مفيش نتائج مطابقة. جرّب كود تاني أو كلمة أقصر.</p>
      <a class="btn btn--wa btn--sm" href="{wa_ask}">كلّمنا على واتساب</a>
    </div>
  </div>
</main>

{render_footer(root)}"""

    out_dir = os.path.join(OUT, "catalog")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(page("كل القطع | %s — قنا" % SITE_NAME,
                      "كل قطع الأثاث المنشورة في معرض RAQ Furniture. ابحث بالكود أو الاسم، "
                      "وفلتر بالقسم. الأسعار عند التواصل.",
                      root, body, canonical_path="/catalog/"))
    return "catalog/index.html"


if __name__ == "__main__":
    sys.exit(main())
