# Passport OCR Bot v2

**Функции:**
1. Распознаёт данные разворота паспорта и страницы прописки.
2. Извлекает ФИО, дату рождения, номер паспорта, кем выдан и адрес регистрации.
3. Отправляет данные в Bitrix24 как лид (если указан BITRIX24_WEBHOOK_URL).

## Быстрый старт

```bash
pip install -r requirements.txt
export TELEGRAM_TOKEN="Ваш_telegram_token"
export BITRIX24_WEBHOOK_URL="https://<домен>.bitrix24.ru/rest/<id>/<code>/crm.lead.add.json"
python main.py
```

### Настройка Bitrix24

1. Зайдите в `Профиль пользователя -> Разработчикам -> Входящие вебхуки`.
2. Создайте новый входящий вебхук с правами `crm`.
3. Скопируйте URL и добавьте `/crm.lead.add.json` в конце.
4. Создайте в CRM пользовательские поля: `UF_CRM_PASSPORT`, `UF_CRM_ISSUED_BY` (текст).

## Развёртывание на Replit
- Загрузите файлы проекта, настройте Secrets `TELEGRAM_TOKEN`, `BITRIX24_WEBHOOK_URL`.
- Запустите `main.py`.
