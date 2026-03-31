# Flower Chatbot

Chatbot tư vấn hoa sử dụng:
- Dữ liệu crawl từ website
- Vector search (FAISS + Sentence Transformers)
- Gemini để sinh câu trả lời
- Telegram Bot để giao tiếp với người dùng

## Yêu cầu

- Python 3.10+
- Tạo bot Telegram và lấy token
- Gemini API key

## Cài đặt

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Tạo file `.env` ở thư mục gốc:

```env
GEMINI_API_KEY=your_gemini_api_key
TELEGRAM_BOT_TOKEN=your_telegram_bot_token
```

## Quy trình chạy (3 bước)

### Bước 1: Crawl dữ liệu

```bash
python crawler/crawl.py
```

Sau bước này sẽ tạo file `hoa_data.json`.

### Bước 2: Build database (FAISS)

```bash
python build_database.py --rebuild
```

Sau bước này sẽ tạo/ghi đè:
- `faiss_hoa.index`
- `faiss_metadata.json`

### Bước 3: Chạy chatbot

```bash
python -m chatbot.bot
```

Bot sẽ chạy polling Telegram. Vào Telegram, nhắn `/start` để bắt đầu chat.

## Lệnh bổ sung

Search nhanh trong terminal:

```bash
python build_database.py --query "hoa sinh nhật" --top_k 5
```

Search interactive:

```bash
python build_database.py --search
```
