import sys
import os
import json
import math
import time

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QGraphicsView, QGraphicsScene,
    QToolBar, QFileDialog, QFrame, QFontDialog, QColorDialog,
    QMessageBox, QGraphicsTextItem, QDialog, QInputDialog,
    QVBoxLayout, QHBoxLayout, QListWidget, QPushButton, QLabel,
    QCheckBox, QDoubleSpinBox, QFormLayout, QToolButton, QProgressDialog
)
from PySide6.QtCore import (
    Qt, QSize, QPointF, QRectF, QTimer, QMimeData, QBuffer, QIODevice,
    QByteArray
)
from PySide6.QtGui import (
    QPainter, QColor, QAction, QWheelEvent,
    QUndoStack, QImage, QUndoCommand, QFont,
    QTextCursor, QTextCharFormat, QPen, QPixmap,
    QTextOption, QKeySequence
)
from PySide6.QtPrintSupport import QPrinter, QPrintDialog, QPrintPreviewDialog

# ======================================================
# PATHS / ÍCONES
# ======================================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

from core.icon_manager import IconManager
from core.persistence import PersistenceManager
from core.item_filter import ItemFilter
from core.positioning import find_best_position_radial
from core.dialogs import FontStyleDialog, ColorPickerDialog, ConnectionStyleDialog
IconManager.set_icons_base(BASE_DIR)

from items.shapes import StyledNode, Handle
from items.group_item import GroupNode
from core.connection import SmartConnection
from items.alignment_guides import AlignmentGuidesManager
from items.media import MediaItem
from items.media import MediaImageItem
from items.media import MediaSliderImageItem
from items.media import MediaAVItem
from items.media import MediaAVSliderItem
import urllib.request


# ======================================================
# TEMAS
# ======================================================
THEMES = {
    "Verde": {
        "primary": "#17572b",
        "primary_light": "#1d6d36",
        "primary_dark": "#124622",
        "primary_darker": "#0e361b",
        "bg_main": "#051109",
        "bg_toolbar": "#081d0e",
        "border": "#0b2b15",
        "border_light": "#0f3a1d",
        "text": "#baf4cb",
        "text_light": "#e1fbe9",
        "accent": "#85f289",
        "scrollbar": "#0b2b15",
        "scrollbar_hover": "#124321",
        "disabled": "#0c2f17",
        "canvas_bg": "#051109",
    },
    "Vermelho": {
        "primary": "#bf0020",
        "primary_light": "#ef0028",
        "primary_dark": "#99001a",
        "primary_darker": "#770014",
        "bg_main": "#260006",
        "bg_toolbar": "#40000b",
        "border": "#5f0010",
        "border_light": "#7f0015",
        "text": "#ffafbe",
        "text_light": "#ffdde3",
        "accent": "#fc655d",
        "scrollbar": "#5f0010",
        "scrollbar_hover": "#930019",
        "disabled": "#670011",
        "canvas_bg": "#260006",
    },
    "Azul": {
        "primary": "#140d94",
        "primary_light": "#1910b9",
        "primary_dark": "#100a76",
        "primary_darker": "#0c085c",
        "bg_main": "#04031e",
        "bg_toolbar": "#070431",
        "border": "#0a064a",
        "border_light": "#0d0963",
        "text": "#b3afff",
        "text_light": "#dfddff",
        "accent": "#8dbafc",
        "scrollbar": "#0a064a",
        "scrollbar_hover": "#0f0a72",
        "disabled": "#0b0750",
        "canvas_bg": "#04031e",
    },
    "Rosa": {
        "primary": "#b80093",
        "primary_light": "#e600b8",
        "primary_dark": "#930076",
        "primary_darker": "#73005c",
        "bg_main": "#25001d",
        "bg_toolbar": "#3d0031",
        "border": "#5c0049",
        "border_light": "#7b0062",
        "text": "#ffafef",
        "text_light": "#ffddf8",
        "accent": "#f5b5ef",
        "scrollbar": "#5c0049",
        "scrollbar_hover": "#8e0071",
        "disabled": "#63004f",
        "canvas_bg": "#25001d",
    },
    # ----------------------------------------------------
    # VARIANTES CLARAS
    # ----------------------------------------------------
    "Verde Claro": {
        "primary": "#85f289",
        "primary_light": "#bcffbe",
        "primary_dark": "#6ac26e",
        "primary_darker": "#539756",
        "bg_main": "#e2f0e2",
        "bg_toolbar": "#f3f7f3",
        "border": "#a1e5a3",
        "border_light": "#d2ead3",
        "text": "#167619",
        "text_light": "#0a4a0c",
        "accent": "#17572b",
        "scrollbar": "#a1e5a3",
        "scrollbar_hover": "#80e484",
        "disabled": "#b6dab7",
        "canvas_bg": "#e2f0e2",
        "btn_text": "#2c512e",
    },
    "Vermelho Claro": {
        "primary": "#fc655d",
        "primary_light": "#ff9f9a",
        "primary_dark": "#ca514a",
        "primary_darker": "#9d3f3a",
        "bg_main": "#f2e1e0",
        "bg_toolbar": "#f7f3f3",
        "border": "#eb9f9b",
        "border_light": "#ecd1d0",
        "text": "#7f120d",
        "text_light": "#500704",
        "accent": "#bf0020",
        "scrollbar": "#eb9f9b",
        "scrollbar_hover": "#ed7d77",
        "disabled": "#ddb5b3",
        "canvas_bg": "#f2e1e0",
        "btn_text": "#54221f",
    },
    "Azul Claro": {
        "primary": "#8dbafc",
        "primary_light": "#cbe0ff",
        "primary_dark": "#7195ca",
        "primary_darker": "#58749d",
        "bg_main": "#e0e8f2",
        "bg_toolbar": "#f3f5f7",
        "border": "#9bbceb",
        "border_light": "#d0dcec",
        "text": "#0e3d7e",
        "text_light": "#042450",
        "accent": "#140d94",
        "scrollbar": "#9bbceb",
        "scrollbar_hover": "#78a8ec",
        "disabled": "#b3c5dd",
        "canvas_bg": "#e0e8f2",
        "btn_text": "#2f3e54",
    },
    "Rosa Claro": {
        "primary": "#f5b5ef",
        "primary_light": "#fff0fe",
        "primary_dark": "#c491bf",
        "primary_darker": "#997195",
        "bg_main": "#f0e2ef",
        "bg_toolbar": "#f7f3f7",
        "border": "#e3a3dd",
        "border_light": "#e9d3e7",
        "text": "#73196c",
        "text_light": "#480c43",
        "accent": "#b80093",
        "scrollbar": "#e3a3dd",
        "scrollbar_hover": "#e183d9",
        "disabled": "#d9b7d6",
        "canvas_bg": "#f0e2ef",
        "btn_text": "#523c50",
    },
}

# Agrupa cada cor em suas variantes clara e escura.
# Chave = nome do grupo (cor), valor = {escuro, claro} (chaves do dict THEMES).
COLOR_GROUPS = {
    "Verde":     {"escuro": "Verde",     "claro": "Verde Claro"},
    "Vermelho":  {"escuro": "Vermelho",  "claro": "Vermelho Claro"},
    "Azul":      {"escuro": "Azul",      "claro": "Azul Claro"},
    "Rosa":      {"escuro": "Rosa",      "claro": "Rosa Claro"},
}

def generate_qss(theme):
    """Gera o QSS a partir do template e do dicionário de cores do tema."""
    qss_path = os.path.join(BASE_DIR, "assets", "styles.qss")
    if not os.path.exists(qss_path):
        return ""
    with open(qss_path, "r", encoding="utf-8") as f:
        qss = f.read()
    replacements = {
        "{{PRIMARY}}": theme["primary"],
        "{{PRIMARY_LIGHT}}": theme["primary_light"],
        "{{PRIMARY_DARK}}": theme["primary_dark"],
        "{{PRIMARY_DARKER}}": theme["primary_darker"],
        "{{BG_MAIN}}": theme["bg_main"],
        "{{BG_TOOLBAR}}": theme["bg_toolbar"],
        "{{BORDER}}": theme["border"],
        "{{BORDER_LIGHT}}": theme["border_light"],
        "{{TEXT}}": theme["text"],
        "{{TEXT_LIGHT}}": theme["text_light"],
        "{{ACCENT}}": theme["accent"],
        "{{SCROLLBAR}}": theme["scrollbar"],
        "{{SCROLLBAR_HOVER}}": theme["scrollbar_hover"],
        "{{DISABLED}}": theme["disabled"],
        "{{BTN_TEXT}}": theme.get("btn_text", "#ffffff"),
    }
    for placeholder, color in replacements.items():
        qss = qss.replace(placeholder, color)
    return qss


# ======================================================
# COMANDOS UNDO/REDO
# ======================================================
def _node_text_snapshot(node):
    """Retorna (HTML, fonte) atuais do texto de um nó."""
    return node.text.document().toHtml(), QFont(node.text.font())


def _mark_node_text_state_current(node):
    """Registra o estado atual do texto como base para a próxima alteração."""
    node._text_undo_baseline_html = node.text.document().toHtml()
    node._text_undo_baseline_font = QFont(node.text.font())


def _nodes_with_text_selection(scene):
    """Retorna os nós que possuem texto selecionado, em ordem de leitura."""
    if scene is None:
        return []
    nodes = []
    for item in scene.items():
        if not isinstance(item, StyledNode):
            continue
        cursor = item.text.textCursor()
        if cursor.hasSelection() and cursor.selectionStart() != cursor.selectionEnd():
            nodes.append(item)
    nodes.sort(key=lambda n: (
        n.sceneBoundingRect().top(), n.sceneBoundingRect().left()))
    return nodes


def _clear_text_selections(scene, except_text=None):
    """Limpa a seleção de texto de todos os nós (exceto o item informado)."""
    if scene is None:
        return
    for item in scene.items():
        if not isinstance(item, StyledNode) or item.text is except_text:
            continue
        cursor = item.text.textCursor()
        if cursor.hasSelection():
            cursor.clearSelection()
            item.text.setTextCursor(cursor)


def _word_range_at_cursor(text_item):
    """Retorna (início, fim) da palavra sob o cursor, ou None."""
    cursor = text_item.textCursor()
    if cursor.hasSelection():
        return None
    word_cursor = QTextCursor(cursor)
    word_cursor.select(QTextCursor.SelectionType.WordUnderCursor)
    if not word_cursor.hasSelection():
        return None
    selected = word_cursor.selectedText()
    if not any(ch.isalnum() or ch == '_' for ch in selected):
        return None
    return word_cursor.selectionStart(), word_cursor.selectionEnd()


def _char_format_at_range(text_item, start, end):
    """Formato do primeiro caractere de um intervalo não vazio."""
    doc = text_item.document()
    max_pos = max(0, doc.characterCount() - 1)
    start = max(0, min(start, max_pos))
    end = max(start + 1, min(end, max_pos))
    cursor = QTextCursor(doc)
    cursor.setPosition(start)
    cursor.setPosition(end, QTextCursor.KeepAnchor)
    return cursor.charFormat()


class ChangeNodeStyleCommand(QUndoCommand):
    """Comando para alterar o estilo/cor de fundo de um nó"""
    def __init__(self, item, old_state, new_state, description="Alterar estilo"):
        super().__init__(description)
        self.item = item
        self.old_state = old_state
        self.new_state = new_state

    def redo(self):
        self._apply_state(self.new_state)

    def undo(self):
        self._apply_state(self.old_state)

    def _apply_state(self, state):
        self.item.node_type = state['node_type']
        if state['custom_color']:
            self.item.set_background(QColor(state['custom_color']))
        else:
            self.item.set_node_type(state['node_type'])


class ChangeTextHtmlCommand(QUndoCommand):
    """Comando para alterar o texto/estilo (HTML) de um nó"""
    def __init__(self, item, old_html, new_html, description="Alterar texto",
                 old_font=None, new_font=None, skip_first_redo=False):
        super().__init__(description)
        self.item = item
        self.old_html = old_html
        self.new_html = new_html
        self.old_font = QFont(old_font) if old_font is not None else None
        self.new_font = QFont(new_font) if new_font is not None else None
        # Alterações digitadas já estão aplicadas no documento quando o comando
        # é criado; o primeiro redo não deve reaplicar o HTML (nem perder o cursor).
        self._skip_first_redo = skip_first_redo

    def redo(self):
        if self._skip_first_redo:
            self._skip_first_redo = False
            _mark_node_text_state_current(self.item)
            return
        self._apply(self.new_html, self.new_font)

    def undo(self):
        self._apply(self.old_html, self.old_font)

    def _apply(self, html, font):
        from core.font_utils import (
            apply_font_from_html, normalize_html_fonts, resolve_style_family)
        node = self.item
        # Preserva o cursor e a seleção de texto ao reaplicar o HTML
        # (importante para formatações sucessivas em um trecho selecionado).
        old_cursor = node.text.textCursor()
        anchor = old_cursor.anchor()
        position = old_cursor.position()
        node._suppress_text_undo = True
        try:
            html = normalize_html_fonts(html)
            node.text.setHtml(html)
            if font is not None:
                font = QFont(font)
                resolved = resolve_style_family(
                    font.family(), font.bold(), font.italic())
                if resolved:
                    font.setFamily(resolved)
                node.text.setFont(font)
            else:
                apply_font_from_html(node.text, html)
            doc = node.text.document()
            max_pos = max(0, doc.characterCount() - 1)
            new_anchor = max(0, min(anchor, max_pos))
            new_position = max(0, min(position, max_pos))
            cursor = QTextCursor(doc)
            cursor.setPosition(new_anchor)
            if new_position != new_anchor:
                cursor.setPosition(new_position, QTextCursor.KeepAnchor)
            node.text.setTextCursor(cursor)
            node.refresh_after_font_change()
        finally:
            node._suppress_text_undo = False
            _mark_node_text_state_current(node)


class ChangeFontCommand(QUndoCommand):
    """Comando para alterar a fonte de um nó (propriedade)"""
    def __init__(self, item, old_font, new_font, description="Alterar fonte"):
        super().__init__(description)
        self.item = item
        self.old_font = old_font
        self.new_font = new_font

    def redo(self):
        self.item.set_font(self.new_font)

    def undo(self):
        self.item.set_font(self.old_font)


class AddItemCommand(QUndoCommand):
    """Comando para adicionar um item à cena"""
    def __init__(self, scene, item, description="Adicionar objeto", window=None):
        super().__init__(description)
        self.scene = scene
        self.item = item
        self.window = window

    def redo(self):
        self.scene.addItem(self.item)
        if isinstance(self.item, StyledNode) and self.window:
            if hasattr(self.item.text, 'selectionChanged'):
                self.item.text.selectionChanged.connect(self.window.update_button_states)
        # Se for uma conexão, atualizar o caminho
        if hasattr(self.item, 'update_path'):
            self.item.update_path()

    def undo(self):
        self.scene.removeItem(self.item)


class RemoveItemCommand(QUndoCommand):
    """Comando para remover um item da cena"""
    def __init__(self, scene, item, description="Remover objeto"):
        super().__init__(description)
        self.scene = scene
        self.item = item
        # Parar mídia se for um item de mídia
        if hasattr(item, 'stop_video'):
            item.stop_video()

    def redo(self):
        self.scene.removeItem(self.item)

    def undo(self):
        self.scene.addItem(self.item)


class SplitMapCommand(QUndoCommand):
    """Move um subgrafo (objeto selecionado + descendentes) para uma nova janela.

    Suporta desfazer/refazer: undo devolve os objetos ao mapa de origem e
    restaura as conexões de contorno; redo os transfere novamente para o
    mapa destino (a nova janela, onde o objeto selecionado vira título).
    """
    def __init__(self, source_scene, target_scene, target_window, nodes,
                 conns_moved, conns_dropped, root):
        super().__init__("Desmembrar mapa mental")
        self.source_scene = source_scene
        self.target_scene = target_scene
        self.target_window = target_window  # Mantém a nova janela viva
        self.nodes = nodes
        self.conns_moved = conns_moved
        self.conns_dropped = conns_dropped
        self.root = root
        self.is_styled_root = isinstance(root, StyledNode)
        self.applied_title = False

    def redo(self):
        # Remover do mapa de origem
        for conn in self.conns_moved + self.conns_dropped:
            if conn.scene() is self.source_scene:
                self.source_scene.removeItem(conn)
        for item in self.nodes:
            if item.scene() is self.source_scene:
                self.source_scene.removeItem(item)
        # Adicionar ao mapa destino
        for item in self.nodes:
            if item.scene() is not self.target_scene:
                self.target_scene.addItem(item)
        for conn in self.conns_moved:
            if conn.scene() is not self.target_scene:
                self.target_scene.addItem(conn)
            conn.update_path()
        # O objeto selecionado torna-se o título do novo mapa
        if self.is_styled_root and not self.root._is_title:
            self.root.set_is_title(True)
            self.applied_title = True

    def undo(self):
        # Reverter o estado de título do objeto selecionado
        if self.applied_title and self.root._is_title:
            self.root.set_is_title(False)
            self.applied_title = False
        # Remover do mapa destino
        for conn in self.conns_moved:
            if conn.scene() is self.target_scene:
                self.target_scene.removeItem(conn)
        for item in self.nodes:
            if item.scene() is self.target_scene:
                self.target_scene.removeItem(item)
        # Devolver ao mapa de origem
        for item in self.nodes:
            if item.scene() is not self.source_scene:
                self.source_scene.addItem(item)
        for conn in self.conns_moved + self.conns_dropped:
            if conn.scene() is not self.source_scene:
                self.source_scene.addItem(conn)
            conn.update_path()


class PasteTextCommand(QUndoCommand):
    """Comando para colar texto em um nó"""
    def __init__(self, node, old_html, new_html, description="Colar texto"):
        super().__init__(description)
        self.node = node
        self.old_html = old_html
        self.new_html = new_html

    def redo(self):
        self._apply(self.new_html)

    def undo(self):
        self._apply(self.old_html)

    def _apply(self, html):
        node = self.node
        node._suppress_text_undo = True
        try:
            node.text.setHtml(html)
            node.refresh_after_font_change()
        finally:
            node._suppress_text_undo = False
            _mark_node_text_state_current(node)


def _update_connections_for_items(scene, items, preview=False):
    """Recalcula uma única vez as conexões ligadas aos itens informados."""
    if scene is None:
        return
    affected = set(items)
    if not affected:
        return
    try:
        for conn in scene.items():
            if not isinstance(conn, SmartConnection):
                continue
            if conn.source not in affected and conn.target not in affected:
                continue
            conn.prepareGeometryChange()
            if preview and hasattr(conn, "update_preview_path"):
                conn.update_preview_path()
            else:
                conn.update_path()
    except Exception:
        pass


def apply_connection_style_globally(style, source_window=None):
    """Aplica o estilo de conexão a todas as janelas abertas e o persiste."""
    if style not in SmartConnection.STYLES:
        style = SmartConnection.DEFAULT_STYLE
    for widget in QApplication.topLevelWidgets():
        if hasattr(widget, "apply_connection_style"):
            widget.apply_connection_style(style, save_config=False)
    if source_window is not None and hasattr(
            source_window, "save_connection_style_to_file"):
        source_window.save_connection_style_to_file(style)


class MoveItemCommand(QUndoCommand):
    """Comando para mover um item na cena"""
    def __init__(self, item, old_pos, new_pos, description="Mover objeto"):
        super().__init__(description)
        self.item = item
        self.old_pos = old_pos
        self.new_pos = new_pos

    def _move_to(self, pos):
        if self.item.pos() == pos:
            return
        previous = getattr(self.item, "_suppress_connection_updates", False)
        self.item._suppress_connection_updates = True
        try:
            self.item.prepareGeometryChange()
            self.item.setPos(pos)
        finally:
            self.item._suppress_connection_updates = previous
        self._update_connections()
        if self.item.scene():
            self.item.scene().update()

    def redo(self):
        self._move_to(self.new_pos)

    def undo(self):
        self._move_to(self.old_pos)
    
    def _update_connections(self):
        if self.item.scene():
            _update_connections_for_items(self.item.scene(), [self.item])

class ConnectionStyleCommand(QUndoCommand):
    """Aplica um estilo a todas as linhas de conexão de todos os arquivos."""
    def __init__(self, window, old_style, new_style,
                 description="Personalizar linhas de conexão"):
        super().__init__(description)
        self.window = window
        self.old_style = old_style
        self.new_style = new_style

    def redo(self):
        apply_connection_style_globally(self.new_style, self.window)

    def undo(self):
        apply_connection_style_globally(self.old_style, self.window)


class ReplaceMediaCommand(QUndoCommand):
    """Comando para substituir um item de mídia por outro"""
    def __init__(self, scene, old_item, new_item, description="Substituir mídia"):
        super().__init__(description)
        self.scene = scene
        self.old_item = old_item
        self.new_item = new_item
        self.new_item.setPos(old_item.pos())

    def redo(self):
        if self.old_item.scene():
            self.scene.removeItem(self.old_item)
        if not self.new_item.scene():
            self.scene.addItem(self.new_item)
        self.new_item.setPos(self.old_item.pos())

    def undo(self):
        if self.new_item.scene():
            self.scene.removeItem(self.new_item)
        if not self.old_item.scene():
            self.scene.addItem(self.old_item)


class ToggleShadowCommand(QUndoCommand):
    """Comando para desfazer/refazer toggle de sombra"""
    def __init__(self, items):
        super().__init__("Alternar sombra")
        self.items = items
        self.old_states = []
        for item in items:
            self.old_states.append({
                'has_shadow': item.has_shadow,
                'effect': item.graphicsEffect()
            })

    def redo(self):
        for item in self.items:
            item.toggle_shadow()

    def undo(self):
        for i, item in enumerate(self.items):
            state = self.old_states[i]
            if state['has_shadow'] and not item.has_shadow:
                item.toggle_shadow()
            elif not state['has_shadow'] and item.has_shadow:
                item.toggle_shadow()


class ApplyStyleFilteredCommand(QUndoCommand):
    """Comando para desfazer/refazer aplicação de estilo a itens filtrados"""
    def __init__(self, items, new_style, scene):
        super().__init__("Aplicar estilo")
        self.items = items
        self.new_style = new_style
        self.scene = scene
        self.old_states = []
        for item in items:
            self.old_states.append({
                'node_type': item.node_type,
                'custom_color': item.custom_color
            })

    def redo(self):
        for item in self.items:
            item.set_node_type(self.new_style)
            item.update_brush()

    def undo(self):
        for i, item in enumerate(self.items):
            state = self.old_states[i]
            item.node_type = state['node_type']
            item.custom_color = state['custom_color']
            item.update_brush()



# ======================================================
# CANVAS INFINITO
# ======================================================
class InfiniteCanvas(QGraphicsView):
    def __init__(self, scene, parent=None):
        super().__init__(scene, parent)

        # Otimizações de renderização para melhor performance
        self.setRenderHints(
            QPainter.Antialiasing |
            QPainter.TextAntialiasing |
            QPainter.SmoothPixmapTransform
        )

        # Otimização de cache para items estáticos
        self.setCacheMode(QGraphicsView.CacheBackground)
        
        self.setBackgroundBrush(QColor("#0f1621"))
        self.setFrameStyle(QFrame.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)

        # Melhorar performance com update otimizado
        self.setViewportUpdateMode(QGraphicsView.FullViewportUpdate)
        
        # essencial para seleção retangular
        self.setRubberBandSelectionMode(Qt.IntersectsItemShape)

        self.main_window = parent
        self._panning = False
        self._last_pos = None
        self.undo_stack = None
        self._item_positions = {}  # Rastreia posições originais para Undo/Redo
        self.alignment_guides = AlignmentGuidesManager(scene)
        self._moving_item = None
        
        # Sistema de drag para itens (evita mover apenas com clique)
        self._dragging_item = None
        self._drag_start_pos = None
        self._is_dragging = False
        
        self._additive_text_drag = False
        self._text_drag_active = False
        # Configurar scrollbars com alcance expandido
        self._setup_expanded_scrollbars()
    
    def _setup_expanded_scrollbars(self):
        """Configura scrollbars com alcance expandido para canvas infinito"""
        h_scroll = self.horizontalScrollBar()
        v_scroll = self.verticalScrollBar()
        h_scroll.setRange(-100000, 100000)
        v_scroll.setRange(-100000, 100000)
    
    def _extend_scroll_range_if_needed(self):
        """Estende o alcance dos scrollbars dinamicamente se necessário"""
        h_scroll = self.horizontalScrollBar()
        v_scroll = self.verticalScrollBar()
        current_min_h, current_max_h = h_scroll.minimum(), h_scroll.maximum()
        current_min_v, current_max_v = v_scroll.minimum(), v_scroll.maximum()
        
        val_h = h_scroll.value()
        val_v = v_scroll.value()
        
        new_min_h, new_max_h = current_min_h, current_max_h
        new_min_v, new_max_v = current_min_v, current_max_v
        
        if val_h < current_min_h + 1000:
            new_min_h = current_min_h - 50000
        if val_h > current_max_h - 1000:
            new_max_h = current_max_h + 50000
        if val_v < current_min_v + 1000:
            new_min_v = current_min_v - 50000
        if val_v > current_max_v - 1000:
            new_max_v = current_max_v + 50000
        
        if (new_min_h != current_min_h or new_max_h != current_max_h or
            new_min_v != current_min_v or new_max_v != current_max_v):
            h_scroll.setRange(new_min_h, new_max_h)
            v_scroll.setRange(new_min_v, new_max_v)

    @staticmethod
    def _auto_pan_delta(rect_min, rect_max, view_min, view_max, margin):
        """Deslocamento mínimo para manter o intervalo visível na viewport."""
        if rect_max - rect_min + 2 * margin <= view_max - view_min:
            if rect_min < view_min + margin:
                return rect_min - (view_min + margin)
            if rect_max > view_max - margin:
                return rect_max - (view_max - margin)
            return 0.0
        # Objeto maior que a viewport: acompanha a borda na direção do arraste.
        if rect_min > view_min:
            return rect_min - view_min
        if rect_max < view_max:
            return rect_max - view_max
        return 0.0

    def _ensure_drag_items_visible(self, items):
        """Auto-pan: mantém os itens arrastados completamente visíveis.

        Se o arraste levar um item para fora da viewport, a viewport é
        deslocada apenas o necessário para exibi-lo por inteiro. O ponto
        inicial do arraste é compensado pelo deslocamento da cena para que
        o objeto continue acompanhando o cursor sem deslocamento em loop.
        """
        if not items:
            return

        bounds = None
        for item in items:
            rect = item.sceneBoundingRect()
            if not rect.isValid() or rect.isNull():
                continue
            bounds = QRectF(rect) if bounds is None else bounds.united(rect)
        if bounds is None or bounds.isNull() or bounds.isEmpty():
            return

        visible = self.mapToScene(self.viewport().rect()).boundingRect()
        if visible.width() <= 0 or visible.height() <= 0:
            return

        scale_x = abs(self.transform().m11()) or 1.0
        scale_y = abs(self.transform().m22()) or 1.0
        margin_px = 16.0
        margin_x = margin_px / scale_x
        margin_y = margin_px / scale_y
        if visible.width() <= 2 * margin_x:
            margin_x = 0.0
        if visible.height() <= 2 * margin_y:
            margin_y = 0.0

        dx = self._auto_pan_delta(
            bounds.left(), bounds.right(),
            visible.left(), visible.right(), margin_x)
        dy = self._auto_pan_delta(
            bounds.top(), bounds.bottom(),
            visible.top(), visible.bottom(), margin_y)
        if abs(dx) < 1e-6 and abs(dy) < 1e-6:
            return

        # Converte o deslocamento desejado em coordenadas da cena para
        # incrementos inteiros das scrollbars (em pixels da viewport).
        transform = self.viewportTransform()
        origin = transform.map(QPointF(0.0, 0.0))
        target = transform.map(QPointF(dx, dy))
        pixel_dx = int(round(target.x() - origin.x()))
        pixel_dy = int(round(target.y() - origin.y()))
        if pixel_dx == 0 and pixel_dy == 0:
            return

        self._extend_scroll_range_if_needed()
        h_scroll = self.horizontalScrollBar()
        v_scroll = self.verticalScrollBar()
        h_scroll.setValue(h_scroll.value() + pixel_dx)
        v_scroll.setValue(v_scroll.value() + pixel_dy)
        self._extend_scroll_range_if_needed()

        new_visible = self.mapToScene(self.viewport().rect()).boundingRect()
        shift = new_visible.topLeft() - visible.topLeft()
        if self._drag_start_pos is not None:
            self._drag_start_pos += shift

    def set_undo_stack(self, undo_stack):
        """Define o stack de Undo/Redo"""
        self.undo_stack = undo_stack

    def keyPressEvent(self, event):
        """Movimento com setas (10 px) para itens selecionados ou pan da tela.
        Durante edição de texto de um nó, as teclas vão para o editor."""
        focus_item = self.scene().focusItem()
        if isinstance(focus_item, QGraphicsTextItem) and \
           (focus_item.textInteractionFlags() & Qt.TextEditable):
            super().keyPressEvent(event)
            return

        key = event.key()

        if key not in (Qt.Key_Left, Qt.Key_Right, Qt.Key_Up, Qt.Key_Down):
            super().keyPressEvent(event)
            return

        step = 10
        delta = {Qt.Key_Left: QPointF(-step, 0),
                 Qt.Key_Right: QPointF(step, 0),
                 Qt.Key_Up: QPointF(0, -step),
                 Qt.Key_Down: QPointF(0, step)}[key]

        selected = [it for it in self.scene().selectedItems()
                    if isinstance(it, (StyledNode, MediaItem))]
        if selected:
            for item in selected:
                item._suppress_connection_updates = True
                item.setPos(item.pos() + delta)
            for item in selected:
                item._suppress_connection_updates = False
            _update_connections_for_items(
                self.scene(), selected, preview=False)
            # Mantém o objeto visível também ao mover pelas setas
            self._ensure_drag_items_visible(selected)
        else:
            # Pan da tela usando as scrollbars
            h_scroll = self.horizontalScrollBar()
            v_scroll = self.verticalScrollBar()
            h_scroll.setValue(h_scroll.value() + int(delta.x()))
            v_scroll.setValue(v_scroll.value() + int(delta.y()))
            self._extend_scroll_range_if_needed()
        event.accept()

    def wheelEvent(self, event: QWheelEvent):
        factor = 1.15 if event.angleDelta().y() > 0 else 0.85
        self.scale(factor, factor)

    def mousePressEvent(self, event):
        """
        Controle do mouse otimizado:
        - Botão esquerdo: move objeto, seleciona, ou pan (se vazio)
        - Botão direito: seleção retangular
        - Arrasta conexões quando clica nelas
        - Seleciona texto quando clica na caixa de texto
        """
        # Limpar seleção de texto em todos os itens quando clica fora
        raw_item = self.itemAt(event.position().toPoint())
        item_clicked = raw_item

        text_parent = None
        if isinstance(raw_item, QGraphicsTextItem):
            candidate = raw_item.parentItem()
            if isinstance(candidate, StyledNode):
                text_parent = candidate

        # Se clicou em um QGraphicsProxyWidget (controles de mídia), deixa passar o evento
        from PySide6.QtWidgets import QGraphicsProxyWidget
        if isinstance(item_clicked, QGraphicsProxyWidget):
            super().mousePressEvent(event)
            return
        
        if not isinstance(item_clicked, (StyledNode, Handle)) and text_parent is None:
            # Clicou fora de qualquer item útil
            # Limpar seleção de texto
            _clear_text_selections(self.scene())
            # Reexibir objetos ocultos ao clicar em espaço vazio
            main_window = QApplication.activeWindow()
            if hasattr(main_window, 'reveal_all_items'):
                main_window.reveal_all_items()
        
        # Clique simples em uma conexão nunca a seleciona nem a destaca.
        # A seleção de conexões ocorre somente por clique duplo preciso.
        if isinstance(item_clicked, SmartConnection):
            event.accept()
            return
        
        # Se clicou em um Handle, sempre deixa o evento passar para o Handle processar
        if isinstance(item_clicked, Handle):
            super().mousePressEvent(event)
            return
        
        # BOTÃO DIREITO: Seleção retangular
        if event.button() == Qt.RightButton:
            # Inicia seleção retangular com o botão direito
            self.setDragMode(QGraphicsView.RubberBandDrag)
            super().mousePressEvent(event)
            return
        
        # BOTÃO ESQUERDO
        if event.button() == Qt.LeftButton:
            ctrl_pressed = bool(event.modifiers() & Qt.ControlModifier)

            # Windows-like: com um texto já selecionado, Ctrl + arrastar em
            # outro bloco de texto adiciona uma nova seleção sem perder as
            # anteriores. Só entra nesse modo quando já há seleção de texto.
            if (ctrl_pressed and text_parent is not None and
                    _nodes_with_text_selection(self.scene())):
                node = text_parent
                if not node.isSelected():
                    node.setSelected(True)
                node.text.setTextInteractionFlags(Qt.TextEditorInteraction)
                self._dragging_item = None
                self._is_dragging = False
                self._additive_text_drag = True
                self._text_drag_active = True
                super().mousePressEvent(event)
                return

            # Clique na caixa de texto de um nó já selecionado: deixa o
            # QGraphicsTextItem posicionar o cursor / selecionar texto.
            if (text_parent is not None and text_parent.isSelected() and
                    not ctrl_pressed):
                _clear_text_selections(self.scene(), except_text=text_parent.text)
                self._additive_text_drag = False
                self._text_drag_active = True
                super().mousePressEvent(event)
                return

            item_clicked = self.itemAt(event.position().toPoint())
            
            # Se clicou em um item
            if item_clicked:
                # Verificar se o item clicado é filho de um StyledNode (ex: texto)
                parent_node = item_clicked
                while parent_node and not isinstance(parent_node, StyledNode):
                    parent_node = parent_node.parentItem()
                
                # Se encontrou um nó pai, usar o pai como item principal
                if parent_node:
                    item_clicked = parent_node
                
                # Se Ctrl está pressionado, alternar seleção (adicionar/remover)
                if event.modifiers() & Qt.ControlModifier:
                    if item_clicked.isSelected():
                        item_clicked.setSelected(False)
                    else:
                        item_clicked.setSelected(True)
                else:
                    # Se não está selecionado, deseleciona outros
                    if not item_clicked.isSelected():
                        self.scene().clearSelection()
                        item_clicked.setSelected(True)

                # Registra a posição original para TODOS os itens selecionados
                self._item_positions.clear()
                for item in self.scene().selectedItems():
                    if hasattr(item, 'setPos'):
                        self._item_positions[item] = item.pos()
                
                # NÃO chama super().mousePressEvent para evitar que o item se mova 
                # apenas com o clique. O movimento será controlado manualmente no mouseMoveEvent.
                self._dragging_item = item_clicked
                self._drag_start_pos = self.mapToScene(event.position().toPoint())
                event.accept()
                return
            
            # Se não clicou em item e não há seleção: inicia pan
            if not self.scene().selectedItems():
                self._panning = True
                self._last_pos = event.position().toPoint()
                self.setCursor(Qt.ClosedHandCursor)
                return

            # Se há seleção mas clicou no vazio, deseleciona
            self.scene().clearSelection()
            event.accept()
            return
        
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        # Se está fazendo pan com movimento suave
        if self._panning:
            # Calcular delta com movimento mais responsivo
            current_pos = event.position().toPoint()
            delta = current_pos - self._last_pos
            
            # Fator adaptativo baseado na velocidade do movimento
            delta_length = (delta.x()**2 + delta.y()**2)**0.5
            smooth_factor = 1.0 + min(delta_length * 0.02, 1.5)  # Mais suave para rápido, mais preciso para lento
            smooth_delta = delta * smooth_factor
            
            self._last_pos = current_pos
            
            # Atualizar scrollbars de forma otimizada
            h_scroll = self.horizontalScrollBar()
            v_scroll = self.verticalScrollBar()
            
            h_scroll.setValue(h_scroll.value() - int(smooth_delta.x()))
            v_scroll.setValue(v_scroll.value() - int(smooth_delta.y()))
            self._extend_scroll_range_if_needed()
            return
        
        # Se está arrastando um item (não apenas clicou, mas realmente está movendo)
        # Mas NÃO move se o foco estiver em uma caixa de texto (permitir seleção de texto)
        if self._dragging_item and event.buttons() & Qt.LeftButton:
            # Verificar se há uma caixa de texto com foco
            focus_item = self.scene().focusItem()
            if isinstance(focus_item, QGraphicsTextItem):
                # Texto tem foco, não mover o objeto
                return
            
            current_pos = self.mapToScene(event.position().toPoint())
            
            # Verificar se o mouse se moveu o suficiente para considerar um drag
            if not self._is_dragging:
                distance = (current_pos - self._drag_start_pos).manhattanLength()
                if distance < 5:  # Threshold de 5 pixels para considerar drag
                    return
                self._is_dragging = True
            
            # Mover TODOS os itens selecionados
            delta = current_pos - self._drag_start_pos
            moved_items = [
                item for item in self._item_positions
                if item.isSelected()
            ]
            
            # Preparar mudança de geometria; as conexões são atualizadas
            # apenas uma vez por movimento e em modo leve (sem busca A*).
            for item in moved_items:
                item._suppress_connection_updates = True
                item.prepareGeometryChange()
            
            for item, original_pos in self._item_positions.items():
                if item.isSelected():
                    new_pos = original_pos + delta
                    item.setPos(new_pos)
            
            _update_connections_for_items(
                self.scene(), moved_items, preview=True)

            # Forçar atualização da cena para redesenhar as conexões
            self.scene().update()

            # Acompanhar o item arrastado, movendo a viewport se necessário
            self._ensure_drag_items_visible(moved_items)
            
            # Mostrar linhas de alinhamento para o item sendo arrastado se estiver ativo
            main_window = QApplication.activeWindow()
            if hasattr(main_window, "alinhar_ativo") and main_window.alinhar_ativo:
                self.alignment_guides.show_guides(self._dragging_item)
            else:
                self.alignment_guides.clear_guides()
            return
        
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        # Limpar linhas de alinhamento
        self.alignment_guides.clear_guides()

        if self._text_drag_active and event.button() == Qt.LeftButton:
            super().mouseReleaseEvent(event)
            self._text_drag_active = False
            self._additive_text_drag = False
        
        # Se estava fazendo seleção retangular (botão direito)
        if event.button() == Qt.RightButton and self.dragMode() == QGraphicsView.RubberBandDrag:
            # Resetar para modo de seleção padrão após seleção retangular
            self.setDragMode(QGraphicsView.NoDrag)
        
        # Se estava arrastando um item
        if self._dragging_item and event.button() == Qt.LeftButton:
            selected_items = [
                item for item in self._item_positions if item.isSelected()
            ]
            for item in self._item_positions:
                item._suppress_connection_updates = False
            # Se não foi um drag real (apenas um clique), restaurar posições originais
            if not self._is_dragging:
                for item, original_pos in self._item_positions.items():
                    item.setPos(original_pos)
            else:
                # Recalcula os trajetos definitivos uma única vez ao soltar.
                _update_connections_for_items(
                    self.scene(), selected_items, preview=False)

                # Rastrear movimento para undo/redo
                main_window = QApplication.activeWindow()
                if hasattr(main_window, 'undo_stack'):
                    for item, original_pos in self._item_positions.items():
                        if item.isSelected() and item.pos() != original_pos:
                            cmd = MoveItemCommand(item, original_pos, item.pos(), "Mover objeto")
                            main_window.undo_stack.push(cmd)

            # Resetar estado de drag
            self._dragging_item = None
            self._drag_start_pos = None
            self._is_dragging = False
            self._item_positions.clear()
        
        # Se estava fazendo pan
        if self._panning and event.button() == Qt.LeftButton:
            self._panning = False
        self.setCursor(Qt.ArrowCursor)



class ExportPreviewCanvas(InfiniteCanvas):
    """Tela do diálogo "Prévia do desmembramento".

    Reproduz a área de trabalho do app sobre a MESMA cena da janela
    principal, mantendo as funções de movimentação e zoom da tela
    principal (arrastar o vazio para deslocar, roda do mouse para zoom,
    setas para deslocar) sem nunca alterar o mapa:

    - modo prévia (editavel=False): somente leitura; clicar não muda
      nada. O diálogo esconde os objetos que não serão exportados.
    - modo Alterar (editavel=True): clicar num objeto alterna a seleção
      (inclui/exclui da exportação) sem mexer nos demais. O objeto raiz
      permanece sempre selecionado.
    """

    def __init__(self, scene, owner, parent=None):
        super().__init__(scene, parent)
        self.main_window = owner
        self.owner = owner
        self.editavel = False
        self.setDragMode(QGraphicsView.NoDrag)
        self.setMouseTracking(True)
        # Copiar background da tela principal para manter consistência visual
        if owner and hasattr(owner, 'view'):
            self.setBackgroundBrush(owner.view.backgroundBrush())
        elif owner and hasattr(owner, 'current_theme_name'):
            theme = THEMES.get(owner.current_theme_name, THEMES.get("Verde"))
            if theme:
                self.setBackgroundBrush(QColor(theme.get("canvas_bg", "#0f1621")))

    # --------------------------------------------------
    # MOVIMENTAÇÃO (idêntica à tela principal)
    # --------------------------------------------------
    def _iniciar_pan(self, pos_view):
        """Desloca a tela arrastando o mouse sobre o vazio."""
        self._panning = True
        self._last_pos = pos_view
        self.setCursor(Qt.ClosedHandCursor)

    def _deslocar_tela(self, delta):
        h_scroll = self.horizontalScrollBar()
        v_scroll = self.verticalScrollBar()
        h_scroll.setValue(h_scroll.value() - int(delta.x()))
        v_scroll.setValue(v_scroll.value() - int(delta.y()))
        self._extend_scroll_range_if_needed()

    def _resolver_objeto_exportavel(self, item):
        """Devolve o objeto (nó/mídia) correspondente ao item clicado.

        Handles e caixas de texto pertencem ao nó pai; os demais itens
        (conexões, grupos, molduras) não são exportáveis.
        """
        if isinstance(item, Handle):
            return item.parent_node
        while item is not None and not isinstance(item, (StyledNode, MediaItem)):
            item = item.parentItem()
        return item

    def _alternar_selecao(self, item):
        """Inclui/exclui o objeto da exportação (clique em Alterar)."""
        if not self.editavel:
            return
        if item is self.owner.root:
            # O objeto raiz vira o título do novo mapa: fica sempre
            # selecionado, não pode ser removido pelo usuário.
            return
        item.setSelected(not item.isSelected())
        self.owner.atualiza_contagem()

    def mousePressEvent(self, event):
        """Clique esquerdo alterna a seleção; clique no vazio desloca."""
        if event.button() == Qt.MiddleButton:
            event.accept()
            return

        if event.button() != Qt.LeftButton:
            # Botão direito não faz seleção retangular na prévia.
            event.accept()
            return

        item = self._resolver_objeto_exportavel(
            self.itemAt(event.position().toPoint())
        )
        if item is not None:
            self._alternar_selecao(item)
            event.accept()
            return

        self._iniciar_pan(event.position().toPoint())
        event.accept()

    def mouseMoveEvent(self, event):
        if self._panning:
            pos_atual = event.position().toPoint()
            delta = pos_atual - self._last_pos
            # Mesma suavização da tela principal
            suavizar = 1.0 + min((delta.x() ** 2 + delta.y() ** 2) ** 0.5 * 0.02, 1.5)
            self._last_pos = pos_atual
            self._deslocar_tela(delta * suavizar)
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self._panning and event.button() == Qt.LeftButton:
            self._panning = False
        self.setCursor(Qt.ArrowCursor)
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event):
        """Setas deslocam a tela (nunca movem objetos); Enter/Esc = OK/Cancelar."""
        key = event.key()
        if key in (Qt.Key_Left, Qt.Key_Right, Qt.Key_Up, Qt.Key_Down):
            passo = 10
            delta = {Qt.Key_Left: QPointF(-passo, 0),
                     Qt.Key_Right: QPointF(passo, 0),
                     Qt.Key_Up: QPointF(0, -passo),
                     Qt.Key_Down: QPointF(0, passo)}[key]
            self._deslocar_tela(-delta)
            event.accept()
            return
        if key in (Qt.Key_Return, Qt.Key_Enter):
            self.owner.accept()
            event.accept()
            return
        if key == Qt.Key_Escape:
            self.owner.reject()
            event.accept()
            return
        super().keyPressEvent(event)

    def wheelEvent(self, event):
        self.setTransformationAnchor(QGraphicsView.NoAnchor)
        super().wheelEvent(event)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)


class ExportPreviewDialog(QDialog):
    """Diálogo "Prévia do desmembramento".

    Não usa lista de objetos: mostra a área de trabalho do app (a mesma
    cena da janela principal) com os objetos que serão exportados
    destacados pela seleção.

    Botões:
    - OK: exporta a seleção atual.
    - Alterar: passa o canvas para o modo de edição, exibindo o mapa
      mental inteiro para incluir/remover objetos clicando neles.
    - Cancelar: fecha sem exportar.
    """

    def __init__(self, window, root, planned, conns_both=None, parent=None):
        super().__init__(parent or window)
        self.window = window
        self.scene_ = window.scene
        self.root = root
        self.planned = list(planned)
        self.conns_both = list(conns_both) if conns_both is not None else []
        self.editavel = False
        self._visibilidade_anterior = {}
        self._selecao_anterior = list(self.scene_.selectedItems())

        self.setWindowTitle("Prévia do desmembramento")
        self.setModal(False)
        self.resize(max(720, int(window.width() * 0.7)),
                    max(520, int(window.height() * 0.7)))
        self.setMinimumSize(560, 420)

        layout = QVBoxLayout(self)
        self.rotulo = QLabel()
        self.rotulo.setWordWrap(True)
        layout.addWidget(self.rotulo)

        self.canvas = ExportPreviewCanvas(self.scene_, self.window, self)
        layout.addWidget(self.canvas, 1)

        botoes = QHBoxLayout()
        self.btn_alterar = QPushButton("Alterar")
        self.btn_ok = QPushButton("OK")
        self.btn_cancelar = QPushButton("Cancelar")
        botoes.addWidget(self.btn_alterar)
        botoes.addStretch(1)
        botoes.addWidget(self.btn_cancelar)
        botoes.addWidget(self.btn_ok)
        layout.addLayout(botoes)

        self.btn_ok.setDefault(True)
        self.btn_ok.clicked.connect(self.accept)
        self.btn_cancelar.clicked.connect(self.reject)
        self.btn_alterar.clicked.connect(self.entrar_modo_edicao)

        # Prévia: destaca (seleciona) o que será exportado e mostra apenas
        # esses objetos no canvas.
        self.scene_.clearSelection()
        for item in self.planned:
            item.setSelected(True)
        self._aplicar_visibilidade(self.planned + self.conns_both)
        self._enquadrar(self.planned)
        self.atualiza_contagem()

    # --------------------------------------------------
    # VISIBILIDADE / ENQUADRAMENTO
    # --------------------------------------------------
    def _aplicar_visibilidade(self, visiveis):
        """Exibe apenas `visiveis` (lista None = todos), guardando estado."""
        alvo = None if visiveis is None else set(visiveis)
        for item in self.scene_.items():
            if not isinstance(item, (StyledNode, MediaItem, GroupNode, SmartConnection)):
                continue
            if item not in self._visibilidade_anterior:
                self._visibilidade_anterior[item] = item.isVisible()
            item.setVisible(self._visibilidade_anterior[item] if alvo is None
                            else item in alvo)

    def _restaurar_visibilidade(self):
        """Devolve aos objetos a visibilidade que tinham antes do diálogo."""
        for item, visivel in self._visibilidade_anterior.items():
            item.setVisible(visivel)
        self._visibilidade_anterior.clear()

    def _enquadrar(self, itens, margem=60):
        """Centraliza a prévia nos objetos indicados."""
        itens = [i for i in itens if i.scene() is self.scene_ and i.isVisible()]
        if not itens:
            self.canvas.resetTransform()
            return
        rect = QRectF(itens[0].sceneBoundingRect())
        for item in itens[1:]:
            rect = rect.united(item.sceneBoundingRect())
        rect.adjust(-margem, -margem, margem, margem)
        self.canvas.fitInView(rect, Qt.KeepAspectRatio)
        self.canvas.centerOn(rect.center())

    def _espelhar_tela_principal(self):
        """Replica o deslocamento/zoom atual da janela principal."""
        tela = self.window.view
        self.canvas.setTransform(tela.transform())
        visiveis = [i for i in self.scene_.items()
                    if isinstance(i, (StyledNode, MediaItem)) and i.isSelected()]
        if not self._cabe_na_tela(visiveis):
            self._enquadrar(visiveis)

    def _cabe_na_tela(self, itens):
        if not itens:
            return True
        visivel = self.canvas.mapToScene(
            self.canvas.viewport().rect()).boundingRect()
        return all(visivel.contains(i.sceneBoundingRect().center()) for i in itens)

    # --------------------------------------------------
    # ESTADOS
    # --------------------------------------------------
    def objetos_selecionados(self):
        """Objetos (nós/mídias) atualmente marcados para exportação."""
        return [i for i in self.scene_.items()
                if isinstance(i, (StyledNode, MediaItem)) and i.isSelected()]

    def atualiza_contagem(self):
        total = len(self.objetos_selecionados())
        if self.editavel:
            texto = (
                f"<b>{total}</b> objeto(s) selecionado(s). "
                "Clique nos objetos para incluí-los ou removê-los da exportação; "
                "os demais continuam como estão. "
                "O objeto marcado como título permanece fixo. "
                "As linhas de conexão são exportadas automaticamente. "
                "Use OK para concluir ou Cancelar para voltar atrás."
            )
        else:
            texto = (
                "Este mapa mental será desmembrado em uma nova janela com "
                f"<b>{total}</b> objeto(s). O título e os objetos destacados "
                "formam o novo mapa e as conexões entre eles são levadas "
                "automaticamente."
            )
        self.rotulo.setText(texto)
        self.rotulo.setTextFormat(Qt.RichText)


    def entrar_modo_edicao(self):
        """Botão Alterar: mostra o mapa inteiro e permite clicar nos objetos."""
        if self.editavel:
            return
        self.editavel = True
        self.canvas.editavel = True
        self._aplicar_visibilidade(None)  # mapa mental inteiro
        self._espelhar_tela_principal()
        self.btn_alterar.setEnabled(False)
        self.btn_alterar.setText("Alterando...")
        self.atualiza_contagem()
        self.canvas.setFocus()

    def showEvent(self, event):
        super().showEvent(event)
        self.canvas.setFocus()

    def done(self, result):
        """Garante a restauração do mapa antes de fechar."""
        self._restaurar_visibilidade()
        if result != QDialog.DialogCode.Accepted:
            self.scene_.clearSelection()
            for item in self._selecao_anterior:
                if item.scene() is self.scene_:
                    item.setSelected(True)
        super().done(result)


# ======================================================
# DIÁLOGO DE OPÇÕES DE IMPRESSÃO
# ======================================================
class PrintOptionsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Opções de Impressão")
        self.setMinimumWidth(360)
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.divide_cb = QCheckBox("Dividir em mais de uma página")
        self.divide_cb.setChecked(False)
        form.addRow(self.divide_cb)
        self.increase_spin = QDoubleSpinBox()
        self.increase_spin.setRange(-90.0, 500.0)
        self.increase_spin.setDecimals(1)
        self.increase_spin.setSuffix(" %")
        self.increase_spin.setValue(0.0)
        self.increase_spin.setToolTip("100% = tamanho atual. Valor é o aumento (pode ser negativo para reduzir).")
        form.addRow("Aumento (%):", self.increase_spin)
        self.margin_spin = QDoubleSpinBox()
        self.margin_spin.setRange(0.0, 10.0)
        self.margin_spin.setDecimals(2)
        self.margin_spin.setSuffix(" cm")
        self.margin_spin.setValue(1.0)
        form.addRow("Margem (cada folha):", self.margin_spin)
        layout.addLayout(form)
        btns = QHBoxLayout()
        ok_btn = QPushButton("OK")
        cancel_btn = QPushButton("Cancelar")
        ok_btn.clicked.connect(self.accept)
        cancel_btn.clicked.connect(self.reject)
        btns.addStretch()
        btns.addWidget(ok_btn)
        btns.addWidget(cancel_btn)
        layout.addLayout(btns)

    def get_options(self):
        return {
            'divide': self.divide_cb.isChecked(),
            'increase_percent': self.increase_spin.value(),
            'margin_cm': self.margin_spin.value(),
        }


# ======================================================
# JANELA PRINCIPAL
# ======================================================
class AmareloMainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Amarelo Mind")
        self.setWindowIcon(IconManager.load_icon("Arquivos.png"))
        # Evita que o menu de contexto padrão da janela (alternar barras)
        # apareça ao clicar com o botão direito nos botões da barra de menus.
        self.setContextMenuPolicy(Qt.NoContextMenu)

        self.undo_stack = QUndoStack(self)
        self._active_text_edit = None
        self.current_file = None
        self.groups = []
        
        # Gerenciador de persistência
        self.persistence = PersistenceManager()
        
        # Autosave configuration
        self.autosave_enabled = False
        self.autosave_timer = QTimer()
        self.autosave_timer.timeout.connect(self._autosave)
        self.autosave_timer.setInterval(2000)  # Auto-save a cada 2 segundos
        self.autosave_timer.start()
        
        # Hide mode - controlled by button
        self.hide_mode_active = False
        self.hide_mode_hidden_items = []
        
        # Conectar sinais para detectar mudanças
        self.undo_stack.indexChanged.connect(self._on_undo_stack_changed)
        self._last_autosave_index = 0

        # Alinhar ativo por padrão
        self.alinhar_ativo = True
        # Estilo global das linhas de conexão (vale para todos os arquivos)
        self.connection_style = self.load_connection_style_from_file()
        
        # Tema atual e modo claro/escuro
        self.current_theme_name = "Verde"
        self.dark_mode = True

        self.scene = QGraphicsScene(-100000, -100000, 200000, 200000)
        self.view = InfiniteCanvas(self.scene, self)
        self.view.set_undo_stack(self.undo_stack)
        self.setCentralWidget(self.view)
        
        # Filtro de itens
        self.item_filter = ItemFilter(self.scene)

        # Atalhos customizados
        self.custom_shortcuts = {
            "Novo": "Ctrl+N",
            "Abrir": "Ctrl+A",
            "Salvar": "Ctrl+S",
            "Importar": "",
            "Exportar": "",
            "Desfazer": "Ctrl+Z",
            "Refazer": "Ctrl+R",
            "Copiar": "Ctrl+C",
            "Colar": "Ctrl+V",
            "Adicionar": "+",
            "Título": "",
            "Conectar": "C",
            "Linhas": "",
            "Ocultar": "Ctrl+O",
            "Excluir": "Delete",
            "Fonte": "",
            "Cores": "",
            "Alinhar": "D",
            "Temas": "",
            "Procurar": "Ctrl+F",
            # Botões da caixa de diálogo "Conectar ou desconectar" (tecla C).
            # Só ficam ativos enquanto o diálogo modal está aberto.
            "Conectar ou desconectar objetos": "",
            "Desmembrar mapa mental": "",
            "Conectar a outro mapa mental": "",
        }
        
        self.load_shortcuts_from_file()
        # Evita atalhos ambíguos (ex.: dois botões com a mesma tecla)
        self.sanitize_duplicate_shortcuts()
        
        self.load_styles()
        self.setup_toolbar()

        self.scene.selectionChanged.connect(self.update_button_states)
        self.scene.changed.connect(self.update_button_states)
        try:
            QApplication.clipboard().dataChanged.connect(self.update_button_states)
        except Exception:
            pass
        # Conecta sinais de seleção de texto em itens existentes
        self._connect_text_signals()
        self.update_button_states()

    def _connect_text_signals(self):
        """Conecta seleção e edição de texto dos StyledNode ao undo/redo."""
        for item in self.scene.items():
            if not isinstance(item, StyledNode):
                continue
            if not getattr(item, "_text_undo_connected", False):
                _mark_node_text_state_current(item)
                item.text.document().contentsChanged.connect(
                    lambda it=item: self._on_node_text_changed(it))
                item._text_undo_connected = True
            if hasattr(item.text, 'selectionChanged') and not getattr(
                    item, "_text_selection_connected", False):
                item.text.selectionChanged.connect(self.update_button_states)
                item._text_selection_connected = True

    def _on_node_text_changed(self, node):
        """Registra alterações de texto feito pelo usuário no undo/redo global."""
        if getattr(node, "_suppress_text_undo", False):
            return
        try:
            current_html, current_font = _node_text_snapshot(node)
            old_html = getattr(node, "_text_undo_baseline_html", None)
            old_font = getattr(node, "_text_undo_baseline_font", None)
            if old_html is None or old_font is None:
                _mark_node_text_state_current(node)
                return
            if current_html == old_html and current_font == old_font:
                return

            now = time.monotonic()
            active = self._active_text_edit
            merge = (
                active is not None and active[0] is node and
                active[1] is not None and (now - active[2]) <= 0.8 and
                self.undo_stack.index() > 0 and
                self.undo_stack.command(self.undo_stack.index() - 1)
                is active[1]
            )
            if merge:
                cmd = active[1]
                cmd.new_html = current_html
                cmd.new_font = QFont(current_font)
                self._active_text_edit = (node, cmd, now)
                node._text_undo_baseline_html = current_html
                node._text_undo_baseline_font = QFont(current_font)
            else:
                cmd = ChangeTextHtmlCommand(
                    node, old_html, current_html, "Alterar texto",
                    old_font=old_font, new_font=current_font,
                    skip_first_redo=True)
                self.undo_stack.push(cmd)
                # push() emite indexChanged (que limpa o estado ativo);
                # registra o novo agrupamento depois disso.
                self._active_text_edit = (node, cmd, now)
            self.update_button_states()
        except RuntimeError:
            pass

    def _on_undo_stack_changed(self, index):
        """Detecta mudanças no undo/redo para acionar autosave"""
        self._active_text_edit = None
        if self.autosave_enabled and index != self._last_autosave_index:
            self._last_autosave_index = index
            # Resetar timer para evitar saves muito frequentes
            self.autosave_timer.stop()
            self.autosave_timer.start()
    
    def _autosave(self):
        """Executa autosave se houver mudanças e arquivo existir"""
        if self.current_file and self.undo_stack.canUndo():
            try:
                self.persistence.save_to_file(self.current_file, self.scene, self.connection_style)
                self._update_window_title()  # Mostrar status de salvo
            except Exception as e:
                print(f"Erro no autosave: {e}")

    # --------------------------------------------------
    # STYLES
    # --------------------------------------------------
    def load_styles(self):
        self.load_theme_from_file()
        theme = THEMES.get(self.current_theme_name, THEMES["Verde"])
        qss = generate_qss(theme)
        if qss:
            self.setStyleSheet(qss)
        canvas_bg = theme.get("canvas_bg", "#0f1621")
        self.view.setBackgroundBrush(QColor(canvas_bg))

    def _get_theme_file(self):
        config_dir = os.path.join(os.path.expanduser("~"), ".config", "amarelo-mind")
        os.makedirs(config_dir, exist_ok=True)
        return os.path.join(config_dir, "theme.json")

    def load_theme_from_file(self):
        theme_file = self._get_theme_file()
        if os.path.exists(theme_file):
            try:
                with open(theme_file, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                    saved_theme = saved.get("theme", "Padrão")
                    self.dark_mode = bool(saved.get("dark_mode", True))
                    # Migração de nomes antigos (Padrão/Vinho/Azul-petróleo/hex) para
                    # o novo conjunto de cores de destaque (Verde/Vermelho/Azul/Rosa)
                    saved_theme = {
                        "Padrão": "Verde",
                        "Padrão Claro": "Verde Claro",
                        "#661f41": "Vermelho",
                        "Vinho": "Vermelho",
                        "Vinho Claro": "Vermelho Claro",
                        "#11799e": "Azul",
                        "Azul-petróleo": "Azul",
                        "Azul-petróleo Claro": "Azul Claro",
                        "#dabbed": "Rosa",
                    }.get(saved_theme, saved_theme)
                    # Descobre o grupo de cor a partir do tema salvo
                    for group, variants in COLOR_GROUPS.items():
                        if saved_theme in variants.values():
                            self.current_theme_name = variants["escuro" if self.dark_mode else "claro"]
                            break
                    else:
                        self.current_theme_name = "Verde"
            except Exception:
                self.current_theme_name = "Verde"
                self.dark_mode = True

    def save_theme_to_file(self):
        theme_file = self._get_theme_file()
        try:
            with open(theme_file, "w", encoding="utf-8") as f:
                json.dump(
                    {"theme": self.current_theme_name, "dark_mode": self.dark_mode},
                    f, indent=2, ensure_ascii=False
                )
        except Exception as e:
            print(f"Aviso: Não foi possível salvar tema: {e}")

    def _get_settings_file(self):
        config_dir = os.path.join(
            os.path.expanduser("~"), ".config", "amarelo-mind")
        os.makedirs(config_dir, exist_ok=True)
        return os.path.join(config_dir, "settings.json")

    def load_connection_style_from_file(self):
        """Carrega o estilo global de conexão (padrão: ortogonal)."""
        style = SmartConnection.DEFAULT_STYLE
        settings_file = self._get_settings_file()
        if os.path.exists(settings_file):
            try:
                with open(settings_file, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                saved_style = saved.get("connection_style")
                if saved_style in SmartConnection.STYLES:
                    style = saved_style
            except Exception as e:
                print(f"Aviso: Não foi possível ler configurações: {e}")
        return style

    def save_connection_style_to_file(self, style=None):
        """Salva o estilo global de conexão em settings.json."""
        if style is None:
            style = self.connection_style
        if style not in SmartConnection.STYLES:
            style = SmartConnection.DEFAULT_STYLE
        settings_file = self._get_settings_file()
        data = {}
        if os.path.exists(settings_file):
            try:
                with open(settings_file, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                if isinstance(loaded, dict):
                    data = loaded
            except Exception:
                data = {}
        data["connection_style"] = style
        try:
            with open(settings_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Aviso: Não foi possível salvar configurações: {e}")

    def apply_connection_style(self, style, save_config=False):
        """Aplica o estilo às conexões desta janela (e opcionalmente salva)."""
        if style not in SmartConnection.STYLES:
            style = SmartConnection.DEFAULT_STYLE
        self.connection_style = style
        changed = False
        for item in self.scene.items():
            if isinstance(item, SmartConnection):
                if item.style_mode != style:
                    item.set_style(style)
                    changed = True
        if changed:
            self.scene.update()
        if save_config:
            self.save_connection_style_to_file(style)

    def apply_theme(self, theme_name):
        if theme_name not in THEMES:
            return
        self.current_theme_name = theme_name
        theme = THEMES[theme_name]
        qss = generate_qss(theme)
        if qss:
            self.setStyleSheet(qss)
        canvas_bg = theme.get("canvas_bg", "#0f1621")
        self.view.setBackgroundBrush(QColor(canvas_bg))
        self.save_theme_to_file()

    def apply_theme_group(self, group_name, dark_mode):
        """Aplica a variante (clara ou escura) de um grupo de cores."""
        variants = COLOR_GROUPS.get(group_name)
        if variants is None:
            return
        self.dark_mode = bool(dark_mode)
        self.apply_theme(variants["escuro" if self.dark_mode else "claro"])

    def _show_non_modal(self, dialog):
        """Exibe uma janela/diálogo secundária sem bloquear a principal."""
        dialog.setModal(False)
        dialog.setWindowModality(Qt.NonModal)
        dialog.setAttribute(Qt.WA_DeleteOnClose, True)
        if not hasattr(self, "_secondary_dialogs"):
            self._secondary_dialogs = []
        self._secondary_dialogs.append(dialog)

        def _forget(*_args):
            try:
                self._secondary_dialogs.remove(dialog)
            except ValueError:
                pass

        dialog.destroyed.connect(_forget)
        dialog.show()
        dialog.raise_()
        dialog.activateWindow()
        return dialog

    def show_themes_dialog(self):
        from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QPushButton,
                                       QLabel, QButtonGroup, QRadioButton, QWidget)
        from PySide6.QtCore import Qt, QSize
        from PySide6.QtGui import QPixmap, QPainter, QColor

        group_names = list(COLOR_GROUPS.keys())

        dialog = QDialog(self)
        dialog.setWindowTitle("Temas")
        dialog.setMinimumWidth(400)
        layout = QVBoxLayout(dialog)

        label = QLabel("Escolha o tema do aplicativo:")
        layout.addWidget(label)

        # ---------- Modo claro / escuro ----------
        mode_label = QLabel("Modo de aparência:")
        layout.addWidget(mode_label)

        mode_group = QButtonGroup(dialog)
        mode_layout = QHBoxLayout()
        rb_dark = QRadioButton("Escuro")
        rb_light = QRadioButton("Claro")
        for rb in (rb_dark, rb_light):
            rb.setStyleSheet("font-size: 14px;")
            mode_layout.addWidget(rb)
        mode_layout.addStretch()
        layout.addLayout(mode_layout)
        mode_group.addButton(rb_dark, 0)
        mode_group.addButton(rb_light, 1)
        (rb_dark if self.dark_mode else rb_light).setChecked(True)

        # ---------- Cores ----------
        color_group = QButtonGroup(dialog)
        swatches = {}
        radios = {}

        label = QLabel("Cor de destaque:")
        layout.addWidget(label)

        for idx, group in enumerate(group_names):
            row = QHBoxLayout()

            swatch = QLabel()
            swatch.setFixedSize(48, 48)
            swatches[group] = swatch
            row.addWidget(swatch)

            rb = QRadioButton(group)
            rb.setStyleSheet("font-size: 14px;")
            radios[group] = rb
            row.addWidget(rb)
            row.addStretch()
            layout.addLayout(row)

            color_group.addButton(rb, idx)

        def _theme_variant(group, dark_mode):
            variants = COLOR_GROUPS[group]
            return THEMES[variants["escuro" if dark_mode else "claro"]]

        def _update_swatches(dark_mode):
            for group in group_names:
                t = _theme_variant(group, dark_mode)
                pix = QPixmap(48, 48)
                pix.fill(Qt.transparent)
                p = QPainter(pix)
                p.setRenderHint(QPainter.Antialiasing)
                p.setBrush(QColor(t["primary"]))
                p.setPen(Qt.NoPen)
                p.drawRoundedRect(0, 0, 48, 48, 8, 8)
                p.setBrush(QColor(t["accent"]))
                p.drawRoundedRect(4, 32, 40, 12, 4, 4)
                p.end()
                swatches[group].setPixmap(pix)

        def _current_group():
            idx = color_group.checkedId()
            return group_names[idx] if 0 <= idx < len(group_names) else group_names[0]

        def _is_dark():
            return mode_group.checkedId() == 0

        # Marcar a cor atual selecionada
        current_group = next(
            (g for g, v in COLOR_GROUPS.items() if self.current_theme_name in v.values()),
            group_names[0]
        )
        radios[current_group].setChecked(True)

        preview = QPushButton()
        preview.setEnabled(False)
        preview.setFixedHeight(44)
        layout.addWidget(preview)

        def _update_preview():
            group = _current_group()
            t = _theme_variant(group, _is_dark())
            preview.setStyleSheet(
                f"background: qlineargradient(x1:0,y1:0,x2:1,y2:0,"
                f"stop:0 {t['primary']}, stop:1 {t['primary_dark']});"
                f"color: {t['text_light']}; border: 1px solid {t['primary_light']};"
                f"border-radius: 10px; font-size: 13px; font-weight: 600;"
            )
            preview.setText(group)

        def _on_mode_changed(dark_mode):
            _update_swatches(_is_dark())
            _update_preview()

        def _on_color_changed():
            _update_preview()

        mode_group.idClicked.connect(_on_mode_changed)
        color_group.idClicked.connect(_on_color_changed)

        _update_swatches(self.dark_mode)
        _update_preview()

        btn_layout = QHBoxLayout()
        apply_btn = QPushButton("Aplicar")
        cancel_btn = QPushButton("Fechar")

        def apply_selected():
            self.apply_theme_group(_current_group(), _is_dark())
            dialog.accept()

        apply_btn.clicked.connect(apply_selected)
        cancel_btn.clicked.connect(dialog.reject)
        btn_layout.addWidget(apply_btn)
        btn_layout.addWidget(cancel_btn)
        layout.addLayout(btn_layout)

        self._show_non_modal(dialog)

    def _get_shortcuts_file(self):
        config_dir = os.path.join(os.path.expanduser("~"), ".config", "amarelo-mind")
        os.makedirs(config_dir, exist_ok=True)
        return os.path.join(config_dir, "shortcuts.json")

    def load_shortcuts_from_file(self):
        shortcuts_file = self._get_shortcuts_file()
        if os.path.exists(shortcuts_file):
            try:
                with open(shortcuts_file, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                    # Migração: o botão "Localizar" passou a se chamar "Procurar".
                    if "Localizar" in saved and "Procurar" not in saved:
                        saved["Procurar"] = saved["Localizar"]
                    for key, value in saved.items():
                        if key in self.custom_shortcuts:
                            self.custom_shortcuts[key] = value
            except Exception as e:
                print(f"Aviso: Não foi carregar atalhos: {e}")

    def save_shortcuts_to_file(self):
        shortcuts_file = self._get_shortcuts_file()
        try:
            with open(shortcuts_file, "w", encoding="utf-8") as f:
                json.dump(self.custom_shortcuts, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Aviso: Não foi salvar atalhos: {e}")

    def sanitize_duplicate_shortcuts(self):
        """Remove atalhos duplicados: quando dois botões usam a mesma combinação,
        o Qt marca o atalho como ambíguo ('Ambiguous shortcut overload') e
        NENHUM dos dois dispara. Mantém o primeiro botão da lista e limpa os demais."""
        seen = {}
        for name in list(self.custom_shortcuts.keys()):
            seq = (self.custom_shortcuts.get(name) or "").strip()
            self.custom_shortcuts[name] = seq
            if not seq:
                continue
            if seq in seen:
                print(f"Aviso: atalho '{seq}' já usado por '{seen[seq]}' - removido de '{name}'")
                self.custom_shortcuts[name] = ""
            else:
                seen[seq] = name

    # --------------------------------------------------
    # TOOLBAR
    # --------------------------------------------------
    def setup_toolbar(self):
        tb = QToolBar()
        tb.setIconSize(QSize(40, 40))
        tb.setToolButtonStyle(Qt.ToolButtonIconOnly)
        tb.setContextMenuPolicy(Qt.NoContextMenu)
        self.addToolBar(tb)

        def make_action(icon, tooltip, slot, shortcut_key=None):
            loaded_icon = IconManager.load_icon(icon, icon[0])
            print(f"DEBUG: Loading icon '{icon}' - valid={not loaded_icon.isNull()}")
            act = QAction(loaded_icon, "", self)
            act.setToolTip(tooltip)
            if shortcut_key is not None:
                # Sempre atribuir o atalho (mesmo vazio limpa o anterior),
                # para que atalhos salvos sejam aplicados JÁ na inicialização.
                act.setShortcut(self.custom_shortcuts.get(shortcut_key, ""))
            act.triggered.connect(slot)
            tb.addAction(act)
            return act

        self.act_new = make_action("Novo.png", "Novo mapa mental", self.new_window, "Novo")
        self.act_open = make_action("Abrir.png", "Abrir mapa mental", self.open_project, "Abrir")
        
        # Save button - autosave always on after file is created
        self.act_save = make_action("Salvar.png", "Salvar alterações", self.save_project, "Salvar")
        
        self.act_import = make_action("Importar.png", "Importar mapa mental de imagem", self.import_image, "Importar")
        self.act_export = make_action("Exportar.png", "Exportar como imagem", self.export_png, "Exportar")
        self.act_print = make_action("imprimir.png", "Imprimir", self.print_map, None)

        tb.addSeparator()

        self.act_undo = self.undo_stack.createUndoAction(self, "")
        self.act_undo.setToolTip(f"Desfazer ({self.custom_shortcuts.get('Desfazer', 'Ctrl+Z')})")
        self.act_undo.setIcon(IconManager.load_icon("Desfazer.png", "↩"))
        self.act_undo.setShortcut(self.custom_shortcuts.get("Desfazer", "Ctrl+Z"))
        tb.addAction(self.act_undo)

        self.act_redo = self.undo_stack.createRedoAction(self, "")
        self.act_redo.setToolTip(f"Refazer ({self.custom_shortcuts.get('Refazer', 'Ctrl+R')})")
        self.act_redo.setIcon(IconManager.load_icon("Refazer.png", "↪"))
        self.act_redo.setShortcut(self.custom_shortcuts.get("Refazer", "Ctrl+R"))
        tb.addAction(self.act_redo)

        tb.addSeparator()

        self.act_copy = make_action("Copiar.png", "Copiar", self.copy_content, "Copiar")
        self.act_paste = make_action("Colar.png", "Colar", self.paste_content, "Colar")

        tb.addSeparator()

        self.act_add = make_action("Adicionar.png", "Adicionar objeto", self.add_object, "Adicionar")
        self.act_title = make_action("Titulo.png", "Marcar como título", self.toggle_title, "Título")
        self.act_connect = make_action("Conectar.png", "Conectar ou desconectar", self.connect_nodes, "Conectar")
        self.act_lines = make_action("linha.png", "Personalizar linhas de conexão", self.customize_connection_lines, "Linhas")
        
        # Botão ocultar/reexibir
        self.act_hide = make_action("Ocultar.png", "Ocultar ou reexibir objetos", self.toggle_hide_mode, "Ocultar")
        
        self.act_delete = make_action("Excluir.png", "Excluir", self.delete_selected, "Excluir")

        tb.addSeparator()

        self.act_font = make_action("Fonte.png", "Fonte", self.change_font, "Fonte")
        self.act_colors = make_action("Cores.png", "Cores", self.change_colors, "Cores")

        tb.addSeparator()

        self.act_align = make_action("Alinhar.png", "Alinhar objetos", self.align_objects, "Alinhar")
        self.act_themes = make_action("Temas.png", "Temas", self.show_themes_dialog, "Temas")

        tb.addSeparator()

        # Botão Procurar
        self.act_search = make_action("Localizar.png", "Procurar", self.show_search_dialog, "Procurar")

        # Botão Teclas de Atalho
        make_action("TecladeAtalho.png", "Teclas de atalho", self.show_shortcuts_dialog)

        # Botão Ajuda
        make_action("Ajuda.png", "Dicas de uso", self.show_help_dialog)

        # Botão Sobre
        make_action("Sobre.png", "Sobre o App", self.show_about_dialog)

        # Nenhum botão da barra de menus deve abrir menu de contexto.
        for button in tb.findChildren(QToolButton):
            button.setContextMenuPolicy(Qt.NoContextMenu)

    # --------------------------------------------------
    # HIDE MODE
    # --------------------------------------------------
    def toggle_hide_mode(self):
        """Alterna modo de ocultar/reexibir objetos"""
        if self.hide_mode_active:
            # Reexibir todos os objetos ocultos
            self.hide_mode_active = False
            for item in self.hide_mode_hidden_items:
                item.setVisible(True)
            self.hide_mode_hidden_items = []
            # Alternar ícone para Ocultar
            if hasattr(self, 'act_hide'):
                self.act_hide.setIcon(IconManager.load_icon("Ocultar.png", "O"))
        else:
            # Ocultar objetos não conectados ao selecionado
            sel = self.scene.selectedItems()
            styled_nodes = [item for item in sel if isinstance(item, StyledNode)]
            
            if len(styled_nodes) != 1:
                return
            
            selected_node = styled_nodes[0]
            self.hide_mode_active = True
            self.hide_mode_hidden_items = []
            
            # Encontrar nós conectados
            connected_nodes = {selected_node}
            connected_connections = set()
            
            for conn in self.scene.items():
                if isinstance(conn, SmartConnection):
                    if conn.source == selected_node:
                        connected_nodes.add(conn.target)
                        connected_connections.add(conn)
                    elif conn.target == selected_node:
                        connected_nodes.add(conn.source)
                        connected_connections.add(conn)
            
            # Ocultar nós não conectados
            for item in self.scene.items():
                if isinstance(item, (StyledNode, MediaItem)) and item not in connected_nodes:
                    if item.isVisible():
                        item.setVisible(False)
                        self.hide_mode_hidden_items.append(item)
            
            # Ocultar conexões não conectadas ao nó selecionado
            for conn in self.scene.items():
                if isinstance(conn, SmartConnection) and conn not in connected_connections:
                    if conn.isVisible():
                        conn.setVisible(False)
                        self.hide_mode_hidden_items.append(conn)
            
            # Alternar ícone para Reexibir
            if hasattr(self, 'act_hide'):
                self.act_hide.setIcon(IconManager.load_icon("Reexibir.png", "R"))
    
    def reveal_all_items(self):
        """Reexibe todos os objetos ocultos"""
        if self.hide_mode_active:
            self.hide_mode_active = False
            for item in self.hide_mode_hidden_items:
                item.setVisible(True)
            self.hide_mode_hidden_items = []
            if hasattr(self, 'act_hide'):
                self.act_hide.setIcon(IconManager.load_icon("Ocultar.png", "O"))
    
    # --------------------------------------------------
    # ESTADOS
    # --------------------------------------------------
    def update_button_states(self):
        try:
            sel = self.scene.selectedItems()
        except RuntimeError:
            return
        
        styled_nodes = [item for item in sel if isinstance(item, StyledNode)]
        
        # Habilitar/desabilitar botão ocultar
        if hasattr(self, 'act_hide'):
            self.act_hide.setEnabled(len(styled_nodes) == 1)
        
        # Botão Título: habilitado apenas com 1 nó selecionado
        if hasattr(self, 'act_title'):
            self.act_title.setEnabled(len(styled_nodes) == 1)
        
        has_sel = bool(self.scene.selectedItems())
        has_items = bool(self.scene.items())
        
        # Verificar se há um nó selecionado
        has_styled_node = any(isinstance(item, StyledNode) for item in sel)
        # Verificar se há mídia selecionada
        has_media_selected = any(isinstance(item, MediaItem) for item in sel)
        
        # Verificar se há foco em um texto dentro de um nó
        focus_item = self.scene.focusItem()
        is_text_in_node = isinstance(focus_item, QGraphicsTextItem) and isinstance(focus_item.parentItem(), StyledNode)
        has_text_selection = bool(_nodes_with_text_selection(self.scene))
        
        # Botões Fonte e Cores habilitados se:
        # - Há um nó selecionado, OU
        # - Há foco em um texto dentro de um nó, OU
        # - Há texto selecionado em um ou mais blocos
        can_format = (has_styled_node or is_text_in_node or has_text_selection) and not has_media_selected

        self.act_font.setEnabled(can_format)
        self.act_colors.setEnabled(can_format)
        self.act_export.setEnabled(has_items)

        # Botão Alinhar: habilitado se há 2+ objetos (StyledNode ou MediaItem)
        alignable = [i for i in sel if isinstance(i, (StyledNode, MediaItem))]
        self.act_align.setEnabled(len(alignable) >= 2)

        # Botão Copiar: habilitado se há texto com seleção OU objetos/linhas
        # selecionados (copiar objetos para clipboard interno + imagem PNG)
        can_copy = has_text_selection
        if not can_copy and focus_item and isinstance(focus_item, QGraphicsTextItem):
            if focus_item.textCursor().hasSelection():
                can_copy = True
        if any(isinstance(item, (StyledNode, MediaItem, SmartConnection))
               for item in sel):
            can_copy = True
        self.act_copy.setEnabled(can_copy)

        # Botão Colar: habilitado se há objetos do app no clipboard (inclusive
        # copiados em outra instância), imagem, ou texto para colar em nó.
        clipboard = QApplication.clipboard()
        mime = clipboard.mimeData() if clipboard else None
        has_internal = bool(
            mime and mime.hasFormat(self.persistence.CLIPBOARD_MIME))
        has_image = bool(mime and mime.hasImage())
        clipboard_text = clipboard.text() if clipboard else ""
        can_paste = has_internal or has_image or (
            bool(clipboard_text) and (is_text_in_node or has_styled_node))
        self.act_paste.setEnabled(can_paste)

        # Botão Conectar: habilitado se há 1+ objeto selecionado (StyledNode ou MediaItem).
        # Com 1 objeto, abre o diálogo de desmembrar/conectar a outro mapa.
        # Com 2+, conecta os selecionados entre si.
        connectable_items = [i for i in sel if isinstance(i, (StyledNode, MediaItem))]
        self.act_connect.setEnabled(len(connectable_items) >= 1)

        # Botão Excluir: habilitado se há 1+ objeto selecionado
        self.act_delete.setEnabled(has_sel)

        # Botão Procurar: habilitado se há pelo menos um objeto com conteúdo textual
        can_search = False
        for item in self.scene.items():
            if isinstance(item, StyledNode):
                text = item.get_text()
                if text and text.strip():
                    can_search = True
                    break
            elif isinstance(item, MediaSliderImageItem):
                if hasattr(item, '_entries') and len(item._entries) > 0:
                    can_search = True
                    break
        self.act_search.setEnabled(can_search)

    def insert_media(self):
        sel = [i for i in self.scene.selectedItems() if isinstance(i, (MediaSliderImageItem, MediaAVSliderItem, MediaImageItem, MediaAVItem))]
        if sel:
            self._edit_media_playlist(sel[0])
            return

        choice = QMessageBox(self)
        choice.setWindowTitle("Inserir mídia")
        choice.setText("Escolha a origem da mídia")
        disco_btn = choice.addButton("Disco", QMessageBox.AcceptRole)
        url_btn = choice.addButton("URL", QMessageBox.ActionRole)
        cancel_btn = choice.addButton("Cancelar", QMessageBox.RejectRole)

        pending_action = {"value": "cancel"}

        def _on_button(button):
            if button == disco_btn:
                pending_action["value"] = "disco"
            elif button == url_btn:
                pending_action["value"] = "url"
            else:
                pending_action["value"] = "cancel"

        def _handle_choice(action):
            base_pos = self.view.mapToScene(self.view.viewport().rect().center())

            if action == "disco":
                filters = (
                    "Imagens (*.png *.jpg *.jpeg *.bmp *.gif *.webp);;"
                    "Áudio (*.mp3 *.wav *.ogg);;"
                    "Vídeo (*.mp4 *.avi *.mkv *.mov);;"
                    "Todos (*.*)"
                )
                paths, _ = QFileDialog.getOpenFileNames(self, "Inserir mídia do disco", "", filters)
                if not paths:
                    return
                images = []
                av_sources = []
                for p in paths:
                    img = QImage(p)
                    if not img.isNull():
                        images.append((img, p))
                    else:
                        av_sources.append(p)
                if not images:
                    if av_sources:
                        if len(av_sources) == 1:
                            item = MediaAVItem(av_sources[0])
                            item.setPos(base_pos)
                            self.undo_stack.push(AddItemCommand(self.scene, item, "Adicionar mídia AV", self))
                        else:
                            slider = MediaAVSliderItem(av_sources)
                            slider.setPos(base_pos)
                            self.undo_stack.push(AddItemCommand(self.scene, slider, "Adicionar slider AV", self))
                    return
                if len(images) == 1:
                    img, src = images[0]
                    item = MediaImageItem(img, source=src)
                    item.setPos(base_pos)
                    self.undo_stack.push(AddItemCommand(self.scene, item, "Adicionar imagem", self))
                else:
                    imgs = [im for im, _ in images]
                    slider = MediaSliderImageItem(imgs, [s for _, s in images])
                    slider.setPos(base_pos)
                    self.undo_stack.push(AddItemCommand(self.scene, slider, "Adicionar slider de imagens", self))
                # Inserir também quaisquer arquivos AV restantes como itens individuais
                if av_sources:
                    base_y = base_pos.y() + 20 + (images[0][0].height() if images else 0)
                    if len(av_sources) == 1:
                        item = MediaAVItem(av_sources[0])
                        item.setPos(QPointF(base_pos.x(), base_y))
                        self.undo_stack.push(AddItemCommand(self.scene, item, "Adicionar mídia AV", self))
                    else:
                        slider = MediaAVSliderItem(av_sources)
                        slider.setPos(QPointF(base_pos.x(), base_y))
                        self.undo_stack.push(AddItemCommand(self.scene, slider, "Adicionar slider AV", self))
                return

            if action == "url":
                text, ok = QInputDialog.getMultiLineText(self, "Inserir por URL", "Uma URL por linha:")
                if not ok or not text.strip():
                    return
                urls = [u.strip() for u in text.splitlines() if u.strip()]
                img_pairs = []
                video_urls = []
                for u in urls:
                    u_lower = u.lower()
                    if any(ext in u_lower for ext in ['.mp4', '.avi', '.mkv', '.mov', '.mp3', '.wav', '.ogg', 'youtube.com', 'youtu.be', 'vimeo.com']):
                        video_urls.append(u)
                    else:
                        try:
                            with urllib.request.urlopen(u) as resp:
                                data = resp.read()
                            img = QImage()
                            img.loadFromData(data)
                            if not img.isNull():
                                img_pairs.append((img, u))
                        except Exception:
                            pass

                if video_urls:
                    if len(video_urls) == 1:
                        item = MediaAVItem(video_urls[0])
                        item.setPos(base_pos)
                        self.undo_stack.push(AddItemCommand(self.scene, item, "Adicionar vídeo", self))
                    else:
                        slider = MediaAVSliderItem(video_urls)
                        slider.setPos(base_pos)
                        self.undo_stack.push(AddItemCommand(self.scene, slider, "Adicionar slider de vídeos", self))
                    if not img_pairs:
                        return

                if not img_pairs:
                    return
                if len(img_pairs) == 1:
                    img, src = img_pairs[0]
                    item = MediaImageItem(img, source=src)
                    item.setPos(base_pos)
                    self.undo_stack.push(AddItemCommand(self.scene, item, "Adicionar imagem", self))
                else:
                    imgs = [im for im, _ in img_pairs]
                    slider = MediaSliderImageItem(imgs, [s for _, s in img_pairs])
                    slider.setPos(base_pos)
                    self.undo_stack.push(AddItemCommand(self.scene, slider, "Adicionar slider de imagens", self))

        choice.buttonClicked.connect(_on_button)

        def _on_finished(_result):
            action = pending_action["value"]
            if action != "cancel":
                QTimer.singleShot(0, lambda a=action: _handle_choice(a))

        choice.finished.connect(_on_finished)
        self._show_non_modal(choice)

    def _edit_media_playlist(self, media_item):
        if isinstance(media_item, MediaSliderImageItem):
            self._edit_image_slider_playlist(media_item)
        elif isinstance(media_item, MediaAVSliderItem):
            self._edit_av_slider_playlist(media_item)
        elif isinstance(media_item, MediaImageItem):
            self._edit_single_image(media_item)
        elif isinstance(media_item, MediaAVItem):
            self._edit_single_av(media_item)

    def _edit_single_image(self, media_item):
        """Edita uma imagem única - oferece converter para slider"""
        dialog = QDialog(self)
        dialog.setWindowTitle("Editar Imagem")
        dialog.setMinimumSize(400, 200)
        layout = QVBoxLayout(dialog)
        
        label = QLabel(f"Imagem: {media_item.source}")
        layout.addWidget(label)
        
        info = QLabel("Esta é uma imagem única. Deseja adicionar mais imagens para criar um slider?")
        layout.addWidget(info)
        
        btn_layout = QHBoxLayout()
        add_btn = QPushButton("Adicionar mais imagens")
        close_btn = QPushButton("Fechar")
        
        def add_more_images():
            filters = "Imagens (*.png *.jpg *.jpeg *.bmp *.gif *.webp);;Todos (*.*)"
            paths, _ = QFileDialog.getOpenFileNames(self, "Selecionar imagens", "", filters)
            if not paths:
                return
            
            # Converter para slider
            images = []
            for p in paths:
                img = QImage(p)
                if not img.isNull():
                    images.append((img, p))
            
            if images:
                # Adicionar a imagem atual como primeira entrada
                current_pix = media_item._pix
                current_source = media_item.source
                
                all_images = [media_item._pix] + [img for img, _ in images]
                all_sources = [media_item.source] + [s for _, s in images]
                
                # Criar novo slider
                slider = MediaSliderImageItem(
                    [media_item._pix] + [img for img, _ in images],
                    [media_item.source] + [s for _, s in images]
                )
                slider.setPos(media_item.pos())
                
                # Substituir o item antigo pelo slider
                self.undo_stack.push(ReplaceMediaCommand(self.scene, media_item, slider, "Converter para slider"))
            
            dialog.accept()
        
        add_btn.clicked.connect(add_more_images)
        btn_layout.addWidget(add_btn)
        btn_layout.addWidget(close_btn)
        layout.addLayout(btn_layout)
        
        close_btn.clicked.connect(dialog.accept)
        self._show_non_modal(dialog)

    def _edit_single_av(self, media_item):
        """Edita um AV único - oferece converter para slider"""
        dialog = QDialog(self)
        dialog.setWindowTitle("Editar Vídeo/Áudio")
        dialog.setMinimumSize(400, 200)
        layout = QVBoxLayout(dialog)
        
        label = QLabel(f"Arquivo: {media_item.source}")
        layout.addWidget(label)
        
        info = QLabel("Este é um arquivo único. Deseja adicionar mais arquivos para criar uma playlist?")
        layout.addWidget(info)
        
        btn_layout = QHBoxLayout()
        add_btn = QPushButton("Adicionar mais arquivos")
        close_btn = QPushButton("Fechar")
        
        def add_more_files():
            filters = "Vídeo (*.mp4 *.avi *.mkv *.mov);;Áudio (*.mp3 *.wav *.ogg);;Todos (*.*)"
            paths, _ = QFileDialog.getOpenFileNames(self, "Selecionar arquivos", "", filters)
            if not paths:
                return
            
            # Criar slider AV
            all_sources = [media_item.source] + paths
            slider = MediaAVSliderItem(all_sources)
            slider.setPos(media_item.pos())
            
            # Substituir o item antigo pelo slider
            self.undo_stack.push(ReplaceMediaCommand(self.scene, media_item, slider, "Converter para playlist"))
            
            dialog.accept()
        
        add_btn.clicked.connect(add_more_files)
        btn_layout.addWidget(add_btn)
        btn_layout.addWidget(close_btn)
        layout.addLayout(btn_layout)
        
        close_btn.clicked.connect(dialog.accept)
        self._show_non_modal(dialog)

    def _edit_image_slider_playlist(self, slider):
        dialog = QDialog(self)
        dialog.setWindowTitle("Editar Playlist de Imagens")
        dialog.setMinimumSize(500, 400)
        layout = QVBoxLayout(dialog)

        list_widget = QListWidget()
        if hasattr(slider, '_entries') and slider._entries:
            for entry in slider._entries:
                if hasattr(entry, 'get') and 'source' in entry:
                    list_widget.addItem(entry['source'])
                else:
                    list_widget.addItem(f"Imagem {list_widget.count() + 1}")
        layout.addWidget(list_widget)

        btn_layout = QHBoxLayout()
        add_btn = QPushButton("Adicionar")
        remove_btn = QPushButton("Remover")
        up_btn = QPushButton("↑ Mover para Cima")
        down_btn = QPushButton("↓ Mover para Baixo")
        btn_layout.addWidget(add_btn)
        btn_layout.addWidget(remove_btn)
        btn_layout.addWidget(up_btn)
        btn_layout.addWidget(down_btn)
        layout.addLayout(btn_layout)

        close_btn = QPushButton("Fechar")
        layout.addWidget(close_btn)

        def add_images():
            filters = "Imagens (*.png *.jpg *.jpeg *.bmp *.gif *.webp);;Todos (*.*)"
            paths, _ = QFileDialog.getOpenFileNames(self, "Selecionar imagens", "", filters)
            if not paths:
                return
            for p in paths:
                img = QImage(p)
                if not img.isNull():
                    pix = QPixmap.fromImage(img)
                    slider._entries.append({"pix": pix, "source": p, "movie": None})
                    list_widget.addItem(p)
            slider._update_label()
            slider._rebuild_playlist_widget()
            slider.update()

        def remove_selected():
            row = list_widget.currentRow()
            if row >= 0 and row < len(slider._entries):
                slider._entries.pop(row)
                list_widget.takeItem(row)
                slider._update_label()
                slider._rebuild_playlist_widget()
                slider.update()

        def move_up():
            row = list_widget.currentRow()
            if row > 0:
                slider._entries[row], slider._entries[row-1] = slider._entries[row-1], slider._entries[row]
                item = list_widget.takeItem(row)
                list_widget.insertItem(row-1, item)
                list_widget.setCurrentRow(row-1)
                slider._rebuild_playlist_widget()
                slider.update()

        def move_down():
            row = list_widget.currentRow()
            if row >= 0 and row < len(slider._entries) - 1:
                slider._entries[row], slider._entries[row+1] = slider._entries[row+1], slider._entries[row]
                item = list_widget.takeItem(row)
                list_widget.insertItem(row+1, item)
                list_widget.setCurrentRow(row+1)
                slider._rebuild_playlist_widget()
                slider.update()

        add_btn.clicked.connect(add_images)
        remove_btn.clicked.connect(remove_selected)
        up_btn.clicked.connect(move_up)
        down_btn.clicked.connect(move_down)
        close_btn.clicked.connect(dialog.accept)

        self._show_non_modal(dialog)

    def _edit_av_slider_playlist(self, slider):
        dialog = QDialog(self)
        dialog.setWindowTitle("Editar Playlist de Vídeos/Áudio")
        dialog.setMinimumSize(500, 400)
        layout = QVBoxLayout(dialog)

        list_widget = QListWidget()
        if hasattr(slider, '_sources') and slider._sources:
            for src in slider._sources:
                list_widget.addItem(src)
        layout.addWidget(list_widget)

        btn_layout = QHBoxLayout()
        add_btn = QPushButton("Adicionar")
        remove_btn = QPushButton("Remover")
        up_btn = QPushButton("↑ Mover para Cima")
        down_btn = QPushButton("↓ Mover para Baixo")
        btn_layout.addWidget(add_btn)
        btn_layout.addWidget(remove_btn)
        btn_layout.addWidget(up_btn)
        btn_layout.addWidget(down_btn)
        layout.addLayout(btn_layout)

        close_btn = QPushButton("Fechar")
        layout.addWidget(close_btn)

        def add_videos():
            filters = "Vídeo (*.mp4 *.avi *.mkv *.mov);;Áudio (*.mp3 *.wav *.ogg);;Todos (*.*)"
            paths, _ = QFileDialog.getOpenFileNames(self, "Selecionar vídeos/áudio", "", filters)
            if not paths:
                return
            for p in paths:
                slider._sources.append(p)
                list_widget.addItem(p)
            slider._load_current()

        def remove_selected():
            row = list_widget.currentRow()
            if row >= 0 and row < len(slider._sources):
                slider._sources.pop(row)
                list_widget.takeItem(row)
                slider._load_current()

        def move_up():
            row = list_widget.currentRow()
            if row > 0:
                slider._sources[row], slider._sources[row-1] = slider._sources[row-1], slider._sources[row]
                item = list_widget.takeItem(row)
                list_widget.insertItem(row-1, item)
                list_widget.setCurrentRow(row-1)
                slider._load_current()

        def move_down():
            row = list_widget.currentRow()
            if row >= 0 and row < len(slider._sources) - 1:
                slider._sources[row], slider._sources[row+1] = slider._sources[row+1], slider._sources[row]
                item = list_widget.takeItem(row)
                list_widget.insertItem(row+1, item)
                list_widget.setCurrentRow(row+1)
                slider._load_current()

        add_btn.clicked.connect(add_videos)
        remove_btn.clicked.connect(remove_selected)
        up_btn.clicked.connect(move_up)
        down_btn.clicked.connect(move_down)
        close_btn.clicked.connect(dialog.accept)

        self._show_non_modal(dialog)

    # --------------------------------------------------
    # FUNCIONALIDADES
    # --------------------------------------------------
    def new_window(self):
        """Abre uma nova janela completamente independente."""
        from PySide6.QtCore import QProcess
        QProcess.startDetached(sys.executable, [__file__])


    def set_node_style(self, style_type):
        """Define o estilo de cor para os nós selecionados"""
        sel = [item for item in self.scene.selectedItems() if isinstance(item, StyledNode)]
        if not sel:
            return

        self.undo_stack.beginMacro(f"Mudar estilo para {style_type}")
        for item in sel:
            old_state = {'node_type': item.node_type, 'custom_color': item.custom_color}
            new_state = {'node_type': style_type, 'custom_color': None}
            cmd = ChangeNodeStyleCommand(item, old_state, new_state)
            self.undo_stack.push(cmd)
        self.undo_stack.endMacro()
    
    def select_all_by_type(self, node_type: str):
        """Seleciona todos os nós de um tipo específico"""
        self.item_filter.select_by_type(node_type)
    
    def select_all_by_text(self, search_text: str):
        """Seleciona todos os nós que contêm um texto"""
        self.item_filter.select_by_text(search_text)
    
    def apply_style_to_filtered(self, style_type: str):
        """Aplica estilo a todos os itens filtrados"""
        items = [item for item in self.item_filter.get_filtered_items() if isinstance(item, StyledNode)]
        if items:
            cmd = ApplyStyleFilteredCommand(items, style_type, self.scene)
            self.undo_stack.push(cmd)

    def add_object(self):
        sel = self.scene.selectedItems()

        if len(sel) == 1 and isinstance(sel[0], (StyledNode, MediaItem)):
            source = sel[0]
            
            new_pos = find_best_position_radial(source, self.scene)
            
            node = StyledNode(new_pos.x(), new_pos.y())
            self.undo_stack.push(AddItemCommand(self.scene, node, "Adicionar objeto", self))
            connection = SmartConnection(source, node, self.connection_style)
            self.undo_stack.push(AddItemCommand(self.scene, connection, "Conectar objeto", self))
            connection.update_path()
        else:
            pos = self.view.mapToScene(self.view.viewport().rect().center())
            node = StyledNode(pos.x(), pos.y())
            self.undo_stack.push(AddItemCommand(self.scene, node, "Adicionar objeto", self))

        self._connect_text_signals()
        self.scene.clearSelection()
        node.setSelected(True)
        node.text.setFocus(Qt.OtherFocusReason)

    def toggle_title(self):
        """Transforma o nó selecionado em título ou remove o título."""
        sel = [item for item in self.scene.selectedItems() if isinstance(item, StyledNode)]
        if len(sel) != 1:
            return
        node = sel[0]
        node.set_is_title(not node._is_title)
        self.scene.update()

    def customize_connection_lines(self):
        """Abre a janela para personalizar as linhas de todos os arquivos."""
        def _apply_style(style, ok):
            if not ok or not style or style == self.connection_style:
                return
            self.undo_stack.push(ConnectionStyleCommand(
                self, self.connection_style, style))
            self.update_button_states()

        ConnectionStyleDialog.get_style_value(
            self.connection_style, self, callback=_apply_style)

    def delete_selected(self):
        to_remove = list(self.scene.selectedItems())
        seen_conn = set()
        
        for item in to_remove:
            if isinstance(item, SmartConnection):
                # Remover conexão diretamente se selecionada
                if item not in seen_conn:
                    seen_conn.add(item)
                    self.undo_stack.push(RemoveItemCommand(self.scene, item, "Remover conexão"))
            elif isinstance(item, (StyledNode, MediaItem)):
                # Remover conexões conectadas ao nó
                for conn in self.scene.items():
                    if isinstance(conn, SmartConnection) and conn not in seen_conn and (conn.source == item or conn.target == item):
                        seen_conn.add(conn)
                        self.undo_stack.push(RemoveItemCommand(self.scene, conn, "Remover conexão"))
                # Remover o nó ou mídia
                self.undo_stack.push(RemoveItemCommand(self.scene, item, "Remover objeto"))

    def connect_nodes(self):
        """Ponto de entrada da ação "Conectar ou desconectar" (tecla C).

        Com exatamente 1 objeto selecionado, abre um diálogo com as opções:
        Conectar ou desconectar objetos, Desmembrar mapa mental, Conectar a
        outro mapa mental e Cancelar.
        Com 2+ objetos, conecta/desconecta os selecionados entre si.
        """
        sel = [i for i in self.scene.selectedItems() if isinstance(i, (StyledNode, MediaItem))]
        
        if len(sel) == 1:
            self._show_connect_dialog(sel[0])
            return
        
        if len(sel) < 2:
            return
        
        self.connect_selected_objects()

    def connect_selected_objects(self):
        """Conecta (ou desconecta) os objetos selecionados com linhas.

        Percorre os objetos selecionados em sequência: cada par vizinho é
        ligado por uma SmartConnection. A operação é booleana: se todos os
        pares já estiverem conectados, remove todas as conexões do conjunto;
        caso contrário, conecta todos os pares que ainda faltam. Assim nunca
        fica um estado misto (alguns conectados e outros não). Menos de 2
        objetos não faz nada.
        """
        sel = [i for i in self.scene.selectedItems()
               if isinstance(i, (StyledNode, MediaItem))]

        if len(sel) < 2:
            return

        pairs = [(sel[i], sel[i + 1]) for i in range(len(sel) - 1)]
        existing = []
        missing = []
        used_connections = set()

        for source, target in pairs:
            existing_connection = None
            for item in self.scene.items():
                if not isinstance(item, SmartConnection):
                    continue
                if item in used_connections:
                    continue
                if (item.source == source and item.target == target) or \
                   (item.source == target and item.target == source):
                    existing_connection = item
                    break
            if existing_connection is not None:
                used_connections.add(existing_connection)
                existing.append(existing_connection)
            else:
                missing.append((source, target))

        if not missing:
            # Todos os pares já estavam conectados: desconecta todos juntos.
            self.undo_stack.beginMacro("Desconectar objetos")
            for conn in existing:
                self.undo_stack.push(
                    RemoveItemCommand(self.scene, conn, "Desconectar nós"))
            self.undo_stack.endMacro()
        else:
            # Há pelo menos um par sem conexão: conecta todos os que faltam.
            self.undo_stack.beginMacro("Conectar objetos")
            for source, target in missing:
                connection = SmartConnection(
                    source, target, self.connection_style)
                self.undo_stack.push(
                    AddItemCommand(self.scene, connection, "Conectar nós", self))
            self.undo_stack.endMacro()

    # --------------------------------------------------
    # DIÁLOGO CONECTAR (1 OBJETO SELECIONADO)
    # --------------------------------------------------
    def _apply_connect_dialog_shortcut(self, button, shortcut_name):
        """Associa a tecla de atalho configurada a um botão do diálogo.

        O atalho vale enquanto a janela do diálogo está ativa, executando a
        ação correspondente sem ambiguidade com a barra de ferramentas.
        """
        seq = (self.custom_shortcuts.get(shortcut_name) or "").strip()
        if not seq:
            return
        key_seq = QKeySequence(seq)
        if key_seq.isEmpty():
            return
        button.setShortcut(key_seq)

    def _show_connect_dialog(self, obj):
        """Exibe o diálogo de conectividade para um único objeto selecionado.

        Ordem dos botões: Conectar ou desconectar objetos, Desmembrar mapa
        mental, Conectar a outro mapa mental e Cancelar (sempre por último, na
        extrema direita). Cada botão pode receber uma tecla de atalho na tela
        de Teclas de Atalho; com o diálogo aberto, a tecla aciona a ação na
        hora.
        """
        msg = QMessageBox(self)
        msg.setWindowTitle("Conectar ou desconectar")
        msg.setIcon(QMessageBox.Icon.Question)
        msg.setText("O que você deseja fazer?")
        btn_connect = msg.addButton("Conectar ou desconectar objetos", QMessageBox.ButtonRole.ActionRole)
        btn_split = msg.addButton("Desmembrar mapa mental", QMessageBox.ButtonRole.AcceptRole)
        btn_merge = msg.addButton("Conectar a outro mapa mental", QMessageBox.ButtonRole.AcceptRole)
        btn_cancel = msg.addButton("Cancelar", QMessageBox.ButtonRole.RejectRole)
        self._apply_connect_dialog_shortcut(btn_connect, "Conectar ou desconectar objetos")
        self._apply_connect_dialog_shortcut(btn_split, "Desmembrar mapa mental")
        self._apply_connect_dialog_shortcut(btn_merge, "Conectar a outro mapa mental")

        pending = {"action": "cancel"}

        def _on_button(button):
            if button == btn_connect:
                pending["action"] = "connect"
            elif button == btn_split:
                pending["action"] = "split"
            elif button == btn_merge:
                pending["action"] = "merge"
            else:
                pending["action"] = "cancel"

        def _on_finished(_result):
            action = pending["action"]
            if action == "connect":
                QTimer.singleShot(0, self.connect_selected_objects)
            elif action == "split":
                QTimer.singleShot(0, lambda: self._split_mindmap(obj))
            elif action == "merge":
                QTimer.singleShot(0, lambda: self._connect_to_other_mindmap(obj))

        msg.buttonClicked.connect(_on_button)
        msg.finished.connect(_on_finished)
        self._show_non_modal(msg)

    def _get_posterior_subgraph(self, obj):
        """Retorna (descendants, conns_both, conns_boundary).

        descendants: objetos alcançados a partir de obj via source→target (recursivo).
        conns_both: conexões com ambas as pontas dentro de {obj} + descendants.
        conns_boundary: conexões que tocam o subgrafo mas só têm uma ponta nele.
        """
        descendants = set()
        stack = [obj]
        while stack:
            cur = stack.pop()
            for item in self.scene.items():
                if not isinstance(item, SmartConnection):
                    continue
                if item.source is cur and item.target not in descendants:
                    descendants.add(item.target)
                    stack.append(item.target)
        
        remove_set = {obj} | descendants
        conns_both = []
        conns_boundary = []
        for item in self.scene.items():
            if not isinstance(item, SmartConnection):
                continue
            in_src = item.source in remove_set
            in_tgt = item.target in remove_set
            if in_src and in_tgt:
                conns_both.append(item)
            elif in_src or in_tgt:
                conns_boundary.append(item)
        return descendants, conns_both, conns_boundary

    def _get_loose_nodes(self):
        """Retorna objetos que não possuem NENHUMA conexão (nem origem nem destino)."""
        connected = set()
        for item in self.scene.items():
            if isinstance(item, SmartConnection):
                connected.add(item.source)
                connected.add(item.target)
        loose = []
        for item in self.scene.items():
            if isinstance(item, (StyledNode, MediaItem)) and item not in connected:
                loose.append(item)
        return loose

    def _locate_node(self, item):
        """Centraliza e dá zoom sobre um objeto (efeito semelhante ao Procurar)."""
        self.scene.clearSelection()
        self.view.resetTransform()
        self.view.scale(1.0, 1.0)
        self.view.centerOn(item)
        self.view.ensureVisible(item)
        item.setSelected(True)
        item.setZValue(1000)
        QTimer.singleShot(2000, lambda: item.setZValue(0))

    def _prompt_loose_nodes(self, loose):
        """Avisa sobre objetos soltos e permite navegar até cada um deles.

        Enquanto houver objetos soltos, o desmembramento fica bloqueado.
        O usuário pode percorrê-los com zoom (efeito Procurar) até que
        todos estejam conectados/removidos.
        """
        idx = getattr(self, "_loose_nav_index", 0)
        if idx >= len(loose):
            idx = 0
        target = loose[idx]
        self._loose_nav_index = idx + 1

        msg = QMessageBox(self)
        msg.setWindowTitle("Objetos sem conexão")
        msg.setIcon(QMessageBox.Icon.Warning)
        msg.setText("Há objetos que não estão conectados a nenhum outro.")
        msg.setInformativeText(
            f"{len(loose)} objeto(s) solto(s) detectado(s).\n"
            "Desmembrar o mapa mental agora poderá comprometer sua integridade.\n"
            "Conecte ou remova os objetos soltos antes de continuar."
        )
        btn_locate = msg.addButton("Localizar objeto solto", QMessageBox.ButtonRole.AcceptRole)
        btn_cancel = msg.addButton("Cancelar", QMessageBox.ButtonRole.RejectRole)

        pending = {"locate": False}

        def _on_button(button):
            pending["locate"] = button == btn_locate

        def _on_finished(_result):
            if pending["locate"]:
                self._locate_node(target)

        msg.buttonClicked.connect(_on_button)
        msg.finished.connect(_on_finished)
        self._show_non_modal(msg)

    def _split_mindmap(self, obj):
        """Desmembra o mapa a partir do objeto selecionado.

        O objeto selecionado vira o TÍTULO de um novo mapa (nova janela),
        junto com toda a sua sub-árvore posterior (source→target). Os objetos
        que levavam até ele permanecem no mapa atual.

        Antes de desmembrar, verifica se há objetos soltos (sem nenhuma
        conexão). Se existirem, o desmembramento é bloqueado e o usuário
        pode localizá-los na tela (com zoom) até conectar/remover todos.

        Em seguida, exibe a prévia do desmembramento: o canvas do diálogo
        reproduz a área de trabalho com os objetos que serão exportados.
        OK exporta; Alterar abre o mapa inteiro no canvas para o usuário
        incluir/remover objetos clicando neles.
        """
        loose = self._get_loose_nodes()
        if loose:
            self._prompt_loose_nodes(loose)
            return

        descendants, conns_both, conns_boundary = self._get_posterior_subgraph(obj)
        
        if not descendants:
            QMessageBox.information(
                self, "Desmembrar mapa mental",
                "O objeto selecionado não possui sub-mapa posterior.\nNenhuma alteração foi feita."
            )
            return
        
        planned = [obj] + sorted(descendants, key=id)
        self._show_export_preview(obj, planned, conns_both=conns_both)

    def _show_export_preview(self, root, planned, conns_both=None):
        """Exibe a prévia de como o mapa mental será exportado.

        O diálogo reproduz a área de trabalho do app (mesma cena), com os
        objetos previstos para a exportação destacados — sem lista de
        objetos. No canvas valem as mesmas funções de movimentação e zoom
        da tela principal.

        Botões:
        - OK: exporta a seleção atual, tal como antes.
        - Alterar: o canvas passa a mostrar o mapa mental inteiro e o
          usuário inclui/remove objetos clicando neles, sem alterar os
          demais, até clicar em OK.
        """
        dlg = ExportPreviewDialog(self, root, planned, conns_both=conns_both, parent=self)

        def _accepted():
            nodes, c_both, c_boundary = self._export_set_from_selection(root)
            if not nodes:
                self.statusBar().showMessage(
                    "Nenhum objeto selecionado. Desmembramento cancelado.", 5000
                )
                return
            self._perform_split(nodes[0], nodes, c_both, c_boundary)
            self.statusBar().showMessage(
                "Mapa mental exportado e removido do mapa atual.", 5000
            )

        def _rejected():
            self.statusBar().showMessage("Desmembramento cancelado.", 5000)

        dlg.accepted.connect(_accepted)
        dlg.rejected.connect(_rejected)
        self._show_non_modal(dlg)

    def _export_set_from_selection(self, root):
        """Monta o conjunto de exportação a partir da seleção atual.

        O objeto raiz (título do novo mapa) é mantido sempre; os demais
        objetos saem na ordem em que aparecem na cena. As linhas de
        conexão são resolvidas automaticamente: as que ligam dois
        objetos exportados vão junto (conns_both) e as que tocam apenas
        um objeto exportado são removidas do mapa de origem
        (conns_boundary).
        """
        if root is not None and root.scene() is self.scene:
            root.setSelected(True)
        sel = [i for i in self.scene.selectedItems()
               if isinstance(i, (StyledNode, MediaItem))]
        if not sel:
            return [], [], []

        if root is not None and root in sel:
            nodes = [root] + sorted((i for i in sel if i is not root), key=id)
        else:
            nodes = sorted(sel, key=id)
            root = nodes[0]

        export_set = set(nodes)
        conns_both = []
        conns_boundary = []
        for item in self.scene.items():
            if not isinstance(item, SmartConnection):
                continue
            in_src = item.source in export_set
            in_tgt = item.target in export_set
            if in_src and in_tgt:
                conns_both.append(item)
            elif in_src or in_tgt:
                conns_boundary.append(item)
        return nodes, conns_both, conns_boundary

    def _perform_split(self, root, nodes, conns_both, conns_boundary):
        """Cria a nova janela e transfere o subgrafo via comando undoável."""
        new_win = AmareloMainWindow()
        if not hasattr(self, "_opened_windows"):
            self._opened_windows = []
        self._opened_windows.append(new_win)
        cmd = SplitMapCommand(
            self.scene, new_win.scene, new_win,
            nodes, conns_both, conns_boundary, root
        )
        self.undo_stack.push(cmd)
        
        new_win._connect_text_signals()
        new_win.scene.clearSelection()
        root.setSelected(True)
        new_win.update_button_states()
        new_win.show()
        new_win.view.centerOn(root)
        
        self.update_button_states()
        # Alteração estrutural recente: garante persistência imediata
        if self.autosave_enabled and self.current_file:
            self._autosave()

    def _connect_to_other_mindmap(self, obj):
        """Conecta o objeto selecionado ao título de outro arquivo de mapa mental."""
        path, _ = QFileDialog.getOpenFileName(
            self, "Abrir Arquivo", "", "Amarelo Mind (*.amind);;JSON (*.json)"
        )
        if not path:
            return
        
        # Ler apenas os dados para descobrir os títulos
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Não foi possível ler o arquivo:\n{e}")
            return
        
        title_nodes = [n for n in data.get("nodes", []) if n.get("is_title")]
        if not title_nodes:
            QMessageBox.warning(
                self, "Erro",
                "O arquivo selecionado não possui nenhum objeto Título."
            )
            return
        
        chosen_title_data = title_nodes[0]
        if len(title_nodes) > 1:
            options = []
            for i, n in enumerate(title_nodes):
                text = (n.get("text") or "").strip()
                options.append(text if text else f"Título {i + 1}")
            choice, ok = QInputDialog.getItem(
                self, "Conectar a outro mapa mental",
                "O arquivo possui mais de um título.\nA qual título o objeto selecionado deve se conectar?",
                options, 0, False
            )
            if not ok:
                return
            idx = options.index(choice) if choice in options else 0
            chosen_title_data = title_nodes[idx]
        
        # Posicionar o mapa importado à direita do objeto selecionado
        anchor = QPointF(
            obj.sceneBoundingRect().right() + 80,
            obj.sceneBoundingRect().top()
        )
        nodes_map, connections = self.persistence.import_from_file(
            path, offset=anchor, connection_style=self.connection_style)
        if nodes_map is None:
            QMessageBox.critical(self, "Erro", "Falha ao importar o arquivo selecionado.")
            return
        if not nodes_map:
            QMessageBox.warning(self, "Erro", "O arquivo selecionado não contém objetos para importar.")
            return
        
        title_node = nodes_map.get(chosen_title_data.get("id"))
        
        self.undo_stack.beginMacro("Conectar a outro mapa mental")
        for node in nodes_map.values():
            self.undo_stack.push(AddItemCommand(self.scene, node, "Conectar a outro mapa mental", self))
        for conn in connections:
            self.undo_stack.push(AddItemCommand(self.scene, conn, "Conectar a outro mapa mental", self))
        if title_node is not None:
            connection = SmartConnection(obj, title_node, self.connection_style)
            self.undo_stack.push(AddItemCommand(self.scene, connection, "Conectar a outro mapa mental", self))
        self.undo_stack.endMacro()
        
        self._connect_text_signals()
        self.scene.clearSelection()
        if title_node is not None:
            title_node.setSelected(True)
        self.update_button_states()

    def _selection_clipboard_items(self):
        """Objetos e conexões que devem ir para o clipboard na seleção atual."""
        selected = list(self.scene.selectedItems())
        object_set = {i for i in selected
                      if isinstance(i, (StyledNode, MediaItem))}
        selected_conns = [i for i in selected if isinstance(i, SmartConnection)]
        # Linhas selecionadas sozinhas levam seus objetos de ponta junto.
        for conn in selected_conns:
            for endpoint in (conn.source, conn.target):
                if isinstance(endpoint, (StyledNode, MediaItem)):
                    object_set.add(endpoint)
        if not object_set:
            return set(), []
        conns = [c for c in self.scene.items()
                 if isinstance(c, SmartConnection)
                 and c.source in object_set and c.target in object_set]
        return object_set, conns

    def _render_items_to_image(self, items, margin=24):
        """Renderiza somente os itens indicados (objetos + conexões) em PNG."""
        items = [i for i in items if i.scene() is self.scene]
        if not items:
            return None
        rect = QRectF(items[0].sceneBoundingRect())
        for item in items[1:]:
            rect = rect.united(item.sceneBoundingRect())
        rect = rect.adjusted(-margin, -margin, margin, margin)
        if rect.width() <= 0 or rect.height() <= 0:
            return None

        # Limita tamanho extremo para não estourar memória.
        scale = 1.0
        max_dim = 12000.0
        if max(rect.width(), rect.height()) > max_dim:
            scale = max_dim / max(rect.width(), rect.height())
        w = max(1, int(math.ceil(rect.width() * scale)))
        h = max(1, int(math.ceil(rect.height() * scale)))
        image = QImage(w, h, QImage.Format_ARGB32)
        image.fill(Qt.transparent)

        scene = self.scene
        render_set = set(items)
        previous_selection = list(scene.selectedItems())
        hidden = []
        # Esconde os demais itens de topo para a imagem conter só a seleção.
        for item in scene.items():
            if item.parentItem() is not None or item in render_set:
                continue
            if item.isVisible():
                item.setVisible(False)
                hidden.append(item)

        # Limpa a seleção temporariamente (remove alças e destaque laranja)
        scene.clearSelection()
        painter = QPainter(image)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.TextAntialiasing)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        try:
            scene.render(painter, QRectF(0, 0, w, h), rect, Qt.IgnoreAspectRatio)
        finally:
            painter.end()
            for item in hidden:
                if item.scene() is scene:
                    item.setVisible(True)
            scene.clearSelection()
            for item in previous_selection:
                if item.scene() is scene:
                    item.setSelected(True)
        return image

    def copy_content(self):
        clipboard = QApplication.clipboard()

        # 1. Texto com seleção ativa em um ou mais blocos: copia como texto.
        selected_text_nodes = _nodes_with_text_selection(self.scene)
        if selected_text_nodes:
            parts = [node.text.textCursor().selectedText()
                     for node in selected_text_nodes]
            clipboard.setText("\n".join(parts))
            return
        focus_item = self.scene.focusItem()
        if isinstance(focus_item, QGraphicsTextItem) and focus_item.textCursor().hasSelection():
            clipboard.setText(focus_item.textCursor().selectedText())
            return

        # 2. Objetos/linhas selecionados: clipboard interno do app (para colar
        #    em outra instância) + imagem PNG (para colar em outro aplicativo).
        object_items, conn_items = self._selection_clipboard_items()
        render_items = list(object_items) + list(conn_items)
        payload = self.persistence.serialize_selection(
            self.scene, self.connection_style)
        image = self._render_items_to_image(render_items) if render_items else None

        if payload is None and image is None:
            # Fallback: cópia de texto simples do nó selecionado.
            sel = [i for i in self.scene.selectedItems() if isinstance(i, StyledNode)]
            if not sel:
                return
            node = sel[0]
            cursor = node.text.textCursor()
            if cursor.hasSelection():
                clipboard.setText(cursor.selectedText())
            else:
                clipboard.setText(node.get_text())
            return

        mime = QMimeData()
        if payload is not None:
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            mime.setData(self.persistence.CLIPBOARD_MIME, QByteArray(data))
        if image is not None and not image.isNull():
            ba = QByteArray()
            buf = QBuffer(ba)
            buf.open(QIODevice.WriteOnly)
            image.save(buf, "PNG")
            buf.close()
            mime.setData("image/png", ba)
        clipboard.setMimeData(mime)
        self.update_button_states()

    def _paste_text_in_node(self, node, text_item, text):
        old_html, old_font = _node_text_snapshot(node)
        node._suppress_text_undo = True
        try:
            cursor = text_item.textCursor()
            # Limpar formato antes de colar para evitar realce branco
            cursor.setCharFormat(QTextCharFormat())
            cursor.insertText(text)
            text_item.setTextCursor(cursor)
            if hasattr(text_item, "_clear_text_highlight"):
                text_item._clear_text_highlight()
            new_html, new_font = _node_text_snapshot(node)
        finally:
            node._suppress_text_undo = False
        if old_html != new_html or old_font != new_font:
            self.undo_stack.push(PasteTextCommand(
                node, old_html, new_html, "Colar texto"))
        self.update_button_states()

    def _paste_payload(self, data):
        """Recria na cena os objetos/conexões de um payload do clipboard."""
        nodes_map, connections = self.persistence.import_from_data(
            data, connection_style=self.connection_style)
        if not nodes_map:
            return False

        nodes = list(nodes_map.values())
        group_rect = None
        for node in nodes:
            r = node.mapRectToScene(node.rect())
            group_rect = r if group_rect is None else group_rect.united(r)

        offset = QPointF(30.0, 30.0)
        if group_rect is not None:
            target = group_rect.translated(offset)
            view_rect = self.view.mapToScene(
                self.view.viewport().rect()).boundingRect()
            # Se o mapa copiado estiver fora da área visível (ex.: outra
            # instância/zoom), centraliza o conjunto na tela atual.
            if not view_rect.intersects(target):
                offset += view_rect.center() - target.center()
            for node in nodes:
                node.setPos(node.pos() + offset)

        self.undo_stack.beginMacro("Colar objetos")
        try:
            for node in nodes:
                self.undo_stack.push(AddItemCommand(
                    self.scene, node, "Colar objeto", self))
            for conn in connections:
                self.undo_stack.push(AddItemCommand(
                    self.scene, conn, "Colar conexão", self))
        finally:
            self.undo_stack.endMacro()

        self._connect_text_signals()
        self.scene.clearSelection()
        for node in nodes:
            node.setSelected(True)
        self.update_button_states()
        return True

    def paste_content(self):
        clipboard = QApplication.clipboard()
        mime = clipboard.mimeData()

        focus_item = self.scene.focusItem()
        focus_node = None
        if isinstance(focus_item, QGraphicsTextItem):
            parent = focus_item.parentItem()
            if isinstance(parent, StyledNode):
                focus_node = parent

        # 1. Editando texto e clipboard tem texto: cola texto no nó.
        if focus_node is not None and mime and mime.hasText():
            text = clipboard.text()
            if text:
                self._paste_text_in_node(focus_node, focus_item, text)
                return

        # 2. Objetos do Amarelo Mind (funciona entre instâncias do app).
        if mime and mime.hasFormat(self.persistence.CLIPBOARD_MIME):
            try:
                raw = bytes(mime.data(self.persistence.CLIPBOARD_MIME)).decode("utf-8")
                data = json.loads(raw)
            except Exception:
                data = None
            if data and self._paste_payload(data):
                return

        # 3. Imagem copiada de outro aplicativo: cola como objeto de mídia.
        if mime and mime.hasImage():
            image = clipboard.image()
            if not image.isNull():
                pos = self.view.mapToScene(
                    self.view.viewport().rect().center())
                item = MediaImageItem(image)
                rect = item.boundingRect()
                item.setPos(pos.x() - rect.width() / 2,
                            pos.y() - rect.height() / 2)
                self.undo_stack.push(AddItemCommand(
                    self.scene, item, "Colar imagem", self))
                self.scene.clearSelection()
                item.setSelected(True)
                self.update_button_states()
                return

        # 4. Texto comum: cola no nó em foco ou selecionado.
        text = clipboard.text()
        if not text:
            return
        if focus_node is not None:
            self._paste_text_in_node(focus_node, focus_item, text)
            return
        sel = [i for i in self.scene.selectedItems() if isinstance(i, StyledNode)]
        if not sel:
            return
        node = sel[0]
        self._paste_text_in_node(node, node.text, text)

    def change_font(self):
        # Nós com texto selecionado (inclusive múltiplos blocos escolhidos
        # com Ctrl) têm prioridade; sem seleção de texto, a palavra sob o
        # cursor de edição é tratada como selecionada. Por fim, usa o nó em
        # foco ou os objetos selecionados, aplicando ao documento inteiro.
        focus_node = None
        focus_item = self.scene.focusItem()
        if isinstance(focus_item, QGraphicsTextItem):
            parent = focus_item.parentItem()
            if isinstance(parent, StyledNode):
                focus_node = parent

        text_nodes = _nodes_with_text_selection(self.scene)
        has_text_selection = bool(text_nodes)
        word_mode = False
        word_range = None
        word_cursor_position = None
        if not has_text_selection and focus_node is not None:
            word_range = _word_range_at_cursor(focus_node.text)
            if word_range is not None:
                word_mode = True
                word_cursor_position = focus_node.text.textCursor().position()
        has_text_range = has_text_selection or word_mode

        if has_text_selection:
            targets = list(text_nodes)
            primary_node = focus_node if focus_node in targets else targets[0]
        elif word_mode:
            targets = [focus_node]
            primary_node = focus_node
        else:
            selected_nodes = [item for item in self.scene.selectedItems()
                              if isinstance(item, StyledNode)]
            targets = list(selected_nodes)
            if focus_node is not None and focus_node not in targets:
                targets.insert(0, focus_node)
            if not targets and focus_node is not None:
                targets = [focus_node]
            if not targets:
                return
            primary_node = focus_node if focus_node in targets else targets[0]

        # Capturar os intervalos das seleções ANTES de abrir o diálogo
        selection_ranges = {}
        if has_text_selection:
            for node in targets:
                cur = node.text.textCursor()
                selection_ranges[node] = (
                    cur.selectionStart(), cur.selectionEnd())
        elif word_mode:
            selection_ranges[focus_node] = word_range

        # Passar a fonte e o formato do cursor para o diálogo
        current_font = primary_node.text.font()
        cursor_format = None
        if has_text_selection:
            cursor = primary_node.text.textCursor()
            cf = cursor.charFormat()
            if cf.font().family():
                current_font = cf.font()
            cursor_format = cf
        elif word_mode:
            cf = _char_format_at_range(
                primary_node.text, word_range[0], word_range[1])
            if cf.font().family():
                current_font = cf.font()
            cursor_format = cf

        def _apply_font(font, fmt, ok):
            if not ok or fmt is None or font is None:
                return

            commands = []
            for target_node in targets:
                old_html = target_node.text.document().toHtml()
                old_font = QFont(target_node.text.font())
                target_node._suppress_text_undo = True
                try:
                    if has_text_range and target_node in selection_ranges:
                        start, end = selection_ranges[target_node]
                        doc = target_node.text.document()
                        max_pos = max(0, doc.characterCount() - 1)
                        start = max(0, min(start, max_pos))
                        end = max(0, min(end, max_pos))
                        cursor = QTextCursor(doc)
                        cursor.setPosition(start)
                        cursor.setPosition(end, QTextCursor.KeepAnchor)
                        cursor.mergeCharFormat(fmt)
                        if word_mode:
                            # Preserva a posição original do cursor de edição
                            restore = QTextCursor(doc)
                            restore.setPosition(
                                max(0, min(word_cursor_position, max_pos)))
                            target_node.text.setTextCursor(restore)
                        else:
                            target_node.text.setTextCursor(cursor)
                    else:
                        # Aplicar a formatação ao objeto inteiro (documento todo)
                        target_node.text.setFont(font)
                        doc_cursor = QTextCursor(target_node.text.document())
                        doc_cursor.select(QTextCursor.SelectionType.Document)
                        doc_cursor.mergeCharFormat(fmt)
                        doc_cursor.clearSelection()
                        doc_cursor.movePosition(QTextCursor.MoveOperation.End)
                        target_node.text.setTextCursor(doc_cursor)

                    target_node.refresh_after_font_change()
                    new_html = target_node.text.document().toHtml()
                    new_font = QFont(target_node.text.font())
                finally:
                    target_node._suppress_text_undo = False

                if old_html != new_html or old_font != new_font:
                    commands.append(ChangeTextHtmlCommand(
                        target_node, old_html, new_html, "Mudar fonte",
                        old_font=old_font, new_font=new_font))

            if commands:
                self.undo_stack.beginMacro("Mudar fonte")
                for cmd in commands:
                    self.undo_stack.push(cmd)
                self.undo_stack.endMacro()
            self.scene.update()

        FontStyleDialog.get_font_and_format(
            current_font, self, cursor_format, callback=_apply_font)

    def change_colors(self):
        target_node = None
        target_connection = None

        for item in self.scene.selectedItems():
            if isinstance(item, SmartConnection):
                target_connection = item
                break

        focus_item = self.scene.focusItem()
        focus_node = None
        if isinstance(focus_item, QGraphicsTextItem):
            parent = focus_item.parentItem()
            if isinstance(parent, StyledNode):
                focus_node = parent

        from core.dialogs import ColorPickerDialog

        if target_connection:
            current_color = target_connection.pen().color()

            def _apply_connection_color(color, ok):
                if not ok or color is None:
                    return
                pen = target_connection.pen()
                pen.setColor(color)
                target_connection.setPen(pen)
                target_connection.update()

            ColorPickerDialog.get_color_value(
                current_color, self, callback=_apply_connection_color)
            return

        # Textos selecionados (um ou vários blocos com Ctrl) ou palavra sob o
        # cursor de edição: aplica a cor apenas aos trechos correspondentes.
        text_nodes = _nodes_with_text_selection(self.scene)
        word_mode = False
        word_range = None
        word_cursor_position = None
        if not text_nodes and focus_node is not None:
            word_range = _word_range_at_cursor(focus_node.text)
            if word_range is not None:
                word_mode = True
                text_nodes = [focus_node]
                word_cursor_position = focus_node.text.textCursor().position()
        if text_nodes:
            primary_node = focus_node if focus_node in text_nodes else text_nodes[0]
            selection_ranges = {}
            if word_mode:
                selection_ranges[focus_node] = word_range
            else:
                for node in text_nodes:
                    cur = node.text.textCursor()
                    selection_ranges[node] = (
                        cur.selectionStart(), cur.selectionEnd())

            if word_mode:
                fmt_initial = _char_format_at_range(
                    primary_node.text, word_range[0], word_range[1])
            else:
                fmt_initial = primary_node.text.textCursor().charFormat()
            initial_color = fmt_initial.foreground().color()
            if not initial_color.isValid():
                initial_color = QColor("#000000")

            def _apply_text_color(color, ok):
                if not ok or color is None:
                    return
                commands = []
                for node in text_nodes:
                    old_html = node.text.document().toHtml()
                    node._suppress_text_undo = True
                    try:
                        start, end = selection_ranges[node]
                        doc = node.text.document()
                        max_pos = max(0, doc.characterCount() - 1)
                        start = max(0, min(start, max_pos))
                        end = max(0, min(end, max_pos))
                        cur = QTextCursor(doc)
                        cur.setPosition(start)
                        cur.setPosition(end, QTextCursor.KeepAnchor)
                        fmt = QTextCharFormat()
                        fmt.setForeground(color)
                        cur.mergeCharFormat(fmt)
                        if word_mode:
                            # Preserva a posição original do cursor de edição
                            restore = QTextCursor(doc)
                            restore.setPosition(
                                max(0, min(word_cursor_position, max_pos)))
                            node.text.setTextCursor(restore)
                        else:
                            node.text.setTextCursor(cur)
                        new_html = doc.toHtml()
                    finally:
                        node._suppress_text_undo = False
                    if old_html != new_html:
                        commands.append(ChangeTextHtmlCommand(
                            node, old_html, new_html,
                            "Mudar cor do texto"))

                if commands:
                    self.undo_stack.beginMacro("Mudar cor do texto")
                    for cmd in commands:
                        self.undo_stack.push(cmd)
                    self.undo_stack.endMacro()
                self.scene.update()

            ColorPickerDialog.get_color_value(
                initial_color, self, callback=_apply_text_color)
            return

        target_node = focus_node
        if not target_node:
            for item in self.scene.selectedItems():
                if isinstance(item, StyledNode):
                    target_node = item
                    break

        if not target_node:
            return

        initial_color = QColor(target_node.custom_color) if target_node.custom_color else QColor("#FFFFFF")

        def _apply_background_color(color, ok):
            if not ok or color is None:
                return
            self.undo_stack.beginMacro("Mudar cor de fundo")
            old_state = {'node_type': target_node.node_type, 'custom_color': target_node.custom_color}
            new_state = {'node_type': target_node.node_type, 'custom_color': color.name()}
            cmd = ChangeNodeStyleCommand(target_node, old_state, new_state)
            self.undo_stack.push(cmd)
            self.undo_stack.endMacro()

        ColorPickerDialog.get_color_value(
            initial_color, self, callback=_apply_background_color)

    def toggle_shadow(self):
        items = [item for item in self.scene.selectedItems() if isinstance(item, StyledNode)]
        if items:
            cmd = ToggleShadowCommand(items)
            self.undo_stack.push(cmd)

    # --------------------------------------------------
    # ALINHAR OBJETOS
    # --------------------------------------------------
    def align_objects(self):
        """Alinha os objetos selecionados no eixo compartilhado (horizontal ou
        vertical), centralizando-os no meio do eixo e distribuindo-os com
        espaçamento igual."""
        sel = [item for item in self.scene.selectedItems()
               if isinstance(item, (StyledNode, MediaItem))]
        if len(sel) < 2:
            return

        rects = {item: item.sceneBoundingRect() for item in sel}
        centers = {item: rects[item].center() for item in sel}
        xs = [c.x() for c in centers.values()]
        ys = [c.y() for c in centers.values()]
        span_x = max(xs) - min(xs)
        span_y = max(ys) - min(ys)
        axis_tol = 40.0

        shares_horizontal = span_y <= axis_tol  # centros na mesma linha
        shares_vertical = span_x <= axis_tol    # centros na mesma coluna

        if shares_horizontal and not shares_vertical:
            horizontal = True
        elif shares_vertical and not shares_horizontal:
            horizontal = False
        elif shares_horizontal and shares_vertical:
            # Quase sobrepostos: distribui no eixo de maior extensão.
            horizontal = span_x >= span_y
        else:
            # Sem eixo compartilhado: usa a direção dominante da seleção.
            horizontal = span_x >= span_y

        old_positions = {item: item.pos() for item in sel}
        for item in sel:
            item._suppress_connection_updates = True

        if horizontal:
            ordered = sorted(sel, key=lambda it: centers[it].x())
            left = min(rects[it].left() for it in ordered)
            right = max(rects[it].right() for it in ordered)
            total_w = sum(rects[it].width() for it in ordered)
            gap = (right - left - total_w) / (len(ordered) - 1)
            if gap < 0:
                gap = 0.0
            span = total_w + gap * (len(ordered) - 1)
            start = (left + right) / 2.0 - span / 2.0
            target_y = sum(ys) / len(ys)
            current_x = start
            for it in ordered:
                r = rects[it]
                it.prepareGeometryChange()
                it.moveBy(current_x - r.left(), target_y - r.center().y())
                current_x += r.width() + gap
        else:
            ordered = sorted(sel, key=lambda it: centers[it].y())
            top = min(rects[it].top() for it in ordered)
            bottom = max(rects[it].bottom() for it in ordered)
            total_h = sum(rects[it].height() for it in ordered)
            gap = (bottom - top - total_h) / (len(ordered) - 1)
            if gap < 0:
                gap = 0.0
            span = total_h + gap * (len(ordered) - 1)
            start = (top + bottom) / 2.0 - span / 2.0
            target_x = sum(xs) / len(xs)
            current_y = start
            for it in ordered:
                r = rects[it]
                it.prepareGeometryChange()
                it.moveBy(target_x - r.center().x(), current_y - r.top())
                current_y += r.height() + gap

        for item in sel:
            item._suppress_connection_updates = False
        moved = [item for item in sel if item.pos() != old_positions[item]]
        # Recalcula o trajeto de todas as conexões ligadas aos objetos movidos
        # antes de redesenhar, garantindo que as linhas assumam o menor
        # caminho entre as novas posições.
        _update_connections_for_items(self.scene, moved, preview=False)
        self.scene.update()
        for item in moved:
            self.undo_stack.push(MoveItemCommand(
                item, old_positions[item], item.pos(), "Alinhar objetos"))

    def _update_window_title(self):
        """Atualiza a barra de título: nome.amind - Amarelo Mind ou Amarelo Mind"""
        if self.current_file:
            name = os.path.basename(self.current_file)
            self.setWindowTitle(f"{name} - Amarelo Mind")
        else:
            self.setWindowTitle("Amarelo Mind")

    def save_project(self):
        """Salva o projeto em JSON"""
        if not self.scene.items():
            QMessageBox.warning(self, "Atenção", "Não há objetos para salvar.")
            return

        path = self.current_file
        if not path:
            path, _ = QFileDialog.getSaveFileName(
                self, "Salvar Projeto", "", "Amarelo Mind (*.amind);;JSON (*.json)"
            )
            if not path:
                return
            if not path.endswith(".amind") and not path.endswith(".json"):
                path += ".amind"
            self.current_file = path

        if self.persistence.save_to_file(path, self.scene, self.connection_style):
            self.current_file = path
            self.autosave_enabled = True  # Habilitar autosave após primeiro salvamento
            self._update_window_title()
        else:
            QMessageBox.critical(self, "Erro", "Falha ao salvar o projeto.")

    def load_file(self, path):
        """Carrega um arquivo passedo como argumento"""
        if not path or not os.path.exists(path):
            return False
        
        self.current_file = path
        self.autosave_enabled = True
        self._last_autosave_index = self.undo_stack.index()
        
        if self.persistence.load_from_file(path, self.scene, self):
            self._update_window_title()
            self._update_custom_colors_from_scene()
            self._connect_text_signals()
            return True
        else:
            QMessageBox.critical(self, "Erro", f"Falha ao carregar o projeto: {os.path.basename(path)}")
            return False
    
    def _update_custom_colors_from_scene(self):
        """Extrai cores personalizadas dos nós e adiciona ao QColorDialog"""
        from PySide6.QtWidgets import QColorDialog
        custom_colors = set()
        for item in self.scene.items():
            if isinstance(item, StyledNode) and item.custom_color:
                custom_colors.add(item.custom_color)
        for i, color_hex in enumerate(sorted(custom_colors)):
            if i >= 16:
                break
            color = QColor(color_hex)
            QColorDialog.setCustomColor(i, color)

    def open_project(self):
        """Abre um ou mais projetos salvos"""
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Abrir Projeto(s)", "", "Amarelo Mind (*.amind);;JSON (*.json)"
        )
        if not paths:
            return

        for i, path in enumerate(paths):
            if i == 0:
                # Carrega o primeiro arquivo na janela atual
                self.current_file = path
                self.autosave_enabled = True  # Habilitar autosave para arquivo carregado
                self._last_autosave_index = self.undo_stack.index()  # Resetar index
                if self.persistence.load_from_file(path, self.scene, self):
                    self._update_window_title()
                    self._connect_text_signals()
                else:
                    QMessageBox.critical(self, "Erro", f"Falha ao carregar o projeto: {os.path.basename(path)}")
            else:
                # Abre os arquivos subsequentes em novas janelas
                new_win = AmareloMainWindow()
                new_win.current_file = path
                if new_win.persistence.load_from_file(path, new_win.scene, new_win):
                    new_win._update_window_title()
                    new_win._connect_text_signals()
                    new_win.show()
                else:
                    QMessageBox.critical(new_win, "Erro", f"Falha ao carregar o projeto: {os.path.basename(path)}")


    def export_png(self):
        if not self.scene.items():
            return

        path, _ = QFileDialog.getSaveFileName(
            self, "Exportar PNG", "", "PNG (*.png)"
        )
        if not path:
            return

        rect = self.scene.itemsBoundingRect().adjusted(-30, -30, 30, 30)
        w, h = max(1, int(rect.width())), max(1, int(rect.height()))

        image = QImage(w, h, QImage.Format_ARGB32)
        image.fill(Qt.transparent)

        painter = QPainter(image)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.TextAntialiasing)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        self.scene.render(
            painter,
            QRectF(0, 0, w, h),
            rect,
            Qt.IgnoreAspectRatio
        )
        painter.end()

        if not path.lower().endswith(".png"):
            path += ".png"
        if not image.save(path, "PNG"):
            QMessageBox.critical(self, "Erro", "Não foi possível salvar a imagem.")
            return
        try:
            map_data = self.persistence.scene_to_data(
                self.scene, self.connection_style)
            self.persistence.write_png_metadata(path, map_data)
        except Exception as e:
            QMessageBox.warning(
                self, "Aviso",
                "A imagem foi salva, mas não foi possível incluir os dados "
                f"do mapa mental nela:\n{e}")

    def _apply_imported_map(self, window, data):
        """Reconstrói o mapa importado como objetos editáveis na janela."""
        try:
            nodes_map, connections = window.persistence.import_from_data(
                data, connection_style=window.connection_style)
        except Exception:
            nodes_map, connections = None, None
        if not nodes_map:
            return False

        window.scene.clear()
        window.undo_stack.clear()
        for node in nodes_map.values():
            window.scene.addItem(node)
        for conn in connections:
            window.scene.addItem(conn)
            conn.update_path()

        window._connect_text_signals()
        window._update_custom_colors_from_scene()
        window.autosave_enabled = False
        window.current_file = None
        window._update_window_title()
        window.scene.clearSelection()
        window.update_button_states()
        rect = window.scene.itemsBoundingRect()
        if not rect.isEmpty():
            window.view.centerOn(rect.center())
        return True

    def import_image(self):
        """Recupera um mapa mental editável a partir de uma imagem exportada."""
        path, _ = QFileDialog.getOpenFileName(
            self, "Importar mapa mental de imagem", "",
            "Imagens (*.png *.jpg *.jpeg *.bmp *.gif *.webp);;"
            "PNG (*.png);;Todos (*.*)"
        )
        if not path:
            return

        # Caminho rápido: mapas exportados com metadados embutidos no PNG.
        data = None
        try:
            data = self.persistence.read_map_data_from_image(
                path, reconstruct=False)
        except Exception:
            data = None

        error_message = None
        if not data:
            # Fallback: reconstrói visualmente mapas exportados sem
            # metadados (versões antigas ou imagens editadas).
            progress_dialog = QProgressDialog(
                "Analisando a imagem...", "", 0, 100, self)
            progress_dialog.setWindowTitle("Importar mapa mental de imagem")
            progress_dialog.setCancelButton(None)
            progress_dialog.setWindowModality(Qt.NonModal)
            progress_dialog.setMinimumDuration(0)
            progress_dialog.setAutoClose(False)
            progress_dialog.setAutoReset(False)
            progress_dialog.setValue(0)
            QApplication.processEvents()

            def update_progress(message, fraction):
                progress_dialog.setLabelText(message)
                progress_dialog.setValue(
                    max(0, min(100, int(round(fraction * 100)))))
                QApplication.processEvents()

            try:
                data = self.persistence.read_map_data_from_image(
                    path, reconstruct=True, progress=update_progress,
                    raise_on_error=True)
            except Exception as exc:
                error_message = str(exc).strip() or None
            finally:
                progress_dialog.close()
                progress_dialog.deleteLater()
                QApplication.processEvents()

        if not data:
            QMessageBox.critical(
                self, "Erro ao importar",
                error_message or
                "A imagem selecionada não é de um mapa mental compatível "
                "com o Amarelo Mind."
            )
            return

        target = self
        if self.scene.items():
            target = AmareloMainWindow()
            if not hasattr(self, "_opened_windows"):
                self._opened_windows = []
            self._opened_windows.append(target)

        if not self._apply_imported_map(target, data):
            if target is not self:
                target.close()
            QMessageBox.critical(
                self, "Erro ao importar",
                "A imagem selecionada não é de um mapa mental compatível "
                "com o Amarelo Mind."
            )
            return

        if target is not self:
            target.show()
        target.statusBar().showMessage(
            "Mapa mental importado da imagem.", 5000)

    def set_search_highlight(self, text):
        """Realça temporariamente o termo procurado nos nós do mapa."""
        try:
            scene = self.scene if hasattr(self, "scene") else None
            if scene is None:
                return
            items = scene.items()
        except RuntimeError:
            return
        for item in items:
            if isinstance(item, StyledNode):
                try:
                    item.text.set_search_highlight(text)
                except RuntimeError:
                    pass

    def show_search_dialog(self):
        """Abre janela de procura/substituição e realça os termos encontrados"""
        from PySide6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLineEdit, QPushButton, QLabel, QListWidget, QListWidgetItem
        from PySide6.QtCore import Qt

        dialog = QDialog(self)
        dialog.setWindowTitle("Procurar")
        dialog.setMinimumWidth(400)

        layout = QVBoxLayout()

        # Campo de pesquisa
        search_label = QLabel("Digite o texto para procurar:")
        layout.addWidget(search_label)

        search_input = QLineEdit()
        search_input.setPlaceholderText("Procurar...")
        layout.addWidget(search_input)

        # Botão procurar
        search_btn = QPushButton("Procurar")
        layout.addWidget(search_btn)

        # Substituição
        replace_label = QLabel("Substituir por:")
        layout.addWidget(replace_label)

        replace_input = QLineEdit()
        replace_input.setPlaceholderText("Substituir por...")
        layout.addWidget(replace_input)

        replace_layout = QHBoxLayout()
        replace_btn = QPushButton("Substituir por")
        replace_all_btn = QPushButton("Substituir todos")
        replace_layout.addWidget(replace_btn)
        replace_layout.addWidget(replace_all_btn)
        layout.addLayout(replace_layout)

        # Lista de resultados
        results_label = QLabel("Resultados:")
        layout.addWidget(results_label)

        results_list = QListWidget()
        layout.addWidget(results_list)

        # Contador de resultados
        counter_label = QLabel("0 de 0 resultados")
        layout.addWidget(counter_label)

        # Botões de navegação
        nav_layout = QHBoxLayout()
        prev_btn = QPushButton("◀ Anterior")
        prev_btn.setEnabled(False)
        nav_layout.addWidget(prev_btn)

        next_btn = QPushButton("Próximo ▶")
        next_btn.setEnabled(False)
        nav_layout.addWidget(next_btn)

        layout.addLayout(nav_layout)

        dialog.setLayout(layout)

        # Variáveis para controle
        search_results = []
        current_index = -1

        def replace_in_node(item, query, replacement, replace_all):
            """Substitui ocorrências mantendo a formatação do texto do nó."""
            doc = item.text.document()
            old_html = item.text.toHtml()
            old_font = QFont(item.text.font())
            item._suppress_text_undo = True
            try:
                count = 0
                pos = 0
                while True:
                    found = doc.find(query, pos)
                    if found.isNull():
                        break
                    found.insertText(replacement)
                    count += 1
                    pos = found.position()
                    if not replace_all:
                        break
                if count == 0:
                    return None
                new_html = item.text.toHtml()
                # Desfaz a alteração direta; o comando de undo aplica o resultado.
                item.text.setHtml(old_html)
                item.text.setFont(old_font)
                item.refresh_after_font_change()
            finally:
                item._suppress_text_undo = False
                _mark_node_text_state_current(item)
            return count, old_html, new_html, old_font

        # Função de busca
        def do_search(preserve_item=None, preserve_index=None):
            nonlocal search_results, current_index
            results_list.clear()
            search_results = []
            current_index = -1

            search_text = search_input.text()
            self.set_search_highlight(search_text)

            if not search_text:
                counter_label.setText("0 de 0 resultados")
                prev_btn.setEnabled(False)
                next_btn.setEnabled(False)
                return

            needle = search_text.lower()
            # Buscar em todos os nós
            for item in self.scene.items():
                if isinstance(item, StyledNode):
                    text = item.get_text().lower()
                    if needle in text:
                        # Criar item na lista com preview do texto
                        preview = item.get_text()[:50] + "..." if len(item.get_text()) > 50 else item.get_text()
                        list_item = QListWidgetItem(preview)
                        list_item.setData(Qt.UserRole, item)  # Guardar referência ao objeto
                        results_list.addItem(list_item)
                        search_results.append(item)

            # Atualizar contador
            total = len(search_results)
            if total > 0:
                target_index = 0
                if preserve_item is not None and preserve_item in search_results:
                    target_index = search_results.index(preserve_item)
                elif preserve_index is not None:
                    target_index = max(0, min(preserve_index, total - 1))
                current_index = target_index
                results_list.setCurrentRow(target_index)
                go_to_result(target_index)
                prev_btn.setEnabled(total > 1)
                next_btn.setEnabled(total > 1)
            else:
                results_list.addItem("Nenhum resultado encontrado")
                counter_label.setText("0 de 0 resultados")
                prev_btn.setEnabled(False)
                next_btn.setEnabled(False)

        # Função para ir para um resultado específico
        def go_to_result(index):
            nonlocal current_index
            if 0 <= index < len(search_results):
                current_index = index
                item = search_results[index]

                # Desselecionar todos os itens primeiro
                self.scene.clearSelection()

                # Ajustar zoom para focar no item (zoom 100%)
                self.view.resetTransform()
                self.view.scale(1.0, 1.0)

                # Centralizar na visualização
                self.view.centerOn(item)

                # Selecionar o item e garantir que está visível
                item.setSelected(True)

                # Garantir que o item está na frente
                item.setZValue(1000)

                # Agendar para restaurar z-value após um tempo
                def restore_z():
                    if item:
                        item.setZValue(0)
                QTimer.singleShot(2000, restore_z)

                # Atualizar lista
                results_list.setCurrentRow(index)

                # Atualizar contador
                counter_label.setText(f"{index + 1} de {len(search_results)} resultados")

                # Atualizar botões
                prev_btn.setEnabled(index > 0)
                next_btn.setEnabled(index < len(search_results) - 1)

        # Navegação anterior
        def go_previous():
            nonlocal current_index
            if current_index > 0:
                go_to_result(current_index - 1)

        # Navegação próximo
        def go_next():
            nonlocal current_index
            if current_index < len(search_results) - 1:
                go_to_result(current_index + 1)

        def replace_current():
            query = search_input.text()
            if not query:
                return
            if not search_results:
                do_search()
                if not search_results:
                    return
            if not (0 <= current_index < len(search_results)):
                return
            item = search_results[current_index]
            old_index = current_index
            result = replace_in_node(item, query, replace_input.text(), False)
            if result is None:
                do_search(preserve_item=item, preserve_index=old_index)
                return
            _, old_html, new_html, old_font = result
            self.undo_stack.push(ChangeTextHtmlCommand(
                item, old_html, new_html, "Substituir texto",
                old_font=old_font, new_font=old_font))
            do_search(preserve_item=item, preserve_index=old_index)
            self.statusBar().showMessage("1 substituição realizada.", 3000)

        def replace_all():
            query = search_input.text()
            if not query:
                return
            needle = query.lower()
            targets = [
                item for item in self.scene.items()
                if isinstance(item, StyledNode) and needle in item.get_text().lower()
            ]
            if not targets:
                do_search()
                return
            replacement = replace_input.text()
            changes = []
            total = 0
            for item in targets:
                result = replace_in_node(item, query, replacement, True)
                if result is not None:
                    count, old_html, new_html, old_font = result
                    changes.append((item, old_html, new_html, old_font))
                    total += count
            if changes:
                self.undo_stack.beginMacro("Substituir todos")
                for item, old_html, new_html, old_font in changes:
                    self.undo_stack.push(ChangeTextHtmlCommand(
                        item, old_html, new_html, "Substituir texto",
                        old_font=old_font, new_font=old_font))
                self.undo_stack.endMacro()
            do_search()
            self.statusBar().showMessage(f"{total} substituição(ões) realizada(s).", 3000)

        # Conectar sinais
        search_btn.clicked.connect(lambda: do_search())
        search_input.returnPressed.connect(lambda: do_search())
        prev_btn.clicked.connect(go_previous)
        next_btn.clicked.connect(go_next)
        results_list.itemClicked.connect(lambda item: go_to_result(results_list.row(item)))
        replace_btn.clicked.connect(replace_current)
        replace_all_btn.clicked.connect(replace_all)
        replace_input.returnPressed.connect(replace_current)

        # O realce vale somente enquanto a janela Procurar estiver aberta.
        def clear_search_highlights(*_args):
            self.set_search_highlight("")

        dialog.finished.connect(clear_search_highlights)
        dialog.destroyed.connect(clear_search_highlights)

        # Focar no campo de pesquisa
        search_input.setFocus()

        self._show_non_modal(dialog)

    def show_shortcuts_dialog(self):
        """Abre diálogo para visualizar e editar teclas de atalho"""
        from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QTableWidget, 
                                       QTableWidgetItem, QPushButton, QLabel, QHeaderView, 
                                       QMessageBox, QLineEdit)
        from PySide6.QtCore import Qt, QEvent, QObject
        
        all_buttons = [
            "Novo", "Abrir", "Salvar", "Importar", "Exportar",
            "Desfazer", "Refazer",
            "Copiar", "Colar",
            "Adicionar", "Título", "Conectar", "Linhas", "Ocultar", "Excluir",
            "Fonte", "Cores",
            "Alinhar", "Temas",
            "Procurar",
            # Botões da caixa de diálogo aberta pela tecla "Conectar"
            "Conectar ou desconectar objetos", "Desmembrar mapa mental",
            "Conectar a outro mapa mental"
        ]
        
        dialog = QDialog(self)
        dialog.setWindowTitle("Teclas de Atalho")
        dialog.setMinimumSize(500, 450)
        
        layout = QVBoxLayout(dialog)
        
        label = QLabel("Selecione uma linha e pressione a combinação de teclas desejada:")
        layout.addWidget(label)
        
        table = QTableWidget()
        table.setColumnCount(2)
        table.setHorizontalHeaderLabels(["Botão", "Atalho"])
        table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        table.setRowCount(len(all_buttons))
        table.setSelectionBehavior(QTableWidget.SelectRows)
        table.setSelectionMode(QTableWidget.SingleSelection)
        table.setColumnWidth(1, 150)
        
        shortcut_edits = {}
        
        display_names = {
            "Conectar": "Conectar ou desconectar",
            "Linhas": "Personalizar linhas de conexão",
        }
        for i, name in enumerate(all_buttons):
            table.setItem(i, 0, QTableWidgetItem(display_names.get(name, name)))
            
            shortcut_edit = QLineEdit()
            shortcut_edit.setReadOnly(True)
            shortcut_edit.setPlaceholderText("Pressione teclas...")
            shortcut_edit.setText(self.custom_shortcuts.get(name, ""))
            shortcut_edit.setMinimumWidth(140)
            shortcut_edit.setAlignment(Qt.AlignCenter)
            shortcut_edit.setMinimumHeight(40)
            shortcut_edits[name] = shortcut_edit
            table.setCellWidget(i, 1, shortcut_edit)
            table.setRowHeight(i, 48)
        
        table.resizeRowsToContents()
        layout.addWidget(table)
        
        info_label = QLabel("Dica: Pressione Escape ou use o botão 'Limpar' para limpar. Selecione a linha e digite as teclas.")
        info_label.setStyleSheet("color: gray; font-style: italic;")
        layout.addWidget(info_label)
        
        btn_layout = QHBoxLayout()
        
        class ShortcutFilter(QObject):
            def __init__(self, tbl, edits, btns):
                super().__init__()
                self.tbl = tbl
                self.edits = edits
                self.btns = btns
            
            def eventFilter(self, obj, event):
                if event.type() == QEvent.KeyPress:
                    row = self.tbl.currentRow()
                    if row < 0:
                        return False
                    
                    key = event.key()
                    modifiers = event.modifiers()
                    
                    if key == Qt.Key_Escape:
                        self.edits[self.btns[row]].setText("")
                        event.accept()
                        return True
                    
                    if key in (Qt.Key_Control, Qt.Key_Shift, Qt.Key_Alt, Qt.Key_Meta,
                           Qt.Key_Tab, Qt.Key_Backtab):
                        return False
                    
                    combo = []
                    if modifiers & Qt.ControlModifier:
                        combo.append("Ctrl")
                    if modifiers & Qt.AltModifier:
                        combo.append("Alt")
                    if modifiers & Qt.ShiftModifier:
                        combo.append("Shift")
                    if modifiers & Qt.MetaModifier:
                        combo.append("Meta")
                    
                    key_name = ""
                    if key == Qt.Key_Space:
                        key_name = "Space"
                    elif key == Qt.Key_Return:
                        key_name = "Enter"
                    elif key == Qt.Key_Backspace:
                        key_name = "Backspace"
                    elif key == Qt.Key_Delete:
                        key_name = "Delete"
                    elif key == Qt.Key_Tab:
                        key_name = "Tab"
                    elif Qt.Key_F1 <= key <= Qt.Key_F12:
                        key_name = f"F{key - Qt.Key_F1 + 1}"
                    elif key == Qt.Key_Left:
                        key_name = "Left"
                    elif key == Qt.Key_Right:
                        key_name = "Right"
                    elif key == Qt.Key_Up:
                        key_name = "Up"
                    elif key == Qt.Key_Down:
                        key_name = "Down"
                    elif Qt.Key_A <= key <= Qt.Key_Z:
                        # Letras diretas (ex.: Ctrl+U -> 'U'). Importante porque
                        # com Ctrl o event.text() vem como caractere de controle
                        # (ex.: '\x15' para Ctrl+U), nao como letra "impressivel".
                        key_name = chr(key).upper()
                    elif 0x30 <= key <= 0x39:
                        # Digitos (ex.: Ctrl+2)
                        key_name = str(key - 0x30)
                    else:
                        key_text = event.text()
                        if key_text and key_text.isprintable():
                            key_name = key_text.upper()
                    
                    if key_name:
                        combo.append(key_name)
                    
                    if combo:
                        self.edits[self.btns[row]].setText("+".join(combo))
                        event.accept()
                        return True
                    
                    return False
                return False
        
        shortcut_filter = ShortcutFilter(table, shortcut_edits, all_buttons)
        dialog.installEventFilter(shortcut_filter)
        table.installEventFilter(shortcut_filter)
        for edit in shortcut_edits.values():
            edit.installEventFilter(shortcut_filter)
        
        def apply_shortcuts():
            # Bloquear atalhos duplicados ANTES de salvar (Qt não dispara combinação ambígua)
            ocorrencias = {}
            for name, edit in shortcut_edits.items():
                seq = edit.text().strip()
                if not seq:
                    continue
                if seq in ocorrencias:
                    QMessageBox.warning(
                        dialog, "Atalho duplicado",
                        f"O atalho '{seq}' já está em uso por '{ocorrencias[seq]}'.\n"
                        "Limpe ou troque um dos dois antes de salvar."
                    )
                    return
                ocorrencias[seq] = name

            for name, edit in shortcut_edits.items():
                self.custom_shortcuts[name] = edit.text().strip()

            self.sanitize_duplicate_shortcuts()
            self.save_shortcuts_to_file()
            update_toolbar_shortcuts()
            QMessageBox.information(dialog, "Sucesso", "Atalhos salvos e atualizados!")
        
        def update_toolbar_shortcuts():
            self.act_new.setShortcut(self.custom_shortcuts.get("Novo", ""))
            self.act_new.setToolTip(f"Novo ({self.custom_shortcuts.get('Novo', '')})")
            
            self.act_open.setShortcut(self.custom_shortcuts.get("Abrir", ""))
            self.act_open.setToolTip(f"Abrir ({self.custom_shortcuts.get('Abrir', '')})")
            
            self.act_save.setShortcut(self.custom_shortcuts.get("Salvar", ""))
            self.act_save.setToolTip(f"Salvar ({self.custom_shortcuts.get('Salvar', '')})")
            
            if hasattr(self, 'act_import'):
                self.act_import.setShortcut(self.custom_shortcuts.get("Importar", ""))
                self.act_import.setToolTip(
                    f"Importar mapa mental de imagem ({self.custom_shortcuts.get('Importar', '')})")

            if hasattr(self, 'act_export'):
                self.act_export.setShortcut(self.custom_shortcuts.get("Exportar", ""))
            
            self.act_undo.setShortcut(self.custom_shortcuts.get("Desfazer", ""))
            self.act_undo.setToolTip(f"Desfazer ({self.custom_shortcuts.get('Desfazer', '')})")
            
            self.act_redo.setShortcut(self.custom_shortcuts.get("Refazer", ""))
            self.act_redo.setToolTip(f"Refazer ({self.custom_shortcuts.get('Refazer', '')})")
            
            self.act_copy.setShortcut(self.custom_shortcuts.get("Copiar", ""))
            self.act_paste.setShortcut(self.custom_shortcuts.get("Colar", ""))
            
            self.act_add.setShortcut(self.custom_shortcuts.get("Adicionar", ""))
            
            if hasattr(self, 'act_title'):
                self.act_title.setShortcut(self.custom_shortcuts.get("Título", ""))
            
            if hasattr(self, 'act_lines'):
                self.act_lines.setShortcut(self.custom_shortcuts.get("Linhas", ""))
            
            self.act_connect.setShortcut(self.custom_shortcuts.get("Conectar", ""))
            self.act_delete.setShortcut(self.custom_shortcuts.get("Excluir", ""))
            
            if hasattr(self, 'act_font'):
                self.act_font.setShortcut(self.custom_shortcuts.get("Fonte", ""))
            
            if hasattr(self, 'act_colors'):
                self.act_colors.setShortcut(self.custom_shortcuts.get("Cores", ""))
            
            if hasattr(self, 'act_align'):
                self.act_align.setShortcut(self.custom_shortcuts.get("Alinhar", ""))
            
            if hasattr(self, 'act_themes'):
                self.act_themes.setShortcut(self.custom_shortcuts.get("Temas", ""))
            
            self.act_search.setShortcut(self.custom_shortcuts.get("Procurar", ""))
            
            if hasattr(self, 'act_hide'):
                self.act_hide.setShortcut(self.custom_shortcuts.get("Ocultar", ""))
        
        def clear_selected_shortcut():
            row = table.currentRow()
            if row < 0:
                return
            name = all_buttons[row]
            shortcut_edits[name].setText("")
        
        clear_btn = QPushButton("Limpar")
        clear_btn.clicked.connect(clear_selected_shortcut)
        
        save_btn = QPushButton("Salvar")
        save_btn.clicked.connect(apply_shortcuts)
        
        close_btn = QPushButton("Fechar")
        close_btn.clicked.connect(dialog.accept)
        
        btn_layout.addWidget(clear_btn)
        btn_layout.addWidget(save_btn)
        btn_layout.addWidget(close_btn)
        layout.addLayout(btn_layout)
        
        self._show_non_modal(dialog)

    def print_map(self):
        if not self.scene.items():
            return
        rect = self.scene.itemsBoundingRect().adjusted(-30, -30, 30, 30)
        if rect.width() <= 0 or rect.height() <= 0:
            return
        dlg = PrintOptionsDialog(self)

        def _options_accepted():
            opts = dlg.get_options()
            scale_factor = 1.0 + (opts['increase_percent'] / 100.0)
            if scale_factor <= 0.01:
                scale_factor = 0.01
            nat_w, nat_h = rect.width(), rect.height()
            big_w = max(1, int(nat_w * scale_factor))
            big_h = max(1, int(nat_h * scale_factor))
            big_img = QImage(big_w, big_h, QImage.Format_ARGB32)
            big_img.fill(Qt.transparent)
            pimg = QPainter(big_img)
            pimg.setRenderHint(QPainter.Antialiasing)
            pimg.setRenderHint(QPainter.TextAntialiasing)
            pimg.setRenderHint(QPainter.SmoothPixmapTransform)
            pimg.scale(scale_factor, scale_factor)
            pimg.translate(-rect.left(), -rect.top())
            self.scene.render(pimg, QRectF(0, 0, big_w, big_h), rect, Qt.IgnoreAspectRatio)
            pimg.end()

            printer = QPrinter(QPrinter.HighResolution)
            margin_cm = float(opts.get('margin_cm', 1.0))
            try:
                from PySide6.QtGui import QPageLayout, QMarginsF
                layoutp = printer.pageLayout()
                layoutp.setUnits(QPageLayout.Centimeter)
                layoutp.setMargins(QMarginsF(margin_cm, margin_cm, margin_cm, margin_cm))
                printer.setPageLayout(layoutp)
            except Exception:
                pass

            print_dlg = QPrintDialog(printer, self)

            def _print_accepted():
                preview = QPrintPreviewDialog(printer, self)
                def paint_preview(prn):
                    try:
                        from PySide6.QtGui import QPageLayout, QMarginsF
                        layoutp = prn.pageLayout()
                        layoutp.setUnits(QPageLayout.Centimeter)
                        layoutp.setMargins(QMarginsF(margin_cm, margin_cm, margin_cm, margin_cm))
                        prn.setPageLayout(layoutp)
                    except Exception:
                        pass
                    painter = QPainter(prn)
                    painter.setRenderHint(QPainter.Antialiasing)
                    painter.setRenderHint(QPainter.SmoothPixmapTransform)
                    try:
                        page_rect_px = prn.pageLayout().paintRectPixels(prn.resolution())
                    except Exception:
                        page_rect_px = prn.pageRect(QPrinter.DevicePixel)
                    tile_w = float(page_rect_px.width())
                    tile_h = float(page_rect_px.height())
                    if tile_w <= 0 or tile_h <= 0:
                        painter.end()
                        return
                    if not opts['divide']:
                        img_w, img_h = float(big_w), float(big_h)
                        scale = min(tile_w / img_w, tile_h / img_h) if img_w > 0 and img_h > 0 else 1.0
                        draw_w = img_w * scale
                        draw_h = img_h * scale
                        x = float(page_rect_px.x()) + (tile_w - draw_w) / 2.0
                        y = float(page_rect_px.y()) + (tile_h - draw_h) / 2.0
                        painter.drawImage(QRectF(x, y, draw_w, draw_h), big_img)
                    else:
                        cols = max(1, int((big_w + int(tile_w) - 1) // int(tile_w))) if int(tile_w) > 0 else 1
                        rows = max(1, int((big_h + int(tile_h) - 1) // int(tile_h))) if int(tile_h) > 0 else 1
                        page_idx = 0
                        for r in range(rows):
                            for c in range(cols):
                                if page_idx > 0:
                                    prn.newPage()
                                src_x = c * tile_w
                                src_y = r * tile_h
                                src_w = min(tile_w, float(big_w) - src_x)
                                src_h = min(tile_h, float(big_h) - src_y)
                                if src_w <= 0 or src_h <= 0:
                                    continue
                                src_rect = QRectF(src_x, src_y, src_w, src_h)
                                dst_rect = QRectF(float(page_rect_px.x()), float(page_rect_px.y()), src_w, src_h)
                                painter.drawImage(dst_rect, big_img, src_rect)
                                page_idx += 1
                    painter.end()
                preview.paintRequested.connect(paint_preview)
                self._show_non_modal(preview)

            print_dlg.accepted.connect(_print_accepted)
            self._show_non_modal(print_dlg)

        dlg.accepted.connect(_options_accepted)
        self._show_non_modal(dlg)

    def show_help_dialog(self):
        """Abre diálogo de ajuda com dicas de uso"""
        from PySide6.QtWidgets import QDialog, QVBoxLayout, QLabel, QPushButton, QScrollArea, QWidget
        from PySide6.QtCore import Qt
        
        dialog = QDialog(self)
        dialog.setWindowTitle("Dicas de Uso")
        dialog.setMinimumSize(500, 400)
        
        layout = QVBoxLayout(dialog)
        
        help_text = """
<h2>Bem-vindo ao Amarelo Mind!</h2>

<p>Aqui estão algumas dicas para ajudá-lo a usar o aplicativo:</p>

<h3>📝 Criando seu mapa mental</h3>
<ul>
<li>Clique no botão <b>Novo</b> para criar um novo mapa mental</li>
<li>Clique no botão <b>Adicionar</b> para adicionar novos nós</li>
<li>Clique duas vezes em um nó para editar o texto</li>
</ul>

<h3>🔗 Conectando nós</h3>
<ul>
<li>Selecione dois nós e clique em <b>Conectar</b> para criar uma conexão</li>
<li>Use <b>Personalizar linhas de conexão</b> para mudar o estilo de todas as linhas (vale para todos os arquivos)</li>
<li>As conexões são automáticas e se ajustam quando você move os nós</li>
</ul>

<h3>🎨 Personalizando</h3>
<ul>
<li>Use <b>Fonte</b> para alterar a fonte do texto</li>
<li>Use <b>Cores</b> para alterar as cores dos nós</li>
<li>Redimensione os nós usando as alças nos cantos</li>
</ul>

<h3>🖼️ Mídia</h3>
<ul>
<li>Cole imagens diretamente na cena</li>
<li>Arraste e solte imagens diretamente na cena</li>
<li>Para múltiplas imagens, um slideshow será criado automaticamente</li>
</ul>

<h3>⌨️ Atalhos de teclado</h3>
<ul>
<li>Clique no botão <b>Teclas de atalho</b> para personalizar os atalhos</li>
<li>Os atalhos são salvos automaticamente</li>
</ul>

<h3>💾 Salvando e exportando</h3>
<ul>
<li>Use <b>Salvar</b> para salvar seu trabalho</li>
<li>Use <b>Exportar</b> para exportar como imagem PNG</li>
<li>Use <b>Importar</b> para recuperar um mapa editável a partir de uma imagem PNG exportada</li>
</ul>
"""
        
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QLabel(help_text)
        content.setTextFormat(Qt.RichText)
        content.setWordWrap(True)
        content.setMargin(10)
        scroll.setWidget(content)
        
        layout.addWidget(scroll)
        
        close_btn = QPushButton("Fechar")
        close_btn.clicked.connect(dialog.accept)
        layout.addWidget(close_btn)
        
        self._show_non_modal(dialog)

    def show_about_dialog(self):
        """Abre diálogo sobre o aplicativo"""
        from PySide6.QtWidgets import QDialog, QVBoxLayout, QLabel, QPushButton
        from PySide6.QtCore import Qt
        
        dialog = QDialog(self)
        dialog.setWindowTitle("Sobre o App")
        dialog.setMinimumSize(400, 300)
        
        layout = QVBoxLayout(dialog)
        
        about_text = """
<h2>Amarelo Mind</h2>

<p><b>Versão 1.6.30</b></p>

<p>Um aplicativo de mapa mental moderno e intuitivo.</p>

<p><b>Recursos:</b></p>
<ul>
<li>Crie e edite mapas mentais com facilidade</li>
<li>Adicione imagens</li>
<li>Conecte nós automaticamente</li>
<li>Personalize cores e fontes</li>
<li>Exporte seu trabalho como imagem</li>
<li>Atalhos de teclado personalizáveis</li>
</ul>

<p>© 2026 Amarelo Mind. Todos os direitos reservados.</p>

<p>Desenvolvido por: Roberto Araujo de Moraes Freitas</p>
"""
        
        label = QLabel(about_text)
        label.setTextFormat(Qt.RichText)
        label.setWordWrap(True)
        label.setAlignment(Qt.AlignCenter)
        label.setMargin(20)
        
        layout.addWidget(label)
        
        close_btn = QPushButton("Fechar")
        close_btn.clicked.connect(dialog.accept)
        layout.addWidget(close_btn)
        
        self._show_non_modal(dialog)

    # --------------------------------------------------
    # QUIZ
    # --------------------------------------------------
    def show_quiz_dialog(self):
        """Abre o diálogo de quiz interativo"""
        from PySide6.QtWidgets import (
            QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
            QRadioButton, QButtonGroup, QWidget, QComboBox
        )
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QFont
        
        file_path = self.current_file if self.current_file else None
        has_content = self.quiz_manager.analyze_scene(self.scene, file_path)
        
        if not has_content:
            QMessageBox.information(
                self, "Quiz",
                "Crie conexões entre objetos no mapa mental para gerar perguntas de quiz."
            )
            return
        
        dialog = QDialog(self)
        dialog.setWindowTitle("Quiz - Perguntas sobre o Mapa")
        dialog.setMinimumSize(600, 500)
        
        layout = QVBoxLayout(dialog)
        
        header = QLabel("Perguntas sobre seu Mapa Mental")
        header.setFont(QFont("Arial", 14, QFont.Bold))
        header.setAlignment(Qt.AlignCenter)
        layout.addWidget(header)
        
        consecutive_label = QLabel("Acertos consecutivos: 0")
        consecutive_label.setFont(QFont("Arial", 12))
        consecutive_label.setAlignment(Qt.AlignCenter)
        consecutive_label.setStyleSheet("color: #0078d4; font-weight: bold;")
        layout.addWidget(consecutive_label)
        
        layout.addWidget(QLabel("<hr>"))
        
        question_label = QLabel("")
        question_label.setFont(QFont("Arial", 11))
        question_label.setWordWrap(True)
        layout.addWidget(question_label)
        
        button_group = QButtonGroup(dialog)
        option_widget = QWidget()
        option_layout = QVBoxLayout(option_widget)
        
        def load_question():
            q = self.quiz_manager.get_next_question()
            if not q:
                question_label.setText("Não há perguntas disponíveis.")
                return False
            
            question_label.setText(f"<b>Pergunta:</b> {q.question}")
            
            for i in option_layout.children():
                if isinstance(i, QWidget):
                    i.deleteLater()
            
            for alt in q.alternatives:
                rb = QRadioButton(alt)
                option_layout.addWidget(rb)
                button_group.addButton(rb)
            
            return True
        
        layout.addWidget(option_widget)
        
        feedback_label = QLabel("")
        feedback_label.setWordWrap(True)
        feedback_label.setStyleSheet("padding: 10px; border-radius: 5px;")
        layout.addWidget(feedback_label)
        
        correction_label = QLabel("")
        correction_label.setWordWrap(True)
        correction_label.setStyleSheet("padding: 10px; background-color: #fff3cd; border-radius: 5px;")
        correction_label.setVisible(False)
        layout.addWidget(correction_label)
        
        def submit_answer():
            selected = button_group.checkedButton()
            if not selected:
                return
            
            selected_text = selected.text()
            result = self.quiz_manager.answer_question(
                self.quiz_manager.state.questions[0].id if self.quiz_manager.state.questions else "",
                selected_text
            )
            
            consecutive = self.quiz_manager.get_consecutive_count()
            consecutive_label.setText(f"Acertos consecutivos: {consecutive}")
            
            if result.get("correct"):
                feedback_label.setText(f"✓ Correto! Muito bem!")
                feedback_label.setStyleSheet("color: green; padding: 10px; font-weight: bold;")
                consecutive_label.setStyleSheet("color: green; font-weight: bold;")
            else:
                feedback_label.setText(f"✗ Errado. A resposta correta é: {result.get('correct_answer', 'N/A')}")
                feedback_label.setStyleSheet("color: red; padding: 10px; font-weight: bold;")
                consecutive_label.setStyleSheet("color: red; font-weight: bold;")
                
                correction_label.setText(
                    f"<b>Explicação:</b> {result.get('explanation', '')}"
                )
                correction_label.setVisible(True)
                
                current_q = self.quiz_manager.state.questions[0] if self.quiz_manager.state.questions else None
                if current_q:
                    correction_layout = QHBoxLayout()
                    correction_layout.addWidget(QLabel("Corrigir resposta:"))
                    correction_combo = QComboBox()
                    for alt in current_q.alternatives:
                        correction_combo.addItem(alt)
                    correction_combo.setCurrentText(result.get('correct_answer', ''))
                    correction_layout.addWidget(correction_combo)
                    
                    def save_correction():
                        new_answer = correction_combo.currentText()
                        self.quiz_manager.correct_answer(current_q.id, new_answer)
                        correction_label.setText(f"Resposta corrigida para: {new_answer}")
                    
                    correct_btn = QPushButton("Salvar Correção")
                    correct_btn.clicked.connect(save_correction)
                    correction_layout.addWidget(correct_btn)
                    correction_layout.addStretch()
                    correction_label.layout() if correction_label.layout() else None
            
            next_btn.setEnabled(True)
        
        def next_question():
            feedback_label.setText("")
            correction_label.setVisible(False)
            correction_label.setText("")
            next_btn.setEnabled(False)
            button_group.setExclusive(False)
            for btn in button_group.buttons():
                btn.setChecked(False)
                btn.setEnabled(True)
            button_group.setExclusive(True)
            load_question()
        
        next_btn = QPushButton("Próxima Pergunta")
        next_btn.setEnabled(False)
        next_btn.clicked.connect(next_question)
        layout.addWidget(next_btn)
        
        submit_btn = QPushButton("Responder")
        submit_btn.clicked.connect(submit_answer)
        layout.addWidget(submit_btn)
        
        close_btn = QPushButton("Fechar")
        close_btn.clicked.connect(dialog.accept)
        layout.addWidget(close_btn)
        
        self._show_non_modal(dialog)


  # ======================================================
  # MAIN
  # ======================================================
  # MAIN
  # ======================================================
if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # Estilo global e configuração
    app.setStyle("Fusion")
    
    app.setApplicationName("AmareloMind")
    app.setApplicationDisplayName("Amarelo Mind")
    
    # Registrar ícone para arquivos .amind (Windows only)
    try:
        from register_icon import register_icon
        register_icon()
    except Exception as e:
        print(f"Aviso: Não foi possível registrar ícone .amind: {e}")
    
    window = AmareloMainWindow()
    window.showMaximized()
    
    sys.exit(app.exec())
