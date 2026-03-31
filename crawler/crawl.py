import json
import time
import logging
from bs4 import BeautifulSoup
import requests


SITEMAPS = [
    "https://hoatuoimymy.com/product-sitemap1.xml",
    "https://hoatuoimymy.com/product-sitemap2.xml",
    "https://hoatuoimymy.com/product-sitemap3.xml",
    "https://hoatuoimymy.com/product-sitemap4.xml",
]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}

DELAY = 0.5 
OUTPUT_FILE = "hoa_data.json"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)

SHOP_NOISE = [
    "Hoa Tươi My My",
    "Hotline",
    "hoatuoimymy1202@gmail.com",
    "www.hoatuoimymy.com",
    "Giới thiệu",
    "Chính sách bảo mật",
    "Điều khoản dịch vụ",
    "Chính sách vận chuyển",
    "Hướng dẫn thanh toán",
    "Bản quyền thuộc về",
    "Mở cửa: 7h - 22h",
]


def is_img_url(url: str) -> bool:
    return any(url.lower().endswith(ext) for ext in (".jpg", ".jpeg", ".png", ".webp", ".gif"))


def get(url: str) -> requests.Response | None:
    for attempt in range(3):
        try:
            r = requests.get(url, headers=HEADERS, timeout=15)
            r.raise_for_status()
            return r
        except requests.RequestException as e:
            log.warning(f"Attempt {attempt+1}/3 failed for {url}: {e}")
            time.sleep(2)
    log.error(f"Bỏ qua URL (không lấy được): {url}")
    return None



def crawl_sitemap(sitemap_url: str) -> list[str]:
    log.info(f"Đang đọc sitemap: {sitemap_url}")
    r = get(sitemap_url)
    if not r:
        return []
    soup = BeautifulSoup(r.content, "xml")
    urls = [
        loc.text.strip()
        for loc in soup.find_all("loc")
        if not is_img_url(loc.text.strip())
    ]
    log.info(f"  -> {len(urls)} URL sản phẩm")
    return urls


def crawl_all_sitemaps(sitemaps: list[str]) -> list[str]:
    all_urls = []
    for sm in sitemaps:
        all_urls.extend(crawl_sitemap(sm))
        time.sleep(DELAY)
    seen = set()
    unique = []
    for u in all_urls:
        if u not in seen:
            seen.add(u)
            unique.append(u)
    log.info(f"Tổng cộng {len(unique)} URL duy nhất từ {len(sitemaps)} sitemap")
    return unique


def is_shop_noise(text: str) -> bool:
    return any(noise.lower() in text.lower() for noise in SHOP_NOISE)


def clean_text(text: str) -> str:
    return " ".join(text.split()).strip()


def get_detail_info(url: str) -> dict | None:
    r = get(url)
    if not r:
        return None

    soup = BeautifulSoup(r.content, "html.parser")

    h1 = soup.find("h1", class_="product_title")
    flower_name = clean_text(h1.text) if h1 else ""

    price_spans = soup.find_all("span", class_="woocommerce-Price-amount amount")

    del_tag = soup.select_one("del .woocommerce-Price-amount")
    ins_tag = soup.select_one("ins .woocommerce-Price-amount")

    if del_tag and ins_tag:
        original_price   = clean_text(del_tag.text)
        discounted_price = clean_text(ins_tag.text)
    elif price_spans:
        original_price   = clean_text(price_spans[0].text)
        discounted_price = clean_text(price_spans[1].text) if len(price_spans) > 1 else None
    else:
        original_price   = None
        discounted_price = None

    discount_tag = (
        soup.find("span", class_="on-sale")
        or soup.find("div",  class_=lambda c: c and "on-sale" in c)
        or soup.find("span", class_=lambda c: c and "badge" in c and "sale" in c)
        or soup.find("div",  class_="badge-inner secondary on-sale")
    )
    discount_percentage = clean_text(discount_tag.text) if discount_tag else None

    img_tag = (
        soup.find("img", class_=lambda c: c and "wp-post-image" in c)
        or soup.select_one(".woocommerce-product-gallery img")
        or soup.select_one(".product-images img")
    )
    if img_tag:
        img_url = (
            img_tag.get("data-large_image")
            or img_tag.get("data-src")
            or img_tag.get("src", "")
        )
    else:
        img_url = None

    flower_slogan = None
    desc_tab = soup.find(id="tab-description") or soup.find("div", class_="woocommerce-Tabs-panel--description")
    if desc_tab:
        h3 = desc_tab.find("h3")
        if h3:
            flower_slogan = clean_text(h3.text)

    if not flower_slogan:
        for h3 in soup.find_all("h3"):
            text = clean_text(h3.text)
            if text and not is_shop_noise(text):
                flower_slogan = text
                break

    flower_description = None
    if desc_tab:
        for tag in desc_tab(["script", "style"]):
            tag.decompose()
        raw = clean_text(desc_tab.get_text(separator=" "))
        lines = [line.strip() for line in raw.split("  ") if line.strip()]
        lines = [l for l in lines if not is_shop_noise(l)]
        flower_description = " ".join(lines)

    categories = [a.get_text(strip=True) for a in soup.select(".posted_in a")]
    tags        = [a.get_text(strip=True) for a in soup.select(".tagged_as a")]

    promotions = []
    short_desc = soup.select(
        ".woocommerce-product-details__short-description li, "
        ".entry-summary ul li"
    )
    for li in short_desc:
        text = clean_text(li.get_text())
        if text and not is_shop_noise(text):
            promotions.append(text)

    return {
        "url":                 url,
        "flower_name":         flower_name,
        "original_price":      original_price,
        "discounted_price":    discounted_price,
        "discount_percentage": discount_percentage,
        "img_url":             img_url,
        "categories":          categories,
        "tags":                tags,
        "promotions":          promotions,
        "flower_slogan":       flower_slogan,
        "flower_description":  flower_description,
    }


def main():
    product_urls = crawl_all_sitemaps(SITEMAPS)

    results = []
    total = len(product_urls)
    for i, url in enumerate(product_urls, 1):
        log.info(f"[{i}/{total}] {url}")
        data = get_detail_info(url)
        if data:
            results.append(data)
        time.sleep(DELAY)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    log.info(f"Xong! Đã lưu {len(results)} sản phẩm vào {OUTPUT_FILE}")

if __name__ == "__main__":
    main()