import re
import time

def escape_html(text):
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", "<br>")

def format_chat_content(text):
    html = escape_html(text)
    # Headers (support #, ##, ###)
    html = re.sub(r'^#{1}\s*(.+)$', r'<h1>\1</h1>', html, flags=re.MULTILINE)
    html = re.sub(r'^#{2}\s*(.+)$', r'<h2>\1</h2>', html, flags=re.MULTILINE)
    html = re.sub(r'^#{3}\s*(.+)$', r'<h3>\1</h3>', html, flags=re.MULTILINE)
    # Code blocks
    html = re.sub(r'```(\w+)?\n(.*?)\n```', lambda m: f'<pre><code class="language-{m.group(1) or ""}">{escape_html(m.group(2))}</code></pre>', html, flags=re.DOTALL)
    # Inline code
    html = re.sub(r'`([^`]+)`', r'<code>\1</code>', html)
    # Bold and Italic
    html = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', html)
    html = re.sub(r'\*(.+?)\*', r'<i>\1</i>', html)
    # Blockquote
    html = re.sub(r'^>\s*(.+?)$', r'<blockquote>\1</blockquote>', html, flags=re.MULTILINE)
    # Horizontal rule
    html = re.sub(r'^---+$', r'<hr>', html, flags=re.MULTILINE)
    # Tables (support simple Markdown tables)
    def table_match(m):
        headers = [h.strip() for h in m.group(1).split('|') if h.strip()]
        rows = [[cell.strip() for cell in row.split('|') if cell.strip()] for row in m.group(3).split('\n') if row.strip()]
        table_html = '<table border="1" style="border-collapse: collapse; width: 100%;">'
        table_html += '<thead><tr>' + ''.join(f'<th>{h}</th>' for h in headers) + '</tr></thead>'
        table_html += '<tbody>' + ''.join('<tr>' + ''.join(f'<td>{cell}</td>' for cell in row) + '</tr>' for row in rows) + '</tbody>'
        table_html += '</table>'
        return table_html
    html = re.sub(r'^\|(.+?)\|\n\|[-:| ]+\|\n((?:\|.+?\|\n?)+)', table_match, html, flags=re.MULTILINE)
    # Lists (unordered and ordered, with wrapping)
    def list_wrap(m):
        items = m.group(0)
        if re.match(r'^\d+\.', items, re.MULTILINE):
            return '<ol>' + items + '</ol>'
        else:
            return '<ul>' + items + '</ul>'
    html = re.sub(r'^([*-]|\d+\.)\s+(.+?)$', r'<li>\2</li>', html, flags=re.MULTILINE)
    html = re.sub(r'(<li>.+?</li>\s*)+', list_wrap, html)
    # Paragraph spacing
    html = re.sub(r'<br>\s*<br>', '<p>', html)  # 用 <p> 增强段落间距
    return html