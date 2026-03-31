# Flower Chatbot

Chatbot tu van hoa su dung:
- Du lieu crawl tu website
- Vector search (FAISS + Sentence Transformers)
- Gemini de sinh cau tra loi
- Telegram Bot de giao tiep voi nguoi dung

## Yeu cau

- Python 3.10+
- Tao bot Telegram va lay token
- Gemini API key

## Cai dat

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Tao file `.env` o thu muc goc:

```env
GEMINI_API_KEY=your_gemini_api_key
TELEGRAM_BOT_TOKEN=your_telegram_bot_token
```

## Quy trinh chay (3 buoc)

### Buoc 1: Crawl du lieu

```bash
python crawler/crawl.py
```

Sau buoc nay se tao file `hoa_data.json`.

### Buoc 2: Build database (FAISS)

```bash
python build_database.py --rebuild
```

Sau buoc nay se tao/ghi de:
- `faiss_hoa.index`
- `faiss_metadata.json`

### Buoc 3: Chay chatbot

```bash
python -m chatbot.bot
```

Bot se chay polling Telegram. Vao Telegram, nhan `/start` de bat dau chat.

## Lenh bo sung

Search nhanh trong terminal:

```bash
python build_database.py --query "hoa sinh nhat" --top_k 5
```

Search interactive:

```bash
python build_database.py --search
```
