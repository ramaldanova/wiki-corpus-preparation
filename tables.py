import re
from bs4 import BeautifulSoup
import wikitextparser as wtp

def table_to_markdown(table):
    '''
    Список списков --> Таблица
    '''
    if not table:
        return ""

    headers = [str(h) for h in table[0]]
    col_count = len(headers)
    rows = table[1:]

    # шапка таблицы
    markdown = "| " + " | ".join(headers) + " |\n"

    # разделитель
    markdown += "| " + " | ".join("---" for _ in headers) + " |\n"

    # строки с выравниванием под число колонок в шапке
    for row in rows:
        normalized = [str(cell) for cell in row[:col_count]]
        if len(normalized) < col_count:
            normalized.extend([''] * (col_count - len(normalized)))
        markdown += "| " + " | ".join(normalized) + " |\n"

    return markdown

def extract_tables_from_html(html_string):
    '''
    Для обработки таблиц, завёрнутых в теги <table></table>
    '''
    soup = BeautifulSoup(html_string, 'html.parser')
    all_tables = []

    for table in soup.find_all('table'):
        if table.find('table'):
            continue

        caption = table.find('caption')
        table_title = caption.get_text(strip=True) if caption else ""

        rows = []
        for tr in table.find_all('tr'):
            row = []
            for cell in tr.find_all(['td', 'th']):

                text = cell.get_text(separator='', strip=True)
                text = re.sub(r'\s+', ' ', text)
                row.append(text)

                colspan = cell.get('colspan')
                if colspan and str(colspan).isdigit():
                    span = int(colspan)
                    if span > 1:
                        row.extend([''] * (span - 1))

            if row:
                rows.append(row)

        if rows:
            all_tables.append({
                'title': table_title,
                'data': rows
            })

    return all_tables
