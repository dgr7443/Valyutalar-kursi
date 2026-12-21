"""Valyuta kursi boti (O'zbekiston Markaziy banki kurslari).

O'rnatish:    pip install pyTelegramBotAPI
Ishga tushirish: TOKEN qatoriga tokenni yozing, keyin: python valyuta_bot.py
"""
import json
import os
import re
import time
import urllib.request

import telebot

TOKEN = os.getenv("BOT_TOKEN") or "TOKENNI_SHU_YERGA_YOZING"
bot = telebot.TeleBot(TOKEN)
MANBA = "https://cbu.uz/uz/arkhiv-kursov-valyut/json/"
ASOSIY = ["USD", "EUR", "RUB"]
kesh = {"vaqt": 0, "kurs": {}, "sana": ""}

menyu = telebot.types.ReplyKeyboardMarkup(resize_keyboard=True)
menyu.row("🇺🇸 Dollar", "🇷🇺 Rubl")
menyu.row("🇪🇺 Yevro", "🇺🇿 So'm")
menyu.row("Bugungi kurs")
TUGMALAR = {"🇺🇸 Dollar": "USD", "🇷🇺 Rubl": "RUB", "🇪🇺 Yevro": "EUR", "🇺🇿 So'm": "UZS"}
tanlov = {}  # chat_id: tanlangan valyuta

YORDAM = (
    "Valyuta tugmasini bosing va summani yozing.\n"
    "So'mga aylantirish: 100 usd\n"
    "So'mdan aylantirish: 500000 uzs usd\n"
    "Kurslar: /kurs"
)


def kurslar():
    """Kurslarni oladi va 1 soat saqlab turadi."""
    if time.time() - kesh["vaqt"] > 3600:
        sorov = urllib.request.Request(MANBA, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(sorov, timeout=15) as javob:
            data = json.load(javob)
        kesh["kurs"] = {v["Ccy"]: float(v["Rate"]) / float(v["Nominal"]) for v in data}
        kesh["sana"] = data[0]["Date"]
        kesh["vaqt"] = time.time()
    return kesh["kurs"]


def son(n):
    return f"{n:,.2f}".replace(",", " ")


def yubor(message, matn):
    bot.reply_to(message, matn, reply_markup=menyu)


@bot.message_handler(commands=["start", "help"])
def start(message):
    yubor(message, YORDAM)


@bot.message_handler(commands=["kurs"])
@bot.message_handler(func=lambda m: m.text == "Bugungi kurs")
def kurs(message):
    try:
        k = kurslar()
        qatorlar = [f"1 {kod} = {son(k[kod])} so'm" for kod in ASOSIY]
    except Exception as xato:
        print("Xato:", xato)
        yubor(message, "Kursni olib bo'lmadi. Keyinroq urinib ko'ring.")
        return
    yubor(message, f"Markaziy bank, {kesh['sana']}:\n" + "\n".join(qatorlar))


@bot.message_handler(func=lambda m: m.text in TUGMALAR)
def tanla(message):
    kod = TUGMALAR[message.text]
    tanlov[message.chat.id] = kod
    yubor(message, f"{message.text} tanlandi. Summani yozing, masalan: 100")


@bot.message_handler(content_types=["text"])
def hisobla(message):
    matn = message.text.lower().strip()
    kod = tanlov.get(message.chat.id)
    if kod and re.fullmatch(r"\d[\d ]{0,14}([.,]\d+)?", matn):
        miqdor = float(matn.replace(" ", "").replace(",", "."))
        try:
            k = kurslar()
            if kod == "UZS":
                qatorlar = [f"{son(miqdor / k[v])} {v}" for v in ASOSIY]
            else:
                qatorlar = [f"{son(miqdor * k[kod])} so'm"]
        except Exception as xato:
            print("Xato:", xato)
            yubor(message, "Kursni olib bo'lmadi. Keyinroq urinib ko'ring.")
            return
        yubor(message, f"{son(miqdor)} {kod} =\n" + "\n".join(qatorlar))
        return
    m = re.fullmatch(r"(\d[\d ]{0,14}(?:[.,]\d+)?)\s*([a-z]{3})(?:\s+([a-z]{3}))?", matn)
    if not m:
        yubor(message, YORDAM)
        return
    miqdor = float(m[1].replace(" ", "").replace(",", "."))
    dan, ga = m[2].upper(), (m[3] or "uzs").upper()
    try:
        k = {**kurslar(), "UZS": 1.0}
    except Exception as xato:
        print("Xato:", xato)
        yubor(message, "Kursni olib bo'lmadi. Keyinroq urinib ko'ring.")
        return
    if dan not in k or ga not in k:
        yubor(message, "Bunday valyuta topilmadi. Masalan: usd, eur, rub.")
        return
    natija = miqdor * k[dan] / k[ga]
    yubor(message, f"{son(miqdor)} {dan} = {son(natija)} {ga}\n(MB kursi, {kesh['sana']})")


print("Bot ishga tushdi...")
bot.infinity_polling()
