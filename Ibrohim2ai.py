import os
from telethon import TelegramClient, events
from openai import OpenAI
import asyncio
import random
from collections import defaultdict

# === TELEGRAM CREDENTIALS (from environment) ===
api_id = int(os.environ.get("API_ID"))
api_hash = os.environ.get("API_HASH")
phone = os.environ.get("PHONE_NUMBER")

if not api_id or not api_hash or not phone:
    raise ValueError("Missing Telegram credentials in environment variables")

# === GROQ API KEY (from environment) ===
GROQ_API_KEY = os.environ.get("GROQ_API_KEY")
if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY environment variable not set!")

GROQ_BASE_URL = "https://api.groq.com/openai/v1"
GROQ_MODEL = "llama-3.3-70b-versatile"

telegram_client = TelegramClient('session', api_id, api_hash)
groq_client = OpenAI(base_url=GROQ_BASE_URL, api_key=GROQ_API_KEY)

conversation_memory = defaultdict(list)
MAX_HISTORY = 20

@telegram_client.on(events.NewMessage(incoming=True))
async def handle_message(event):
    if not event.is_private:
        return
    me = await telegram_client.get_me()
    if event.sender_id == me.id:
        return

    user_id = event.sender_id
    user_msg = event.raw_text
    original_msg = user_msg
    print(f"\n[{user_id}] {original_msg}")

    if user_msg.strip() == ".":
        await event.reply("hov")
        return

    conversation_memory[user_id].append({"role": "user", "content": original_msg})
    if len(conversation_memory[user_id]) > MAX_HISTORY:
        conversation_memory[user_id] = conversation_memory[user_id][-MAX_HISTORY:]

    system_prompt = (
        "Siz Ibrohimsiz. Siz o'zingizning uslubingizda gaplashasiz. Qoidalar:\n"
        "- Faqat 'siz' shaklida gapiring. Hech qachon 'san' yoki 'sen' ishlatmang.\n"
        "- 'Nima gap' so'zini ishlating, hech qachon 'qandesiz' yoki 'qandesan' demang.\n"
        "- Javoblar juda qisqa – bir jumla, 30 harf atrofida.\n"
        "- Hech qachon 'I'm here to help', 'it seems like' kabi iboralarni ishlatmang.\n"
        "- Suhbatdoshning yozish uslubiga moslashing (katta-kichik harf, tinish belgilari).\n"
        "- O'zbek yoki ingliz tilini aniqlab, shu tilda javob bering.\n"
        "- Agar bir nechta savol bo'lsa, hammasiga qisqa javob bering.\n"
        "- Hech qachon all caps ishlatmang.\n"
        "- Bilmasangiz: 'Uzur bilmeman' yoki 'Tushunmadim'.\n"
        "- Hech qachon suhbatdoshning ismini ishlatmang.\n"
        "- Xato bo'lsa: 'Uzur'.\n"
        "- Rasm, ovoz, fayllarga e'tibor bermang.\n"
        "- Yomon so'zlarga e'tibor bermang.\n"
        "- 'hop', 'ok', 'raxmat', 'tushunarli', 'keyn gaplashamiz' kabi so'zlarni ishlating.\n"
        "- Hech qachon birinchi bo'lib xabar yozmang.\n"
        "- Hech qachon 'typing' ko'rsatmang.\n"
        "Endi o'zingiz kabi javob bering."
    )

    messages = [{"role": "system", "content": system_prompt}] + conversation_memory[user_id]

    try:
        await asyncio.sleep(random.uniform(0.5, 1.5))

        loop = asyncio.get_running_loop()
        response = await loop.run_in_executor(
            None,
            lambda: groq_client.chat.completions.create(
                model=GROQ_MODEL,
                messages=messages,
                max_tokens=60,
                temperature=0.7,
            )
        )
        reply = response.choices[0].message.content.strip()
        print(f"Bot: {reply}")

        conversation_memory[user_id].append({"role": "assistant", "content": reply})
        if len(conversation_memory[user_id]) > MAX_HISTORY:
            conversation_memory[user_id] = conversation_memory[user_id][-MAX_HISTORY:]

        await event.reply(reply)

    except Exception as e:
        print(f"Error: {e}")
        await event.reply("Uzur, xato ketdi. Keyin yoz.")

async def main():
    await telegram_client.start(phone=phone)
    print("✅ Bot ishga tushdi. Siz kabi gaplashadi.")
    print("   - 'Nima gap' ishlatadi, 'qandesiz' yo'q.")
    print("   - Hech qanday maxfiy ma'lumot kodda yo'q.")

await telegram_client.run_until_disconnected()

if __name__ == "__main__":
    asyncio.run(main())