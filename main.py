import os, io, re, json, requests
from aiogram import Bot, Dispatcher, types
from aiogram.utils import executor
from PIL import Image
import easyocr

# === Конфигурация ===
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "YOUR_BOT_TOKEN_HERE")
BITRIX_WEBHOOK = os.getenv("BITRIX24_WEBHOOK_URL")  # https://<домен>.bitrix24.ru/rest/...
BITRIX_LEAD_FIELDS = {  # Поля CRM лида, которые будем заполнять
    "ФИО": "NAME",
    "Дата рождения": "BIRTHDATE",
    "Номер паспорта": "UF_CRM_PASSPORT",
    "Кем выдан": "UF_CRM_ISSUED_BY",
    "Адрес регистрации": "ADDRESS"
}

bot = Bot(token=TELEGRAM_TOKEN)
dp = Dispatcher(bot)
reader = easyocr.Reader(['ru'])

# === Хэндлер получения фото ===
@dp.message_handler(content_types=types.ContentType.PHOTO)
async def handle_photo(message: types.Message):
    file = await bot.get_file(message.photo[-1].file_id)
    downloaded = await bot.download_file(file.file_path)
    image = Image.open(downloaded)

    buf = io.BytesIO()
    image.save(buf, format='JPEG')
    buf.seek(0)

    # OCR
    result = reader.readtext(buf.read(), detail=0, paragraph=True)
    raw_text = "\n".join(result)

    # Извлечение данных
    data = extract_passport_data(raw_text)

    if data:
        await message.answer(format_data(data))

        # Отправка в CRM, если настроен вебхук
        if BITRIX_WEBHOOK:
            crm_resp = send_to_bitrix(data)
            if crm_resp.ok:
                await message.answer("✅ Данные отправлены в CRM.")
            else:
                await message.answer(f"⚠️ Не удалось отправить в CRM: {crm_resp.text}")
    else:
        await message.answer("❌ Не удалось распознать данные. Попробуйте другое фото.")

# === Функции ===
def extract_passport_data(text: str) -> dict:
    data = {}

    # Номер паспорта
    m = re.search(r"\b\d{4}\s?\d{6}\b", text)
    if m:
        data["Номер паспорта"] = m.group().replace(" ", "")

    # ФИО
    fio = re.findall(r"[А-ЯЁ][а-яё]+\s[А-ЯЁ][а-яё]+\s[А-ЯЁ][а-яё]+", text)
    if fio:
        data["ФИО"] = fio[0].title()

    # Дата рождения
    b = re.search(r"\d{2}\.\d{2}\.\d{4}", text)
    if b:
        data["Дата рождения"] = b.group()

    # Кем выдан
    issued_lines = []
    for line in text.split("\n"):
        if "ОВД" in line.upper() or "ПАСПОРТ" in line.upper():
            issued_lines.append(line.strip())
    if issued_lines:
        data["Кем выдан"] = issued_lines[0]

    # Адрес регистрации (ищем ключевые слова)
    addr_lines = []
    for line in text.split("\n"):
        if any(k in line.lower() for k in ["г.", "ул.", "д.", "республика", "область", "просп.", "пер."]):
            addr_lines.append(line.strip())
    if addr_lines:
        data["Адрес регистрации"] = ", ".join(addr_lines[:3])

    return data

def format_data(d: dict) -> str:
    return "\n".join([f"{k}: {v}" for k, v in d.items()])

def send_to_bitrix(data: dict):
    payload = { "fields": {}, "params": {"REGISTER_SONET_EVENT":"Y"} }
    for k, v in data.items():
        bitrix_field = BITRIX_LEAD_FIELDS.get(k)
        if bitrix_field:
            payload["fields"][bitrix_field] = v
    payload["fields"]["TITLE"] = f"Паспорт {data.get('ФИО', '')}"
    headers = {"Content-Type": "application/json"}
    return requests.post(BITRIX_WEBHOOK, data=json.dumps(payload), headers=headers, timeout=10)

if __name__ == "__main__":
    executor.start_polling(dp, skip_updates=True)
