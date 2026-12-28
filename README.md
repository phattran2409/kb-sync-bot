# kb-sync-bot: kế hoạch làm bài

Luồng chạy: scrape -> Markdown -> so sánh delta -> upload vector store -> hỏi bot.

## Cấu trúc

```
kb-sync-bot/
├── main.py                  # Phần 3: chạy cả pipeline một lần rồi thoát
├── app/
│   ├── config.py            # Đọc biến môi trường
│   ├── scraper.py           # Phần 1: lấy bài từ Zendesk API
│   ├── converter.py         # Phần 1: HTML -> Markdown, lưu <slug>.md
│   ├── delta.py             # Phần 3: phân loại added / updated / skipped
│   └── uploader.py          # Phần 2: upload vào Gemini File Search
├── prompts/system_prompt.txt  # Nguyên văn từ đề, không sửa
├── scripts/ask.py           # Phần 2: hỏi thử bot
├── tests/                   # Bonus: delta, uploader (giả lập API), ask
├── docs/README_SUBMIT.md    # Mẫu README tiếng Anh để nộp
├── Dockerfile
├── requirements.txt
└── .env.sample
```

## Thứ tự làm

### Bước 0. Cài đặt (15 phút)
    python -m venv .venv
    source .venv/bin/activate        # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    cp .env.sample .env              # rồi điền API_KEY

### Bước 1. Scrape và Markdown (2,5 giờ, 25 điểm)
File: `scraper.py`, `converter.py`. Chạy: `python scripts/scrape.py`
- [x] Đi theo `next_page` cho đến hết, bỏ bài `draft`
- [x] Giữ heading, code block, link tương đối
- [x] Dòng đầu mỗi file: `Article URL: <html_url>`
- Xong khi: `data/` có ít nhất 30 file .md, mở vài file đọc thấy sạch

### Bước 2. Vector store và bot (2 giờ, 20 điểm)
File: `uploader.py`, `scripts/ask.py`
- [x] Tạo (hoặc tìm lại) File Search store
- [x] Upload từng file, đặt cấu hình chunking
- [x] Log số file và số chunk (ước lượng nếu API không trả)
- Xong khi: hỏi "How do I add a YouTube video?" trả lời đúng, có `Article URL:`

### Bước 3. Job hằng ngày (2,5 giờ, 15 điểm)
File: `delta.py`, `main.py`, `Dockerfile`
- [x] Hash nội dung Markdown, lưu hash trong metadata của file trên store
- [x] Bài sửa: xóa bản cũ rồi upload bản mới
- [x] In `added=… updated=… skipped=…`
- [x] Workflow GitHub Actions chạy 1 lần/ngày (`.github/workflows/daily-sync.yml`)
- [ ] Push lên GitHub, thêm secret `API_KEY`, chạy thử, lấy link log
- Xong khi: chạy lần 2 liên tiếp cho ra `added=0 updated=0`

### Bước 4. Hoàn thiện (1 giờ, 10 điểm)
- [x] Viết test cho `delta.py`
- [ ] Chụp màn hình câu trả lời
- [ ] Chép `docs/README_SUBMIT.md` đè lên README này (tối đa 1 trang)
- [x] Commit sau mỗi bước, không commit `.env`
