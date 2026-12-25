# Інструкції для агента (dose-guide)

Статичний 4-мовний (`en`, `uk`, `ru`, `es`) офіційний сайт, сторінки контактів організації та довідник сумісності добавок/ліків для **Dose** (`https://getdoseapp.com/`, GitHub Pages із папки `docs/`).

## Правила роботи
- Вихідні файли: `src/style.css`, `src/app.js`, `src/assets/`, `data/interactions.json`, `data/terms/*.txt`, `build.py`.
- `data/interactions.json` має дослівно збігатися з `~/Antigravity/Dose/assets/interactions.json`.
- Не редагуй згенеровані HTML у `docs/` вручну — змінюй шаблони/дані та перезбирай генератором.

## Обов'язкова перевірка після змін
```bash
python3 build.py && python3 verify.py
```
