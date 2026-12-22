import re
from PySide6.QtGui import QFont, QFontDatabase


_STYLE_FALLBACK_CANDIDATES = (
    'Noto Sans', 'DejaVu Sans', 'Liberation Sans', 'Arial', 'Segoe UI',
)


def family_style_support(family):
    """Retorna (tem_negrito, tem_italico) para a família informada.

    Famílias não instaladas explicitamente retornam (True, True) porque o Qt
    fará a substituição automática por uma fonte do sistema com os estilos.
    """
    if not family:
        return False, False
    styles = QFontDatabase.styles(family)
    if not styles:
        return True, True
    has_bold = any(
        QFontDatabase.weight(family, style) >= 600 for style in styles)
    has_italic = any(
        QFontDatabase.italic(family, style) for style in styles)
    return has_bold, has_italic


def resolve_style_family(family, need_bold=False, need_italic=False):
    """Escolhe uma família capaz de renderizar os estilos solicitados.

    Fontes com apenas a face Regular (ex.: Andale Mono) não exibem negrito
    nem itálico mesmo quando marcados no formato do texto. Nesses casos,
    troca-se para uma família instalada que possua as faces necessárias.
    """
    family = (family or '').strip()
    has_bold, has_italic = family_style_support(family)
    if not ((need_bold and not has_bold) or
            (need_italic and not has_italic)):
        return family

    installed = set(QFontDatabase.families())
    for candidate in _STYLE_FALLBACK_CANDIDATES + tuple(sorted(installed)):
        if candidate not in installed:
            continue
        c_bold, c_italic = family_style_support(candidate)
        if (not need_bold or c_bold) and (not need_italic or c_italic):
            return candidate
    return family


def normalize_html_fonts(html):
    """Ajusta famílias sem as faces necessárias no HTML antes de exibi-lo."""
    if not html:
        return html
    font = font_from_html(html, None)
    if font is None:
        return html
    resolved = resolve_style_family(
        font.family(), font.bold(), font.italic())
    if not resolved or resolved == font.family():
        return html
    pattern = re.compile(
        r"(font-family\s*:\s*)(['\"]?)" +
        re.escape(font.family()) + r"\2", re.IGNORECASE)
    return pattern.sub(
        lambda m: f"{m.group(1)}{m.group(2)}{resolved}{m.group(2)}", html)


def font_from_html(html, base_font=None):
    """Extrai a fonte padrão do estilo do <body> de um HTML do Qt.

    Retorna None quando o HTML não possui informações de fonte no body.
    """
    if not html:
        return None
    match = re.search(r'<body[^>]*style="([^"]*)"', html, re.IGNORECASE)
    if not match:
        return None

    props = {}
    for part in match.group(1).split(';'):
        if ':' not in part:
            continue
        key, value = part.split(':', 1)
        props[key.strip().lower()] = value.strip().strip('\'"')

    font = QFont(base_font) if base_font is not None else QFont()
    changed = False

    family = props.get('font-family')
    if family:
        font.setFamily(family)
        changed = True

    size = props.get('font-size')
    if size:
        m = re.search(r'([0-9]+(?:\.[0-9]+)?)\s*pt', size, re.IGNORECASE)
        if m:
            value = float(m.group(1))
            if value.is_integer():
                font.setPointSize(int(value))
            else:
                font.setPointSizeF(value)
            changed = True

    weight = props.get('font-weight')
    if weight:
        try:
            numeric = int(float(weight))
            font.setBold(numeric >= 600)
            changed = True
        except ValueError:
            w = weight.lower()
            if w in ('bold', 'bolder'):
                font.setBold(True)
                changed = True
            elif w in ('normal', 'lighter'):
                font.setBold(False)
                changed = True

    style = props.get('font-style')
    if style:
        s = style.lower()
        font.setItalic('italic' in s or 'oblique' in s)
        changed = True

    decoration = props.get('text-decoration')
    if decoration:
        d = decoration.lower()
        font.setUnderline('underline' in d)
        font.setStrikeOut('line-through' in d)
        changed = True

    return font if changed else None


def apply_font_from_html(text_item, html):
    """Aplica ao QGraphicsTextItem a fonte padrão descrita no HTML."""
    font = font_from_html(html, text_item.font())
    if font is not None:
        resolved = resolve_style_family(
            font.family(), font.bold(), font.italic())
        if resolved and resolved != font.family():
            font.setFamily(resolved)
        text_item.setFont(font)
    return font
