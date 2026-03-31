import os
import logging
import asyncio
import re
import csv
from datetime import datetime
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from dotenv import load_dotenv

from chatbot.agent import process_message

load_dotenv()
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")

if not TELEGRAM_BOT_TOKEN:
    raise ValueError("TELEGRAM_BOT_TOKEN chưa được cấu hình!")

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    welcome_message = (
        "Xin chào! Tôi là trợ lý AI chuyên tư vấn mua hoa.\n"
        "Bạn đang cần tìm hoa cho dịp gì (Khai trương, sinh nhật, kỉ niệm...), "
        "mức giá bao nhiêu, hay có yêu cầu đặc biệt nào không thì cứ nhắn cho tôi nhé!"
    )
    await update.message.reply_text(welcome_message)

async def handle_text_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.message.text or not update.effective_chat:
        return
        
    user_text = update.message.text
    
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='typing')
    
    try:
        loop = asyncio.get_running_loop()
        reply_text, recommended_items = await loop.run_in_executor(None, process_message, user_text)

        phone_match = re.search(r'\[PHONE:\s*(.*?)\]', reply_text)
        if phone_match:
            phone_number = phone_match.group(1).strip()
            reply_text = re.sub(r'\[PHONE:\s*.*?\]', '', reply_text).strip()

            csv_file = "customers.csv"
            file_exists = os.path.isfile(csv_file)

            try:
                username = "Unknown"
                if update.message and update.message.from_user:
                    username = update.message.from_user.username or update.message.from_user.full_name or "Unknown"

                chat_id = "Unknown"
                if update.effective_chat:
                    chat_id = update.effective_chat.id

                time_now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                with open(csv_file, mode="a", encoding="utf-8", newline="") as f:
                    writer = csv.writer(f)
                    if not file_exists:
                        writer.writerow(["Timestamp", "Chat ID", "Username", "Phone Number", "Context Message"])
                    writer.writerow([time_now, chat_id, username, phone_number, user_text])
                logging.info(f"Da luu SDT {phone_number} vao {csv_file}")
            except Exception as ex:
                logging.error(f"Lỗi khi lưu file CSV: {ex}")

        show_ids = []
        for match in re.finditer(r'\[SHOW:\s*(\d+)\]', reply_text):
            show_ids.append(int(match.group(1)))

        reply_text = re.sub(r'\[SHOW:\s*\d+\]', '', reply_text)

        messages = [msg.strip() for msg in reply_text.split('[SPLIT]') if msg.strip()]
        if not messages:
            messages = [reply_text.strip()]

        for idx, msg in enumerate(messages):
            if idx > 0:
                await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='typing')
                await asyncio.sleep(1.5)

            try:
                if update.message:
                    await update.message.reply_text(msg, parse_mode='Markdown')
            except Exception as e:
                logging.warning(f"Lỗi parse Markdown: {e}, fallback sang plaintext.")
                if update.message:
                    await update.message.reply_text(msg)

        count = 0
        for item in recommended_items:
            item_id = item.get("id")
            if item_id is not None and item_id in show_ids:
                if count >= 3:
                    break

                img_url = item.get("img_url")
                if img_url:
                    price = item.get('discounted_price') or item.get('original_price') or ''
                    caption = f"{item.get('flower_name', 'Hoa dep')} - {price}\nLink: {item.get('url', '')}"
                    try:
                        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='upload_photo')
                        await context.bot.send_photo(
                            chat_id=update.effective_chat.id, 
                            photo=img_url, 
                            caption=caption
                        )
                        count += 1
                        await asyncio.sleep(0.5)
                    except Exception as e:
                        logging.error(f"Lỗi khi gửi ảnh {img_url}: {e}")
    except Exception as e:
        logging.error(f"Lỗi khi xử lý message: {str(e)}")
        await update.message.reply_text("Xin lỗi, hệ thống đang gặp lỗi xử lý. Bạn đợi trong giây lát rồi nhắn lại nhé!")

def main() -> None:
    application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text_message))

    print("Bat dau khoi chay Bot Telegram...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
