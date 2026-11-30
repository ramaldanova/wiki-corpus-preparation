import json
import wikitextparser as wtp

from links import modify_wikilinks
from tables import table_to_markdown, extract_tables_from_html
from templates import format_infobox, expand_templates

def process_article(article: dict) -> dict:
    '''
    Полная обработка одной статьи
    '''
    text, cats = modify_wikilinks(wtp.parse(article["text"]))

    p = wtp.parse(text)
    for t in p.tables:
        text = text.replace(str(t), table_to_markdown(t.data()))

    p = wtp.parse(text)
    for tag in p.get_tags():
        if str(tag).startswith("<table"):
            for tbl in extract_tables_from_html(str(tag)):
                md = table_to_markdown(tbl["data"])
                block = f"{tbl['title']}\n{md}\n\n" if tbl["title"] else f"{md}\n\n"
                text = text.replace(str(tag), block)

    p = wtp.parse(text)
    for tpl in p.templates[:3]:
        if "|" in str(tpl) and "=" in str(tpl) and "\n" in str(tpl):
            text = text.replace(str(tpl), format_infobox(tpl, article.get("title", "")))

    if wtp.parse(text).templates:
        text = expand_templates(text)

    for ref_tag in wtp.parse(text).get_tags("ref"):
        text = text.replace(str(ref_tag), "")

    return {
        "page_id": article.get("page_id"),
        "title": article.get("title"),
        "text": wtp.remove_markup(text).strip(),
        "categories": cats,
        "revision_timestamp": article.get("revision_timestamp"),
    }

def run_pipeline(input_path: str, output_path: str) -> None:
    with open(input_path, "r", encoding="utf-8") as fin, open(output_path, "w", encoding="utf-8") as fout:
        for line in fin:
            if line.strip():
                fout.write(json.dumps(process_article(json.loads(line)), ensure_ascii=False) + "\n")

if __name__ == "__main__":
    run_pipeline("articles_raw_1000.jsonl", "articles_cleaned_1000.jsonl")
