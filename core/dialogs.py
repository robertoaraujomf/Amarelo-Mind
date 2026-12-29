from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                               QComboBox, QSpinBox, QPushButton, QGroupBox,
                               QGridLayout, QWidget, QLineEdit, QSlider, QCheckBox,
                               QDialogButtonBox, QRadioButton, QButtonGroup)
from PySide6.QtGui import QFont, QColor, QTextCharFormat, QFontDatabase
from PySide6.QtCore import Qt, Signal


def _show_non_modal_dialog(dialog):
    """Exibe um diálogo sem bloquear a janela principal."""
    dialog.setModal(False)
    dialog.setWindowModality(Qt.NonModal)
    dialog.setAttribute(Qt.WA_DeleteOnClose, True)
    dialog.show()
    dialog.raise_()
    dialog.activateWindow()
    return dialog


class FontStyleDialog(QDialog):
    def __init__(self, current_font=None, parent=None, current_format=None):
        super().__init__(parent)
        self.setWindowTitle("Estilo da Fonte")
        self.setMinimumWidth(500)
        self.current_font = current_font or QFont()
        self.current_format = current_format
        self.selected_format = QTextCharFormat()
        self._setup_ui()
        self._load_current_format()
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        
        font_family_group = QGroupBox("Família da Fonte")
        font_family_layout = QVBoxLayout()
        
        self.font_family_combo = QComboBox()
        self.font_family_combo.setEditable(True)
        self.font_family_combo.setMinimumWidth(300)
        
        families = QFontDatabase.families()
        self.font_family_combo.addItems(families)

        # Inicializar a família com base no formato selecionado (se houver),
        # para que a formatação da fonte reflita o texto selecionado pelo usuário
        initial_family = self.current_font.family()
        if self.current_format is not None:
            try:
                cf = self.current_format.font()
                if cf.family():
                    initial_family = cf.family()
            except Exception:
                pass
        # Se a família atual não estiver instalada (ex.: "Segoe UI" no Linux),
        # mantenha-a selecionada em vez de cair silenciosamente na primeira
        # fonte da lista (que costuma ser "Andale Mono", sem face negrito).
        if initial_family:
            if initial_family not in families:
                self.font_family_combo.insertItem(0, initial_family)
            self.font_family_combo.setCurrentText(initial_family)
        
        font_family_layout.addWidget(self.font_family_combo)
        font_family_group.setLayout(font_family_layout)
        layout.addWidget(font_family_group)
        
        format_group = QGroupBox("Formatação")
        format_layout = QGridLayout()
        
        self.bold_btn = QCheckBox("Negrito")
        self.italic_btn = QCheckBox("Itálico")
        self.underline_btn = QCheckBox("Sublinhado")
        self.strikethrough_btn = QCheckBox("Tachado")
        self.overline_btn = QCheckBox("Linha Acima")
        
        format_layout.addWidget(self.bold_btn, 0, 0)
        format_layout.addWidget(self.italic_btn, 0, 1)
        format_layout.addWidget(self.underline_btn, 0, 2)
        format_layout.addWidget(self.strikethrough_btn, 1, 0)
        format_layout.addWidget(self.overline_btn, 1, 1)
        
        format_group.setLayout(format_layout)
        layout.addWidget(format_group)
        
        size_group = QGroupBox("Tamanho")
        size_layout = QHBoxLayout()
        
        self.size_spin = QSpinBox()
        self.size_spin.setRange(6, 144)
        self.size_spin.setValue(int(self.current_font.pointSize()))
        self.size_spin.setSuffix(" pt")
        
        self.size_slider = QSlider(Qt.Orientation.Horizontal)
        self.size_slider.setRange(6, 72)
        self.size_slider.setValue(int(self.current_font.pointSize()))
        
        self.size_spin.valueChanged.connect(self.size_slider.setValue)
        self.size_slider.valueChanged.connect(self.size_spin.setValue)
        
        size_layout.addWidget(self.size_spin)
        size_layout.addWidget(self.size_slider)
        size_group.setLayout(size_layout)
        layout.addWidget(size_group)
        
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | 
                                   QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
    

    
    def _load_current_format(self):
        if self.current_format:
            weight = self.current_format.fontWeight()
            self.bold_btn.setChecked(weight >= QFont.Weight.Bold)
            self.italic_btn.setChecked(self.current_format.fontItalic())
            self.underline_btn.setChecked(self.current_format.fontUnderline())
            self.strikethrough_btn.setChecked(self.current_format.fontStrikeOut())
            self.overline_btn.setChecked(self.current_format.fontOverline())
            if self.current_format.fontPointSize() > 0:
                self.size_spin.setValue(int(self.current_format.fontPointSize()))
        else:
            self.bold_btn.setChecked(self.current_font.bold())
            self.italic_btn.setChecked(self.current_font.italic())
            self.underline_btn.setChecked(self.current_font.underline())
            self.strikethrough_btn.setChecked(False)
            self.overline_btn.setChecked(False)
    
    def _selected_family(self, need_bold, need_italic):
        from core.font_utils import resolve_style_family
        return resolve_style_family(
            self.font_family_combo.currentText().strip(),
            need_bold, need_italic)

    def get_font(self):
        bold = self.bold_btn.isChecked()
        italic = self.italic_btn.isChecked()
        family = self._selected_family(bold, italic)
        font = QFont(family)
        font.setPointSize(self.size_spin.value())
        font.setBold(bold)
        font.setItalic(italic)
        font.setUnderline(self.underline_btn.isChecked())
        font.setStrikeOut(self.strikethrough_btn.isChecked())
        font.setOverline(self.overline_btn.isChecked())
        return font
    
    def get_format(self):
        fmt = QTextCharFormat()
        font = self.get_font()
        fmt.setFont(font)
        # Definir explicitamente todas as propriedades de formatação para
        # garantir que sejam aplicadas tanto a nós inteiros quanto a trechos
        # selecionados.
        family = font.family()
        if family:
            fmt.setFontFamilies([family])
        fmt.setFontPointSize(float(font.pointSize()))
        fmt.setFontWeight(
            QFont.Weight.Bold if self.bold_btn.isChecked()
            else QFont.Weight.Normal)
        fmt.setFontItalic(self.italic_btn.isChecked())
        fmt.setFontUnderline(self.underline_btn.isChecked())
        fmt.setFontStrikeOut(self.strikethrough_btn.isChecked())
        fmt.setFontOverline(self.overline_btn.isChecked())
        return fmt
    
    @staticmethod
    def get_font_and_format(current_font=None, parent=None,
                            current_format=None, callback=None):
        """Abre o diálogo de fonte.

        Com ``callback``, o diálogo é exibido de forma não modal e o callback
        recebe ``(font, fmt, ok)`` ao ser confirmado/cancelado. Sem callback,
        mantém o comportamento síncrono antigo.
        """
        dialog = FontStyleDialog(current_font, parent, current_format)
        if callback is None:
            result = dialog.exec()
            if result:
                return dialog.get_font(), dialog.get_format(), True
            return None, None, False

        def _accepted():
            callback(dialog.get_font(), dialog.get_format(), True)

        def _rejected():
            callback(None, None, False)

        dialog.accepted.connect(_accepted)
        dialog.rejected.connect(_rejected)
        _show_non_modal_dialog(dialog)
        return dialog


class ColorPickerDialog(QDialog):
    color_changed = Signal(QColor)
    
    # Amarelo padrão dos novos objetos (NODE_COLORS["Normal"]["light"]).
    DEFAULT_YELLOW = QColor("#FFFF00")
    
    def __init__(self, initial_color=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Escolher Cor")
        self.setMinimumWidth(450)
        self._current_color = initial_color or Qt.white
        self._setup_ui()
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        
        self.hex_input = QLineEdit()
        self.hex_input.setPlaceholderText("#RRGGBB ou #RGB")
        self.hex_input.textChanged.connect(self._on_hex_changed)
        layout.addWidget(QLabel("Código Hexadecimal:"))
        layout.addWidget(self.hex_input)
        
        rgb_group = QGroupBox("RGB")
        rgb_layout = QGridLayout()
        
        self.rgb_r_spin = self._make_color_spin("Vermelho (R)")
        self.rgb_g_spin = self._make_color_spin("Verde (G)")
        self.rgb_b_spin = self._make_color_spin("Azul (B)")
        
        rgb_layout.addWidget(self.rgb_r_spin[0], 0, 0)
        rgb_layout.addWidget(self.rgb_g_spin[0], 1, 0)
        rgb_layout.addWidget(self.rgb_b_spin[0], 2, 0)
        
        rgb_layout.addWidget(self.rgb_r_spin[1], 0, 1)
        rgb_layout.addWidget(self.rgb_g_spin[1], 1, 1)
        rgb_layout.addWidget(self.rgb_b_spin[1], 2, 1)
        
        rgb_group.setLayout(rgb_layout)
        layout.addWidget(rgb_group)
        
        cmyk_group = QGroupBox("CMYK")
        cmyk_layout = QGridLayout()
        
        self.cmyk_c_spin = self._make_color_spin("Ciano (C)")
        self.cmyk_m_spin = self._make_color_spin("Magenta (M)")
        self.cmyk_y_spin = self._make_color_spin("Amarelo (Y)")
        self.cmyk_k_spin = self._make_color_spin("Preto (K)")
        
        cmyk_layout.addWidget(self.cmyk_c_spin[0], 0, 0)
        cmyk_layout.addWidget(self.cmyk_m_spin[0], 1, 0)
        cmyk_layout.addWidget(self.cmyk_y_spin[0], 2, 0)
        cmyk_layout.addWidget(self.cmyk_k_spin[0], 3, 0)
        
        cmyk_layout.addWidget(self.cmyk_c_spin[1], 0, 1)
        cmyk_layout.addWidget(self.cmyk_m_spin[1], 1, 1)
        cmyk_layout.addWidget(self.cmyk_y_spin[1], 2, 1)
        cmyk_layout.addWidget(self.cmyk_k_spin[1], 3, 1)
        
        cmyk_group.setLayout(cmyk_layout)
        layout.addWidget(cmyk_group)
        
        palette_group = QGroupBox("Paleta de Cores")
        palette_layout = QVBoxLayout()
        
        self.palette_widget = QWidget()
        self.palette_layout = QGridLayout(self.palette_widget)
        self.palette_layout.setSpacing(2)
        self._create_palette()
        
        palette_layout.addWidget(self.palette_widget)
        palette_group.setLayout(palette_layout)
        layout.addWidget(palette_group)
        
        buttons_layout = QHBoxLayout()
        
        self.reset_btn = QPushButton("Resetar (Cor Padrão)")
        self.reset_btn.clicked.connect(self._on_reset)
        
        self.preview_btn = QPushButton()
        self.preview_btn.setFixedHeight(40)
        self.preview_btn.setEnabled(False)
        
        buttons_layout.addWidget(self.reset_btn)
        buttons_layout.addWidget(self.preview_btn)
        
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | 
                                   QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        
        main_buttons_layout = QVBoxLayout()
        main_buttons_layout.addLayout(buttons_layout)
        main_buttons_layout.addWidget(buttons)
        layout.addLayout(main_buttons_layout)
        
        self._update_from_color(self._current_color)
    
    def _make_color_spin(self, label):
        label_widget = QLabel(label)
        spin = QSpinBox()
        spin.setRange(0, 255)
        spin.valueChanged.connect(self._on_rgb_changed)
        return label_widget, spin
    
    def _create_palette(self):
        colors = [
            "#FF0000", "#FF4500", "#FF8C00", "#FFD700", "#FFFF00", "#9ACD32",
            "#32CD32", "#00FF00", "#00FA9A", "#00CED1", "#00BFFF", "#1E90FF",
            "#0000FF", "#8A2BE2", "#9932CC", "#FF00FF", "#FF1493", "#FF69B4",
            "#000000", "#2F4F4F", "#696969", "#808080", "#A9A9A9", "#D3D3D3",
            "#FFFFFF", "#F5DEB3", "#DEB887", "#D2691E", "#8B4513", "#A0522D",
            "#F5C542", "#E6B800", "#CC9900", "#B8860B", "#DAA520", "#BDB76B",
        ]
        
        for i, hex_color in enumerate(colors):
            btn = QPushButton()
            btn.setFixedSize(30, 30)
            btn.setStyleSheet(f"background-color: {hex_color}; border: 1px solid #888;")
            btn.clicked.connect(lambda checked, c=hex_color: self._on_palette_clicked(c))
            row, col = divmod(i, 6)
            self.palette_layout.addWidget(btn, row, col)
    
    def _on_hex_changed(self, text):
        if text.startswith("#") and len(text) in (4, 7):
            color = QColor(text)
            if color.isValid():
                self._update_rgb_spins(color)
                self._update_cmyk_spins(color)
                self._update_preview(color)
    
    def _on_rgb_changed(self):
        r = self.rgb_r_spin[1].value()
        g = self.rgb_g_spin[1].value()
        b = self.rgb_b_spin[1].value()
        color = QColor(r, g, b)
        self._update_from_rgb(color)
    
    def _on_cmyk_changed(self):
        c = self.cmyk_c_spin[1].value() / 100.0
        m = self.cmyk_m_spin[1].value() / 100.0
        y = self.cmyk_y_spin[1].value() / 100.0
        k = self.cmyk_k_spin[1].value() / 100.0
        
        r = int(255 * (1 - c) * (1 - k))
        g = int(255 * (1 - m) * (1 - k))
        b = int(255 * (1 - y) * (1 - k))
        
        color = QColor(r, g, b)
        self._update_from_cmyk(color)
    
    def _on_palette_clicked(self, hex_color):
        color = QColor(hex_color)
        self._update_from_color(color)
    
    def _on_reset(self):
        self._update_from_color(self.DEFAULT_YELLOW)
    
    def _update_from_color(self, color):
        self._current_color = color
        self.hex_input.setText(color.name())
        self._update_rgb_spins(color)
        self._update_cmyk_spins(color)
        self._update_preview(color)
    
    def _update_from_rgb(self, color):
        self._current_color = color
        self.hex_input.blockSignals(True)
        self.hex_input.setText(color.name())
        self.hex_input.blockSignals(False)
        self._update_cmyk_spins(color)
        self._update_preview(color)
    
    def _update_from_cmyk(self, color):
        self._current_color = color
        self.hex_input.blockSignals(True)
        self.hex_input.setText(color.name())
        self.hex_input.blockSignals(False)
        self._update_rgb_spins(color)
        self._update_preview(color)
    
    def _update_rgb_spins(self, color):
        self.rgb_r_spin[1].blockSignals(True)
        self.rgb_g_spin[1].blockSignals(True)
        self.rgb_b_spin[1].blockSignals(True)
        
        self.rgb_r_spin[1].setValue(color.red())
        self.rgb_g_spin[1].setValue(color.green())
        self.rgb_b_spin[1].setValue(color.blue())
        
        self.rgb_r_spin[1].blockSignals(False)
        self.rgb_g_spin[1].blockSignals(False)
        self.rgb_b_spin[1].blockSignals(False)
    
    def _update_cmyk_spins(self, color):
        r, g, b = color.red() / 255, color.green() / 255, color.blue() / 255
        k = 1 - max(r, g, b)
        if k < 1:
            c = (1 - r - k) / (1 - k)
            m = (1 - g - k) / (1 - k)
            y = (1 - b - k) / (1 - k)
        else:
            c = m = y = 0
        
        self.cmyk_c_spin[1].blockSignals(True)
        self.cmyk_m_spin[1].blockSignals(True)
        self.cmyk_y_spin[1].blockSignals(True)
        self.cmyk_k_spin[1].blockSignals(True)
        
        self.cmyk_c_spin[1].setValue(int(c * 100))
        self.cmyk_m_spin[1].setValue(int(m * 100))
        self.cmyk_y_spin[1].setValue(int(y * 100))
        self.cmyk_k_spin[1].setValue(int(k * 100))
        
        self.cmyk_c_spin[1].blockSignals(False)
        self.cmyk_m_spin[1].blockSignals(False)
        self.cmyk_y_spin[1].blockSignals(False)
        self.cmyk_k_spin[1].blockSignals(False)
    
    def _update_preview(self, color):
        self.preview_btn.setStyleSheet(f"background-color: {color.name()}; border: 2px solid #333;")
    
    def get_color(self):
        return self._current_color
    
    @staticmethod
    def get_color_value(initial_color=None, parent=None, callback=None):
        """Abre o seletor de cor.

        Com ``callback``, exibe de forma não modal e chama
        ``callback(color, ok)`` ao confirmar/cancelar.
        """
        dialog = ColorPickerDialog(initial_color, parent)
        if callback is None:
            result = dialog.exec()
            if result:
                return dialog.get_color(), True
            return None, False

        def _accepted():
            callback(dialog.get_color(), True)

        def _rejected():
            callback(None, False)

        dialog.accepted.connect(_accepted)
        dialog.rejected.connect(_rejected)
        _show_non_modal_dialog(dialog)
        return dialog


class ConnectionStyleDialog(QDialog):
    """Janela não modal para personalizar todas as linhas de conexão do arquivo."""

    OPTIONS = (
        ("free", "Retas livres"),
        ("orthogonal", "Retas, com curvas de 90 graus"),
        ("curved", "Curvas leves"),
    )

    def __init__(self, current_style="orthogonal", parent=None):
        super().__init__(parent)
        self.setWindowTitle("Personalizar linhas de conexão")
        self.setMinimumWidth(400)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(
            "Escolha o estilo das linhas de conexão (aplicado a todos os arquivos):"))

        self._group = QButtonGroup(self)
        self._buttons = {}
        for index, (style, label) in enumerate(self.OPTIONS):
            radio = QRadioButton(label)
            self._group.addButton(radio, index)
            self._buttons[style] = radio
            layout.addWidget(radio)

        if current_style not in self._buttons:
            current_style = "orthogonal"
        self._buttons[current_style].setChecked(True)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok |
            QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_style(self):
        checked = self._group.checkedId()
        if 0 <= checked < len(self.OPTIONS):
            return self.OPTIONS[checked][0]
        return "orthogonal"

    @staticmethod
    def get_style_value(current_style="orthogonal", parent=None,
                        callback=None):
        """Abre o seletor de estilo de conexão.

        Com ``callback``, exibe de forma não modal e chama
        ``callback(style, ok)`` ao confirmar/cancelar.
        """
        dialog = ConnectionStyleDialog(current_style, parent)
        if callback is None:
            result = dialog.exec()
            if result == QDialog.DialogCode.Accepted:
                return dialog.get_style(), True
            return None, False

        def _accepted():
            callback(dialog.get_style(), True)

        def _rejected():
            callback(None, False)

        dialog.accepted.connect(_accepted)
        dialog.rejected.connect(_rejected)
        _show_non_modal_dialog(dialog)
        return dialog
