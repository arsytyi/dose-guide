#!/usr/bin/env python3
"""Static site generator for Dose (https://getdoseapp.com/).

Option B v2 — Editorial Health & Wellness Precision:
- /{lang}/          Product-first landing page for BOTH daily wellness/sports supplements & regular medications
- /{lang}/guide/    Full searchable/sortable compatibility directory (all N entries)
- /{lang}/s/{key}/  SEO substance card with verbatim texts & cited rules (NO refund block on substance pages)
- /{lang}/contact/  Official organization contacts (Google Play Organization)
- /{lang}/terms/    Verbatim Terms of Use (terms_v1)

Zero external trackers, zero external font/image CDN requests.
Follows DECISIONS.md (D-06..D-33).
"""

from __future__ import annotations

import datetime
import html
import json
import re
import shutil
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
DATA_PATH = ROOT / "data" / "interactions.json"
TERMS_DIR = ROOT / "data" / "terms"
SRC_DIR = ROOT / "src"
OUT_DIR = ROOT / "docs"

CUSTOM_DOMAIN = "getdoseapp.com"
BASE_URL = f"https://{CUSTOM_DOMAIN}"
PRIVACY_URL = "https://arsytyi.github.io/dose-privacy/"
SUPPORT_EMAIL = "arsytyisupport@gmail.com"
ORG_EMAIL = "contact@getdoseapp.com"
PLAY_BASE = "https://play.google.com/store/apps/details?id=app.dose.reminder"
PLAY_LIVE = False
APP_VERSION = "v0.23.0"
GOOGLE_REFUND_URL = "https://support.google.com/googleplay/workflow/9813244"

LANGS = ("en", "uk", "ru", "es")
OG_LOCALE = {"en": "en_US", "uk": "uk_UA", "ru": "ru_RU", "es": "es_ES"}
LANG_LABEL = {
    "en": ("EN", "English"),
    "uk": ("UK", "Українська"),
    "ru": ("RU", "Русский"),
    "es": ("ES", "Español"),
}

TEASER_KEYS = (
    "creatine",
    "magnesium",
    "vitamin_d",
    "iron",
    "omega3",
    "levothyroxine",
    "warfarin",
    "ssri",
)

GUIDE_CHIPS_KEYS = (
    "creatine",
    "magnesium",
    "vitamin_d",
    "iron",
    "levothyroxine",
    "warfarin",
    "ssri",
)

THEME_INIT_JS = (
    "<script>(function(){document.documentElement.classList.add('js');"
    "try{var t=localStorage.getItem('dose-theme');"
    "if(t==='dark'||t==='light')document.documentElement.setAttribute('data-theme',t);"
    "}catch(e){}})();</script>"
)

SVG_ICONS = {
    "sun": '<svg class="icon-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2"/><path d="M12 20v2"/><path d="m4.93 4.93 1.41 1.41"/><path d="m17.66 17.66 1.41 1.41"/><path d="M2 12h2"/><path d="M20 12h2"/><path d="m6.34 17.66-1.41 1.41"/><path d="m19.07 4.93-1.41 1.41"/></svg>',
    "moon": '<svg class="icon-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/></svg>',
    "menu": '<svg class="icon-menu" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><line x1="4" y1="7" x2="20" y2="7"/><line x1="4" y1="12" x2="20" y2="12"/><line x1="4" y1="17" x2="20" y2="17"/></svg>',
    "close": '<svg class="icon-close" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><line x1="6" y1="6" x2="18" y2="18"/><line x1="18" y1="6" x2="6" y2="18"/></svg>',
    "plus": '<svg class="faq-plus" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>',
    "check": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="20 6 9 17 4 12"/></svg>',
    "shield": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>',
    "play": '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M5 3.868v16.264c0 .938 1.044 1.503 1.832.993l12.567-8.132a1.18 1.18 0 0 0 0-1.986L6.832 2.875C6.044 2.365 5 2.93 5 3.868Z"/></svg>',
    "wifi_off": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><line x1="2" y1="2" x2="22" y2="22"/><path d="M8.5 16.5a5 5 0 0 1 7 0"/><path d="M2 8.82a15 15 0 0 1 4.17-2.65"/><path d="M10.66 5c4.01-.36 8.14.9 11.34 3.76"/><path d="M16.85 11.25a10 10 0 0 1 2.22 1.68"/><path d="M5 13a10 10 0 0 1 5.24-2.76"/><line x1="12" y1="20" x2="12.01" y2="20"/></svg>',
    "wallet": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect width="20" height="14" x="2" y="5" rx="2"/><line x1="2" x2="22" y1="10" y2="10"/></svg>',
    "search": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg>',
    "avoid": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"/><path d="m4.9 4.9 14.2 14.2"/></svg>',
    "separate": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>',
    "together": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"/><path d="M12 16v-4"/><path d="M12 8h.01"/></svg>',
    "chevron": '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="6 9 12 15 18 9"/></svg>',
}


def plural_slavic(n: int, one: str, few: str, many: str) -> str:
    mod10 = n % 10
    mod100 = n % 100
    if mod10 == 1 and mod100 != 11:
        return f"{n} {one}"
    if 2 <= mod10 <= 4 and not (12 <= mod100 <= 14):
        return f"{n} {few}"
    return f"{n} {many}"


def plural_rules(lang: str, n: int) -> str:
    if lang == "en":
        return f"{n} rule" if n == 1 else f"{n} rules"
    if lang == "es":
        return f"{n} regla" if n == 1 else f"{n} reglas"
    return plural_slavic(n, "правило", "правила", "правил")


def short_chip_name(lang: str, key: str, full_name: str) -> str:
    if key == "ssri":
        return {
            "en": "SSRI antidepressants",
            "uk": "Антидепресанти",
            "ru": "Антидепрессанты",
            "es": "Antidepresivos",
        }[lang]
    return full_name.split(" (", 1)[0]


def ui_strings(reviewed: str) -> dict[str, dict[str, Any]]:
    return {
        "en": {
            "skip": "Skip to content",
            "brand_sub": "Vitamins, supplements & meds",
            "nav_how": "How it works",
            "nav_dir": "Guide",
            "nav_contact": "Contact",
            "menu_label": "Toggle menu",
            "theme_label": "Toggle color theme",
            "lang_nav_label": "Language",
            "phone_light": "Light",
            "phone_dark": "Dark",
            "landing_title": f"Dose — Offline Vitamin, Supplement & Medication Reminder",
            "landing_desc": "Stay consistent with daily vitamins, sports supplements, and regular medications — offline, no accounts, no subscriptions. Built-in compatibility guide backed by NIH & FDA sources.",
            "hero_title": "Order in\u00a0your vitamins, supplements &\u00a0meds.",
            "hero_title_accent": "Every day, offline.",
            "hero_lead": "From daily vitamin D, magnesium, and creatine to regular prescriptions. Offline reminders, NIH & FDA compatibility checks, and stock alerts — with no accounts or subscriptions.",
            "cta_play": "Get Dose on Google Play",
            "cta_coming": "Coming soon on Google Play",
            "cta_how": "See how it works ↓",
            "hero_meta": f"Android · {APP_VERSION} · 14-day free trial, then one-time purchase",
            "shot_today_alt": "Dose Doses timeline screen showing taken and scheduled reminders with a Now line",
            "shot_schedule_alt": "Dose Schedule editor with daily, weekday, cycle, and duration options",
            "shot_stock_alt": "Dose Omega-3 stock tracking screen showing days left and Purchased button",
            "shot_substance_alt": "Dose built-in reference card showing description, label directions, and cautions",
            "shot_filter_alt": "Dose Medications filter sheet with day, time, type, low stock, and course chips",
            "shot_stats_alt": "Dose 30-day Statistics screen showing streak, adherence rate, and smooth trend chart",
            "cue_1": "08:00 Metformin · taken",
            "cue_2": "13:00 Omega-3 · low stock · 5 d",
            "cue_3": "Now 13:21",
            "rhythm_eyebrow": "Fits your routine",
            "rhythm_title": "Built for your rhythm",
            "rhythm_sub": "One calm app whether you track sports supplements, daily vitamin courses, or regular prescriptions.",
            "rhythm_tabs": [
                {
                    "id": "sport",
                    "label": "Sports & active life",
                    "badge": "Creatine · Beta-alanine · Magnesium · Omega-3 · Zinc",
                    "title": "Flexible schedules and steady consistency",
                    "bullets": [
                        "Set schedules by days of the week, intervals, or cycles to match training days",
                        "Track your streak and smooth 30-day adherence trend without clutter",
                        "Separate minerals like iron and zinc when labels recommend spacing",
                        "Keep track of jars and packs so you restock before running out",
                    ],
                    "shot": "schedule",
                },
                {
                    "id": "wellness",
                    "label": "Daily vitamins & courses",
                    "badge": "Vitamin D3 · Iron + Vitamin C · Collagen · Melatonin",
                    "title": "Calm daily routine and timely restocks",
                    "bullets": [
                        "Simple morning, afternoon, and evening timeline with one-tap check-offs",
                        "Run finite courses by day count, end date, or number of doses",
                        "Get a clear «Running low» alert days before a pack ends",
                        "Update remaining stock in one tap with the «Purchased» button",
                    ],
                    "shot": "detailstock",
                },
                {
                    "id": "meds",
                    "label": "Regular medications",
                    "badge": "Levothyroxine · Metformin · Blood pressure meds",
                    "title": "Offline reminders and cited warnings",
                    "bullets": [
                        "Reminders work offline and reschedule automatically after a phone reboot",
                        "Warns about known conflicts between drugs and supplements (NIH & FDA sources)",
                        "Review missed doses by day and jump straight back into your timeline",
                        "Drug cards provide general guidance and cautions without dosing advice",
                    ],
                    "shot": "today",
                },
            ],
            "how_eyebrow": f"Inside Dose {APP_VERSION}",
            "how_title": "How Dose works",
            "how_sub": "Four focused screens designed to stay out of your way until it is time for a dose.",
            "how_steps": [
                {
                    "id": "step-today",
                    "title": "«Doses» timeline",
                    "desc": "See the whole day at a glance with a live «Now» line, grouped times, and one-tap completion.",
                    "shot": "today",
                },
                {
                    "id": "step-ref",
                    "title": "Reference & compatibility",
                    "desc": "Label directions and compatibility alerts for supplements and medications citing NIH ODS, MedlinePlus, NCCIH, and FDA labels.",
                    "shot": "substance",
                },
                {
                    "id": "step-meds",
                    "title": "Filters & stock alerts",
                    "desc": "Filter by day, time of day, type, low stock, as-needed, or active courses. Sort alphabetically or by type.",
                    "shot": "medsfilter",
                },
                {
                    "id": "step-stats",
                    "title": "30-day statistics",
                    "desc": "Interactive KPI tiles (streak, 30-day rate, missed doses) and a smooth trend curve you can scrub by day.",
                    "shot": "stats",
                },
            ],
            "trust_eyebrow": "Privacy & terms",
            "trust_title": "Private by design. No subscriptions.",
            "trust1_t": "Offline, no accounts, no ads",
            "trust1_b": "The Google Play build does not declare the INTERNET permission. Your data stays on your phone with no accounts and no servers of ours. Android may include it in your personal Google backup if Auto Backup is enabled.",
            "trust2_t": "14 days free, then one purchase",
            "trust2_b": "No subscription, no ads, no card to start. After 14 days without buying, only reminders, dose check-offs, and pausing schedules for already-added items keep working (plus backups). Everything else — new items, editing doses and schedules, statistics and history, in-app guide, stock alerts, and custom sounds — unlocks with one purchase.",
            "teaser_eyebrow": "Built-in reference",
            "teaser_title": "What to space apart — and what not to combine",
            "teaser_sub": "Popular vitamins, sports supplements, and common medication classes citing NIH ODS, MedlinePlus, NCCIH, and FDA labels. Open an example below or search the full guide.",
            "teaser_cta": "Open compatibility guide →",
            "faq_title": "Common questions",
            "faqs": [
                (
                    "What happens after the 14-day free trial?",
                    "After 14 days, reminders, marking doses, and pausing schedules for items you already added keep working forever for free (you can always save a backup too). Everything else — adding new items, editing doses and schedules, 30-day statistics and monthly history, the in-app guide, stock alerts, and custom sounds — unlocks permanently with a single one-time purchase.",
                ),
                (
                    "Why is there no internet access, and how does backup work?",
                    "The Google Play build omits the INTERNET permission, so your health schedule does not leave the app to our servers. There are no accounts or tracking SDKs. Android Auto Backup may still save app data into your personal Google account backup if you keep it enabled in system settings.",
                ),
                (
                    "Where do the compatibility rules come from?",
                    "Every card and interaction rule cites open authoritative sources — NIH Office of Dietary Supplements, MedlinePlus, NCCIH, and DailyMed/FDA prescribing labels (plus Linus Pauling Institute and MSKCC for selected herbs/nutrients without primary monographs). The reference never guarantees safety and does not replace a doctor.",
                ),
            ],
            "final_title": "Try Dose free for 14 days",
            "final_sub": "No account, no subscription, no ads. Just calm offline reminders and cited compatibility notes.",
            # Guide page
            "guide_title": "Supplement & Medication Compatibility Guide — Dose",
            "guide_desc": "Searchable compatibility guide for vitamins, supplements, and common medication classes citing NIH ODS, MedlinePlus, NCCIH, and FDA labels.",
            "guide_h1": "Supplement & medication guide",
            "guide_sub": "Vitamins, sports supplements, and common medication classes with compatibility rules citing NIH ODS, MedlinePlus, NCCIH, and FDA labels.",
            "search_label": "Search substances by name or brand",
            "search_ph": "Search: Iron, Creatine, Levothyroxine, Magnesium...",
            "filter_all": "All",
            "filter_supp": "Supplements",
            "filter_drug": "Medication classes",
            "shown_label": "Showing:",
            "sort_label": "Sort:",
            "sort_alpha": "A–Z",
            "sort_rules": "Most rules",
            "empty_search": "No substances match your search. Try a generic name or clear the filter.",
            "kind_supp": "Supplement",
            "kind_drug": "Medication class",
            # Substance page
            "crumb_home": "Home",
            "crumb_guide": "Guide",
            "sub_title": "{name}: Description, Cautions & Compatibility — Dose Guide",
            "reviewed_label": f"Catalog reviewed: {reviewed}",
            "aliases_summary": "Also searched as ({n})",
            "sec_about": "What it is",
            "sec_intake": "Label directions",
            "sec_cautions": "Cautions",
            "drug_no_dose": "Medication class cards provide general intake rules and cautions from official labels without dosage recommendations. Always follow your prescription.",
            "sec_rules": "Compatibility & interactions",
            "rule_filter_all": "All ({n})",
            "rule_filter_avoid": "Avoid ({n})",
            "rule_filter_separate": "Space apart ({n})",
            "rule_filter_together": "Taken together ({n})",
            "no_rules_note": f"No known pair interactions are listed for this entry in the current Dose reference catalog (reviewed {reviewed}). This does not guarantee safety — consult a doctor or pharmacist before combining supplements and medications.",
            "avoid_badge": "Avoid without a doctor",
            "separate_summary": "{n} · Space apart",
            "separate_badge": "Keep at least {h} h apart",
            "together_badge": "Often taken together",
            "source_label": "Source:",
            "sec_sources": "Reference sources",
            "sub_cta_t": "Stop keeping intervals in your head",
            "sub_cta_b": "Dose checks {name} against your schedule automatically and sends offline reminders without subscriptions. 14 days free, then a one-time purchase.",
            # Contact & Terms
            "disclaimer": "Medical disclaimer: Dose and this guide do not replace a doctor's or pharmacist's consultation. Dose is a personal tracking and organizational tool — not a medical device — and does not diagnose, treat, cure, or prevent any medical condition. Reference notes do not account for your individual dosages, pregnancy, age, or health conditions.",
            "footer_privacy": "Privacy Policy",
            "footer_terms": "Terms of Use",
            "footer_contact": "About & Contact",
            "footer_guide": "Guide",
            "footer_play": "Google Play",
            "footer_support": "Support",
            "footer_meta": f"Catalog reviewed {reviewed} · NIH ODS / MedlinePlus / NCCIH / FDA",
            "terms_title": "Terms of Use — Dose (getdoseapp.com)",
            "terms_desc": "Official Terms of Use for Dose (app.dose.reminder): offline architecture, 14-day trial, one-time purchase, refunds, and reference limitations.",
            "terms_h1": "Dose Terms of Use",
            "contact_lbl_terms": "Terms of Use",
            "contact_title": "About & Contact — Dose (getdoseapp.com)",
            "contact_desc": "Official organization website, business contact, user support, and privacy policy for Dose (app.dose.reminder).",
            "contact_h1": "About Dose & Organization Contacts",
            "contact_lead": "Official website of Dose (app.dose.reminder) — an independent Android software publisher in Ukraine focused on offline medication, vitamin, and supplement reminder tools.",
            "contact_org_kicker": "Publisher & Contacts",
            "contact_lbl_app": "Application",
            "contact_val_app": "Dose — Offline Pill & Supplement Reminder (Android, package app.dose.reminder)",
            "contact_lbl_site": "Official website",
            "contact_lbl_org_email": "Organization & business inquiries",
            "contact_lbl_sup_email": "User support (Google Play)",
            "contact_lbl_privacy": "Privacy Policy",
            "contact_lbl_country": "Country",
            "contact_val_country": "Ukraine (independent software publisher)",
            "contact_sources_kicker": "Data Policy & Sources",
            "contact_sources_body": f"The Google Play build of Dose does not declare the INTERNET permission; user data stays locally on the phone (Android Auto Backup may include it in the user's Google backup if enabled). The built-in compatibility catalog (reviewed {reviewed}) cites NIH ODS, MedlinePlus, NCCIH, and DailyMed/FDA (plus secondary herb/nutrient references LPI and MSKCC where no primary monograph exists).",
            "refund_kicker": "Purchases & Refunds (Google Play)",
            "refund_body": "The optional one-time Dose Pro unlock (no subscription) is processed and managed by Google Play. You can request a refund directly through the official Google Play refund workflow, or contact user support if you need help restoring a purchase.",
            "refund_link_label": "Request a refund on Google Play",
        },
        "uk": {
            "skip": "Перейти до основного вмісту",
            "brand_sub": "Вітаміни, добавки і ліки",
            "nav_how": "Як працює",
            "nav_dir": "Довідник",
            "nav_contact": "Контакти",
            "menu_label": "Відкрити меню",
            "theme_label": "Перемкнути тему оформлення",
            "lang_nav_label": "Мова",
            "phone_light": "Світла",
            "phone_dark": "Темна",
            "landing_title": "Dose — Офлайн-нагадування про вітаміни, добавки та ліки",
            "landing_desc": "Порядок у щоденних вітамінах, спортивних добавках і ліках — офлайн, без акаунтів і підписок. Вбудований довідник сумісності за джерелами NIH та FDA.",
            "hero_title": "Порядок у\u00a0вітамінах, добавках і\u00a0ліках.",
            "hero_title_accent": "Щодня й\u00a0офлайн.",
            "hero_lead": "Від щоденного вітаміну D, магнію та креатину до регулярних схем за призначенням лікаря. Нагадування без інтернету, перевірка сумісності за NIH і FDA та контроль запасів.",
            "cta_play": "Завантажити Dose в Google Play",
            "cta_coming": "Незабаром у Google Play",
            "cta_how": "Подивитися, як працює ↓",
            "hero_meta": f"Android · {APP_VERSION} · 14 днів безкоштовно, без підписки та реклами",
            "shot_today_alt": "Екран Прийоми у Dose із позначеними та запланованими нагадуваннями й лінією Зараз",
            "shot_schedule_alt": "Редактор розкладу Dose: щодня, дні тижня, цикл і тривалість курсу",
            "shot_stock_alt": "Екран обліку запасу Омега-3 у Dose із залишком днів і кнопкою Купив",
            "shot_substance_alt": "Картка речовини у довіднику Dose: опис, правила з інструкції та застереження",
            "shot_filter_alt": "Фільтри Препаратів у Dose за днем, часом доби, типом, малим запасом і курсами",
            "shot_stats_alt": "Екран Статистика за 30 днів у Dose із серією, відсотком виконання та графіком",
            "cue_1": "08:00 Метформін · прийнято",
            "cue_2": "13:00 Омега-3 · мало запасу · 5 дн",
            "cue_3": "Зараз 13:21",
            "rhythm_eyebrow": "Один застосунок",
            "rhythm_title": "Під ваш ритм",
            "rhythm_sub": "Зручний і спокійний інструмент для спортивних добавок, щоденних вітамінів і регулярного прийому ліків.",
            "rhythm_tabs": [
                {
                    "id": "sport",
                    "label": "Спорт і активність",
                    "badge": "Креатин · Бета-аланін · Магній · Омега-3 · Цинк",
                    "title": "Гнучкий графік і стабільна серія",
                    "bullets": [
                        "Налаштовуйте розклад за днями тижня, інтервалами або циклами під тренувальні дні",
                        "Відстежуйте серію днів поспіль і плавний 30-денний графік у Статистиці",
                        "Розводьте мінерали на кшталт заліза та цинку, коли інструкція радить паузу",
                        "Контролюйте залишок банок, щоб не згадувати про покупку в останній день",
                    ],
                    "shot": "schedule",
                },
                {
                    "id": "wellness",
                    "label": "Вітаміни та курси",
                    "badge": "Вітамін D3 · Залізо + Вітамін C · Колаген · Мелатонін",
                    "title": "Спокійна рутина та вчасні покупки",
                    "bullets": [
                        "Зрозуміла стрічка дня (ранок, день, вечір) із відміткою в один дотик",
                        "Ведіть курси за кількістю днів, датою завершення або числом прийомів",
                        "Отримуйте позначку «Мало запасу» за кілька днів до кінця упаковки",
                        "Оновлюйте залишок одним натисканням кнопки «Купив»",
                    ],
                    "shot": "detailstock",
                },
                {
                    "id": "meds",
                    "label": "Регулярні ліки",
                    "badge": "Левотироксин · Метформін · Препарати тиску",
                    "title": "Офлайн-нагадування та застереження",
                    "bullets": [
                        "Нагадування працюють без інтернету та відновлюються після перезавантаження телефона",
                        "Попереджає про відомі конфлікти ліків і добавок за джерелами NIH і FDA",
                        "Розбір пропусків за днями з переходом прямо до потрібної дати у «Прийомах»",
                        "Картки ліків містять загальні правила та застереження без рекомендацій щодо доз",
                    ],
                    "shot": "today",
                },
            ],
            "how_eyebrow": f"Усередині Dose {APP_VERSION}",
            "how_title": "Як працює Dose",
            "how_sub": "Чотири продумані екрани, які не відволікають, доки не настане час прийому.",
            "how_steps": [
                {
                    "id": "step-today",
                    "title": "Стрічка «Прийоми»",
                    "desc": "Увесь день перед очима: лінія «Зараз», згруповані прийоми та відмітка в один дотик.",
                    "shot": "today",
                },
                {
                    "id": "step-ref",
                    "title": "Довідник і сумісність",
                    "desc": "Правила з інструкцій і попередження про конфлікти добавок та ліків із посиланнями на NIH ODS, MedlinePlus, NCCIH та FDA.",
                    "shot": "substance",
                },
                {
                    "id": "step-meds",
                    "title": "Фільтри та запас",
                    "desc": "Фільтр за днем, часом доби, типом, малим запасом, курсами та прийомом за потреби.",
                    "shot": "medsfilter",
                },
                {
                    "id": "step-stats",
                    "title": "Статистика за 30 днів",
                    "desc": "Натискні плитки (серія, відсоток за 30 днів, пропуски) і плавний графік, що ведеться пальцем.",
                    "shot": "stats",
                },
            ],
            "trust_eyebrow": "Приватність і умови",
            "trust_title": "Приватно за задумом. Без підписок.",
            "trust1_t": "Офлайн, без акаунтів і реклами",
            "trust1_b": "Версія для Google Play не запитує дозвіл INTERNET. Дані зберігаються на телефоні без акаунтів і наших серверів. Android може зберегти їх у вашу резервну копію Google, якщо вона увімкнена.",
            "trust2_t": "14 днів безкоштовно, далі одна покупка",
            "trust2_b": "Без підписки, реклами та картки на старті. Через 14 днів без покупки для вже доданих препаратів назавжди й безкоштовно працюють нагадування, відмітки прийомів і пауза розкладів (а також резервна копія). Усе інше — нові препарати, зміна доз і графіків, статистика й історія, довідник у застосунку, облік запасу та власні звуки — відкривається однією покупкою.",
            "teaser_eyebrow": "Вбудований довідник",
            "teaser_title": "Що рознести в часі, а що — не поєднувати",
            "teaser_sub": "Популярні вітаміни, спортивні добавки та основні групи ліків із посиланнями на NIH ODS, MedlinePlus, NCCIH та інструкції FDA. Відкрийте приклад або перейдіть до пошуку.",
            "teaser_cta": "Відкрити довідник сумісності →",
            "faq_title": "Часті запитання",
            "faqs": [
                (
                    "Що буде після 14 днів пробного періоду?",
                    "Через 14 днів нагадування, відмітки прийомів і пауза розкладів для вже доданих препаратів працюють завжди й безкоштовно (резервна копія також доступна завжди). Усе інше — нові препарати та зміна доз і графіка, статистика за 30 днів та історія за місяцями, довідник у застосунку, облік запасу і власні звуки — відкривається назавжди однією покупкою.",
                ),
                (
                    "Чому в застосунку немає інтернету і як працює резервна копія?",
                    "Збірка для Google Play не має дозволу INTERNET, тож ваш розклад не передається на жодні наші сервери. Акаунтів і трекерів немає. Водночас Android може включити дані в вашу особисту резервну копію Google, якщо вона увімкнена в налаштуваннях телефона.",
                ),
                (
                    "Звідки беруться правила сумісності?",
                    "Кожна картка і правило посилаються на відкриті офіційні джерела: NIH ODS, MedlinePlus, NCCIH і DailyMed/FDA (та вторинні LPI і MSKCC для окремих трав і нутрієнтів). Довідник не гарантує безпеки й не замінює консультацію лікаря.",
                ),
            ],
            "final_title": "Спробуйте Dose 14 днів безкоштовно",
            "final_sub": "Без акаунта, без підписки, без реклами. Спокійні офлайн-нагадування та перевірені джерела.",
            # Guide page
            "guide_title": "Довідник сумісності вітамінів, БАДів і ліків — Dose",
            "guide_desc": "Зручний пошук по вітамінах, спортивних добавках і групах ліків із правилами сумісності за джерелами NIH ODS, MedlinePlus, NCCIH та FDA.",
            "guide_h1": "Довідник добавок і ліків",
            "guide_sub": "Вітаміни, спортивні добавки та основні групи ліків із правилами сумісності за посиланнями на NIH ODS, MedlinePlus, NCCIH та інструкції FDA.",
            "search_label": "Пошук речовин за назвою або брендом",
            "search_ph": "Пошук: Залізо, Креатин, Сорбіфер, Еутирокс...",
            "filter_all": "Усі",
            "filter_supp": "Добавки",
            "filter_drug": "Групи ліків",
            "shown_label": "Показано:",
            "sort_label": "Сортування:",
            "sort_alpha": "За алфавітом",
            "sort_rules": "За кількістю правил",
            "empty_search": "Нічого не знайдено. Спробуйте іншу назву або скиньте фільтр.",
            "kind_supp": "Добавка",
            "kind_drug": "Група ліків",
            # Substance page
            "crumb_home": "Головна",
            "crumb_guide": "Довідник",
            "sub_title": "{name}: опис, застереження та сумісність — Довідник Dose",
            "reviewed_label": f"Каталог звірено: {reviewed}",
            "aliases_summary": "Також шукають як ({n})",
            "sec_about": "Що це",
            "sec_intake": "Правила з інструкції",
            "sec_cautions": "Застереження",
            "drug_no_dose": "Для груп ліків наводяться лише загальні правила прийому та застереження з офіційних інструкцій — без рекомендацій щодо доз. Дотримуйтеся призначення лікаря.",
            "sec_rules": "Сумісність і взаємодії",
            "rule_filter_all": "Усі ({n})",
            "rule_filter_avoid": "Не поєднувати ({n})",
            "rule_filter_separate": "Рознести в часі ({n})",
            "rule_filter_together": "Часто разом ({n})",
            "no_rules_note": f"У поточній версії довідника Dose (звірено {reviewed}) для цієї речовини не знайдено відомих парних взаємодій. Це не гарантує безпеки — проконсультуйтеся з лікарем або фармацевтом.",
            "avoid_badge": "Не поєднувати без лікаря",
            "separate_summary": "{n} · Рознести в часі",
            "separate_badge": "Рознести щонайменше на {h} год",
            "together_badge": "Часто приймають разом",
            "source_label": "Джерело:",
            "sec_sources": "Джерела",
            "sub_cta_t": "Не тримайте інтервали в голові",
            "sub_cta_b": "Dose автоматично перевірить «{name}» у вашому розкладі й нагадає вчасно без інтернету та підписок. 14 днів безкоштовно, далі одна покупка назавжди.",
            # Contact & Terms
            "disclaimer": "Медичний дисклеймер: довідник і застосунок Dose не замінюють консультацію лікаря або фармацевта. Dose призначений лише для особистого обліку та нагадувань, не є медичним виробом і не діагностує, не лікує, не виліковує та не запобігає жодним захворюванням. Довідка не враховує ваші індивідуальні дозування, вагітність, вік і супутні діагнози.",
            "footer_privacy": "Політика конфіденційності",
            "footer_terms": "Умови використання",
            "footer_contact": "Про нас і контакти",
            "footer_guide": "Довідник",
            "footer_play": "Google Play",
            "footer_support": "Підтримка",
            "footer_meta": f"Каталог звірено {reviewed} · NIH ODS / MedlinePlus / NCCIH / FDA",
            "terms_title": "Умови використання — Dose (getdoseapp.com)",
            "terms_desc": "Офіційні Умови використання застосунку Dose (app.dose.reminder): офлайн-робота, 14-денний пробний період, разова покупка, повернення коштів і обмеження довідника.",
            "terms_h1": "Умови використання Dose",
            "contact_lbl_terms": "Умови використання",
            "contact_title": "Про нас і контакти організації — Dose (getdoseapp.com)",
            "contact_desc": "Офіційний сайт організації, ділові контакти, підтримка користувачів і політика конфіденційності застосунку Dose (app.dose.reminder).",
            "contact_h1": "Про Dose та контакти організації",
            "contact_lead": "Офіційний сайт застосунку Dose (app.dose.reminder) — незалежного розробника ПЗ в Україні, що створює офлайн-інструменти для обліку прийому ліків, вітамінів і БАДів.",
            "contact_org_kicker": "Видавець і контакти",
            "contact_lbl_app": "Застосунок",
            "contact_val_app": "Dose — офлайн-нагадування про ліки та БАДи (Android, пакет app.dose.reminder)",
            "contact_lbl_site": "Офіційний сайт",
            "contact_lbl_org_email": "Контакти організації та ділові запити",
            "contact_lbl_sup_email": "Підтримка користувачів (Google Play)",
            "contact_lbl_privacy": "Політика конфіденційності",
            "contact_lbl_country": "Країна",
            "contact_val_country": "Україна (незалежний видавець ПЗ)",
            "contact_sources_kicker": "Приватність і джерела довідника",
            "contact_sources_body": f"Збірка Dose для Google Play не запитує дозвіл INTERNET; дані зберігаються на телефоні користувача без наших серверів (Android може зберегти їх у вашу резервну копію Google, якщо вона увімкнена). Вбудований довідник сумісності (звірено {reviewed}) посилається на NIH ODS, MedlinePlus, NCCIH і DailyMed/FDA (та вторинні джерела LPI й MSKCC для окремих трав і нутрієнтів).",
            "refund_kicker": "Покупки й повернення коштів (Google Play Refund)",
            "refund_body": "Разова покупка повної версії Dose Pro (без підписки) обробляється платформою Google Play. Повернення коштів можна оформити безпосередньо через офіційну форму Google Play, а з питань відновлення покупки звертайтеся в підтримку.",
            "refund_link_label": "Оформити повернення в Google Play",
        },
        "ru": {
            "skip": "Перейти к основному содержимому",
            "brand_sub": "Витамины, добавки и лекарства",
            "nav_how": "Как работает",
            "nav_dir": "Справочник",
            "nav_contact": "Контакты",
            "menu_label": "Открыть меню",
            "theme_label": "Переключить тему оформления",
            "lang_nav_label": "Язык",
            "phone_light": "Светлая",
            "phone_dark": "Тёмная",
            "landing_title": "Dose — Офлайн-напоминания о витаминах, добавках и лекарствах",
            "landing_desc": "Порядок в ежедневных витаминах, спортивных добавках и лекарствах — офлайн, без аккаунтов и подписок. Встроенный справочник совместимости по источникам NIH и FDA.",
            "hero_title": "Порядок в\u00a0витаминах, добавках и\u00a0лекарствах.",
            "hero_title_accent": "Каждый день и\u00a0офлайн.",
            "hero_lead": "От ежедневного витамина D, магния и креатина до регулярных схем по назначению врача. Напоминания без интернета, проверка совместимости по NIH и FDA и контроль запасов.",
            "cta_play": "Скачать Dose в Google Play",
            "cta_coming": "Скоро в Google Play",
            "cta_how": "Посмотреть, как работает ↓",
            "hero_meta": f"Android · {APP_VERSION} · 14 дней бесплатно, без подписки и рекламы",
            "shot_today_alt": "Экран Приёмы в Dose с отмеченными и запланированными напоминаниями и линией Сейчас",
            "shot_schedule_alt": "Редактор расписания Dose: каждый день, дни недели, цикл и длительность курса",
            "shot_stock_alt": "Экран учёта запаса Омега-3 в Dose с остатком дней и кнопкой Купил",
            "shot_substance_alt": "Карточка вещества в справочнике Dose: описание, правила из инструкции и предостережения",
            "shot_filter_alt": "Фильтры Препаратов в Dose по дню, времени суток, типу, малому запасу и курсам",
            "shot_stats_alt": "Экран Статистика за 30 дней в Dose с серией, процентом выполнения и графиком",
            "cue_1": "08:00 Метформин · принято",
            "cue_2": "13:00 Омега-3 · мало запаса · 5 дн",
            "cue_3": "Сейчас 13:21",
            "rhythm_eyebrow": "Одно приложение",
            "rhythm_title": "Под ваш ритм",
            "rhythm_sub": "Спокойный и понятный инструмент для спортивных добавок, ежедневных витаминов и регулярного приёма лекарств.",
            "rhythm_tabs": [
                {
                    "id": "sport",
                    "label": "Спорт и активность",
                    "badge": "Креатин · Бета-аланин · Магний · Омега-3 · Цинк",
                    "title": "Гибкое расписание и стабильная серия",
                    "bullets": [
                        "Настраивайте график по дням недели, интервалам или циклам под тренировочные дни",
                        "Отслеживайте серию дней подряд и плавный 30-дневный график в Статистике",
                        "Разносите минералы вроде железа и цинка, когда инструкция советует интервал",
                        "Контролируйте остаток банок, чтобы докупить заранее",
                    ],
                    "shot": "schedule",
                },
                {
                    "id": "wellness",
                    "label": "Витамины и курсы",
                    "badge": "Витамин D3 · Железо + Витамин C · Коллаген · Мелатонин",
                    "title": "Спокойная рутина и контроль запаса",
                    "bullets": [
                        "Простая лента дня (утро, день, вечер) с отметкой в одно нажатие",
                        "Ведите курсы по количеству дней, дате окончания или числу приёмов",
                        "Получайте отметку «Мало запаса» за несколько дней до конца упаковки",
                        "Обновляйте остаток в одно нажатие кнопкой «Купил»",
                    ],
                    "shot": "detailstock",
                },
                {
                    "id": "meds",
                    "label": "Регулярные лекарства",
                    "badge": "Левотироксин · Метформин · Препараты давления",
                    "title": "Офлайн-напоминания и предупреждения",
                    "bullets": [
                        "Напоминания работают без интернета и восстанавливаются после перезагрузки телефона",
                        "Предупреждает об известных конфликтах лекарств и добавок по NIH и FDA",
                        "Разбор пропусков по дням с переходом прямо к нужной дате в «Приёмах»",
                        "Карточки лекарств содержат общие правила и предостережения без доз",
                    ],
                    "shot": "today",
                },
            ],
            "how_eyebrow": f"Внутри Dose {APP_VERSION}",
            "how_title": "Как работает Dose",
            "how_sub": "Четыре продуманных экрана, которые не мешают, пока не настанет время приёма.",
            "how_steps": [
                {
                    "id": "step-today",
                    "title": "Лента «Приёмы»",
                    "desc": "Весь день на одном экране: линия «Сейчас», сгруппированные приёмы и отметка в одно нажатие.",
                    "shot": "today",
                },
                {
                    "id": "step-ref",
                    "title": "Справочник и совместимость",
                    "desc": "Правила из инструкций и предупреждения о конфликтах добавок и лекарств со ссылками на NIH ODS, MedlinePlus, NCCIH и инструкции FDA.",
                    "shot": "substance",
                },
                {
                    "id": "step-meds",
                    "title": "Фильтры и запас",
                    "desc": "Фильтр по дню, времени суток, типу, малому запасу, курсам и приёму по необходимости.",
                    "shot": "medsfilter",
                },
                {
                    "id": "step-stats",
                    "title": "Статистика за 30 дней",
                    "desc": "Нажимаемые плитки (серия, процент за 30 дней, пропуски) и плавный график, который ведётся пальцем.",
                    "shot": "stats",
                },
            ],
            "trust_eyebrow": "Приватность и условия",
            "trust_title": "Приватно по замыслу. Без подписок.",
            "trust1_t": "Офлайн, без аккаунтов и рекламы",
            "trust1_b": "Сборка для Google Play не запрашивает разрешение INTERNET. Данные хранятся на телефоне без аккаунтов и наших серверов. Android может сохранить их в вашу резервную копию Google, если она включена.",
            "trust2_t": "14 дней бесплатно, затем одна покупка",
            "trust2_b": "Без подписки, рекламы и карты на старте. Через 14 дней без покупки для уже добавленных препаратов навсегда и бесплатно работают напоминания, отметки приёмов и пауза расписаний (а также резервная копия). Всё остальное — новые препараты, изменение доз и графиков, статистика и история, справочник в приложении, учёт запаса и свои звуки — открывается одной покупкой.",
            "teaser_eyebrow": "Встроенный справочник",
            "teaser_title": "Что разнести по времени, а что — не сочетать",
            "teaser_sub": "Популярные витамины, спортивные добавки и основные группы лекарств со ссылками на NIH ODS, MedlinePlus, NCCIH и инструкции FDA. Откройте пример или перейдите к поиску.",
            "teaser_cta": "Открыть справочник совместимости →",
            "faq_title": "Частые вопросы",
            "faqs": [
                (
                    "Что будет после 14 дней пробного периода?",
                    "Через 14 дней напоминания, отметки приёмов и пауза расписаний для уже добавленных препаратов работают всегда и бесплатно (резервная копия тоже доступна всегда). Всё остальное — новые препараты и изменение доз и графика, статистика за 30 дней и история по месяцам, справочник в приложении, учёт запаса и свои звуки — открывается навсегда одной покупкой.",
                ),
                (
                    "Почему в приложении нет интернета и как работает резервная копия?",
                    "Сборка для Google Play не запрашивает разрешение INTERNET, поэтому ваше расписание не уходит на наши серверы. Аккаунтов и трекеров нет. При этом Android может включить данные в вашу личную резервную копию Google, если она включена в настройках телефона.",
                ),
                (
                    "Откуда берутся правила совместимости?",
                    "Каждая карточка и правило ссылаются на открытые официальные источники: NIH ODS, MedlinePlus, NCCIH и DailyMed/FDA (а также вторичные LPI и MSKCC для отдельных трав и нутриентов). Справочник не гарантирует безопасности и не заменяет врача.",
                ),
            ],
            "final_title": "Попробуйте Dose 14 дней бесплатно",
            "final_sub": "Без аккаунта, без подписки, без рекламы. Спокойные офлайн-напоминания и проверенные источники.",
            # Guide page
            "guide_title": "Справочник совместимости витаминов, БАДов и лекарств — Dose",
            "guide_desc": "Поиск по витаминам, спортивным добавкам и группам лекарств с правилами совместимости по источникам NIH ODS, MedlinePlus, NCCIH и FDA.",
            "guide_h1": "Справочник добавок и лекарств",
            "guide_sub": "Витамины, спортивные добавки и основные группы лекарств с правилами совместимости со ссылками на NIH ODS, MedlinePlus, NCCIH и инструкции FDA.",
            "search_label": "Поиск веществ по названию или бренду",
            "search_ph": "Поиск: Железо, Креатин, Сорбифер, Эутирокс...",
            "filter_all": "Все",
            "filter_supp": "Добавки",
            "filter_drug": "Группы лекарств",
            "shown_label": "Показано:",
            "sort_label": "Сортировка:",
            "sort_alpha": "По алфавиту",
            "sort_rules": "По числу правил",
            "empty_search": "Ничего не найдено. Попробуйте другое название или сбросьте фильтр.",
            "kind_supp": "Добавка",
            "kind_drug": "Группа лекарств",
            # Substance page
            "crumb_home": "Главная",
            "crumb_guide": "Справочник",
            "sub_title": "{name}: описание, предостережения и совместимость — Справочник Dose",
            "reviewed_label": f"Каталог сверен: {reviewed}",
            "aliases_summary": "Также ищут как ({n})",
            "sec_about": "Что это",
            "sec_intake": "Правила из инструкции",
            "sec_cautions": "Предостережения",
            "drug_no_dose": "Для групп лекарств приводятся общие правила приёма и предостережения из официальных инструкций — без рекомендаций по дозам. Следуйте назначению врача.",
            "sec_rules": "Совместимость и взаимодействия",
            "rule_filter_all": "Все ({n})",
            "rule_filter_avoid": "Не сочетать ({n})",
            "rule_filter_separate": "Разнести по времени ({n})",
            "rule_filter_together": "Часто вместе ({n})",
            "no_rules_note": f"В текущей версии справочника Dose (сверено {reviewed}) для этого вещества не найдено известных парных взаимодействий. Это не гарантирует безопасности — проконсультируйтесь с врачом или фармацевтом.",
            "avoid_badge": "Не сочетать без врача",
            "separate_summary": "{n} · Разнести по времени",
            "separate_badge": "Разнести минимум на {h} ч",
            "together_badge": "Часто принимают вместе",
            "source_label": "Источник:",
            "sec_sources": "Источники",
            "sub_cta_t": "Не держите интервалы в голове",
            "sub_cta_b": "Dose сам предупредит о конфликте «{name}» при настройке расписания и напомнит вовремя без интернета и подписок. 14 дней бесплатно, затем одна покупка навсегда.",
            # Contact & Terms
            "disclaimer": "Медицинский дисклеймер: справочник и приложение Dose не заменяют консультацию врача или фармацевта. Dose предназначено для личного учёта и напоминаний, не является медицинским изделием и не диагностирует, не лечит, не излечивает и не предотвращает какие-либо заболевания. Справка не учитывает ваши индивидуальные дозировки, беременность, возраст и диагнозы.",
            "footer_privacy": "Политика конфиденциальности",
            "footer_terms": "Условия использования",
            "footer_contact": "О нас и контакты",
            "footer_guide": "Справочник",
            "footer_play": "Google Play",
            "footer_support": "Поддержка",
            "footer_meta": f"Каталог сверен {reviewed} · NIH ODS / MedlinePlus / NCCIH / FDA",
            "terms_title": "Условия использования — Dose (getdoseapp.com)",
            "terms_desc": "Официальные Условия использования приложения Dose (app.dose.reminder): офлайн-архитектура, 14-дневный пробный период, разовая покупка, возврат средств и ограничения справочника.",
            "terms_h1": "Условия использования Dose",
            "contact_lbl_terms": "Условия использования",
            "contact_title": "О нас и контакты организации — Dose (getdoseapp.com)",
            "contact_desc": "Официальный сайт организации, деловые контакты, поддержка пользователей и политика конфиденциальности приложения Dose (app.dose.reminder).",
            "contact_h1": "О Dose и контакты организации",
            "contact_lead": "Официальный сайт приложения Dose (app.dose.reminder) — независимого разработчика ПО в Украине, создающего офлайн-инструменты для учёта приёма лекарств, витаминов и БАДов.",
            "contact_org_kicker": "Издатель и контакты",
            "contact_lbl_app": "Приложение",
            "contact_val_app": "Dose — офлайн-напоминания о лекарствах и БАДах (Android, пакет app.dose.reminder)",
            "contact_lbl_site": "Официальный сайт",
            "contact_lbl_org_email": "Контакты организации и деловые запросы",
            "contact_lbl_sup_email": "Поддержка пользователей (Google Play)",
            "contact_lbl_privacy": "Политика конфиденциальности",
            "contact_lbl_country": "Страна",
            "contact_val_country": "Украина (независимый издатель ПО)",
            "contact_sources_kicker": "Приватность и источники справочника",
            "contact_sources_body": f"Сборка Dose для Google Play не запрашивает разрешение INTERNET; данные хранятся на телефоне без наших серверов (Android может сохранить их в вашу резервную копию Google, если она включена). Встроенный справочник совместимости (сверен {reviewed}) ссылается на NIH ODS, MedlinePlus, NCCIH и DailyMed/FDA (а также вторичные источники LPI и MSKCC для отдельных трав и нутриентов).",
            "refund_kicker": "Покупки и возврат средств (Google Play Refund)",
            "refund_body": "Разовая покупка полной версии Dose Pro (без подписки) обрабатывается платформой Google Play. Запросить возврат средств можно напрямую через официальную форму Google Play, а по вопросам восстановления покупки пишите в поддержку.",
            "refund_link_label": "Запросить возврат в Google Play",
        },
        "es": {
            "skip": "Ir al contenido principal",
            "brand_sub": "Vitaminas, suplementos y fármacos",
            "nav_how": "Cómo funciona",
            "nav_dir": "Guía",
            "nav_contact": "Contacto",
            "menu_label": "Abrir menú",
            "theme_label": "Cambiar tema de color",
            "lang_nav_label": "Idioma",
            "phone_light": "Claro",
            "phone_dark": "Oscuro",
            "landing_title": "Dose — Recordatorio offline de vitaminas, suplementos y medicamentos",
            "landing_desc": "Organiza vitaminas diarias, suplementos deportivos y medicamentos sin conexión, sin cuentas ni suscripciones. Guía de compatibilidad basada en fuentes NIH y FDA.",
            "hero_title": "Orden en\u00a0tus vitaminas, suplementos y\u00a0fármacos.",
            "hero_title_accent": "Cada día y\u00a0sin\u00a0conexión.",
            "hero_lead": "Desde vitamina D, magnesio y creatina hasta tratamientos regulares. Recordatorios offline, avisos de compatibilidad NIH y FDA y control de stock — sin cuentas ni suscripciones.",
            "cta_play": "Descargar Dose en Google Play",
            "cta_coming": "Próximamente en Google Play",
            "cta_how": "Ver cómo funciona ↓",
            "hero_meta": f"Android · {APP_VERSION} · 14 días gratis, sin suscripción ni anuncios",
            "shot_today_alt": "Pantalla Tomas de Dose con recordatorios completados, pendientes y línea Ahora",
            "shot_schedule_alt": "Editor de horarios de Dose con opciones diarias, por días de la semana, ciclo y duración",
            "shot_stock_alt": "Pantalla de stock de Omega-3 en Dose con días restantes y botón Comprado",
            "shot_substance_alt": "Ficha de referencia en Dose con descripción, indicaciones del prospecto y precauciones",
            "shot_filter_alt": "Filtros de Medicamentos en Dose por día, momento, tipo, stock bajo y cursos",
            "shot_stats_alt": "Pantalla de Estadísticas de 30 días en Dose con racha, cumplimiento y gráfico suave",
            "cue_1": "08:00 Metformina · tomada",
            "cue_2": "13:00 Omega-3 · stock bajo · 5 d",
            "cue_3": "Ahora 13:21",
            "rhythm_eyebrow": "Una sola app",
            "rhythm_title": "Adaptado a tu ritmo",
            "rhythm_sub": "Una herramienta tranquila tanto para suplementos deportivos y vitaminas diarias como para medicación regular.",
            "rhythm_tabs": [
                {
                    "id": "sport",
                    "label": "Deporte y actividad",
                    "badge": "Creatina · Beta-alanina · Magnesio · Omega-3 · Zinc",
                    "title": "Horarios flexibles y constancia diaria",
                    "bullets": [
                        "Configura tomas por días de la semana, intervalos o ciclos según tus entrenamientos",
                        "Sigue tu racha y la tendencia suave de 30 días sin distracciones",
                        "Separa minerales como hierro y zinc cuando las guías recomiendan espacio",
                        "Controla el stock de tus envases para reponer antes de agotarlos",
                    ],
                    "shot": "schedule",
                },
                {
                    "id": "wellness",
                    "label": "Vitaminas y cursos",
                    "badge": "Vitamina D3 · Hierro + Vitamina C · Colágeno · Melatonina",
                    "title": "Rutina clara y reposición a tiempo",
                    "bullets": [
                        "Línea de tiempo sencilla (mañana, tarde, noche) con registro en un toque",
                        "Gestiona cursos por días, fecha límite o número de tomas",
                        "Recibe el aviso de stock bajo días antes de que se termine el envase",
                        "Actualiza el inventario en un toque con el botón «Comprado»",
                    ],
                    "shot": "detailstock",
                },
                {
                    "id": "meds",
                    "label": "Medicación regular",
                    "badge": "Levotiroxina · Metformina · Tensión arterial",
                    "title": "Recordatorios offline y avisos con fuente",
                    "bullets": [
                        "Los recordatorios funcionan sin internet y se restauran tras reiniciar el móvil",
                        "Avisa de posibles conflictos entre fármacos y suplementos (NIH y FDA)",
                        "Revisa omisiones por día y abre esa fecha directamente en «Tomas»",
                        "Las fichas de fármacos ofrecen pautas generales sin recomendaciones de dosis",
                    ],
                    "shot": "today",
                },
            ],
            "how_eyebrow": f"Dentro de Dose {APP_VERSION}",
            "how_title": "Cómo funciona Dose",
            "how_sub": "Cuatro pantallas claras diseñadas para no molestar hasta que toque tu toma.",
            "how_steps": [
                {
                    "id": "step-today",
                    "title": "Línea «Tomas»",
                    "desc": "Todo tu día de un vistazo con la línea «Ahora», horas agrupadas y registro en un toque.",
                    "shot": "today",
                },
                {
                    "id": "step-ref",
                    "title": "Guía y compatibilidad",
                    "desc": "Indicaciones del prospecto y avisos de compatibilidad para suplementos y medicamentos con fuentes NIH ODS, MedlinePlus, NCCIH y FDA.",
                    "shot": "substance",
                },
                {
                    "id": "step-meds",
                    "title": "Filtros y stock",
                    "desc": "Filtra por día, hora del día, tipo, stock bajo, a demanda o cursos activos.",
                    "shot": "medsfilter",
                },
                {
                    "id": "step-stats",
                    "title": "Estadísticas de 30 días",
                    "desc": "Tarjetas interactivas (racha, porcentaje en 30 días, omisiones) y gráfico suave por día.",
                    "shot": "stats",
                },
            ],
            "trust_eyebrow": "Privacidad y condiciones",
            "trust_title": "Privacidad real. Sin suscripciones.",
            "trust1_t": "Sin conexión, sin cuentas ni anuncios",
            "trust1_b": "La versión de Google Play no solicita permiso de INTERNET. Tus datos se guardan en tu teléfono sin cuentas ni servidores nuestros. Android puede incluirlos en tu copia de seguridad de Google si la tienes activada.",
            "trust2_t": "14 días gratis, luego un pago único",
            "trust2_b": "Sin suscripciones, anuncios ni tarjeta al empezar. Tras 14 días sin comprar, siguen funcionando siempre gratis los recordatorios, el registro de tomas y pausar horarios de los productos ya añadidos (además de copias de seguridad). Todo lo demás — añadir productos, editar dosis y horarios, estadísticas e historial, guía en la app, stock y sonidos propios — se desbloquea con un solo pago.",
            "teaser_eyebrow": "Guía integrada",
            "teaser_title": "Qué separar en el tiempo y qué no combinar",
            "teaser_sub": "Vitaminas populares, suplementos deportivos y principales grupos de medicamentos con fuentes NIH ODS, MedlinePlus, NCCIH y FDA. Abre un ejemplo o busca en la guía.",
            "teaser_cta": "Abrir guía de compatibilidad →",
            "faq_title": "Preguntas frecuentes",
            "faqs": [
                (
                    "¿Qué pasa después de los 14 días de prueba?",
                    "Tras 14 días, los recordatorios, el registro de tomas y pausar horarios de los productos ya añadidos siguen funcionando siempre gratis (y siempre puedes guardar copias de seguridad). Todo lo demás — añadir productos nuevos, cambiar dosis y horarios, estadísticas de 30 días e historial mensual, la guía en la app, alertas de stock y sonidos propios — se desbloquea para siempre con un solo pago.",
                ),
                (
                    "¿Por qué no usa internet y cómo funciona la copia de seguridad?",
                    "La compilación de Google Play omite el permiso INTERNET para que tus datos no salgan hacia nuestros servidores. No hay cuentas ni rastreadores. Android Auto Backup puede guardar los datos en tu copia personal de Google si la mantienes activa.",
                ),
                (
                    "¿De dónde proceden las reglas de compatibilidad?",
                    "Cada ficha y regla cita fuentes oficiales abiertas: NIH ODS, MedlinePlus, NCCIH y DailyMed/FDA (además de LPI y MSKCC para hierbas y nutrientes sin monografía primaria). La guía no garantiza seguridad ni sustituye al médico.",
                ),
            ],
            "final_title": "Prueba Dose gratis durante 14 días",
            "final_sub": "Sin cuenta, sin suscripción, sin anuncios. Recordatorios offline claros y fuentes verificadas.",
            # Guide page
            "guide_title": "Guía de compatibilidad de suplementos y medicamentos — Dose",
            "guide_desc": "Directorio con búsqueda de vitaminas, suplementos y grupos de medicamentos con reglas basadas en NIH ODS, MedlinePlus, NCCIH y FDA.",
            "guide_h1": "Guía de suplementos y medicamentos",
            "guide_sub": "Vitaminas, suplementos deportivos y principales grupos de medicamentos con reglas de compatibilidad basadas en NIH ODS, MedlinePlus, NCCIH y FDA.",
            "search_label": "Buscar sustancias por nombre o marca",
            "search_ph": "Buscar: Hierro, Creatina, Euthyrox, Magnesio...",
            "filter_all": "Todas",
            "filter_supp": "Suplementos",
            "filter_drug": "Medicamentos",
            "shown_label": "Mostrando:",
            "sort_label": "Ordenar:",
            "sort_alpha": "A–Z",
            "sort_rules": "Más reglas",
            "empty_search": "No hay coincidencias. Prueba con otro nombre o limpia el filtro.",
            "kind_supp": "Suplemento",
            "kind_drug": "Grupo de fármacos",
            # Substance page
            "crumb_home": "Inicio",
            "crumb_guide": "Guía",
            "sub_title": "{name}: descripción, precauciones y compatibilidad — Guía Dose",
            "reviewed_label": f"Catálogo revisado: {reviewed}",
            "aliases_summary": "También buscado como ({n})",
            "sec_about": "Qué es",
            "sec_intake": "Indicaciones del prospecto",
            "sec_cautions": "Precauciones",
            "drug_no_dose": "Las fichas de grupos de medicamentos ofrecen pautas generales y precauciones de fuentes oficiales, sin recomendaciones de dosis. Sigue siempre la pauta de tu médico.",
            "sec_rules": "Compatibilidad e interacciones",
            "rule_filter_all": "Todas ({n})",
            "rule_filter_avoid": "No combinar ({n})",
            "rule_filter_separate": "Separar ({n})",
            "rule_filter_together": "Suelen ir juntos ({n})",
            "no_rules_note": f"No se han encontrado interacciones de pares conocidas para esta ficha en el catálogo de referencia actual de Dose (revisado {reviewed}). Esto no garantiza seguridad — consulta siempre con tu médico o farmacéutico.",
            "avoid_badge": "No combinar sin médico",
            "separate_summary": "{n} · Separar en el tiempo",
            "separate_badge": "Separar al menos {h} h",
            "together_badge": "Se suelen tomar juntos",
            "source_label": "Fuente:",
            "sec_sources": "Fuentes de referencia",
            "sub_cta_t": "Deja de memorizar intervalos",
            "sub_cta_b": "Dose comprueba {name} en tu horario automáticamente y avisa sin conexión ni suscripciones. 14 días gratis y luego un solo pago para siempre.",
            # Contact & Terms
            "disclaimer": "Aviso médico: Dose y esta guía no sustituyen la consulta médica ni farmacéutica. Dose es una herramienta personal de organización y recordatorio, no es un dispositivo médico y no diagnostica, trata, cura ni previene ninguna enfermedad. La referencia no tiene en cuenta tus dosis individuales, embarazo, edad ni diagnósticos.",
            "footer_privacy": "Política de privacidad",
            "footer_terms": "Términos de uso",
            "footer_contact": "Contacto y organización",
            "footer_guide": "Guía",
            "footer_play": "Google Play",
            "footer_support": "Soporte",
            "footer_meta": f"Catálogo revisado {reviewed} · NIH ODS / MedlinePlus / NCCIH / FDA",
            "terms_title": "Términos de uso — Dose (getdoseapp.com)",
            "terms_desc": "Términos de uso oficiales de Dose (app.dose.reminder): arquitectura offline, prueba de 14 días, pago único, reembolsos y limitaciones de la guía.",
            "terms_h1": "Términos de uso de Dose",
            "contact_lbl_terms": "Términos de uso",
            "contact_title": "Contacto y organización — Dose (getdoseapp.com)",
            "contact_desc": "Sitio web oficial de la organización, contacto profesional, soporte de usuarios y política de privacidad de Dose (app.dose.reminder).",
            "contact_h1": "Sobre Dose y contacto de la organización",
            "contact_lead": "Sitio web oficial de Dose (app.dose.reminder), editor independiente de software en Ucrania dedicado a herramientas offline para organizar tomas de medicamentos, vitaminas y suplementos.",
            "contact_org_kicker": "Editor y contactos",
            "contact_lbl_app": "Aplicación",
            "contact_val_app": "Dose — Recordatorio offline de pastillas y suplementos (Android, paquete app.dose.reminder)",
            "contact_lbl_site": "Sitio web oficial",
            "contact_lbl_org_email": "Contacto de la organización y asuntos comerciales",
            "contact_lbl_sup_email": "Soporte de usuarios (Google Play)",
            "contact_lbl_privacy": "Política de privacidad",
            "contact_lbl_country": "País",
            "contact_val_country": "Ucrania (editor independiente de software)",
            "contact_sources_kicker": "Privacidad y fuentes del catálogo",
            "contact_sources_body": f"La versión de Google Play de Dose no solicita permiso de INTERNET; los datos permanecen en el teléfono sin servidores nuestros (Android puede incluirlos en tu copia de Google si está activada). El catálogo integrado de compatibilidad (revisado {reviewed}) cita NIH ODS, MedlinePlus, NCCIH y DailyMed/FDA (además de fuentes secundarias LPI y MSKCC para hierbas y nutrientes sin monografía primaria).",
            "refund_kicker": "Compras y reembolsos (Google Play)",
            "refund_body": "El pago único de Dose Pro (sin suscripción) se gestiona mediante Google Play. Puedes solicitar un reembolso directamente a través del formulario oficial de Google Play o escribir a soporte si necesitas ayuda para restaurar tu compra.",
            "refund_link_label": "Solicitar reembolso en Google Play",
        },
    }


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def truncate_meta(text: str, max_len: int = 158) -> str:
    clean = " ".join(text.split())
    if len(clean) <= max_len:
        return clean
    cut = clean[: max_len - 1].rsplit(" ", 1)[0]
    return cut.rstrip(",.;:") + "…"


def play_url(lang: str, page_type: str) -> str:
    return (
        f"{PLAY_BASE}&referrer="
        f"utm_source%3Dweb_guide%26utm_medium%3Dseo%26utm_campaign%3D{lang}_{page_type}"
    )


def render_play_cta(lang: str, t: dict[str, Any], page_type: str) -> str:
    if PLAY_LIVE:
        return (
            f'<a class="btn btn-primary" href="{esc(play_url(lang, page_type))}" target="_blank" rel="noopener noreferrer">'
            f'{SVG_ICONS["play"]}<span>{esc(t["cta_play"])}</span>'
            f'</a>'
        )
    return (
        f'<span class="btn btn-coming" role="status">'
        f'{SVG_ICONS["play"]}<span>{esc(t["cta_coming"])}</span>'
        f'</span>'
    )


def hreflang_links(rel_path_by_lang: dict[str, str]) -> str:
    lines = [
        f'  <link rel="alternate" hreflang="{lg}" href="{esc(BASE_URL + "/" + rel_path_by_lang[lg])}" />'
        for lg in LANGS
    ]
    lines.append(
        f'  <link rel="alternate" hreflang="x-default" href="{esc(BASE_URL + "/" + rel_path_by_lang["en"])}" />'
    )
    return "\n".join(lines)


def render_phone_frame(
    asset_prefix: str,
    lang: str,
    shot: str,
    alt: str,
    *,
    eager: bool = False,
    frame_id: str = "",
) -> str:
    id_attr = f' id="{frame_id}"' if frame_id else ""
    load_light = 'fetchpriority="high"' if eager else 'loading="lazy"'
    return (
        f'<div{id_attr} class="phone-frame">'
        f'<div class="phone-screen">'
        f'<img class="shot-light" src="{asset_prefix}shots/{lang}-{shot}-light.webp" alt="{esc(alt)}" width="480" height="1013" {load_light} />'
        f'<img class="shot-dark" src="{asset_prefix}shots/{lang}-{shot}-dark.webp" alt="{esc(alt)}" width="480" height="1013" loading="lazy" />'
        f'</div></div>'
    )


def render_phone_deck(
    asset_prefix: str,
    lang: str,
    slides: list[tuple[str, str, str]],
    *,
    eager_first: bool = False,
    frame_id: str = "",
    deck_name: str = "",
    with_glint: bool = False,
) -> str:
    id_attr = f' id="{frame_id}"' if frame_id else ""
    deck_attr = f' data-phone-deck="{esc(deck_name)}"' if deck_name else ""
    slide_html = []
    for i, (slide_id, shot, alt) in enumerate(slides):
        cls = "phone-slide is-active" if i == 0 else "phone-slide"
        aria_hidden = "false" if i == 0 else "true"
        load_light = 'fetchpriority="high"' if (eager_first and i == 0) else 'loading="lazy"'
        slide_html.append(
            f'<div class="{cls}" data-slide-id="{esc(slide_id)}" data-slide-idx="{i}" aria-hidden="{aria_hidden}">'
            f'<img class="shot-light" src="{asset_prefix}shots/{lang}-{shot}-light.webp" alt="{esc(alt)}" width="480" height="1013" {load_light} />'
            f'<img class="shot-dark" src="{asset_prefix}shots/{lang}-{shot}-dark.webp" alt="{esc(alt)}" width="480" height="1013" loading="lazy" />'
            f'</div>'
        )
    glint_html = '<span class="phone-glint" aria-hidden="true"></span>' if with_glint else ""
    return (
        f'<div{id_attr} class="phone-frame phone-deck"{deck_attr}>'
        f'<div class="phone-screen">'
        f'{"".join(slide_html)}'
        f'{glint_html}'
        f'</div></div>'
    )


def render_header(
    lang: str,
    t: dict[str, Any],
    asset_prefix: str,
    home_href: str,
    how_href: str,
    guide_href: str,
    contact_href: str,
    lang_hrefs: dict[str, str],
    active_nav: str = "",
) -> str:
    def cur(key: str) -> str:
        return ' aria-current="page"' if active_nav == key else ""

    lang_links = "".join(
        f'<a class="lang-pill" href="{esc(lang_hrefs[lg])}" hreflang="{lg}"'
        + (' aria-current="page"' if lg == lang else "")
        + f' aria-label="{esc(LANG_LABEL[lg][1])}">{LANG_LABEL[lg][0]}</a>'
        for lg in LANGS
    )
    lang_menu = "".join(
        f'<a class="lang-dropdown-item" href="{esc(lang_hrefs[lg])}" hreflang="{lg}"'
        + (' aria-current="page"' if lg == lang else "")
        + f'><span>{esc(LANG_LABEL[lg][1])}</span><span>{LANG_LABEL[lg][0]}</span></a>'
        for lg in LANGS
    )
    return f"""<header class="site-header">
  <div class="container header-inner">
    <a class="brand" href="{esc(home_href)}">
      <img class="brand-icon" src="{asset_prefix}icon-192.png" alt="Dose" width="36" height="36" />
      <span class="brand-text">
        <span class="brand-name">Dose</span>
        <span class="brand-sub">{esc(t['brand_sub'])}</span>
      </span>
    </a>
    <nav class="header-desktop-nav" aria-label="Main navigation">
      <a class="nav-link" href="{esc(how_href)}">{esc(t['nav_how'])}</a>
      <a class="nav-link" href="{esc(guide_href)}"{cur('guide')}>{esc(t['nav_dir'])}</a>
      <a class="nav-link" href="{esc(contact_href)}"{cur('contact')}>{esc(t['nav_contact'])}</a>
    </nav>
    <div class="header-controls">
      <nav class="lang-switcher" aria-label="{esc(t['lang_nav_label'])}">{lang_links}</nav>
      <details class="lang-dropdown">
        <summary aria-label="{esc(t['lang_nav_label'])}"><span>{LANG_LABEL[lang][0]}</span>{SVG_ICONS['chevron']}</summary>
        <div class="lang-dropdown-menu">{lang_menu}</div>
      </details>
      <button id="theme-toggle" class="icon-btn" type="button" aria-label="{esc(t['theme_label'])}" aria-pressed="false">
        {SVG_ICONS['moon']}{SVG_ICONS['sun']}
      </button>
      <button id="menu-toggle" class="icon-btn menu-btn" type="button" aria-label="{esc(t['menu_label'])}" aria-expanded="false" aria-controls="mobile-drawer">
        {SVG_ICONS['menu']}{SVG_ICONS['close']}
      </button>
    </div>
  </div>
  <div id="mobile-drawer" class="mobile-drawer" hidden>
    <nav class="mobile-drawer-links" aria-label="Mobile navigation">
      <a class="mobile-drawer-link" href="{esc(how_href)}"><span>{esc(t['nav_how'])}</span><span aria-hidden="true">→</span></a>
      <a class="mobile-drawer-link" href="{esc(guide_href)}"{cur('guide')}><span>{esc(t['nav_dir'])}</span><span aria-hidden="true">→</span></a>
      <a class="mobile-drawer-link" href="{esc(contact_href)}"{cur('contact')}><span>{esc(t['nav_contact'])}</span><span aria-hidden="true">→</span></a>
    </nav>
  </div>
</header>"""


def render_footer(lang: str, t: dict[str, Any], page_type: str, guide_href: str, contact_href: str, terms_href: str) -> str:
    play_link = (
        f'\n        <a href="{esc(play_url(lang, page_type))}" target="_blank" rel="noopener noreferrer">{esc(t["footer_play"])}</a>'
        if PLAY_LIVE
        else ""
    )
    return f"""<footer class="site-footer">
  <div class="container">
    <div class="disclaimer-box" role="note">{esc(t['disclaimer'])}</div>
    <div class="footer-row">
      <div class="footer-links">
        <strong>Dose</strong>
        <a href="{esc(guide_href)}">{esc(t['footer_guide'])}</a>
        <a href="{esc(contact_href)}">{esc(t['footer_contact'])}</a>{play_link}
        <a href="{esc(PRIVACY_URL)}" target="_blank" rel="noopener noreferrer">{esc(t['footer_privacy'])}</a>
        <a href="{esc(terms_href)}">{esc(t['footer_terms'])}</a>
        <a href="mailto:{ORG_EMAIL}">{ORG_EMAIL}</a>
        <a href="mailto:{SUPPORT_EMAIL}">{esc(t['footer_support'])}: {SUPPORT_EMAIL}</a>
      </div>
      <div>{esc(t['footer_meta'])}</div>
    </div>
  </div>
</footer>"""


def render_page_shell(
    *,
    lang: str,
    title: str,
    description: str,
    canonical: str,
    hreflangs_html: str,
    og_image: str,
    json_ld: dict[str, Any],
    asset_prefix: str,
    header_html: str,
    main_html: str,
    footer_html: str,
    skip_label: str,
) -> str:
    ld_str = json.dumps(json_ld, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}" />
  <link rel="canonical" href="{esc(canonical)}" />
{hreflangs_html}
  <meta property="og:type" content="website" />
  <meta property="og:site_name" content="Dose" />
  <meta property="og:locale" content="{OG_LOCALE[lang]}" />
  <meta property="og:title" content="{esc(title)}" />
  <meta property="og:description" content="{esc(description)}" />
  <meta property="og:url" content="{esc(canonical)}" />
  <meta property="og:image" content="{esc(og_image)}" />
  <meta property="og:image:width" content="1024" />
  <meta property="og:image:height" content="500" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{esc(title)}" />
  <meta name="twitter:description" content="{esc(description)}" />
  <meta name="twitter:image" content="{esc(og_image)}" />
  <link rel="icon" type="image/png" href="{asset_prefix}favicon.png" />
  <link rel="apple-touch-icon" href="{asset_prefix}icon-192.png" />
  {THEME_INIT_JS}
  <link rel="stylesheet" href="{asset_prefix}style.css" />
  <script type="application/ld+json">{ld_str}</script>
</head>
<body>
  <a class="skip-link" href="#main">{esc(skip_label)}</a>
{header_html}
  <main id="main">
{main_html}
  </main>
{footer_html}
  <script src="{asset_prefix}app.js" defer></script>
</body>
</html>
"""


def build_landing(
    lang: str,
    t: dict[str, Any],
    subs_by_key: dict[str, dict[str, Any]],
    reviewed: str,
) -> str:
    shot_alts = {
        "today": t["shot_today_alt"],
        "schedule": t["shot_schedule_alt"],
        "detailstock": t["shot_stock_alt"],
        "substance": t["shot_substance_alt"],
        "medsfilter": t["shot_filter_alt"],
        "stats": t["shot_stats_alt"],
    }
    play_href = play_url(lang, "landing")

    # Hero 3-screen carousel
    hero_slides = [
        ("hero-today", "today", t["shot_today_alt"]),
        ("hero-stock", "detailstock", t["shot_stock_alt"]),
        ("hero-substance", "substance", t["shot_substance_alt"]),
    ]

    # Rhythm 3-tab switcher with ONE persistent phone deck
    rhythm_btns = []
    rhythm_panels = []
    rhythm_slides = []
    for i, tab in enumerate(t["rhythm_tabs"]):
        selected = "true" if i == 0 else "false"
        tabindex = "0" if i == 0 else "-1"
        hidden_attr = "" if i == 0 else " hidden"
        rhythm_btns.append(
            f'<button type="button" class="tab-btn" role="tab" aria-selected="{selected}" '
            f'tabindex="{tabindex}" data-tab-target="{esc(tab["id"])}">{esc(tab["label"])}</button>'
        )
        bullets = "".join(f'<li>{SVG_ICONS["check"]}<span>{esc(b)}</span></li>' for b in tab["bullets"])
        rhythm_panels.append(
            f'<div class="tab-panel" role="tabpanel" data-tab-panel="{esc(tab["id"])}"{hidden_attr}>'
            f'<span class="pill pill-primary">{esc(tab["badge"])}</span>'
            f'<h3 class="rhythm-title">{esc(tab["title"])}</h3>'
            f'<ul class="feature-list">{bullets}</ul>'
            f'</div>'
        )
        rhythm_slides.append((tab["id"], tab["shot"], shot_alts[tab["shot"]]))

    # How Dose works 4-step switcher with ONE persistent phone deck & progress bar
    step_btns = []
    step_slides = []
    for i, step in enumerate(t["how_steps"]):
        selected = "true" if i == 0 else "false"
        tabindex = "0" if i == 0 else "-1"
        step_btns.append(
            f'<button type="button" class="step-btn" role="tab" aria-selected="{selected}" '
            f'tabindex="{tabindex}" data-tab-target="{esc(step["id"])}">'
            f'<span class="step-title"><span class="step-num tabular">{i + 1}</span><span>{esc(step["title"])}</span></span>'
            f'<span class="step-desc">{esc(step["desc"])}</span>'
            f'<span class="step-progress" aria-hidden="true"></span>'
            f'</button>'
        )
        step_slides.append((step["id"], step["shot"], shot_alts[step["shot"]]))

    # Balanced 8-chip teaser
    teaser_chips = []
    for k in TEASER_KEYS:
        if k not in subs_by_key:
            continue
        sub = subs_by_key[k]
        dot_cls = "chip-dot chip-dot-drug" if sub.get("kind") == "drug" else "chip-dot"
        label = short_chip_name(lang, k, sub[lang])
        teaser_chips.append(
            f'<a class="chip-link" href="s/{esc(k)}/"><span class="{dot_cls}" aria-hidden="true"></span><span>{esc(label)}</span></a>'
        )

    faq_items = "".join(
        f'<details class="faq-item">'
        f'<summary><span>{esc(q)}</span>{SVG_ICONS["plus"]}</summary>'
        f'<p class="faq-body">{esc(a)}</p>'
        f'</details>'
        for q, a in t["faqs"]
    )

    main_html = f"""    <section class="hero-section">
      <div class="container hero-grid">
        <div class="hero-copy">
          <h1 class="hero-title">{esc(t['hero_title'])} <span class="hero-title-accent">{esc(t['hero_title_accent'])}</span></h1>
          <p class="hero-lead">{esc(t['hero_lead'])}</p>
          <div class="hero-cta-row">
            {render_play_cta(lang, t, "landing")}
            <a class="btn btn-ghost" href="#how-it-works">{esc(t['cta_how'])}</a>
          </div>
          <p class="hero-meta tabular">{esc(t['hero_meta'])}</p>
        </div>
        <div class="hero-visual">
          <div class="phone-theme-switch" role="group" aria-label="{esc(t['theme_label'])}">
            <button type="button" class="phone-theme-btn" data-phone-theme-btn="light" aria-pressed="true">{esc(t['phone_light'])}</button>
            <button type="button" class="phone-theme-btn" data-phone-theme-btn="dark" aria-pressed="false">{esc(t['phone_dark'])}</button>
          </div>
          <div class="phone-stage-wrap">
            {render_phone_deck("../assets/", lang, hero_slides, eager_first=True, frame_id="hero-phone-frame", deck_name="hero", with_glint=True)}
            <div class="hero-cues">
              <div class="hero-cue hero-cue-1 tabular" data-cue-slides="0"><span class="hero-cue-dot taken" aria-hidden="true"></span><span>{esc(t['cue_1'])}</span></div>
              <div class="hero-cue hero-cue-2 tabular" data-cue-slides="0,1"><span class="hero-cue-dot warn" aria-hidden="true"></span><span>{esc(t['cue_2'])}</span></div>
              <div class="hero-cue hero-cue-3 tabular" data-cue-slides="0"><span class="hero-cue-dot now" aria-hidden="true"></span><span>{esc(t['cue_3'])}</span></div>
            </div>
          </div>
          <div class="hero-dots" role="group" aria-label="{esc(t['how_eyebrow'])}">
            <button type="button" class="hero-dot" data-hero-dot="0" aria-pressed="true" aria-label="{esc(t['shot_today_alt'])}"></button>
            <button type="button" class="hero-dot" data-hero-dot="1" aria-pressed="false" aria-label="{esc(t['shot_stock_alt'])}"></button>
            <button type="button" class="hero-dot" data-hero-dot="2" aria-pressed="false" aria-label="{esc(t['shot_substance_alt'])}"></button>
          </div>
        </div>
      </div>
    </section>

    <section class="landing-section landing-band">
      <div class="container stack-lg reveal" data-tab-group>
        <div>
          <p class="eyebrow">{esc(t['rhythm_eyebrow'])}</p>
          <h2 class="section-heading">{esc(t['rhythm_title'])}</h2>
          <p class="section-sub">{esc(t['rhythm_sub'])}</p>
        </div>
        <div class="tabs-scroll" role="tablist" aria-label="{esc(t['rhythm_title'])}">
          {"".join(rhythm_btns)}
        </div>
        <div class="rhythm-card">
          <div class="rhythm-copy">
            {"".join(rhythm_panels)}
          </div>
          <div class="rhythm-media">
            {render_phone_deck("../assets/", lang, rhythm_slides, deck_name="rhythm")}
          </div>
        </div>
      </div>
    </section>

    <section id="how-it-works" class="landing-section">
      <div class="container stack-lg reveal" data-tab-group data-auto-tour="4800">
        <div>
          <p class="eyebrow">{esc(t['how_eyebrow'])}</p>
          <h2 class="section-heading">{esc(t['how_title'])}</h2>
          <p class="section-sub">{esc(t['how_sub'])}</p>
        </div>
        <div class="showcase-layout">
          <div class="showcase-steps" role="tablist" aria-label="{esc(t['how_title'])}">
            {"".join(step_btns)}
          </div>
          <div class="showcase-stage">
            {render_phone_deck("../assets/", lang, step_slides, deck_name="how")}
          </div>
        </div>
      </div>
    </section>

    <section class="landing-section landing-band">
      <div class="container stack-lg reveal">
        <div>
          <p class="eyebrow">{esc(t['trust_eyebrow'])}</p>
          <h2 class="section-heading">{esc(t['trust_title'])}</h2>
        </div>
        <div class="dual-grid">
          <div class="editorial-card">
            <div class="tonal-icon">{SVG_ICONS['wifi_off']}</div>
            <h3 class="editorial-card-title">{esc(t['trust1_t'])}</h3>
            <p class="editorial-card-body">{esc(t['trust1_b'])}</p>
          </div>
          <div class="editorial-card">
            <div class="tonal-icon">{SVG_ICONS['wallet']}</div>
            <h3 class="editorial-card-title">{esc(t['trust2_t'])}</h3>
            <p class="editorial-card-body">{esc(t['trust2_b'])}</p>
          </div>
        </div>
      </div>
    </section>

    <section class="landing-section">
      <div class="container stack-xl">
        <div class="guide-teaser reveal">
          <div class="stack-sm">
            <p class="eyebrow">{esc(t['teaser_eyebrow'])}</p>
            <h2 class="section-heading">{esc(t['teaser_title'])}</h2>
            <p class="section-sub">{esc(t['teaser_sub'])}</p>
          </div>
          <div class="chip-row">{"".join(teaser_chips)}</div>
          <div>
            <a class="btn btn-tonal" href="guide/">{esc(t['teaser_cta'])}</a>
          </div>
        </div>

        <div class="stack-md reveal">
          <h2 class="section-heading">{esc(t['faq_title'])}</h2>
          <div class="faq-list">{faq_items}</div>
        </div>

        <div class="final-cta reveal">
          <h2 class="final-cta-title">{esc(t['final_title'])}</h2>
          <p class="final-cta-sub">{esc(t['final_sub'])}</p>
          {render_play_cta(lang, t, "landing")}
        </div>
      </div>
    </section>"""

    rel_paths = {lg: f"{lg}/" for lg in LANGS}
    lang_hrefs = {lg: f"../{lg}/" for lg in LANGS}
    canonical = f"{BASE_URL}/{lang}/"
    app_ld: dict[str, Any] = {
        "@type": "SoftwareApplication",
        "name": "Dose",
        "applicationCategory": "HealthApplication",
        "operatingSystem": "Android",
        "url": canonical,
        "inLanguage": list(LANGS),
        "dateModified": reviewed,
        "offers": {
            "@type": "Offer",
            "price": "0",
            "priceCurrency": "USD",
            "description": "Free to download with a 14-day full free trial, then optional one-time lifetime unlock (no subscription).",
        },
    }
    if PLAY_LIVE:
        app_ld["downloadUrl"] = play_href
    json_ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebSite",
                "name": "Dose",
                "url": f"{BASE_URL}/",
                "inLanguage": list(LANGS),
            },
            app_ld,
        ],
    }

    return render_page_shell(
        lang=lang,
        title=t["landing_title"],
        description=t["landing_desc"],
        canonical=canonical,
        hreflangs_html=hreflang_links(rel_paths),
        og_image=f"{BASE_URL}/assets/og-{lang}.png",
        json_ld=json_ld,
        asset_prefix="../assets/",
        header_html=render_header(lang, t, "../assets/", "./", "#how-it-works", "guide/", "contact/", lang_hrefs),
        main_html=main_html,
        footer_html=render_footer(lang, t, "landing", "guide/", "contact/", "terms/"),
        skip_label=t["skip"],
    )


def build_guide(
    lang: str,
    t: dict[str, Any],
    substances: list[dict[str, Any]],
    subs_by_key: dict[str, dict[str, Any]],
    rules_by_sub: dict[str, list[dict[str, Any]]],
    reviewed: str,
) -> str:
    sorted_subs = sorted(substances, key=lambda s: s[lang].casefold())
    rows_html = []
    for s in sorted_subs:
        key = s["key"]
        name = s[lang]
        is_drug = s.get("kind") == "drug"
        kind_code = "drug" if is_drug else "supp"
        kind_label = t["kind_drug"] if is_drug else t["kind_supp"]
        pill_cls = "pill-drug" if is_drug else "pill-primary"
        rcount = len(rules_by_sub[key])
        rules_cls = "rules-badge has-rules tabular" if rcount > 0 else "rules-badge tabular"
        aliases = s.get("aliases", [])
        raw_tokens = " ".join(
            [name, s["en"], s["uk"], s["ru"], s["es"], key.replace("_", " ")] + aliases
        ).lower().split()
        search_hay = " ".join(dict.fromkeys(raw_tokens))
        rows_html.append(
            f'<a class="dir-row" href="../s/{esc(key)}/" data-kind="{kind_code}" '
            f'data-rules="{rcount}" data-name="{esc(name.casefold())}" data-search="{esc(search_hay)}">'
            f'<span class="dir-row-main">'
            f'<span class="dir-row-name">{esc(name)}</span>'
            f'<span class="dir-row-tags"><span class="pill {pill_cls}">{esc(kind_label)}</span></span>'
            f'</span>'
            f'<span class="dir-row-side">'
            f'<span class="{rules_cls}">{esc(plural_rules(lang, rcount))}</span>'
            f'<span class="dir-arrow" aria-hidden="true">→</span>'
            f'</span>'
            f'</a>'
        )

    quick_chips = []
    for k in GUIDE_CHIPS_KEYS:
        if k not in subs_by_key:
            continue
        label = short_chip_name(lang, k, subs_by_key[k][lang])
        quick_chips.append(
            f'<button type="button" class="chip-btn" data-chip="{esc(label.lower())}" aria-pressed="false">{esc(label)}</button>'
        )

    main_html = f"""    <div class="page-main">
      <div class="container stack-lg">
        <nav class="breadcrumb" aria-label="Breadcrumb">
          <a href="../">{esc(t['crumb_home'])}</a>
          <span aria-hidden="true">/</span>
          <span aria-current="page">{esc(t['crumb_guide'])}</span>
        </nav>

        <header class="stack-sm">
          <div class="sub-header-meta">
            <span class="pill pill-muted">{esc(t['reviewed_label'])}</span>
          </div>
          <h1 class="page-title">{esc(t['guide_h1'])}</h1>
          <p class="section-sub">{esc(t['guide_sub'])}</p>
        </header>

        <div class="dir-toolbar">
          <div class="dir-search-row">
            <div class="search-wrap">
              <label class="sr-only" for="dir-search">{esc(t['search_label'])}</label>
              {SVG_ICONS['search']}
              <input id="dir-search" class="search-input" type="search" autocomplete="off" placeholder="{esc(t['search_ph'])}" />
            </div>
            <div class="seg-group" role="group" aria-label="{esc(t['guide_h1'])}">
              <button type="button" class="seg-btn" data-filter="all" aria-pressed="true">{esc(t['filter_all'])}</button>
              <button type="button" class="seg-btn" data-filter="supp" aria-pressed="false">{esc(t['filter_supp'])}</button>
              <button type="button" class="seg-btn" data-filter="drug" aria-pressed="false">{esc(t['filter_drug'])}</button>
            </div>
          </div>
          <div class="chip-row">{"".join(quick_chips)}</div>
        </div>

        <div class="dir-meta-bar">
          <span id="dir-count-wrap" aria-live="polite" hidden>{esc(t['shown_label'])} <strong id="dir-count" class="tabular"></strong></span>
          <div class="sort-group" role="group" aria-label="{esc(t['sort_label'])}">
            <span>{esc(t['sort_label'])}</span>
            <button type="button" class="sort-btn" data-sort="alpha" aria-pressed="true">{esc(t['sort_alpha'])}</button>
            <button type="button" class="sort-btn" data-sort="rules" aria-pressed="false">{esc(t['sort_rules'])}</button>
          </div>
        </div>

        <div id="dir-list" class="dir-list">{"".join(rows_html)}</div>
        <p id="dir-empty" class="empty-state" hidden>{esc(t['empty_search'])}</p>
      </div>
    </div>"""

    rel_paths = {lg: f"{lg}/guide/" for lg in LANGS}
    lang_hrefs = {lg: f"../../{lg}/guide/" for lg in LANGS}
    canonical = f"{BASE_URL}/{lang}/guide/"
    json_ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": t["crumb_home"], "item": f"{BASE_URL}/{lang}/"},
                    {"@type": "ListItem", "position": 2, "name": t["crumb_guide"], "item": canonical},
                ],
            },
            {
                "@type": "CollectionPage",
                "name": t["guide_title"],
                "url": canonical,
                "inLanguage": lang,
                "dateModified": reviewed,
                "description": t["guide_desc"],
            },
        ],
    }

    return render_page_shell(
        lang=lang,
        title=t["guide_title"],
        description=t["guide_desc"],
        canonical=canonical,
        hreflangs_html=hreflang_links(rel_paths),
        og_image=f"{BASE_URL}/assets/og-{lang}.png",
        json_ld=json_ld,
        asset_prefix="../../assets/",
        header_html=render_header(lang, t, "../../assets/", "../", "../#how-it-works", "./", "../contact/", lang_hrefs, active_nav="guide"),
        main_html=main_html,
        footer_html=render_footer(lang, t, "guide", "./", "../contact/", "../terms/"),
        skip_label=t["skip"],
    )


def build_substance(
    lang: str,
    t: dict[str, Any],
    sub: dict[str, Any],
    subs_by_key: dict[str, dict[str, Any]],
    rules: list[dict[str, Any]],
    reviewed: str,
) -> str:
    key = sub["key"]
    name = sub[lang]
    is_drug = sub.get("kind") == "drug"
    kind_label = t["kind_drug"] if is_drug else t["kind_supp"]
    kind_pill_cls = "pill-drug" if is_drug else "pill-primary"
    info = sub["info"][lang]

    severity_rank = {"avoid": 0, "separate": 1, "together": 2}
    sorted_rules = sorted(
        rules,
        key=lambda r: (
            severity_rank.get(r["type"], 9),
            -(r.get("hours") or 0),
            subs_by_key[r["b"] if r["a"] == key else r["a"]][lang].casefold(),
        ),
    )

    avoid_n = sum(1 for r in sorted_rules if r["type"] == "avoid")
    sep_n = sum(1 for r in sorted_rules if r["type"] == "separate")
    tog_n = sum(1 for r in sorted_rules if r["type"] == "together")

    summary_pills = []
    if avoid_n:
        summary_pills.append(
            f'<span class="pill pill-bad">{SVG_ICONS["avoid"]}<span>{avoid_n} · {esc(t["avoid_badge"])}</span></span>'
        )
    if sep_n:
        summary_pills.append(
            f'<span class="pill pill-warn">{SVG_ICONS["separate"]}<span>{esc(t["separate_summary"].format(n=sep_n))}</span></span>'
        )
    if tog_n:
        summary_pills.append(
            f'<span class="pill pill-muted">{SVG_ICONS["together"]}<span>{tog_n} · {esc(t["together_badge"])}</span></span>'
        )
    if not summary_pills:
        summary_pills.append(
            f'<span class="pill pill-muted"><span>{esc(plural_rules(lang, 0))}</span></span>'
        )

    seen_alias = {name.casefold()}
    display_aliases = []
    for a in sub.get("aliases", []):
        norm = a.strip()
        if norm and norm.casefold() not in seen_alias and len(norm) >= 2:
            seen_alias.add(norm.casefold())
            display_aliases.append(norm)
    aliases_html = ""
    if display_aliases:
        shown_aliases = display_aliases[:16]
        aliases_html = (
            f'<details class="aliases-details">'
            f'<summary><span>{esc(t["aliases_summary"].format(n=len(shown_aliases)))}</span>{SVG_ICONS["chevron"]}</summary>'
            f'<p class="aliases-line">{esc(" · ".join(shown_aliases))}</p>'
            f'</details>'
        )

    drug_note_html = f'<p class="note-box">{esc(t["drug_no_dose"])}</p>' if is_drug else ""

    rule_types_present = sum(1 for cnt in (avoid_n, sep_n, tog_n) if cnt > 0)
    rule_filter_html = ""
    if rule_types_present >= 2:
        btns = [f'<button type="button" class="chip-btn" data-rule-filter="all" aria-pressed="true">{esc(t["rule_filter_all"].format(n=len(sorted_rules)))}</button>']
        if avoid_n:
            btns.append(f'<button type="button" class="chip-btn" data-rule-filter="avoid" aria-pressed="false">{esc(t["rule_filter_avoid"].format(n=avoid_n))}</button>')
        if sep_n:
            btns.append(f'<button type="button" class="chip-btn" data-rule-filter="separate" aria-pressed="false">{esc(t["rule_filter_separate"].format(n=sep_n))}</button>')
        if tog_n:
            btns.append(f'<button type="button" class="chip-btn" data-rule-filter="together" aria-pressed="false">{esc(t["rule_filter_together"].format(n=tog_n))}</button>')
        rule_filter_html = f'<div class="chip-row">{"".join(btns)}</div>'

    if sorted_rules:
        rule_tiles = []
        for r in sorted_rules:
            partner_key = r["b"] if r["a"] == key else r["a"]
            partner_name = subs_by_key[partner_key][lang]
            rtype = r["type"]
            if rtype == "avoid":
                b_cls, b_icon, b_lbl = "pill-bad", SVG_ICONS["avoid"], t["avoid_badge"]
            elif rtype == "separate":
                b_cls, b_icon, b_lbl = (
                    "pill-warn",
                    SVG_ICONS["separate"],
                    t["separate_badge"].format(h=r.get("hours", 2)),
                )
            else:
                b_cls, b_icon, b_lbl = "pill-muted", SVG_ICONS["together"], t["together_badge"]
            rule_tiles.append(
                f'<div class="tile rule-tile rule-tile-{esc(rtype)}" data-rule-type="{esc(rtype)}">'
                f'<div class="rule-head">'
                f'<a class="rule-partner" href="../{esc(partner_key)}/">{esc(partner_name)}&nbsp;→</a>'
                f'<span class="pill {b_cls}">{b_icon}<span>{esc(b_lbl)}</span></span>'
                f'</div>'
                f'<p class="rule-text">{esc(r[lang])}</p>'
                f'<p class="rule-source">{esc(t["source_label"])} '
                f'<a href="{esc(r["url"])}" target="_blank" rel="noopener noreferrer">{esc(r["source"])}</a></p>'
                f'</div>'
            )
        rules_block = f'<div class="tile-group">{"".join(rule_tiles)}</div>'
    else:
        rules_block = f'<div class="card-compact"><p class="prose" style="color:var(--text-muted)">{esc(t["no_rules_note"])}</p></div>'

    sources_seen: set[str] = set()
    all_sources: list[tuple[str, str]] = []
    for src in sub["info"].get("sources", []):
        u = src["url"]
        if u not in sources_seen:
            sources_seen.add(u)
            all_sources.append((src["name"], u))
    for r in sorted_rules:
        u = r["url"]
        if u not in sources_seen:
            sources_seen.add(u)
            all_sources.append((r["source"], u))

    sources_items = "".join(
        f'<li><a href="{esc(u)}" target="_blank" rel="noopener noreferrer">{esc(nm)}</a></li>'
        for nm, u in all_sources
    )

    play_href = play_url(lang, "substance")
    main_html = f"""    <div class="page-main">
      <div class="container stack-lg">
        <nav class="breadcrumb" aria-label="Breadcrumb">
          <a href="../../">{esc(t['crumb_home'])}</a>
          <span aria-hidden="true">/</span>
          <a href="../../guide/">{esc(t['crumb_guide'])}</a>
          <span aria-hidden="true">/</span>
          <span aria-current="page">{esc(name)}</span>
        </nav>

        <article class="stack-lg">
          <header class="card stack-sm">
            <div class="sub-header-meta">
              <span class="pill {kind_pill_cls}">{esc(kind_label)}</span>
              <span class="pill pill-muted">{esc(t['reviewed_label'])}</span>
            </div>
            <h1 class="page-title">{esc(name)}</h1>
            <div class="summary-pills">{"".join(summary_pills)}</div>
            {aliases_html}
          </header>

          <section class="tile-group" aria-label="{esc(name)}">
            <div class="tile">
              <h2 class="tile-kicker">{esc(t['sec_about'])}</h2>
              <p class="prose">{esc(info['about'])}</p>
            </div>
            <div class="tile">
              <h2 class="tile-kicker">{esc(t['sec_intake'])}</h2>
              <p class="prose">{esc(info['intake'])}</p>
              {drug_note_html}
            </div>
            <div class="tile">
              <h2 class="tile-kicker tile-kicker-warn">{esc(t['sec_cautions'])}</h2>
              <p class="prose">{esc(info['cautions'])}</p>
            </div>
          </section>

          <section class="stack-md" aria-labelledby="rules-heading">
            <h2 id="rules-heading" class="section-heading">{esc(t['sec_rules'])} ({len(sorted_rules)})</h2>
            {rule_filter_html}
            {rules_block}
          </section>

          <div class="bottom-grid">
            <section class="card-compact" aria-labelledby="sources-heading">
              <h2 id="sources-heading" class="tile-kicker">{esc(t['sec_sources'])}</h2>
              <ul class="sources-list">{sources_items}</ul>
            </section>
            <aside class="cta-card">
              <div class="stack-sm">
                <h2 class="cta-title">{esc(t['sub_cta_t'])}</h2>
                <p class="cta-body">{esc(t['sub_cta_b'].format(name=name))}</p>
              </div>
              <div>
                {render_play_cta(lang, t, "substance")}
              </div>
            </aside>
          </div>
        </article>
      </div>
    </div>"""

    rel_paths = {lg: f"{lg}/s/{key}/" for lg in LANGS}
    lang_hrefs = {lg: f"../../../{lg}/s/{key}/" for lg in LANGS}
    canonical = f"{BASE_URL}/{lang}/s/{key}/"
    page_title = t["sub_title"].format(name=name)
    meta_desc = truncate_meta(info["about"])

    json_ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": t["crumb_home"], "item": f"{BASE_URL}/{lang}/"},
                    {"@type": "ListItem", "position": 2, "name": t["crumb_guide"], "item": f"{BASE_URL}/{lang}/guide/"},
                    {"@type": "ListItem", "position": 3, "name": name, "item": canonical},
                ],
            },
            {
                "@type": "MedicalWebPage",
                "name": page_title,
                "url": canonical,
                "inLanguage": lang,
                "lastReviewed": reviewed,
                "description": meta_desc,
                "citation": [u for _, u in all_sources],
                "isPartOf": {"@type": "WebSite", "name": "Dose", "url": f"{BASE_URL}/"},
            },
        ],
    }

    return render_page_shell(
        lang=lang,
        title=page_title,
        description=meta_desc,
        canonical=canonical,
        hreflangs_html=hreflang_links(rel_paths),
        og_image=f"{BASE_URL}/assets/og-{lang}.png",
        json_ld=json_ld,
        asset_prefix="../../../assets/",
        header_html=render_header(lang, t, "../../../assets/", "../../", "../../#how-it-works", "../../guide/", "../../contact/", lang_hrefs, active_nav="guide"),
        main_html=main_html,
        footer_html=render_footer(lang, t, "substance", "../../guide/", "../../contact/", "../../terms/"),
        skip_label=t["skip"],
    )


def build_contact(lang: str, t: dict[str, Any], reviewed: str) -> str:
    play_href = play_url(lang, "contact")
    main_html = f"""    <div class="page-main">
      <div class="container stack-lg">
        <nav class="breadcrumb" aria-label="Breadcrumb">
          <a href="../">{esc(t['crumb_home'])}</a>
          <span aria-hidden="true">/</span>
          <span aria-current="page">{esc(t['nav_contact'])}</span>
        </nav>

        <article class="stack-lg">
          <header class="card stack-sm">
            <div class="sub-header-meta">
              <span class="pill pill-primary">{SVG_ICONS['shield']}<span>{esc(CUSTOM_DOMAIN)}</span></span>
              <span class="pill pill-muted">{esc(t['reviewed_label'])}</span>
            </div>
            <h1 class="page-title">{esc(t['contact_h1'])}</h1>
            <p class="prose" style="color:var(--text-muted)">{esc(t['contact_lead'])}</p>
          </header>

          <section class="stack-md" aria-labelledby="org-heading">
            <h2 id="org-heading" class="section-heading">{esc(t['contact_org_kicker'])}</h2>
            <div class="tile-group">
              <div class="tile kv-row">
                <span class="kv-label">{esc(t['contact_lbl_app'])}</span>
                <span class="kv-value">{esc(t['contact_val_app'])}</span>
              </div>
              <div class="tile kv-row">
                <span class="kv-label">{esc(t['contact_lbl_site'])}</span>
                <span class="kv-value"><a href="{BASE_URL}/">{esc(BASE_URL)}</a></span>
              </div>
              <div class="tile kv-row">
                <span class="kv-label">{esc(t['contact_lbl_org_email'])}</span>
                <span class="kv-value"><a href="mailto:{ORG_EMAIL}">{ORG_EMAIL}</a></span>
              </div>
              <div class="tile kv-row">
                <span class="kv-label">{esc(t['contact_lbl_sup_email'])}</span>
                <span class="kv-value"><a href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a></span>
              </div>
              <div class="tile kv-row">
                <span class="kv-label">{esc(t['contact_lbl_privacy'])}</span>
                <span class="kv-value"><a href="{esc(PRIVACY_URL)}" target="_blank" rel="noopener noreferrer">{esc(PRIVACY_URL)}</a></span>
              </div>
              <div class="tile kv-row">
                <span class="kv-label">{esc(t['contact_lbl_terms'])}</span>
                <span class="kv-value"><a href="../terms/">{esc(BASE_URL + "/" + lang + "/terms/")}</a></span>
              </div>
              <div class="tile kv-row">
                <span class="kv-label">{esc(t['contact_lbl_country'])}</span>
                <span class="kv-value">{esc(t['contact_val_country'])}</span>
              </div>
            </div>
          </section>

          <section class="card-compact stack-sm" aria-labelledby="refund-heading">
            <h2 id="refund-heading" class="tile-kicker">{esc(t['refund_kicker'])}</h2>
            <p class="prose">{esc(t['refund_body'])}</p>
            <div class="btn-row" style="padding-top:4px;">
              <a class="btn btn-tonal" href="{esc(GOOGLE_REFUND_URL)}" target="_blank" rel="noopener noreferrer">{esc(t['refund_link_label'])}</a>
              <a class="support-email-link" href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a>
            </div>
          </section>

          <div class="bottom-grid">
            <section class="card-compact stack-sm" aria-labelledby="policy-heading">
              <h2 id="policy-heading" class="tile-kicker">{esc(t['contact_sources_kicker'])}</h2>
              <p class="prose">{esc(t['contact_sources_body'])}</p>
            </section>
            <aside class="cta-card">
              <div class="stack-sm">
                <h2 class="cta-title">{esc(t['final_title'])}</h2>
                <p class="cta-body">{esc(t['final_sub'])}</p>
              </div>
              <div>
                {render_play_cta(lang, t, "contact")}
              </div>
            </aside>
          </div>
        </article>
      </div>
    </div>"""

    rel_paths = {lg: f"{lg}/contact/" for lg in LANGS}
    lang_hrefs = {lg: f"../../{lg}/contact/" for lg in LANGS}
    canonical = f"{BASE_URL}/{lang}/contact/"
    json_ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": t["crumb_home"], "item": f"{BASE_URL}/{lang}/"},
                    {"@type": "ListItem", "position": 2, "name": t["nav_contact"], "item": canonical},
                ],
            },
            {
                "@type": "Organization",
                "name": "Dose",
                "url": f"{BASE_URL}/",
                "email": ORG_EMAIL,
                "contactPoint": [
                    {
                        "@type": "ContactPoint",
                        "contactType": "business inquiries",
                        "email": ORG_EMAIL,
                        "availableLanguage": list(LANGS),
                    },
                    {
                        "@type": "ContactPoint",
                        "contactType": "customer support",
                        "email": SUPPORT_EMAIL,
                        "availableLanguage": list(LANGS),
                    },
                ],
            },
            {
                "@type": "ContactPage",
                "name": t["contact_title"],
                "url": canonical,
                "inLanguage": lang,
                "dateModified": reviewed,
            },
        ],
    }

    return render_page_shell(
        lang=lang,
        title=t["contact_title"],
        description=t["contact_desc"],
        canonical=canonical,
        hreflangs_html=hreflang_links(rel_paths),
        og_image=f"{BASE_URL}/assets/og-{lang}.png",
        json_ld=json_ld,
        asset_prefix="../../assets/",
        header_html=render_header(lang, t, "../../assets/", "../", "../#how-it-works", "../guide/", "./", lang_hrefs, active_nav="contact"),
        main_html=main_html,
        footer_html=render_footer(lang, t, "contact", "../guide/", "./", "../terms/"),
        skip_label=t["skip"],
    )


_LINK_TOKEN_RE = re.compile(r"(https?://[^\s<>()]+|[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})")


def linkify_terms_text(text: str) -> str:
    parts: list[str] = []
    last = 0
    for m in _LINK_TOKEN_RE.finditer(text):
        start, end = m.span()
        parts.append(esc(text[last:start]))
        token = m.group(0)
        stripped = token.rstrip(".,;:)")
        trail = token[len(stripped):]
        if stripped.startswith(("http://", "https://")):
            parts.append(
                f'<a href="{esc(stripped)}" target="_blank" rel="noopener noreferrer">{esc(stripped)}</a>'
            )
        else:
            parts.append(f'<a href="mailto:{esc(stripped)}">{esc(stripped)}</a>')
        parts.append(esc(trail))
        last = end
    parts.append(esc(text[last:]))
    return "".join(parts)


def build_terms(lang: str, t: dict[str, Any], terms_text: str, reviewed: str) -> str:
    lines = [ln.rstrip() for ln in terms_text.splitlines()]
    meta_line = ""
    sections: list[tuple[str, list[str]]] = []
    cur_heading: str | None = None
    cur_paras: list[str] = []
    for ln in lines:
        if not ln.strip():
            continue
        if ln.startswith("> ") and not meta_line and cur_heading is None:
            meta_line = ln[2:].strip()
        elif ln.startswith("## "):
            if cur_heading is not None:
                sections.append((cur_heading, cur_paras))
            cur_heading = ln[3:].strip()
            cur_paras = []
        else:
            cur_paras.append(ln.strip())
    if cur_heading is not None:
        sections.append((cur_heading, cur_paras))

    section_tiles = [
        f'<section class="tile stack-sm">'
        f'<h2 class="tile-kicker">{esc(heading)}</h2>'
        + "".join(f'<p class="prose">{linkify_terms_text(p)}</p>' for p in paras)
        + '</section>'
        for heading, paras in sections
    ]

    meta_pill = f'<span class="pill pill-muted">{esc(meta_line)}</span>' if meta_line else ""
    main_html = f"""    <div class="page-main">
      <div class="container stack-lg">
        <nav class="breadcrumb" aria-label="Breadcrumb">
          <a href="../">{esc(t['crumb_home'])}</a>
          <span aria-hidden="true">/</span>
          <span aria-current="page">{esc(t['footer_terms'])}</span>
        </nav>

        <article class="stack-lg">
          <header class="card stack-sm">
            <div class="sub-header-meta">
              <span class="pill pill-primary">{SVG_ICONS['shield']}<span>{esc(CUSTOM_DOMAIN)}</span></span>
              {meta_pill}
            </div>
            <h1 class="page-title">{esc(t['terms_h1'])}</h1>
          </header>

          <div class="tile-group">{"".join(section_tiles)}</div>
        </article>
      </div>
    </div>"""

    rel_paths = {lg: f"{lg}/terms/" for lg in LANGS}
    lang_hrefs = {lg: f"../../{lg}/terms/" for lg in LANGS}
    canonical = f"{BASE_URL}/{lang}/terms/"
    json_ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": t["crumb_home"], "item": f"{BASE_URL}/{lang}/"},
                    {"@type": "ListItem", "position": 2, "name": t["footer_terms"], "item": canonical},
                ],
            },
            {
                "@type": "WebPage",
                "name": t["terms_title"],
                "url": canonical,
                "inLanguage": lang,
                "dateModified": reviewed,
            },
        ],
    }

    return render_page_shell(
        lang=lang,
        title=t["terms_title"],
        description=t["terms_desc"],
        canonical=canonical,
        hreflangs_html=hreflang_links(rel_paths),
        og_image=f"{BASE_URL}/assets/og-{lang}.png",
        json_ld=json_ld,
        asset_prefix="../../assets/",
        header_html=render_header(lang, t, "../../assets/", "../", "../#how-it-works", "../guide/", "../contact/", lang_hrefs),
        main_html=main_html,
        footer_html=render_footer(lang, t, "terms", "../guide/", "../contact/", "./"),
        skip_label=t["skip"],
    )


def build_root_redirect(slug: str, title: str, description: str, heading: str) -> str:
    rel_paths = {lg: f"{lg}/{slug}/" for lg in LANGS}
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{esc(title)} — Dose ({CUSTOM_DOMAIN})</title>
  <meta name="description" content="{esc(description)}" />
  <link rel="canonical" href="{BASE_URL}/en/{slug}/" />
{hreflang_links(rel_paths)}
  <meta http-equiv="refresh" content="0; url=../en/{slug}/" />
  <link rel="icon" type="image/png" href="../assets/favicon.png" />
  <link rel="stylesheet" href="../assets/style.css" />
</head>
<body>
  <main class="container">
    <div class="card root-wrap stack-sm">
      <h1 class="page-title">{esc(heading)}</h1>
      <p class="section-sub">Redirecting to <a href="../en/{slug}/">English</a> (<a href="../uk/{slug}/">Українська</a> · <a href="../ru/{slug}/">Русский</a> · <a href="../es/{slug}/">Español</a>).</p>
      <p class="aliases-line">Organization: <a href="mailto:{ORG_EMAIL}">{ORG_EMAIL}</a> · Support: <a href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a> · <a href="{PRIVACY_URL}">Privacy Policy</a></p>
    </div>
  </main>
</body>
</html>
"""


def build_root_index() -> str:
    rel_paths = {lg: f"{lg}/" for lg in LANGS}
    cards = "".join(
        f'<a class="root-lang-card" href="{lg}/" hreflang="{lg}">'
        f'<span>{esc(LANG_LABEL[lg][1])}</span>'
        f'<small>{esc(BASE_URL + "/" + lg + "/")}</small>'
        f'</a>'
        for lg in LANGS
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Dose — Offline Vitamin, Supplement &amp; Medication Reminder</title>
  <meta name="description" content="Choose your language for Dose — offline vitamin, supplement, and medication reminder with a built-in compatibility guide backed by NIH and FDA sources." />
  <link rel="canonical" href="{BASE_URL}/en/" />
{hreflang_links(rel_paths)}
  <link rel="icon" type="image/png" href="assets/favicon.png" />
  {THEME_INIT_JS}
  <link rel="stylesheet" href="assets/style.css" />
  <script>
    (function () {{
      try {{
        var p = (navigator.language || '').toLowerCase();
        var map = {{ uk: 'uk/', ru: 'ru/', es: 'es/', en: 'en/' }};
        var code = p.slice(0, 2);
        if (map[code] && !window.location.search.includes('stay')) {{
          window.location.replace(map[code]);
        }}
      }} catch (e) {{}}
    }})();
  </script>
</head>
<body>
  <main class="container">
    <div class="card root-wrap stack-sm">
      <div class="brand">
        <img class="brand-icon" src="assets/icon-192.png" alt="Dose" width="36" height="36" />
        <span class="brand-text">
          <span class="brand-name">Dose</span>
          <span class="brand-sub">Vitamins, supplements &amp; meds</span>
        </span>
      </div>
      <h1 class="page-title">Choose your language</h1>
      <p class="section-sub">Offline vitamin, supplement, and medication reminders · built-in compatibility guide backed by NIH, MedlinePlus, and FDA sources.</p>
      <div class="root-lang-grid">{cards}</div>
      <p class="aliases-line" style="padding-top:8px;">
        <a href="en/guide/">Guide</a> ·
        <a href="en/contact/">About &amp; Contact</a> ·
        <a href="mailto:{ORG_EMAIL}">{ORG_EMAIL}</a> ·
        <a href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a> ·
        <a href="{PRIVACY_URL}" target="_blank" rel="noopener noreferrer">Privacy Policy</a> ·
        <a href="en/terms/">Terms of Use</a>
      </p>
    </div>
  </main>
</body>
</html>
"""


def build_sitemap(substances: list[dict[str, Any]], lastmod: str) -> str:
    url_blocks = []

    def add_url_group(rel_by_lang: dict[str, str], priority: str) -> None:
        alts = "\n".join(
            f'    <xhtml:link rel="alternate" hreflang="{lg}" href="{esc(BASE_URL + "/" + rel_by_lang[lg])}" />'
            for lg in LANGS
        )
        xdef = f'    <xhtml:link rel="alternate" hreflang="x-default" href="{esc(BASE_URL + "/" + rel_by_lang["en"])}" />'
        for lg in LANGS:
            loc = f"{BASE_URL}/{rel_by_lang[lg]}"
            url_blocks.append(
                f"  <url>\n"
                f"    <loc>{esc(loc)}</loc>\n"
                f"    <lastmod>{lastmod}</lastmod>\n"
                f"    <priority>{priority}</priority>\n"
                f"{alts}\n"
                f"{xdef}\n"
                f"  </url>"
            )

    add_url_group({lg: f"{lg}/" for lg in LANGS}, "1.0")
    add_url_group({lg: f"{lg}/guide/" for lg in LANGS}, "0.9")
    add_url_group({lg: f"{lg}/contact/" for lg in LANGS}, "0.6")
    add_url_group({lg: f"{lg}/terms/" for lg in LANGS}, "0.5")
    for s in sorted(substances, key=lambda x: x["key"]):
        k = s["key"]
        add_url_group({lg: f"{lg}/s/{k}/" for lg in LANGS}, "0.8")

    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
        '        xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
        + "\n".join(url_blocks)
        + "\n</urlset>\n"
    )


def build() -> None:
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    substances: list[dict[str, Any]] = data["substances"]
    rules: list[dict[str, Any]] = data["rules"]
    reviewed: str = data.get("reviewed", "2026-12")

    subs_by_key = {s["key"]: s for s in substances}
    rules_by_sub: dict[str, list[dict[str, Any]]] = {s["key"]: [] for s in substances}
    for r in rules:
        rules_by_sub[r["a"]].append(r)
        rules_by_sub[r["b"]].append(r)

    total = len(substances)
    drugs = sum(1 for s in substances if s.get("kind") == "drug")
    supps = total - drugs
    ui = ui_strings(reviewed)

    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    assets_out = OUT_DIR / "assets"
    assets_out.mkdir(parents=True, exist_ok=True)

    shutil.copy2(SRC_DIR / "style.css", assets_out / "style.css")
    shutil.copy2(SRC_DIR / "app.js", assets_out / "app.js")
    for f in (SRC_DIR / "assets").iterdir():
        if f.is_file():
            shutil.copy2(f, assets_out / f.name)
    shots_src = SRC_DIR / "assets" / "shots"
    if shots_src.is_dir():
        shots_out = assets_out / "shots"
        shots_out.mkdir(parents=True, exist_ok=True)
        for f in shots_src.iterdir():
            if f.is_file():
                shutil.copy2(f, shots_out / f.name)

    (OUT_DIR / ".nojekyll").write_text("", encoding="utf-8")
    (OUT_DIR / "CNAME").write_text(f"{CUSTOM_DOMAIN}\n", encoding="utf-8")
    (OUT_DIR / "index.html").write_text(build_root_index(), encoding="utf-8")
    for slug, title, desc, heading in (
        ("guide", "Compatibility Guide", "Searchable Dose compatibility guide backed by NIH and FDA sources.", "Dose — Compatibility Guide"),
        ("contact", "About & Contact", "Official organization contacts, user support, and privacy policy for Dose (app.dose.reminder).", "Dose — Organization Contacts"),
        ("terms", "Terms of Use", "Official Terms of Use for Dose (app.dose.reminder).", "Dose — Terms of Use"),
    ):
        d = OUT_DIR / slug
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(build_root_redirect(slug, title, desc, heading), encoding="utf-8")

    (OUT_DIR / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\n\nSitemap: {BASE_URL}/sitemap.xml\n",
        encoding="utf-8",
    )
    lastmod = datetime.date.today().isoformat()
    (OUT_DIR / "sitemap.xml").write_text(build_sitemap(substances, lastmod), encoding="utf-8")

    page_count = 0
    for lang in LANGS:
        lang_dir = OUT_DIR / lang
        lang_dir.mkdir(parents=True, exist_ok=True)
        (lang_dir / "index.html").write_text(
            build_landing(lang, ui[lang], subs_by_key, reviewed),
            encoding="utf-8",
        )
        page_count += 1
        guide_dir = lang_dir / "guide"
        guide_dir.mkdir(parents=True, exist_ok=True)
        (guide_dir / "index.html").write_text(
            build_guide(lang, ui[lang], substances, subs_by_key, rules_by_sub, reviewed),
            encoding="utf-8",
        )
        page_count += 1
        contact_dir = lang_dir / "contact"
        contact_dir.mkdir(parents=True, exist_ok=True)
        (contact_dir / "index.html").write_text(
            build_contact(lang, ui[lang], reviewed),
            encoding="utf-8",
        )
        page_count += 1
        terms_dir = lang_dir / "terms"
        terms_dir.mkdir(parents=True, exist_ok=True)
        terms_text = (TERMS_DIR / f"{lang}.txt").read_text(encoding="utf-8")
        (terms_dir / "index.html").write_text(
            build_terms(lang, ui[lang], terms_text, reviewed),
            encoding="utf-8",
        )
        page_count += 1
        for sub in substances:
            sub_dir = lang_dir / "s" / sub["key"]
            sub_dir.mkdir(parents=True, exist_ok=True)
            (sub_dir / "index.html").write_text(
                build_substance(lang, ui[lang], sub, subs_by_key, rules_by_sub[sub["key"]], reviewed),
                encoding="utf-8",
            )
            page_count += 1

    print(
        f"Built {page_count} content pages (+4 root helpers, CNAME={CUSTOM_DOMAIN}) in {OUT_DIR}: "
        f"{total} entries ({supps} supplements + {drugs} drug classes), {len(rules)} rules, reviewed {reviewed}."
    )


if __name__ == "__main__":
    build()
