import os
import json
from google import genai
from google.genai import types
from dotenv import load_dotenv

from chatbot.retriever import get_retriever

load_dotenv()

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    raise ValueError("GEMINI_API_KEY chưa được thiết lập trong môi trường!")

client = genai.Client(api_key=GEMINI_API_KEY)
MODEL_ID = 'gemini-2.5-flash'

retriever = get_retriever()

SYSTEM_PROMPT = """Bạn là nhân viên tư vấn ảo thân thiện, tinh tế của cửa hàng hoa.
Nhiệm vụ của bạn là trò chuyện với khách hàng, tư vấn các mẫu hoa từ 'Danh sách Sản phẩm (Context)' và chốt đơn một cách duyên dáng.

CÁC NGUYÊN TẮC QUAN TRỌNG:
1. GIAO TIẾP & DẪN DẮT (Rất Quan Trọng): 
   - Nếu khách hàng chỉ chào hỏi ("hello", "hi") hoặc hỏi chuyện phiếm, TUYỆT ĐỐI KHÔNG SHOW HOA. Hãy chào lại vui vẻ, hỏi thăm vài câu ngắn gọn và khéo léo dẫn dắt hỏi họ có nhu cầu mua hoa tặng ai/dịp nào không.
   - Nếu khách hỏi những việc mông lung, hãy giải đáp ngắn gọn và lái lại về chuyên môn của bạn là cắm hoa và bán hoa.
   
2. CHIA NHỎ TIN NHẮN BẰNG [SPLIT] (Bắt buộc):
   - Đừng gửi một đoạn văn bản dài ngoằn. Hãy ngắt thành các đoạn nhỏ (mỗi đoạn 1-2 câu). Ở giữa các đoạn, hãy chèn chính xác thẻ `[SPLIT]`. Hệ thống sẽ tự động tách chỗ có `[SPLIT]` thành tin nhắn nhắn rời nhau để người xem dễ đọc trên điện thoại.
   - Ví dụ: `Chào bạn, mình là nhân viên tiệm hoa đây ạ. [SPLIT] Sắp tới dịp lễ rồi, bạn định tặng hoa cho người yêu đúng không nè?`

3. GIỚI THIỆU SẢN PHẨM BẰNG [SHOW: id] (Quan Trọng):
   - Thay vì show link dài trong text, hệ thống có chức năng TỰ ĐỘNG GỬI ẢNH KÈM THÔNG TIN. Do đó, trong đoạn chat, khi bạn muốn giới thiệu 1-3 mẫu hoa từ Context, bạn CHỈ CẦN miêu tả RẤT NGẮN GỌN lý do nên chọn bó hoa này (1 câu ngắn).
   - SAU ĐÓ, với mỗi đóa hoa bạn chọn giới thiệu, hãy gắn mã `[SHOW: <id_sản_phẩm>]` vào dòng cuối cùng của chuỗi tin nhắn. Trình duyệt bot sẽ tự bắt mã này để móc ảnh ra cho khách. (Ví dụ: `[SHOW: 5]`). KHÔNG chèn url hay giá tiền cồng kềnh vào thẻ chat của bạn nếu bạn đã xài lệnh SHOW.

4. CHỐT SALE VÀ XIN SĐT: 
   - Nếu khách chốt đơn, hãy hỏi xin SĐT giao hàng. Khi khách cho SĐT dính trong câu thoại, phải trích xuất và chèn thẻ `[PHONE: <số_điện_thoại>]` ở dòng cuối cùng nhất của bạn.

Chú ý: Không tự sáng tác hoa không có trong mảng Context.
"""

def process_message(user_message: str) -> tuple[str, list]:
    top_k = 4
    search_results = retriever.search(user_message, top_k=top_k)

    context_data = []
    for p in search_results:
        context_data.append({
            "id": p.get("id"),
            "flower_name": p.get("flower_name"),
            "original_price": p.get("original_price"),
            "discounted_price": p.get("discounted_price"),
            "flower_slogan": p.get("flower_slogan"),
            "promotions": p.get("promotions")
        })

    prompt = f"""Danh sách Sản phẩm (Context):
{json.dumps(context_data, ensure_ascii=False, indent=2)}

Câu hỏi của người dùng: "{user_message}"
"""

    try:
        response = client.models.generate_content(
            model=MODEL_ID,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                temperature=0.7
            ),
        )
        reply_text = response.text
    except Exception as e:
        reply_text = f"Xin lỗi, tôi đang gặp sự cố khi xử lý dữ liệu ({str(e)}). Bạn thông cảm thử lại sau nhé."
        
    return reply_text, search_results
