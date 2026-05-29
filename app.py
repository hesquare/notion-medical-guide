import os
import requests
from flask import Flask, render_template, jsonify

app = Flask(__name__)

NOTION_TOKEN = os.environ.get("NOTION_TOKEN", "")
DATABASE_ID = os.environ.get("NOTION_DATABASE_ID", "4a233c0be27c484192df19b0a3b94d9f")
NOTION_VERSION = "2022-06-28"

HEADERS = {
    "Authorization": f"Bearer {NOTION_TOKEN}",
    "Notion-Version": NOTION_VERSION,
    "Content-Type": "application/json",
}


def get_plain_text(rich_text_list):
    if not rich_text_list:
        return ""
    return "".join(item.get("plain_text", "") for item in rich_text_list)


def fetch_notion_pages():
    url = f"https://api.notion.com/v1/databases/{DATABASE_ID}/query"
    pages = []
    has_more = True
    start_cursor = None

    while has_more:
        body = {"page_size": 100}
        if start_cursor:
            body["start_cursor"] = start_cursor

        resp = requests.post(url, headers=HEADERS, json=body, timeout=10)
        resp.raise_for_status()
        data = resp.json()

        for page in data.get("results", []):
            props = page.get("properties", {})

            # 标题：找第一个 title 类型的属性
            title = ""
            for prop in props.values():
                if prop.get("type") == "title":
                    title = get_plain_text(prop.get("title", []))
                    break

            # 摘要：支持 rich_text 或 text 类型，按常见中文字段名匹配
            summary = ""
            for key in ["摘要", "Summary", "描述", "Description", "内容", "Content"]:
                if key in props:
                    p = props[key]
                    if p.get("type") == "rich_text":
                        summary = get_plain_text(p.get("rich_text", []))
                    break

            # 链接：支持 url 类型
            link = ""
            for key in ["链接", "Link", "URL", "url", "Url"]:
                if key in props:
                    p = props[key]
                    if p.get("type") == "url":
                        link = p.get("url") or ""
                    break

            # PDF标识：优先读 checkbox 属性，否则判断链接后缀
            is_pdf = False
            for key in ["is_pdf", "Is PDF", "Is_PDF", "PDF", "pdf"]:
                if key in props:
                    p = props[key]
                    if p.get("type") == "checkbox":
                        is_pdf = p.get("checkbox", False)
                    break
            if not is_pdf and link:
                is_pdf = link.lower().split("?")[0].endswith(".pdf")

            pages.append({
                "title": title or "（无标题）",
                "summary": summary,
                "link": link,
                "is_pdf": is_pdf,
                "page_url": page.get("url", ""),
            })

        has_more = data.get("has_more", False)
        start_cursor = data.get("next_cursor")

    return pages


@app.route("/")
def index():
    try:
        pages = fetch_notion_pages()
        error = None
    except requests.HTTPError as e:
        pages = []
        error = f"Notion API 错误：{e.response.status_code} {e.response.text}"
    except Exception as e:
        pages = []
        error = str(e)
    return render_template("index.html", pages=pages, error=error)


@app.route("/api/pages")
def api_pages():
    try:
        return jsonify({"pages": fetch_notion_pages(), "error": None})
    except Exception as e:
        return jsonify({"pages": [], "error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True, port=5000)
