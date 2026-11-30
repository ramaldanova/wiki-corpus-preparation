import wikitextparser as wtp
from config import CODES, HEMISPHERES

def format_infobox(template: wtp.Template, article_title: str = "") -> str:
    """
    "Распаковываем" инфобокс. Пустые поля, предусмотренные шаблоном, убираем.
    """
    lines = []
    seen_keys = set()

    for arg in template.arguments:
        # игнорируем позиционные аргументы без имени (если вдруг попадутся)
        if arg.positional:
            continue

        key = arg.name.strip()
        val = arg.value.strip()

        if not key or not val:
            continue

        # на случай дубликатов ключей в одном шаблоне
        if key in seen_keys:
            continue
        seen_keys.add(key)

        lines.append(f"{key}: {val}.")

    if not lines:
        return ""

    template_name = " ".join(template.name.strip().split())
    entity_name = ""
    for candidate_key in ("Название", "Имя", "Заголовок", "Name", "Title"):
        for arg in template.arguments:
            if not arg.positional and arg.name.strip() == candidate_key and arg.value.strip():
                entity_name = arg.value.strip()
                break
        if entity_name:
            break

    title_part = entity_name or article_title.strip()
    header = f"Инфобокс: " + (f"{title_part}" if title_part else "")

    return header + "\n" + "\n".join(lines)

def _format_coord_half(parts: list[str], hemi: str) -> str:
    '''
    Собирает координаты
    '''
    symbols = ("°", "′", "″")
    chunk = parts[:3]
    formatted = "".join(f"{num}{sym}" for num, sym in zip(chunk, symbols))
    return f"{formatted} {hemi}".strip()

def _parse_coord_args(pos: list[str]) -> str:
    '''
    Разбирает позиционные аргументы {{coord...}}
    '''
    hemi_indices = [i for i, v in enumerate(pos) if v.lower() in HEMISPHERES]
    if len(hemi_indices) >= 2:
        lat_idx, lon_idx = hemi_indices[0], hemi_indices[1]
        lat_str = _format_coord_half(pos[:lat_idx], HEMISPHERES[pos[lat_idx].lower()])  # Форматируем широту
        lon_str = _format_coord_half(pos[lat_idx + 1 : lon_idx], HEMISPHERES[pos[lon_idx].lower()])  # Форматируем долготу
        return f"{lat_str}, {lon_str}"  # объединяем в одну строку координат
    return " ".join(pos)  # запасной вариант, если формат нестандартный


def expand_templates(text: str) -> str:
    '''
    Раскрывает содержательные шаблоны в тексте
    '''
    p = wtp.parse(text)
    replacements = [] # список замен: ((начало, конец), новая_строка)

    for template in p.templates:
        name = template.name.strip().lower() # приводим имя шаблона к нижнему регистру без лишних пробелов
        pos = [a.value.strip() for a in template.arguments if a.positional and a.value.strip()]  # непустые позиционные аргументы
        val = None  # итоговая подстановка для шаблона

        if name == "y":
            val = "✓"
        elif name in {"coord", "coord-simple"}: # шаблоны географических координат
            val = _parse_coord_args(pos)
        elif  name == "s":
            if pos:
                val = pos[0]
        elif name == "iw":
            # берём все позиционные аргументы
            raw_pos = [a.value.strip() for a in template.arguments if a.positional]
            if len(raw_pos) > 1 and raw_pos[1]:
                val = raw_pos[1]
            elif raw_pos and raw_pos[0]:
                val = raw_pos[0]
        elif "медаль" in name:
            val = template.name.strip()
        elif name in CODES:
            val = CODES[name]
        elif name in {"флаг", "flag", "flagicon", "flagcountry", "флагификация"} or name.startswith("флаг"):  # шаблоны флагов
            if pos:  # если есть позиционные аргументы
                raw_val = pos[-1] if len(pos) > 1 and not pos[-1].isdigit() else pos[0]  # берём текст/подпись или первый аргумент
            elif name.startswith("флаг "):  # если страна указана в самом имени шаблона
                raw_val = name.removeprefix("флаг ").strip()  # выделяем название страны
            else:  # Если аргументов нет
                raw_val = ""  # Пустое значение
            if raw_val:  # Если что-то нашли
                val = CODES.get(raw_val.strip().lower(), raw_val)
        elif name.startswith("lang-"):
            if pos:
                val = pos[-1]  # берём текст на нужном языке (обычно последний аргумент)
        elif name in {"нп+россия", "нп", "нп-украина"} or name.startswith("нп"):  # шаблоны населённых пунктов
            if len(pos) > 1:
                val = pos[1]
            elif pos:
                val = pos[0]
        elif name in {"фио", "население", "месторождения", "местосмерти", "мр"}:
            if pos: # если есть позиционные аргументы, берём первое значение
                val = pos[0]
            else: # если аргументы именованные
                for arg in template.arguments: # ищем первый непустой аргумент
                    if arg.value.strip():
                        val = arg.value.strip()
                        break

        if val: # если удалось сформировать замену
            replacements.append((template.span, expand_templates(val))) # рекурсивно раскрываем вложенные шаблоны и сохраняем замену

    for (start, end), repl in sorted(replacements, key=lambda x: x[0][0], reverse=True):
        text = text[:start] + repl + text[end:]

    return text
