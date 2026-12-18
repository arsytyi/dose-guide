#!/usr/bin/env python3
"""Static site generator for Dose Compatibility Guide (arsytyi/dose-guide).

Follows DECISIONS.md (D-06..D-13):
- 4 localized landing/directory pages + N substance pages x 4 languages (en, uk, ru, es)
- All pair compatibility rules rendered inside both involved substance pages (no separate pair pages)
- Verbatim texts and sources from data/interactions.json without rewriting
- No browser compatibility checker in v1
- Zero external trackers or third-party font requests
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
GOOGLE_REFUND_URL = "https://support.google.com/googleplay/workflow/9813244"

LANGS = ("en", "uk", "ru", "es")
OG_LOCALE = {
    "en": "en_US",
    "uk": "uk_UA",
    "ru": "ru_RU",
    "es": "es_ES",
}
LANG_LABEL = {
    "en": ("EN", "English"),
    "uk": ("UK", "Українська"),
    "ru": ("RU", "Русский"),
    "es": ("ES", "Español"),
}

THEME_INIT_JS = (
    "<script>(function(){try{var t=localStorage.getItem('dose-theme');"
    "if(t==='dark'||t==='light')document.documentElement.setAttribute('data-theme',t);"
    "}catch(e){}})();</script>"
)

SVG_ICONS = {
    "sun": '<svg class="icon-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2"/><path d="M12 20v2"/><path d="m4.93 4.93 1.41 1.41"/><path d="m17.66 17.66 1.41 1.41"/><path d="M2 12h2"/><path d="M20 12h2"/><path d="m6.34 17.66-1.41 1.41"/><path d="m19.07 4.93-1.41 1.41"/></svg>',
    "moon": '<svg class="icon-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/></svg>',
    "shield": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>',
    "play": '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M5 3.868v16.264c0 .938 1.044 1.503 1.832.993l12.567-8.132a1.18 1.18 0 0 0 0-1.986L6.832 2.875C6.044 2.365 5 2.93 5 3.868Z"/></svg>',
    "wifi_off": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><line x1="2" y1="2" x2="22" y2="22"/><path d="M8.5 16.5a5 5 0 0 1 7 0"/><path d="M2 8.82a15 15 0 0 1 4.17-2.65"/><path d="M10.66 5c4.01-.36 8.14.9 11.34 3.76"/><path d="M16.85 11.25a10 10 0 0 1 2.22 1.68"/><path d="M5 13a10 10 0 0 1 5.24-2.76"/><line x1="12" y1="20" x2="12.01" y2="20"/></svg>',
    "book": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1 0-5H20"/></svg>',
    "wallet": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect width="20" height="14" x="2" y="5" rx="2"/><line x1="2" x2="22" y1="10" y2="10"/></svg>',
    "search": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg>',
    "avoid": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"/><path d="m4.9 4.9 14.2 14.2"/></svg>',
    "separate": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>',
    "together": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"/><path d="M12 16v-4"/><path d="M12 8h.01"/></svg>',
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


def ui_strings(total: int, supps: int, drugs: int, rules: int, reviewed: str) -> dict[str, dict[str, Any]]:
    uk_supps = plural_slavic(supps, "добавка", "добавки", "добавок")
    uk_drugs = plural_slavic(drugs, "група ліків", "групи ліків", "груп ліків")
    uk_entries = plural_slavic(total, "запис", "записи", "записів")
    uk_rules = plural_slavic(rules, "правило", "правила", "правил")
    ru_supps = plural_slavic(supps, "добавка", "добавки", "добавок")
    ru_drugs = plural_slavic(drugs, "группа лекарств", "группы лекарств", "групп лекарств")
    ru_entries = plural_slavic(total, "запись", "записи", "записей")
    ru_rules = plural_slavic(rules, "правило", "правила", "правил")
    return {
        "en": {
            "skip": "Skip to content",
            "brand_sub": "Compatibility Guide",
            "nav_dir": f"Directory ({total})",
            "theme_label": "Toggle color theme",
            "lang_nav_label": "Language",
            "landing_title": f"Dose — Supplement & Medication Compatibility Guide ({total} Entries, NIH & FDA)",
            "landing_desc": f"Offline pill reminder & compatibility guide covering {total} supplements and medication classes ({supps} supplements + {drugs} drug classes) and {rules} cited rules from NIH, MedlinePlus, and FDA.",
            "hero_badge": f"No INTERNET permission · {total} entries · {rules} rules",
            "hero_title": "Supplement & medication compatibility backed by NIH and FDA sources",
            "hero_lead": f"Check what is often taken together, what needs 2–6 hours spacing, and what to avoid without a doctor. All {total} entries are open to read here; the Dose Android app checks your schedule offline.",
            "cta_play": "Get Dose on Google Play",
            "cta_browse": f"Browse {total} substances",
            "shot_alt": "Dose Android app Doses screen with offline medication and supplement reminders",
            "trust1_t": "Offline, no accounts, no ads",
            "trust1_b": "The Google Play build does not declare the INTERNET permission. Your data stays on your phone with no accounts and no servers of ours (Android may include it in your Google backup if enabled).",
            "trust2_t": f"{total} entries · {rules} cited rules",
            "trust2_b": f"{supps} supplements and {drugs} medication classes. Every card and compatibility rule cites NIH ODS, MedlinePlus, NCCIH, or FDA labels. Drug cards provide general guidance without dosing advice.",
            "trust3_t": "14-day free trial, then $3.99 once",
            "trust3_b": "No subscription, no ads, no card required. After 14 days without purchasing, reminders and marking doses for already-added items continue to work (while stock alerts pause and custom sounds revert to default).",
            "dir_title": "Substance directory",
            "dir_sub": f"All {rules} compatibility rules are organized inside each substance page. Search by name or brand, or filter by category.",
            "search_label": "Search substances by name or brand",
            "search_ph": "Search: Iron, Euthyrox, Magnesium...",
            "filter_all": f"All ({total})",
            "filter_supp": f"Supplements ({supps})",
            "filter_drug": f"Medication classes ({drugs})",
            "shown_label": "Showing:",
            "empty_search": "No substances match your search. Try a generic name or clear the filter.",
            "kind_supp": "Supplement",
            "kind_drug": "Medication class",
            "crumb_home": "Home",
            "sub_title": "{name}: Description, Cautions & Compatibility — Dose Guide",
            "reviewed_label": f"Catalog reviewed: {reviewed}",
            "aliases_label": "Also searched as:",
            "sec_about": "What it is",
            "sec_intake": "Label directions",
            "sec_cautions": "Cautions",
            "drug_no_dose": "Medication class cards provide general intake rules and cautions from official labels without dosage recommendations. Always follow your prescription.",
            "sec_rules": "Compatibility & interactions",
            "no_rules_note": f"No known pair interactions are listed for this entry in the current Dose reference catalog (reviewed {reviewed}). This does not guarantee safety — consult a doctor or pharmacist before combining supplements and medications.",
            "avoid_badge": "Avoid without a doctor",
            "separate_badge": "Keep at least {h} h apart",
            "together_badge": "Often taken together",
            "source_label": "Source:",
            "sec_sources": "Reference sources",
            "sub_cta_t": "Automatic offline schedule checks",
            "sub_cta_b": "Dose warns you of conflicts as soon as you set intake times and sends exact offline reminders without accounts or subscriptions. 14-day full free trial, then a one-time $3.99 unlock.",
            "disclaimer": "Medical disclaimer: Dose and this guide do not replace a doctor's or pharmacist's consultation. Dose is a personal tracking and organizational tool — not a medical device — and does not diagnose, treat, cure, or prevent any medical condition. Reference notes do not account for your individual dosages, pregnancy, age, or health conditions.",
            "footer_privacy": "Privacy Policy",
            "footer_terms": "Terms of Use",
            "footer_contact": "About & Contact",
            "footer_play": "Google Play",
            "footer_support": "Support",
            "footer_meta": f"Catalog reviewed {reviewed} · NIH ODS / MedlinePlus / NCCIH / FDA",
            "nav_contact": "Contact",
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
            "contact_sources_body": f"The Google Play build of Dose does not declare the INTERNET permission; user data stays locally on the phone (Android Auto Backup may include it in the user's Google backup if enabled). Compatibility entries ({total} entries, {rules} rules, reviewed {reviewed}) cite NIH ODS, MedlinePlus, NCCIH, and DailyMed/FDA (plus secondary herb/nutrient references LPI and MSKCC where no primary monograph exists).",
            "refund_kicker": "Purchases & Refunds (Google Play)",
            "refund_body": "The optional one-time Dose Pro unlock (no subscription) is processed and managed by Google Play. You can request a refund directly through the official Google Play refund workflow, or contact user support if you need help restoring a purchase.",
            "refund_link_label": "Request a refund on Google Play",
        },
        "uk": {
            "skip": "Перейти до основного вмісту",
            "brand_sub": "Довідник сумісності",
            "nav_dir": f"Довідник ({total})",
            "theme_label": "Перемкнути тему оформлення",
            "lang_nav_label": "Мова",
            "landing_title": f"Dose — Довідник сумісності вітамінів, БАДів і ліків ({total} речовин, NIH і FDA)",
            "landing_desc": f"Офлайн-нагадування про ліки й довідник сумісності: {uk_entries} ({uk_supps} + {uk_drugs}) і {uk_rules} із джерелами NIH, MedlinePlus і FDA.",
            "hero_badge": f"Без дозволу INTERNET · {uk_entries} · {uk_rules}",
            "hero_title": "Сумісність вітамінів, БАДів і ліків — на основі джерел NIH і FDA",
            "hero_lead": f"Перевіряйте, які речовини часто приймають разом, що варто рознести на 2–6 годин, а чого уникати без лікаря. Усі {total} карток відкрито тут, а застосунок Dose перевіряє ваш розклад офлайн.",
            "cta_play": "Завантажити Dose в Google Play",
            "cta_browse": f"Перейти до {total} речовин",
            "shot_alt": "Екран Прийоми у застосунку Dose з офлайн-нагадуваннями про прийом ліків і вітамінів",
            "trust1_t": "Без інтернету, акаунтів і реклами",
            "trust1_b": "Версія для Google Play не запитує дозвіл INTERNET. Дані зберігаються на телефоні, без акаунтів і без наших серверів (Android може зберегти їх у вашу резервну копію Google, якщо вона увімкнена).",
            "trust2_t": f"{uk_entries} · {uk_rules} із джерелами",
            "trust2_b": f"{uk_supps} і {uk_drugs}. Кожна картка та правило посилаються на NIH ODS, MedlinePlus, NCCIH або інструкції FDA. Картки ліків містять загальні правила без доз.",
            "trust3_t": "14 днів безкоштовно, далі 99 грн назавжди",
            "trust3_b": "Без підписки й реклами, без картки на старті. Навіть без покупки після 14 днів нагадування та відмітка прийомів для вже доданих препаратів продовжують працювати (зупиняються лише нагадування про запас і власні звуки).",
            "dir_title": "Довідник речовин",
            "dir_sub": f"Усі {rules} правил сумісності зібрано всередині сторінок відповідних речовин. Шукайте за назвою або популярним брендом.",
            "search_label": "Пошук речовин за назвою або брендом",
            "search_ph": "Пошук: Залізо, Сорбіфер, Еутирокс...",
            "filter_all": f"Усі ({total})",
            "filter_supp": f"Добавки ({supps})",
            "filter_drug": f"Групи ліків ({drugs})",
            "shown_label": "Показано:",
            "empty_search": "Нічого не знайдено. Спробуйте іншу назву речовини або скиньте фільтр.",
            "kind_supp": "Добавка",
            "kind_drug": "Група ліків",
            "crumb_home": "Головна",
            "sub_title": "{name}: опис, застереження та сумісність — Довідник Dose",
            "reviewed_label": f"Каталог звірено: {reviewed}",
            "aliases_label": "Також шукають як:",
            "sec_about": "Що це",
            "sec_intake": "Правила з інструкції",
            "sec_cautions": "Застереження",
            "drug_no_dose": "Для груп ліків наводяться лише загальні правила прийому та застереження з офіційних інструкцій — без рекомендацій щодо доз. Дотримуйтеся призначення лікаря.",
            "sec_rules": "Сумісність і взаємодії",
            "no_rules_note": f"У поточній версії довідника Dose (звірено {reviewed}) для цієї речовини не знайдено відомих парних взаємодій. Це не гарантує безпеки — проконсультуйтеся з лікарем або фармацевтом.",
            "avoid_badge": "Не поєднувати без лікаря",
            "separate_badge": "Рознести щонайменше на {h} год",
            "together_badge": "Часто приймають разом",
            "source_label": "Джерело:",
            "sec_sources": "Джерела",
            "sub_cta_t": "Автоматична перевірка розкладу офлайн",
            "sub_cta_b": "Застосунок Dose попередить про можливий конфлікт просто під час налаштування часу прийому й нагадає вчасно без інтернету й підписок. 14 днів безкоштовно, далі 99 грн назавжди.",
            "disclaimer": "Медичний дисклеймер: довідник і застосунок Dose не замінюють консультацію лікаря або фармацевта. Dose призначений лише для особистого обліку та нагадувань, не є медичним виробом і не діагностує, не лікує, не виліковує та не запобігає жодним захворюванням. Довідка не враховує ваші індивідуальні дозування, вагітність, вік і супутні діагнози.",
            "footer_privacy": "Політика конфіденційності",
            "footer_terms": "Умови використання",
            "footer_contact": "Про нас і контакти",
            "footer_play": "Google Play",
            "footer_support": "Підтримка",
            "footer_meta": f"Каталог звірено {reviewed} · NIH ODS / MedlinePlus / NCCIH / FDA",
            "nav_contact": "Контакти",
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
            "contact_sources_body": f"Збірка Dose для Google Play не запитує дозвіл INTERNET; дані зберігаються на телефоні користувача без наших серверів (Android може зберегти їх у вашу резервну копію Google, якщо вона увімкнена). Довідник ({uk_entries}, {uk_rules}, звірено {reviewed}) посилається на NIH ODS, MedlinePlus, NCCIH і DailyMed/FDA (та вторинні джерела LPI й MSKCC для окремих трав і нутрієнтів).",
            "refund_kicker": "Покупки й повернення коштів (Google Play Refund)",
            "refund_body": "Разова покупка повної версії Dose Pro (без підписки) обробляється платформою Google Play. Повернення коштів можна оформити безпосередньо через офіційну форму Google Play, а з питань відновлення покупки звертайтеся в підтримку.",
            "refund_link_label": "Оформити повернення в Google Play",
        },
        "ru": {
            "skip": "Перейти к основному содержимому",
            "brand_sub": "Справочник совместимости",
            "nav_dir": f"Справочник ({total})",
            "theme_label": "Переключить тему оформления",
            "lang_nav_label": "Язык",
            "landing_title": f"Dose — Справочник совместимости витаминов, БАДов и лекарств ({total} записей, NIH и FDA)",
            "landing_desc": f"Офлайн-напоминания о лекарствах и справочник совместимости: {ru_entries} ({ru_supps} + {ru_drugs}) и {ru_rules} с источниками NIH, MedlinePlus и FDA.",
            "hero_badge": f"Без разрешения INTERNET · {ru_entries} · {ru_rules}",
            "hero_title": "Совместимость витаминов, БАДов и лекарств по источникам NIH и FDA",
            "hero_lead": f"Проверяйте, какие вещества часто принимают вместе, что нужно разнести на 2–6 часов, а чего избегать без врача. Все {total} карточек открыты здесь, а приложение Dose проверяет расписание офлайн.",
            "cta_play": "Скачать Dose в Google Play",
            "cta_browse": f"Перейти к {total} веществам",
            "shot_alt": "Экран Приёмы в приложении Dose с офлайн-напоминаниями о приёме лекарств и витаминов",
            "trust1_t": "Офлайн, без аккаунтов и рекламы",
            "trust1_b": "Версия для Google Play не запрашивает разрешение INTERNET. Данные хранятся на телефоне, без аккаунтов и без наших серверов (Android может сохранить их в вашу резервную копию Google, если она включена).",
            "trust2_t": f"{ru_entries} · {ru_rules} со ссылками",
            "trust2_b": f"{ru_supps} и {ru_drugs}. Каждая карточка и правило ссылаются на NIH ODS, MedlinePlus, NCCIH или инструкции FDA. Карточки лекарств содержат общие правила без доз.",
            "trust3_t": "14 дней бесплатно, затем одна покупка",
            "trust3_b": "Без подписки и рекламы ($3.99 в Tier-1, 99 грн в Украине). Даже без покупки после 14 дней напоминания и отметка приёмов для уже добавленных препаратов продолжают работать (останавливаются только напоминания о запасе и свои звуки).",
            "dir_title": "Справочник веществ",
            "dir_sub": f"Все {rules} правил совместимости собраны внутри страниц соответствующих веществ. Ищите по названию или бренду.",
            "search_label": "Поиск веществ по названию или бренду",
            "search_ph": "Поиск: Железо, Сорбифер, Эутирокс...",
            "filter_all": f"Все ({total})",
            "filter_supp": f"Добавки ({supps})",
            "filter_drug": f"Группы лекарств ({drugs})",
            "shown_label": "Показано:",
            "empty_search": "Ничего не найдено. Попробуйте другое название или сбросьте фильтр.",
            "kind_supp": "Добавка",
            "kind_drug": "Группа лекарств",
            "crumb_home": "Главная",
            "sub_title": "{name}: описание, предостережения и совместимость — Справочник Dose",
            "reviewed_label": f"Каталог сверен: {reviewed}",
            "aliases_label": "Также ищут как:",
            "sec_about": "Что это",
            "sec_intake": "Правила из инструкции",
            "sec_cautions": "Предостережения",
            "drug_no_dose": "Для групп лекарств приводятся общие правила приёма и предостережения из официальных инструкций — без рекомендаций по дозам. Следуйте назначению врача.",
            "sec_rules": "Совместимость и взаимодействия",
            "no_rules_note": f"В текущей версии справочника Dose (сверено {reviewed}) для этого вещества не найдено известных парных взаимодействий. Это не гарантирует безопасности — проконсультируйтесь с врачом или фармацевтом.",
            "avoid_badge": "Не сочетать без врача",
            "separate_badge": "Разнести минимум на {h} ч",
            "together_badge": "Часто принимают вместе",
            "source_label": "Источник:",
            "sec_sources": "Источники",
            "sub_cta_t": "Автоматическая проверка расписания офлайн",
            "sub_cta_b": "Приложение Dose предупредит о возможном конфликте прямо при настройке времени приёма и напомнит без интернета и подписок. 14 дней бесплатно, далее разовая покупка навсегда.",
            "disclaimer": "Медицинский дисклеймер: справочник и приложение Dose не заменяют консультацию врача или фармацевта. Dose предназначено для личного учёта и напоминаний, не является медицинским изделием и не диагностирует, не лечит, не излечивает и не предотвращает какие-либо заболевания. Справка не учитывает ваши индивидуальные дозировки, беременность, возраст и диагнозы.",
            "footer_privacy": "Политика конфиденциальности",
            "footer_terms": "Условия использования",
            "footer_contact": "О нас и контакты",
            "footer_play": "Google Play",
            "footer_support": "Поддержка",
            "footer_meta": f"Каталог сверен {reviewed} · NIH ODS / MedlinePlus / NCCIH / FDA",
            "nav_contact": "Контакты",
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
            "contact_sources_body": f"Сборка Dose для Google Play не запрашивает разрешение INTERNET; данные хранятся на телефоне без наших серверов (Android может сохранить их в вашу резервную копию Google, если она включена). Справочник ({ru_entries}, {ru_rules}, сверен {reviewed}) ссылается на NIH ODS, MedlinePlus, NCCIH и DailyMed/FDA (а также вторичные источники LPI и MSKCC для отдельных трав и нутриентов).",
            "refund_kicker": "Покупки и возврат средств (Google Play Refund)",
            "refund_body": "Разовая покупка полной версии Dose Pro (без подписки) обрабатывается платформой Google Play. Запросить возврат средств можно напрямую через официальную форму Google Play, а по вопросам восстановления покупки пишите в поддержку.",
            "refund_link_label": "Запросить возврат в Google Play",
        },
        "es": {
            "skip": "Ir al contenido principal",
            "brand_sub": "Guía de compatibilidad",
            "nav_dir": f"Directorio ({total})",
            "theme_label": "Cambiar tema de color",
            "lang_nav_label": "Idioma",
            "landing_title": f"Dose — Guía de compatibilidad de suplementos y medicamentos ({total} fichas, NIH y FDA)",
            "landing_desc": f"Recordatorio offline de pastillas y guía de compatibilidad con {total} fichas ({supps} suplementos + {drugs} grupos de fármacos) y {rules} reglas con fuentes NIH, MedlinePlus y FDA.",
            "hero_badge": f"Sin permiso de INTERNET · {total} fichas · {rules} reglas",
            "hero_title": "Compatibilidad de suplementos y medicamentos con fuentes NIH y FDA",
            "hero_lead": f"Consulta qué sustancias suelen tomarse juntas, cuáles conviene separar 2–6 horas y cuáles evitar sin médico. Las {total} fichas son abiertas aquí; la app Dose revisa tu horario sin conexión.",
            "cta_play": "Descargar Dose en Google Play",
            "cta_browse": f"Ver las {total} sustancias",
            "shot_alt": "Pantalla Tomas de la app Dose con recordatorios offline de pastillas y suplementos",
            "trust1_t": "Sin conexión, sin cuentas ni anuncios",
            "trust1_b": "La versión de Google Play no solicita permiso de INTERNET. Tus datos se guardan en tu teléfono sin cuentas ni servidores nuestros (Android puede incluirlos en tu copia de seguridad de Google si la tienes activada).",
            "trust2_t": f"{total} fichas · {rules} reglas con fuentes",
            "trust2_b": f"{supps} suplementos y {drugs} grupos de medicamentos. Cada ficha y regla cita NIH ODS, MedlinePlus, NCCIH o prospectos FDA. Las fichas de medicamentos no incluyen recomendaciones de dosis.",
            "trust3_t": "14 días gratis, luego un pago único",
            "trust3_b": "Sin suscripciones ni anuncios ($3.99 Tier-1). Tras 14 días sin comprar, siguen funcionando los recordatorios y el registro de los productos ya añadidos (se pausan las alertas de stock y los sonidos propios vuelven al predeterminado).",
            "dir_title": "Directorio de sustancias",
            "dir_sub": f"Todas las {rules} reglas de compatibilidad están dentro de cada ficha. Busca por nombre o marca comercial.",
            "search_label": "Buscar sustancias por nombre o marca",
            "search_ph": "Buscar: Hierro, Euthyrox, Magnesio...",
            "filter_all": f"Todas ({total})",
            "filter_supp": f"Suplementos ({supps})",
            "filter_drug": f"Medicamentos ({drugs})",
            "shown_label": "Mostrando:",
            "empty_search": "No hay coincidencias. Prueba con otro nombre o limpia el filtro.",
            "kind_supp": "Suplemento",
            "kind_drug": "Grupo de fármacos",
            "crumb_home": "Inicio",
            "sub_title": "{name}: descripción, precauciones y compatibilidad — Guía Dose",
            "reviewed_label": f"Catálogo revisado: {reviewed}",
            "aliases_label": "También buscado como:",
            "sec_about": "Qué es",
            "sec_intake": "Indicaciones del prospecto",
            "sec_cautions": "Precauciones",
            "drug_no_dose": "Las fichas de grupos de medicamentos ofrecen pautas generales y precauciones de fuentes oficiales, sin recomendaciones de dosis. Sigue siempre la pauta de tu médico.",
            "sec_rules": "Compatibilidad e interacciones",
            "no_rules_note": f"No se han encontrado interacciones de pares conocidas para esta ficha en el catálogo de referencia actual de Dose (revisado {reviewed}). Esto no garantiza seguridad — consulta siempre con tu médico o farmacéutico.",
            "avoid_badge": "No combinar sin médico",
            "separate_badge": "Separar al menos {h} h",
            "together_badge": "Se suelen tomar juntos",
            "source_label": "Fuente:",
            "sec_sources": "Fuentes de referencia",
            "sub_cta_t": "Avisos automáticos en tu horario sin conexión",
            "sub_cta_b": "Dose te avisa de posibles conflictos al configurar tus horarios y envía recordatorios exactos sin internet ni suscripciones. 14 días gratis y luego un solo pago de $3.99 para siempre.",
            "disclaimer": "Aviso médico: Dose y esta guía no sustituyen la consulta médica ni farmacéutica. Dose es una herramienta personal de organización y recordatorio, no es un dispositivo médico y no diagnostica, trata, cura ni previene ninguna enfermedad. La referencia no tiene en cuenta tus dosis individuales, embarazo, edad ni diagnósticos.",
            "footer_privacy": "Política de privacidad",
            "footer_terms": "Términos de uso",
            "footer_contact": "Contacto y organización",
            "footer_play": "Google Play",
            "footer_support": "Soporte",
            "footer_meta": f"Catálogo revisado {reviewed} · NIH ODS / MedlinePlus / NCCIH / FDA",
            "nav_contact": "Contacto",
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
            "contact_sources_body": f"La versión de Google Play de Dose no solicita permiso de INTERNET; los datos permanecen en el teléfono sin servidores nuestros (Android puede incluirlos en tu copia de Google si está activada). El catálogo ({total} fichas, {rules} reglas, revisado {reviewed}) cita NIH ODS, MedlinePlus, NCCIH y DailyMed/FDA (además de fuentes secundarias LPI y MSKCC para hierbas y nutrientes sin monografía primaria).",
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


def hreflang_links(rel_path_by_lang: dict[str, str]) -> str:
    lines = []
    for lg in LANGS:
        href = f"{BASE_URL}/{rel_path_by_lang[lg]}"
        lines.append(f'  <link rel="alternate" hreflang="{lg}" href="{esc(href)}" />')
    lines.append(
        f'  <link rel="alternate" hreflang="x-default" href="{esc(BASE_URL + "/" + rel_path_by_lang["en"])}" />'
    )
    return "\n".join(lines)


def render_header(
    lang: str,
    t: dict[str, Any],
    asset_prefix: str,
    home_href: str,
    dir_href: str,
    contact_href: str,
    lang_hrefs: dict[str, str],
) -> str:
    lang_links = "".join(
        f'<a class="lang-pill" href="{esc(lang_hrefs[lg])}" hreflang="{lg}"'
        + (' aria-current="page"' if lg == lang else "")
        + f' aria-label="{esc(LANG_LABEL[lg][1])}">{LANG_LABEL[lg][0]}</a>'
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
    <div class="header-actions">
      <a class="nav-link" href="{esc(dir_href)}">{esc(t['nav_dir'])}</a>
      <a class="nav-link" href="{esc(contact_href)}">{esc(t['nav_contact'])}</a>
      <nav class="lang-switcher" aria-label="{esc(t['lang_nav_label'])}">{lang_links}</nav>
      <button id="theme-toggle" class="theme-toggle" type="button" aria-label="{esc(t['theme_label'])}" aria-pressed="false">
        {SVG_ICONS['moon']}{SVG_ICONS['sun']}
      </button>
    </div>
  </div>
</header>"""


def render_footer(lang: str, t: dict[str, Any], page_type: str, contact_href: str, terms_href: str) -> str:
    return f"""<footer class="site-footer">
  <div class="container">
    <div class="disclaimer-box" role="note">{esc(t['disclaimer'])}</div>
    <div class="footer-row">
      <div class="footer-links">
        <strong>Dose</strong>
        <a href="{esc(contact_href)}">{esc(t['footer_contact'])}</a>
        <a href="{esc(play_url(lang, page_type))}" target="_blank" rel="noopener noreferrer">{esc(t['footer_play'])}</a>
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
  <main id="main" class="container stack-lg">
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
    substances: list[dict[str, Any]],
    rules_by_sub: dict[str, list[dict[str, Any]]],
    reviewed: str,
) -> str:
    sorted_subs = sorted(substances, key=lambda s: s[lang].casefold())
    cards_html = []
    for s in sorted_subs:
        key = s["key"]
        name = s[lang]
        is_drug = s.get("kind") == "drug"
        kind_code = "drug" if is_drug else "supp"
        kind_label = t["kind_drug"] if is_drug else t["kind_supp"]
        pill_cls = "pill-drug" if is_drug else "pill-primary"
        rcount = len(rules_by_sub[key])
        aliases = s.get("aliases", [])
        search_hay = " ".join(
            [name, s["en"], s["uk"], s["ru"], s["es"], key.replace("_", " ")] + aliases
        ).lower()
        cards_html.append(
            f'<a class="sub-card" href="s/{esc(key)}/" data-kind="{kind_code}" data-search="{esc(search_hay)}">'
            f'<span class="sub-card-top">'
            f'<span class="sub-card-name">{esc(name)}</span>'
            f'<span class="pill {pill_cls}">{esc(kind_label)}</span>'
            f'</span>'
            f'<span class="sub-card-meta">'
            f'<span>{esc(plural_rules(lang, rcount))}</span>'
            f'<span class="sub-card-arrow" aria-hidden="true">→</span>'
            f'</span>'
            f'</a>'
        )

    play_href = play_url(lang, "landing")
    main_html = f"""    <section class="card hero-grid" aria-labelledby="hero-title">
      <div class="stack-md">
        <div>
          <span class="pill pill-primary">{SVG_ICONS['shield']}<span>{esc(t['hero_badge'])}</span></span>
        </div>
        <h1 id="hero-title" class="hero-title">{esc(t['hero_title'])}</h1>
        <p class="hero-lead">{esc(t['hero_lead'])}</p>
        <div class="btn-row">
          <a class="btn btn-primary" href="{esc(play_href)}" target="_blank" rel="noopener noreferrer">
            {SVG_ICONS['play']}<span>{esc(t['cta_play'])}</span>
          </a>
          <a class="btn btn-tonal" href="#directory">{esc(t['cta_browse'])}</a>
        </div>
      </div>
      <div class="phone-showcase">
        <img class="shot-light" src="../assets/shot-{lang}-light.webp" alt="{esc(t['shot_alt'])}" width="540" height="960" fetchpriority="high" />
        <img class="shot-dark" src="../assets/shot-{lang}-dark.webp" alt="{esc(t['shot_alt'])}" width="540" height="960" loading="lazy" />
      </div>
    </section>

    <section class="trust-grid" aria-label="Dose highlights">
      <div class="card-compact">
        <div class="tonal-icon">{SVG_ICONS['wifi_off']}</div>
        <h2 class="trust-title">{esc(t['trust1_t'])}</h2>
        <p class="trust-body">{esc(t['trust1_b'])}</p>
      </div>
      <div class="card-compact">
        <div class="tonal-icon">{SVG_ICONS['book']}</div>
        <h2 class="trust-title">{esc(t['trust2_t'])}</h2>
        <p class="trust-body">{esc(t['trust2_b'])}</p>
      </div>
      <div class="card-compact">
        <div class="tonal-icon">{SVG_ICONS['wallet']}</div>
        <h2 class="trust-title">{esc(t['trust3_t'])}</h2>
        <p class="trust-body">{esc(t['trust3_b'])}</p>
      </div>
    </section>

    <section id="directory" class="stack-md" aria-labelledby="dir-heading">
      <div>
        <h2 id="dir-heading" class="section-heading">{esc(t['dir_title'])}</h2>
        <p class="section-sub">{esc(t['dir_sub'])}</p>
      </div>
      <div class="dir-controls">
        <div class="search-wrap">
          <label class="sr-only" for="dir-search">{esc(t['search_label'])}</label>
          {SVG_ICONS['search']}
          <input id="dir-search" class="search-input" type="search" autocomplete="off" placeholder="{esc(t['search_ph'])}" />
        </div>
        <div class="seg-group" role="group" aria-label="{esc(t['dir_title'])}">
          <button type="button" class="seg-btn" data-filter="all" aria-pressed="true">{esc(t['filter_all'])}</button>
          <button type="button" class="seg-btn" data-filter="supp" aria-pressed="false">{esc(t['filter_supp'])}</button>
          <button type="button" class="seg-btn" data-filter="drug" aria-pressed="false">{esc(t['filter_drug'])}</button>
        </div>
      </div>
      <p class="sr-only" aria-live="polite">{esc(t['shown_label'])} <span id="dir-count">{len(substances)}</span></p>
      <div id="dir-grid" class="dir-grid">
        {"".join(cards_html)}
      </div>
      <p id="dir-empty" class="empty-state" hidden>{esc(t['empty_search'])}</p>
    </section>"""

    rel_paths = {lg: f"{lg}/" for lg in LANGS}
    lang_hrefs = {lg: f"../{lg}/" for lg in LANGS}
    canonical = f"{BASE_URL}/{lang}/"
    json_ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebSite",
                "name": "Dose Compatibility Guide",
                "url": f"{BASE_URL}/",
                "inLanguage": list(LANGS),
            },
            {
                "@type": "SoftwareApplication",
                "name": "Dose",
                "applicationCategory": "HealthApplication",
                "operatingSystem": "Android",
                "url": canonical,
                "downloadUrl": play_href,
                "inLanguage": list(LANGS),
                "dateModified": reviewed,
                "offers": {
                    "@type": "Offer",
                    "price": "3.99",
                    "priceCurrency": "USD",
                    "description": "14-day full free trial, then one-time lifetime unlock (no subscription).",
                },
            },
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
        header_html=render_header(lang, t, "../assets/", "./", "#directory", "contact/", lang_hrefs),
        main_html=main_html,
        footer_html=render_footer(lang, t, "landing", "contact/", "terms/"),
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

    # Sort rules: avoid first, then separate (largest hours first), then together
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
            f'<span class="pill pill-warn">{SVG_ICONS["separate"]}<span>{esc(plural_rules(lang, sep_n))}</span></span>'
        )
    if tog_n:
        summary_pills.append(
            f'<span class="pill pill-muted">{SVG_ICONS["together"]}<span>{tog_n} · {esc(t["together_badge"])}</span></span>'
        )
    if not summary_pills:
        summary_pills.append(
            f'<span class="pill pill-muted"><span>{esc(plural_rules(lang, 0))}</span></span>'
        )

    # Display clean deduplicated aliases distinct from primary name
    seen_alias = {name.casefold()}
    display_aliases = []
    for a in sub.get("aliases", []):
        norm = a.strip()
        if norm and norm.casefold() not in seen_alias and len(norm) >= 2:
            seen_alias.add(norm.casefold())
            display_aliases.append(norm)
    aliases_html = ""
    if display_aliases:
        aliases_html = (
            f'<p class="aliases-line"><strong>{esc(t["aliases_label"])}</strong> '
            f'{esc(" · ".join(display_aliases[:12]))}</p>'
        )

    drug_note_html = f'<p class="note-box">{esc(t["drug_no_dose"])}</p>' if is_drug else ""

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
                f'<div class="tile">'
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

    # Collect unique authoritative sources (info.sources + rule sources)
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
    main_html = f"""    <nav class="breadcrumb" aria-label="Breadcrumb">
      <a href="../../">{esc(t['crumb_home'])}</a>
      <span aria-hidden="true">/</span>
      <a href="../../#directory">{esc(t['dir_title'])}</a>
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
        {aliases_html}
        <div class="summary-pills">{"".join(summary_pills)}</div>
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
        {rules_block}
      </section>

      <section class="card-compact stack-sm" aria-labelledby="refund-heading">
        <h2 id="refund-heading" class="tile-kicker">{esc(t['refund_kicker'])}</h2>
        <p class="prose">{esc(t['refund_body'])}</p>
        <div class="btn-row" style="padding-top:4px;">
          <a class="btn btn-tonal" href="{esc(GOOGLE_REFUND_URL)}" target="_blank" rel="noopener noreferrer">{esc(t['refund_link_label'])}</a>
          <a class="nav-link" href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a>
        </div>
      </section>

      <div class="bottom-grid">
        <section class="card-compact" aria-labelledby="sources-heading">
          <h2 id="sources-heading" class="tile-kicker">{esc(t['sec_sources'])}</h2>
          <ul class="sources-list">{sources_items}</ul>
        </section>
        <aside class="cta-card">
          <div class="stack-sm">
            <h2 class="cta-title">{esc(t['sub_cta_t'])}</h2>
            <p class="cta-body">{esc(t['sub_cta_b'])}</p>
          </div>
          <div>
            <a class="btn btn-primary" href="{esc(play_href)}" target="_blank" rel="noopener noreferrer">
              {SVG_ICONS['play']}<span>{esc(t['cta_play'])}</span>
            </a>
          </div>
        </aside>
      </div>
    </article>"""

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
                    {"@type": "ListItem", "position": 2, "name": t["dir_title"], "item": f"{BASE_URL}/{lang}/#directory"},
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
                "isPartOf": {"@type": "WebSite", "name": "Dose Compatibility Guide", "url": f"{BASE_URL}/"},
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
        header_html=render_header(lang, t, "../../../assets/", "../../", "../../#directory", "../../contact/", lang_hrefs),
        main_html=main_html,
        footer_html=render_footer(lang, t, "substance", "../../contact/", "../../terms/"),
        skip_label=t["skip"],
    )


def build_contact(lang: str, t: dict[str, Any], reviewed: str) -> str:
    play_href = play_url(lang, "contact")
    main_html = f"""    <nav class="breadcrumb" aria-label="Breadcrumb">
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
          <a class="nav-link" href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a>
        </div>
      </section>

      <div class="bottom-grid">
        <section class="card-compact stack-sm" aria-labelledby="policy-heading">
          <h2 id="policy-heading" class="tile-kicker">{esc(t['contact_sources_kicker'])}</h2>
          <p class="prose">{esc(t['contact_sources_body'])}</p>
        </section>
        <aside class="cta-card">
          <div class="stack-sm">
            <h2 class="cta-title">{esc(t['sub_cta_t'])}</h2>
            <p class="cta-body">{esc(t['sub_cta_b'])}</p>
          </div>
          <div>
            <a class="btn btn-primary" href="{esc(play_href)}" target="_blank" rel="noopener noreferrer">
              {SVG_ICONS['play']}<span>{esc(t['cta_play'])}</span>
            </a>
          </div>
        </aside>
      </div>
    </article>"""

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
        header_html=render_header(lang, t, "../../assets/", "../", "../#directory", "./", lang_hrefs),
        main_html=main_html,
        footer_html=render_footer(lang, t, "contact", "./", "../terms/"),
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

    section_tiles = []
    for heading, paras in sections:
        paras_html = "".join(f'<p class="prose">{linkify_terms_text(p)}</p>' for p in paras)
        section_tiles.append(
            f'<section class="tile stack-sm">'
            f'<h2 class="tile-kicker">{esc(heading)}</h2>'
            f'{paras_html}'
            f'</section>'
        )

    meta_pill = f'<span class="pill pill-muted">{esc(meta_line)}</span>' if meta_line else ""
    main_html = f"""    <nav class="breadcrumb" aria-label="Breadcrumb">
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

      <div class="tile-group">
        {"".join(section_tiles)}
      </div>
    </article>"""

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
        header_html=render_header(lang, t, "../../assets/", "../", "../#directory", "../contact/", lang_hrefs),
        main_html=main_html,
        footer_html=render_footer(lang, t, "terms", "../contact/", "./"),
        skip_label=t["skip"],
    )


def build_terms_root_redirect() -> str:
    rel_paths = {lg: f"{lg}/terms/" for lg in LANGS}
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Terms of Use — Dose ({CUSTOM_DOMAIN})</title>
  <meta name="description" content="Official Terms of Use for Dose (app.dose.reminder)." />
  <link rel="canonical" href="{BASE_URL}/en/terms/" />
{hreflang_links(rel_paths)}
  <meta http-equiv="refresh" content="0; url=../en/terms/" />
  <link rel="icon" type="image/png" href="../assets/favicon.png" />
  <link rel="stylesheet" href="../assets/style.css" />
</head>
<body>
  <main class="container">
    <div class="card root-wrap stack-sm">
      <h1 class="page-title">Dose — Terms of Use</h1>
      <p class="section-sub">Redirecting to <a href="../en/terms/">English Terms of Use</a> (<a href="../uk/terms/">Українська</a> · <a href="../ru/terms/">Русский</a> · <a href="../es/terms/">Español</a>).</p>
      <p class="aliases-line">Organization: <a href="mailto:{ORG_EMAIL}">{ORG_EMAIL}</a> · Support: <a href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a> · <a href="{PRIVACY_URL}">Privacy Policy</a></p>
    </div>
  </main>
</body>
</html>
"""


def build_contact_root_redirect() -> str:
    rel_paths = {lg: f"{lg}/contact/" for lg in LANGS}
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>About &amp; Contact — Dose ({CUSTOM_DOMAIN})</title>
  <meta name="description" content="Official organization contacts, user support, and privacy policy for Dose (app.dose.reminder)." />
  <link rel="canonical" href="{BASE_URL}/en/contact/" />
{hreflang_links(rel_paths)}
  <meta http-equiv="refresh" content="0; url=../en/contact/" />
  <link rel="icon" type="image/png" href="../assets/favicon.png" />
  <link rel="stylesheet" href="../assets/style.css" />
</head>
<body>
  <main class="container">
    <div class="card root-wrap stack-sm">
      <h1 class="page-title">Dose — Organization Contacts</h1>
      <p class="section-sub">Redirecting to <a href="../en/contact/">English contact page</a> (<a href="../uk/contact/">Українська</a> · <a href="../ru/contact/">Русский</a> · <a href="../es/contact/">Español</a>).</p>
      <p class="aliases-line">Organization: <a href="mailto:{ORG_EMAIL}">{ORG_EMAIL}</a> · Support: <a href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a> · <a href="{PRIVACY_URL}">Privacy Policy</a></p>
    </div>
  </main>
</body>
</html>
"""


def build_root_index(total: int, rules: int) -> str:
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
  <title>Dose — Supplement &amp; Medication Compatibility Guide</title>
  <meta name="description" content="Choose your language for the Dose compatibility guide ({total} supplements and medication classes, {rules} rules backed by NIH and FDA sources)." />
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
          <span class="brand-sub">Supplement &amp; Medication Compatibility Guide</span>
        </span>
      </div>
      <h1 class="page-title">Choose your language</h1>
      <p class="section-sub">{total} supplements and medication classes · {rules} rules backed by NIH, MedlinePlus, and FDA sources.</p>
      <div class="root-lang-grid">{cards}</div>
      <p class="aliases-line" style="padding-top:8px;">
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
    ui = ui_strings(total, supps, drugs, len(rules), reviewed)

    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    assets_out = OUT_DIR / "assets"
    assets_out.mkdir(parents=True, exist_ok=True)

    # Copy static assets
    shutil.copy2(SRC_DIR / "style.css", assets_out / "style.css")
    shutil.copy2(SRC_DIR / "app.js", assets_out / "app.js")
    for f in (SRC_DIR / "assets").iterdir():
        if f.is_file():
            shutil.copy2(f, assets_out / f.name)

    # Root language chooser + custom domain CNAME + technical SEO files
    (OUT_DIR / ".nojekyll").write_text("", encoding="utf-8")
    (OUT_DIR / "CNAME").write_text(f"{CUSTOM_DOMAIN}\n", encoding="utf-8")
    (OUT_DIR / "index.html").write_text(build_root_index(total, len(rules)), encoding="utf-8")
    contact_root = OUT_DIR / "contact"
    contact_root.mkdir(parents=True, exist_ok=True)
    (contact_root / "index.html").write_text(build_contact_root_redirect(), encoding="utf-8")
    terms_root = OUT_DIR / "terms"
    terms_root.mkdir(parents=True, exist_ok=True)
    (terms_root / "index.html").write_text(build_terms_root_redirect(), encoding="utf-8")
    (OUT_DIR / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\n\nSitemap: {BASE_URL}/sitemap.xml\n",
        encoding="utf-8",
    )
    lastmod = datetime.date.today().isoformat()
    (OUT_DIR / "sitemap.xml").write_text(build_sitemap(substances, lastmod), encoding="utf-8")

    # 4 landings + 4 contact pages + N*4 substance pages
    page_count = 0
    for lang in LANGS:
        lang_dir = OUT_DIR / lang
        lang_dir.mkdir(parents=True, exist_ok=True)
        (lang_dir / "index.html").write_text(
            build_landing(lang, ui[lang], substances, rules_by_sub, reviewed),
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
        f"Built {page_count} content pages (+2 root helpers, CNAME={CUSTOM_DOMAIN}) in {OUT_DIR}: "
        f"{total} entries ({supps} supplements + {drugs} drug classes), {len(rules)} rules, reviewed {reviewed}."
    )


if __name__ == "__main__":
    build()
