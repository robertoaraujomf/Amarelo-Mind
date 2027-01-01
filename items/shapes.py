from PySide6.QtWidgets import (
    QGraphicsRectItem, QGraphicsTextItem, QApplication, QGraphicsDropShadowEffect,
    QGraphicsItem, QGraphicsProxyWidget
)
from PySide6.QtCore import Qt, QRectF, QPointF, QObject, Signal
from PySide6.QtGui import (
    QColor, QBrush, QLinearGradient, QFont, QPen, QPainter, QPainterPath,
    QTextCursor, QTextCharFormat, QTextOption, QKeySequence
)
from .node_styles import NODE_COLORS, NODE_STATE

MIN_W, MIN_H = 80, 50


def _update_node_connections(node, preview=False):
    """Atualiza (ou pré-visualiza) as conexões ligadas a um objeto."""
    scene = node.scene() if hasattr(node, "scene") else None
    if scene is None:
        return
    try:
        from core.connection import SmartConnection
        for item in scene.items():
            if isinstance(item, SmartConnection) and (
                    item.source is node or item.target is node):
                item.prepareGeometryChange()
                if preview and hasattr(item, "update_preview_path"):
                    item.update_preview_path()
                else:
                    item.update_path()
    except Exception:
        pass


class SelectionAwareTextItem(QGraphicsTextItem):
    """QGraphicsTextItem que emite sinais quando há seleção de texto"""
    selectionChanged = Signal(bool)  # True se há seleção, False caso contrário
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._last_has_selection = False
        self._sanitizing_highlight = False
        self._search_highlight = ""
        # Conectar ao documento para detectar mudanças
        self.document().contentsChanged.connect(self._check_selection)
        self.document().contentsChanged.connect(self._clear_text_highlight)

    def set_search_highlight(self, text):
        """Define o termo realçado temporariamente (busca); vazio limpa o realce."""
        text = text or ""
        if text == self._search_highlight:
            return
        self._search_highlight = text
        self.update()

    def _search_highlight_rects(self):
        query = self._search_highlight
        if not query:
            return []
        doc = self.document()
        rects = []
        pos = 0
        while True:
            found = doc.find(query, pos)
            if found.isNull():
                break
            start = found.selectionStart()
            end = found.selectionEnd()
            if end <= start:
                break
            rects.extend(self._text_range_rects(doc, start, end))
            pos = end
        return rects

    def _text_range_rects(self, doc, start, end):
        rects = []
        block = doc.findBlock(start)
        doc_layout = doc.documentLayout()
        while block.isValid() and block.position() < end:
            block_pos = block.position()
            block_end = block_pos + max(0, block.length() - 1)
            seg_start = max(start, block_pos)
            seg_end = min(end, block_end)
            if seg_start < seg_end:
                layout = block.layout()
                if layout is not None:
                    block_rect = doc_layout.blockBoundingRect(block)
                    for i in range(layout.lineCount()):
                        line = layout.lineAt(i)
                        line_start = block_pos + line.textStart()
                        line_end = line_start + line.textLength()
                        s = max(seg_start, line_start)
                        e = min(seg_end, line_end)
                        if s < e:
                            # QTextLine.cursorToX espera posição relativa ao bloco.
                            x1, _ = line.cursorToX(s - block_pos)
                            x2, _ = line.cursorToX(e - block_pos)
                            if x2 < x1:
                                x1, x2 = x2, x1
                            if x2 - x1 > 0.5:
                                y = block_rect.top() + line.y()
                                rects.append(QRectF(
                                    block_rect.left() + x1,
                                    y + 1.0,
                                    x2 - x1,
                                    max(1.0, line.height() - 2.0)
                                ))
            block = block.next()
        return rects

    def paint(self, painter, option, widget=None):
        if self._search_highlight:
            rects = self._search_highlight_rects()
            if rects:
                painter.save()
                painter.setRenderHint(QPainter.Antialiasing, True)
                painter.setBrush(QColor(255, 110, 0, 115))
                painter.setPen(QPen(QColor(255, 145, 0, 235), 1.0))
                for rect in rects:
                    painter.drawRoundedRect(rect, 2.0, 2.0)
                painter.restore()
        super().paint(painter, option, widget)
    
    def _check_selection(self):
        """Verifica se há seleção e emite sinal se mudou"""
        has_sel = self.textCursor().hasSelection()
        if has_sel != self._last_has_selection:
            self._last_has_selection = has_sel
            self.selectionChanged.emit(has_sel)
    
    def _clear_text_highlight(self):
        """Mantém o realce (fundo) do texto sempre transparente.

        Conteúdos vindos da área de transferência (rich text/HTML) podem
        carregar cor de realce. Removemos apenas o fundo dos trechos que o
        possuem, preservando fonte e cor do texto.
        """
        if self._sanitizing_highlight:
            return
        self._sanitizing_highlight = True
        try:
            doc = self.document()
            ranges = []
            block = doc.begin()
            while block.isValid():
                it = block.begin()
                while not it.atEnd():
                    frag = it.fragment()
                    if frag.isValid():
                        fmt = frag.charFormat()
                        bg = fmt.background()
                        if bg.style() != Qt.NoBrush and bg.color().alpha() != 0:
                            clean = QTextCharFormat(fmt)
                            clean.clearBackground()
                            ranges.append((frag.position(), frag.length(), clean))
                    it += 1
                block = block.next()

            for pos, length, clean in ranges:
                cursor = QTextCursor(doc)
                cursor.setPosition(pos)
                cursor.setPosition(pos + length, QTextCursor.KeepAnchor)
                cursor.setCharFormat(clean)
        finally:
            self._sanitizing_highlight = False

    def _paste_plain_text(self):
        """Cola somente o texto simples, sem trazer realce do clipboard."""
        clipboard = QApplication.clipboard()
        text = clipboard.text() if clipboard else ""
        if not text:
            return
        cursor = self.textCursor()
        fmt = QTextCharFormat(cursor.charFormat())
        fmt.clearBackground()
        cursor.insertText(text, fmt)
        self.setTextCursor(cursor)
        self._clear_text_highlight()

    def mouseMoveEvent(self, event):
        """Detecta movimentos de mouse para seleção de texto"""
        super().mouseMoveEvent(event)
        self._check_selection()
    
    def mouseReleaseEvent(self, event):
        """Detecta liberação do mouse após seleção"""
        super().mouseReleaseEvent(event)
        self._check_selection()
    
    def keyReleaseEvent(self, event):
        """Detecta liberação de tecla para seleção com teclado"""
        super().keyReleaseEvent(event)
        self._check_selection()
    
    def _main_undo_stack(self):
        """Retorna o QUndoStack da janela principal que contém este item."""
        scene = self.scene()
        if scene is None:
            return None
        for view in scene.views():
            stack = getattr(view, "undo_stack", None)
            if stack is not None:
                return stack
        return None

    @staticmethod
    def _matches_key_sequence(event, seq_text):
        if not seq_text:
            return False
        seq = QKeySequence(seq_text)
        for i in range(seq.count()):
            if event.keyCombination() == seq[i]:
                return True
        return False

    def keyPressEvent(self, event):
        """Trata eventos de teclado especiais como TAB"""
        # Desfazer/refazer do texto precisa passar pelo QUndoStack global
        # (botões da barra), em vez do histórico interno do QTextDocument.
        stack = self._main_undo_stack()
        if stack is not None:
            view = self.scene().views()[0] if self.scene().views() else None
            window = getattr(view, "main_window", None)
            shortcuts = getattr(window, "custom_shortcuts", {}) or {}
            undo_seq = shortcuts.get("Desfazer")
            redo_seq = shortcuts.get("Refazer")
            is_undo = event.matches(QKeySequence.StandardKey.Undo) or \
                self._matches_key_sequence(event, undo_seq)
            is_redo = event.matches(QKeySequence.StandardKey.Redo) or \
                self._matches_key_sequence(event, redo_seq)
            if is_undo and not is_redo:
                if stack.canUndo():
                    stack.undo()
                event.accept()
                return
            if is_redo:
                if stack.canRedo():
                    stack.redo()
                event.accept()
                return
        if event.matches(QKeySequence.StandardKey.Paste) or (
                event.key() == Qt.Key_Insert and
                event.modifiers() & Qt.ShiftModifier):
            self._paste_plain_text()
            event.accept()
            return
        if event.key() == Qt.Key_Tab:
            # Insere tabulação literal sem afetar o tamanho indevidamente
            cursor = self.textCursor()
            cursor.insertText("\t")
            event.accept()
            return
        elif event.key() == Qt.Key_Backtab:
            # Shift+TAB: remove tabulação ou espaços anteriores
            cursor = self.textCursor()
            block = cursor.block()
            text = block.text()
            pos = cursor.position() - block.position()
            
            # Remove tabulação ou espaços no início da linha atual
            if pos > 0:
                if text.startswith("\t") and pos > 0:
                    # Remove uma tabulação
                    cursor.movePosition(QTextCursor.StartOfBlock)
                    cursor.movePosition(QTextCursor.Right, QTextCursor.KeepAnchor, 1)
                    cursor.removeSelectedText()
                elif text.startswith("  "):
                    # Remove até 2 espaços
                    cursor.movePosition(QTextCursor.StartOfBlock)
                    spaces_to_remove = min(2, pos)
                    cursor.movePosition(QTextCursor.Right, QTextCursor.KeepAnchor, spaces_to_remove)
                    cursor.removeSelectedText()
            event.accept()
            return
        
        super().keyPressEvent(event)
    
class Handle(QGraphicsRectItem):
    """Handle de canto para redimensionamento manual"""
    def __init__(self, parent_node, corner):
        super().__init__(-7, -7, 14, 14, parent_node)
        self.parent_node = parent_node
        self.corner = corner  # 'tl', 'tr', 'bl', 'br'
        self.setBrush(QColor("#f2f71d"))
        self.setPen(QPen(QColor("#1a1a1a"), 1))
        self.setZValue(100)
        self.setCursor(Qt.SizeFDiagCursor if corner in ('tl', 'br') else Qt.SizeBDiagCursor)
        # Handle NÃO é selecionável nem movável
        self.setFlag(QGraphicsItem.ItemIsSelectable, False)
        self.setFlag(QGraphicsItem.ItemIsMovable, False)
        # Aceita TODOS os botões do mouse
        self.setAcceptedMouseButtons(Qt.LeftButton | Qt.RightButton | Qt.MiddleButton)
        self._is_resizing = False

    def mousePressEvent(self, event):
        # Inicia redimensionamento; evita recalcular rotas a cada pixel.
        self._is_resizing = True
        self.parent_node._suppress_connection_updates = True
        event.accept()

    def mouseMoveEvent(self, event):
        # Redimensiona durante o movimento do mouse
        if self._is_resizing:
            try:
                self.parent_node.resize_from_corner(
                    self.corner, event.scenePos(), preview=True)
            except TypeError:
                self.parent_node.resize_from_corner(
                    self.corner, event.scenePos())
                _update_node_connections(self.parent_node, preview=True)
        event.accept()

    def mouseReleaseEvent(self, event):
        # Finaliza o redimensionamento e recalcula o trajeto definitivo uma vez
        was_resizing = self._is_resizing
        self._is_resizing = False
        self.parent_node._suppress_connection_updates = False
        if was_resizing:
            if hasattr(self.parent_node, "_update_connections"):
                self.parent_node._update_connections()
            else:
                _update_node_connections(self.parent_node)
        event.accept()
class StyledNode(QGraphicsRectItem):
    def __init__(self, x, y, w=200, h=100, node_type="Normal", brush=None):
        super().__init__(0, 0, w, h)

        self._suppress_connection_updates = False
        self.setPos(x, y)
        self.setFlags(
            QGraphicsRectItem.ItemIsMovable |
            QGraphicsRectItem.ItemIsSelectable |
            QGraphicsRectItem.ItemSendsGeometryChanges
        )
        self.setFlag(QGraphicsItem.ItemClipsChildrenToShape, True)

        self.node_type = node_type
        self.custom_color = None  # Stores custom background color hex if set
        self.has_shadow = True
        self._is_title = False
        self.width = w
        self.height = h

        if brush is not None:
            self.setBrush(brush)
        else:
            grad = QLinearGradient(0, 0, 0, h)
            grad.setColorAt(0, QColor("#ffff00"))
            grad.setColorAt(1, QColor("#e8e813"))
            self.setBrush(QBrush(grad))
        self.setPen(QPen(Qt.NoPen))

        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(10)
        shadow.setOffset(6, 6)
        shadow.setColor(QColor(0, 0, 0, 100))
        self.setGraphicsEffect(shadow)

        self.text = SelectionAwareTextItem(self)
        self.text.setTextWidth(w - 20)
        self.text.setPos(10, 10)
        if node_type in ["Preto", "Azul", "Refutar"]:
            self.text.setDefaultTextColor(Qt.white)
        else:
            self.text.setDefaultTextColor(Qt.black)
        self.text.setFont(QFont("Segoe UI", 11))
        self.text.setTextInteractionFlags(Qt.TextEditorInteraction)
        
        # Configurar alinhamento justificado
        text_option = QTextOption()
        text_option.setAlignment(Qt.AlignJustify)
        self.text.document().setDefaultTextOption(text_option)

        self.text.document().contentsChanged.connect(self._adjust_rect_to_text)
        self._center_text_vertical()

        # Media proxy/widget (inicialmente nenhum)
        self._media_proxy = None
        self._media_widget = None
        self._embedded_image = None

        self.handles = {}
        for corner in ('tl', 'tr', 'bl', 'br'):
            self.handles[corner] = Handle(self, corner)
        self._update_handle_positions()
        self._set_handles_visible(False)

    def _center_text_vertical(self):
        """Centraliza o texto verticalmente no objeto"""
        r = self.rect()
        
        # Salvar cursor para preservar posição/seleção durante adjustSize
        saved_cursor = self.text.textCursor()
        
        # Salvar a largura atual do texto
        current_text_width = self.text.textWidth()
        
        # Forçar atualização do layout do texto (altura)
        self.text.adjustSize()
        
        # Se tinhamos uma largura definida, restaurá-la
        if current_text_width > 0:
            self.text.setTextWidth(current_text_width)
        
        # Restaurar cursor
        self.text.setTextCursor(saved_cursor)
        
        # Obter dimensões reais do texto
        text_rect = self.text.boundingRect()
        th = text_rect.height()
        tw = text_rect.width()
        
        if self._is_title:
            # Centralizar texto no círculo
            cx = r.width() / 2
            cy = r.height() / 2
            x = cx - tw / 2
            y = cy - th / 2
        else:
            # Calcular posição Y para centralizar verticalmente
            y = (r.height() - th) / 2
            
            # Manter X em 10 (margem esquerda)
            x = 10
        
        # Garantir que não fique negativo
        x = max(5, x)
        y = max(5, y)
        
        # Aplicar posição
        self.text.setPos(x, y)
        
        # Forçar atualização visual
        self.text.update()

    def _adjust_rect_to_text(self):
        if self._is_title:
            self._center_text_vertical()
            return
        doc = self.text.document()
        if not doc.isEmpty():
            self.prepareGeometryChange()
            
            # Temporariamente remover a largura fixa para calcular o tamanho real do texto
            old_text_width = self.text.textWidth()
            self.text.setTextWidth(-1)  # -1 = sem limite de largura
            
            # Forçar atualização do layout
            doc.adjustSize()
            ideal = doc.size()
            
            # Restaurar a largura do texto
            self.text.setTextWidth(old_text_width)
            
            r = self.rect()
            # Calcular nova largura baseada no conteúdo real (sem wrapping forçado)
            new_w = max(MIN_W, ideal.width() + 30)
            new_h = max(MIN_H, ideal.height() + 30)
            
            if new_w != r.width() or new_h != r.height():
                super().setRect(0, 0, new_w, new_h)
                self.text.setTextWidth(max(20, new_w - 20))
                self._center_text_vertical()
                self._update_handle_positions()
                self._update_media_proxy_geometry()
                self.width = new_w
                self.height = new_h

    def _update_handle_positions(self):
        r = self.rect()
        w, h = r.width(), r.height()
        self.handles['tl'].setPos(0, 0)
        self.handles['tr'].setPos(w, 0)
        self.handles['bl'].setPos(0, h)
        self.handles['br'].setPos(w, h)
        # Atualiza posição/size do proxy de mídia se existir
        self._update_media_proxy_geometry()

    def _set_handles_visible(self, visible):
        for h in self.handles.values():
            h.setVisible(visible)

    def shape(self):
        if self._is_title:
            path = QPainterPath()
            path.addEllipse(self.rect())
            return path
        return super().shape()

    def resize_from_corner(self, corner, scene_pos, preview=False):
        if self._is_title:
            return
        self.prepareGeometryChange()
        local = self.mapFromScene(scene_pos)
        r = self.rect()
        px, py = self.pos().x(), self.pos().y()
        w, h = r.width(), r.height()

        if corner == 'tl':
            # Handle 1: redimensiona à esquerda e para cima
            new_w = max(MIN_W, (px + w) - (px + local.x()))
            new_h = max(MIN_H, (py + h) - (py + local.y()))
            self.setPos(px + w - new_w, py + h - new_h)
            super().setRect(0, 0, new_w, new_h)
        elif corner == 'tr':
            # Handle 2: redimensiona à direita e para cima
            new_w = max(MIN_W, local.x())
            new_h = max(MIN_H, (py + h) - (py + local.y()))
            self.setPos(px, py + h - new_h)
            super().setRect(0, 0, new_w, new_h)
        elif corner == 'bl':
            # Handle 3: redimensiona à esquerda e para baixo
            new_w = max(MIN_W, (px + w) - (px + local.x()))
            new_h = max(MIN_H, local.y())
            self.setPos(px + w - new_w, py)
            super().setRect(0, 0, new_w, new_h)
        else:  # br
            # Handle 4: redimensiona à direita e para baixo
            new_w = max(MIN_W, local.x())
            new_h = max(MIN_H, local.y())
            super().setRect(0, 0, new_w, new_h)

        # Atualizar largura do texto para acompanhar o redimensionamento
        new_text_width = max(20, self.rect().width() - 20)
        
        # Centralizar verticalmente primeiro (vai ajustar o tamanho ao conteúdo)
        self._center_text_vertical()
        
        # Depois definir a largura do texto para preencher o objeto
        self.text.setTextWidth(new_text_width)
        self.text.document().setTextWidth(new_text_width)
        
        self._update_handle_positions()
        self._update_media_proxy_geometry()
        self.width = self.rect().width()
        self.height = self.rect().height()
        self._update_connections(preview=preview)

    def _update_connections(self, preview=False):
        """Atualiza todas as conexões ligadas a este nó (origem ou destino)."""
        if not self.scene():
            return
        if self._suppress_connection_updates and not preview:
            return
        try:
            from core.connection import SmartConnection
            for item in self.scene().items():
                if isinstance(item, SmartConnection) and (item.source == self or item.target == self):
                    item.prepareGeometryChange()
                    if preview and hasattr(item, "update_preview_path"):
                        item.update_preview_path()
                    else:
                        item.update_path()
        except Exception:
            pass

    def itemChange(self, change, value):
        if change == QGraphicsItem.ItemSelectedChange:
            self._set_handles_visible(bool(value))
            # Quando selecionado, tornar o texto editável mas NÃO dar foco automaticamente
            if value:
                self.text.setTextInteractionFlags(Qt.TextEditorInteraction)
                # Limpar qualquer seleção de texto para não aparecer selecionado
                cursor = self.text.textCursor()
                cursor.clearSelection()
                self.text.setTextCursor(cursor)
            else:
                # Quando desselecionado, remover edição e garantir que não está selecionado
                self.text.setTextInteractionFlags(Qt.NoTextInteraction)
                self.text.clearFocus()
        if change == QGraphicsRectItem.ItemPositionChange:
            main = QApplication.activeWindow()
            if hasattr(main, "alinhar_ativo") and main.alinhar_ativo:
                pos = value
        if change == QGraphicsItem.ItemPositionHasChanged:
            # Atualizar TODAS as conexões onde este nó é origem ou destino
            self._update_connections()
        return super().itemChange(change, value)

    def paint(self, painter, option, widget=None):
        """Renderiza o nó com a imagem incorporada se houver"""
        # Garantir que o texto esteja centralizado antes de desenhar
        self._center_text_vertical()
        
        if self._is_title:
            painter.setRenderHint(QPainter.Antialiasing)
            painter.setBrush(self.brush())
            painter.setPen(QPen(Qt.NoPen))
            painter.drawEllipse(self.rect())
            if self.isSelected():
                painter.setPen(QPen(QColor("#00ff88"), 2, Qt.DashLine))
                painter.setBrush(Qt.NoBrush)
                painter.drawEllipse(self.rect().adjusted(2, 2, -2, -2))
        else:
            # Renderizar o background e border do nó
            super().paint(painter, option, widget)

        # Se há uma imagem incorporada, renderizá-la
        if self._embedded_image:
            r = self.rect()
            # Posicionar a imagem abaixo do texto
            img_y = 40
            img_x = 5
            
            # Escalar a imagem para caber no nó
            max_w = r.width() - 10
            max_h = r.height() - img_y - 5
            
            scaled = self._embedded_image.scaled(
                int(max_w), int(max_h),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )
            
            # Desenhar a imagem
            painter.drawPixmap(int(img_x), int(img_y), scaled)

    # -------------------------------
    def remove_media_player(self):
        if self._media_proxy:
            try:
                self.scene().removeItem(self._media_proxy)
            except Exception:
                pass
            self._media_proxy = None
            self._media_widget = None
        self._embedded_image = None

    def _update_media_proxy_geometry(self):
        """Posiciona e redimensiona o proxy de mídia dentro do nó."""
        if not self._media_proxy:
            return

        r = self.rect()
        pw = max(100, int(r.width()) - 10)
        ph = 140
        x = 5
        text_area_height = max(60, r.height() - 160)
        y = text_area_height
        self._media_proxy.setPos(x, y)
        self._media_proxy.widget().setFixedWidth(pw)
        self._media_proxy.widget().setFixedHeight(ph)

    # -------------------------------
    # CORES E ESTILOS
    # -------------------------------
    def update_color(self):
        # Uma cor personalizada tem prioridade sobre o estilo predefinido,
        # inclusive quando o objeto vira título ou deixa de ser título.
        if self.custom_color:
            color = QColor(self.custom_color)
            grad = QLinearGradient(0, 0, 0, max(1.0, self.rect().height()))
            grad.setColorAt(0, color.lighter(115))
            grad.setColorAt(1, color.darker(110))
            self.setBrush(QBrush(grad))
            return
        if self.node_type in NODE_COLORS:
            colors = NODE_COLORS[self.node_type]
            grad = QLinearGradient(0, 0, 0, self.rect().height())
            grad.setColorAt(0, QColor(colors["light"]))
            grad.setColorAt(1, QColor(colors["dark"]))
            self.setBrush(QBrush(grad))

    def set_node_type(self, node_type):
        self.node_type = node_type
        self.custom_color = None
        self.update_color()
        if node_type in ["Preto", "Azul", "Refutar"]:
            self.text.setDefaultTextColor(Qt.white)
        else:
            self.text.setDefaultTextColor(Qt.black)

    def toggle_shadow(self):
        if self.has_shadow:
            self.setGraphicsEffect(None)
            self.has_shadow = False
        else:
            shadow = QGraphicsDropShadowEffect()
            shadow.setBlurRadius(10)
            shadow.setOffset(6, 6)  # Mesmo offset do padrão
            shadow.setColor(QColor(0, 0, 0, 100))
            self.setGraphicsEffect(shadow)
            self.has_shadow = True

    # -------------------------------
    # TEXTO
    # -------------------------------
    def get_text(self):
        return self.text.toPlainText()

    def set_text(self, txt):
        self.text.setPlainText(txt)

    def set_font(self, font):
        self.text.setFont(font)

    def set_background(self, color):
        self.custom_color = color.name()
        self.update_color()

    # -------------------------------
    # TÍTULO
    # -------------------------------
    def set_is_title(self, is_title):
        """Transforma o nó em título ou remove o título."""
        if bool(is_title) == self._is_title:
            return
        if is_title:
            self._apply_title_state()
        else:
            self._remove_title_state()

    def _apply_title_state(self):
        self._is_title = True
        self._original_rect = self.rect()
        self._original_font_size = self.text.font().pointSize()

        # Aplicar fonte de título primeiro para medir o texto corretamente
        font = self.text.font()
        font.setPointSize(self._original_font_size * 3)
        font.setBold(True)
        self.text.setFont(font)

        # Centralizar o texto (horizontal e verticalmente) no círculo
        text_option = QTextOption()
        text_option.setAlignment(Qt.AlignCenter)
        self.text.document().setDefaultTextOption(text_option)

        self._fit_title_rect()
        self.update_color()
        self.update()

    def _fit_title_rect(self):
        """Ajusta o círculo do título ao tamanho atual do texto."""
        if not self._is_title:
            return
        orig = getattr(self, '_original_rect', self.rect())
        size = max(orig.width(), orig.height(), 80)

        for _ in range(20):
            inscribed = size / 1.414
            tw = max(20, inscribed - 20)
            self.text.setTextWidth(tw)
            text_size = self.text.document().size()

            if text_size.width() <= inscribed - 10 and text_size.height() <= inscribed - 10:
                break

            size = max(
                (text_size.width() + 20) * 1.42,
                (text_size.height() + 20) * 1.42,
                size * 1.15
            )

        self.prepareGeometryChange()
        self.setRect(QRectF(0, 0, size, size))

        # Garantir largura do texto conforme tamanho final
        inscribed = size / 1.414
        self.text.setTextWidth(max(20, inscribed - 20))
        self._center_text_vertical()
        self._update_handle_positions()

    def _remove_title_state(self):
        self._is_title = False
        self.prepareGeometryChange()

        if not hasattr(self, '_original_rect'):
            self._original_rect = self.rect()
        self.setRect(self._original_rect)

        if hasattr(self, '_original_font_size'):
            font = self.text.font()
            font.setPointSize(self._original_font_size)
            font.setBold(False)
            self.text.setFont(font)

        # Restaurar alinhamento justificado padrão dos nós comuns
        text_option = QTextOption()
        text_option.setAlignment(Qt.AlignJustify)
        self.text.document().setDefaultTextOption(text_option)

        self.text.setTextWidth(max(20, self._original_rect.width() - 20))
        self._center_text_vertical()
        self.update_color()

    def refresh_after_font_change(self):
        """Recalcula o layout do nó após alteração de fonte/formatação."""
        if self._is_title:
            self._fit_title_rect()
        else:
            self._adjust_rect_to_text()
            self._center_text_vertical()
        self.update()

    def clone_without_content(self):
        r = self.rect()
        clone = StyledNode(self.x() + 30, self.y() + 30, int(r.width()), int(r.height()),
                          self.node_type, brush=self.brush())
        clone.custom_color = self.custom_color
        if self.graphicsEffect():
            sh = QGraphicsDropShadowEffect()
            sh.setBlurRadius(10)
            sh.setOffset(6, 6)  # Mesmo offset do padrão
            sh.setColor(QColor(0, 0, 0, 100))
            clone.setGraphicsEffect(sh)
            clone.has_shadow = True
        return clone
