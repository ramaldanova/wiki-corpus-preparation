import re
import pymorphy3
import wikitextparser as wtp
from config import INTERWIKI_PREFIXES

morph = pymorphy3.MorphAnalyzer()

def _tokenize_lemmatize(text):
    tokens = re.findall(r'\w+', text.lower())
    lemmas = set()
    for t in tokens:
        try:
            lemmas.add(morph.parse(t)[0].normal_form)
        except Exception:
            lemmas.add(t)
    return lemmas

def replace_aliases(link):
    '''
    Функция принимает в качестве аргумента вики-ссылку формата [[a|b]]
    Если a != b, возвращает ссылку в формате b (a)
    Если a == b, возвращает b
    Если a содержит '#' - значит, это ссылка на подраздел статьи. В большинстве случаев названия раздела не синонимично понятию.
    # Например, "Сельджукиды#Керманский султанат|султан" (Керманский султанат и султан). Будем убирать такие ссылки как шум
    '''
    inner = link[2:-2]
    if "|" in inner:
        f, g = inner.split("|", 1)
        if '#' in f:
          f = g
    else:
        if '#' in inner: # один случай
          inner = inner[1:]
        f = g = inner

    f = f.strip()
    g = g.strip()

    lemmas_f = _tokenize_lemmatize(f)
    lemmas_g = _tokenize_lemmatize(g)

    intersection = lemmas_f & lemmas_g
    smaller = min(len(lemmas_f), len(lemmas_g))

    if len(intersection) < 0.5 * smaller: # Эвристика: если общие леммы составляют меньше половины числа токенов из меньшей последовательности,
                                          # то мы выводим альтернативное название в скобках. Пытаемся найти баланс между шумом и семантическим обогащением.
        return f"{g} ({f})"
    return g

def modify_wikilinks(wikitext):
    '''
    '''
    links = [str(link) for link in wikitext.wikilinks]

    # удаление файлов
    files = [link for link in links if 'Файл:' in link]
    pattern = "|".join(map(re.escape, sorted(files, key=len, reverse=True)))
    wikitext = re.sub(pattern, "", str(wikitext))

    other = [link for link in links if 'Файл:' not in link and 'Категория:' not in link]

    # удаление ссылок с интервики-префиксом
    interwiki = [l for l in other if any(l[2:].lower().startswith(p) for p in INTERWIKI_PREFIXES)]
    if interwiki:
      iw_map = {l: (l[2:-2].split("|", 1)[1].strip() if "|" in l else "") for l in interwiki} # если в ссылке есть символ "|", оставляем только подстроку после него (это часть текста статьи)
      pattern = re.compile("|".join(map(re.escape, sorted(iw_map, key=len, reverse=True))))
      wikitext = pattern.sub(lambda m: iw_map[m.group(0)], wikitext)

    # преобразование ссылок на другие статьи
    refs = [link for link in other if link not in interwiki]
    if refs:
      alias_map = {ref: replace_aliases(ref) for ref in refs}
      pattern = re.compile(
        "|".join(map(re.escape, sorted(alias_map, key=len, reverse=True)))
      )
      wikitext = pattern.sub(lambda m: alias_map[m.group(0)], wikitext)

    # категории вынесем в метаданные
    categories = [link for link in links if 'Категория:' in link]
    pattern = "|".join(map(re.escape, categories))
    wikitext = re.sub(pattern, "", str(wikitext))
    names_of_categories = [c[2:-2].split(':', 1)[1].strip() for c in categories]

    return wikitext.strip(), names_of_categories
