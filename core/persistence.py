import json
import os
import struct
import zlib
from typing import Dict, List, Any
from PySide6.QtGui import QColor

DEFAULT_CONNECTION_STYLE = "orthogonal"


class PersistenceManager:
    """Gerencia salvamento e carregamento de projetos Amarelo Mind"""
    
    FILE_EXTENSION = ".amind"
    FILE_VERSION = "1.0"
    CLIPBOARD_MIME = "application/x-amarelo-mind+json"
    PNG_METADATA_KEY = "AmareloMind"
    PNG_MAP_FORMAT = "amarelo-mind-png"
    PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"

    def __init__(self, scene=None):
        self.scene = scene
        self.nodes_map = {}  # Mapeia IDs de objetos para referência
    
    def _update_font_from_html(self, node, html):
        """Extrai informações de fonte do HTML e aplica ao widget"""
        from core.font_utils import apply_font_from_html
        apply_font_from_html(node.text, html)
    
    @staticmethod
    def _node_to_data(item) -> Dict[str, Any]:
        """Serializa um StyledNode para o formato de arquivo/clipboard."""
        return {
            "id": id(item),
            "x": item.pos().x(),
            "y": item.pos().y(),
            "w": item.rect().width(),
            "h": item.rect().height(),
            "text": item.get_text(),
            "html": item.text.document().toHtml(),  # Salvar HTML completo com formatação
            "type": item.node_type,
            "shadow": item.has_shadow,
            "custom_color": item.custom_color,
            "is_title": bool(getattr(item, "_is_title", False))
        }

    def serialize_selection(self, scene, connection_style=None):
        """Monta um payload JSON com os objetos e conexões selecionados.

        Inclui automaticamente os objetos nas pontas de conexões selecionadas
        e todas as conexões cujas duas pontas estejam entre os objetos
        selecionados, para que o mapa copiado mantenha a estrutura.
        Retorna None se não houver nenhum objeto StyledNode selecionado.
        """
        from items.shapes import StyledNode
        from core.connection import SmartConnection

        selected = list(scene.selectedItems())
        selected_nodes = [i for i in selected if isinstance(i, StyledNode)]
        selected_conns = [i for i in selected if isinstance(i, SmartConnection)]

        node_set = set(selected_nodes)
        # Conexões selecionadas sozinhas levam junto seus objetos de ponta.
        for conn in selected_conns:
            for endpoint in (conn.source, conn.target):
                if isinstance(endpoint, StyledNode):
                    node_set.add(endpoint)

        if not node_set:
            return None

        nodes_data = []
        for item in scene.items():
            if isinstance(item, StyledNode) and item in node_set:
                nodes_data.append(self._node_to_data(item))

        connections_data = []
        for item in scene.items():
            if not isinstance(item, SmartConnection):
                continue
            if item.source in node_set and item.target in node_set:
                connections_data.append({
                    "source_id": id(item.source),
                    "target_id": id(item.target),
                    "style": getattr(
                        item, "style_mode", DEFAULT_CONNECTION_STYLE),
                })

        connection_style = connection_style or DEFAULT_CONNECTION_STYLE

        return {
            "version": self.FILE_VERSION,
            "connection_style": connection_style,
            "nodes": nodes_data,
            "connections": connections_data,
        }

    def scene_to_data(self, scene, connection_style=None) -> Dict[str, Any]:
        """Monta o dicionário JSON completo da cena (formato .amind)."""
        from items.shapes import StyledNode
        from core.connection import SmartConnection

        data = {
            "version": self.FILE_VERSION,
            "connection_style": (connection_style or
                                 DEFAULT_CONNECTION_STYLE),
            "nodes": [],
            "connections": []
        }

        for item in scene.items():
            if isinstance(item, StyledNode):
                data["nodes"].append(self._node_to_data(item))

        for item in scene.items():
            if isinstance(item, SmartConnection):
                try:
                    data["connections"].append({
                        "source_id": id(item.source),
                        "target_id": id(item.target),
                        "style": getattr(
                            item, "style_mode",
                            DEFAULT_CONNECTION_STYLE),
                    })
                except Exception:
                    pass  # Ignora conexões órfãs

        return data

    def save_to_file(self, file_path: str, scene, connection_style=None) -> bool:
        """
        Varre a cena e salva todos os dados em formato JSON
        
        Args:
            file_path: Caminho do arquivo para salvar
            scene: Cena a ser salva
            connection_style: Estilo global das linhas (opcional)
        
        Returns:
            bool: True se salvo com sucesso
        """
        try:
            if not file_path.endswith(self.FILE_EXTENSION):
                file_path += self.FILE_EXTENSION

            data = self.scene_to_data(scene, connection_style)

            # Criar diretório se não existir
            os.makedirs(os.path.dirname(file_path) or ".", exist_ok=True)
            
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            return True
        except Exception as e:
            print(f"Erro ao salvar projeto: {e}")
            return False

    @staticmethod
    def _make_png_chunk(chunk_type: bytes, data: bytes) -> bytes:
        """Monta um chunk PNG válido (tamanho + tipo + dados + CRC)."""
        crc = zlib.crc32(chunk_type)
        crc = zlib.crc32(data, crc) & 0xFFFFFFFF
        return (struct.pack(">I", len(data)) + chunk_type + data +
                struct.pack(">I", crc))

    def write_png_metadata(self, file_path: str, data,
                           key: str = PNG_METADATA_KEY):
        """Incorpora os dados do mapa no PNG exportado (chunk tEXt)."""
        payload = json.dumps({
            "format": self.PNG_MAP_FORMAT,
            "version": self.FILE_VERSION,
            "map": data,
        }, ensure_ascii=True, separators=(",", ":"))
        encoded_key = key.encode("latin-1")
        chunk_data = encoded_key + b"\x00" + payload.encode("ascii")

        with open(file_path, "rb") as f:
            raw = f.read()
        if not raw.startswith(self.PNG_SIGNATURE):
            raise ValueError("Arquivo não é um PNG válido")

        result = bytearray(self.PNG_SIGNATURE)
        offset = len(self.PNG_SIGNATURE)
        inserted = False
        while offset < len(raw):
            if offset + 12 > len(raw):
                raise ValueError("PNG truncado")
            length = struct.unpack(">I", raw[offset:offset + 4])[0]
            chunk_type = raw[offset + 4:offset + 8]
            end = offset + 12 + length
            if end > len(raw):
                raise ValueError("PNG truncado")
            chunk = raw[offset:end]

            if chunk_type == b"tEXt":
                old_data = raw[offset + 8:offset + 8 + length]
                old_key = old_data.split(b"\x00", 1)[0]
                if old_key == encoded_key:
                    offset = end
                    continue

            if chunk_type == b"IEND" and not inserted:
                result.extend(self._make_png_chunk(b"tEXt", chunk_data))
                inserted = True
            result.extend(chunk)
            offset = end

        if not inserted:
            raise ValueError("PNG sem chunk IEND")

        with open(file_path, "wb") as f:
            f.write(result)

    def read_png_metadata(self, file_path: str,
                          key: str = PNG_METADATA_KEY):
        """Lê o valor de um chunk de texto do PNG; None se inexistente."""
        try:
            with open(file_path, "rb") as f:
                raw = f.read()
        except Exception:
            return None
        if not raw.startswith(self.PNG_SIGNATURE):
            return None

        target = key.encode("latin-1")
        offset = len(self.PNG_SIGNATURE)
        while offset + 12 <= len(raw):
            length = struct.unpack(">I", raw[offset:offset + 4])[0]
            chunk_type = raw[offset + 4:offset + 8]
            end = offset + 12 + length
            if end > len(raw):
                return None
            chunk_data = raw[offset + 8:offset + 8 + length]

            if chunk_type == b"tEXt":
                if b"\x00" in chunk_data:
                    name, value = chunk_data.split(b"\x00", 1)
                    if name == target:
                        try:
                            return value.decode("utf-8")
                        except UnicodeDecodeError:
                            return value.decode("latin-1")
            elif chunk_type == b"zTXt":
                if b"\x00" in chunk_data:
                    name, rest = chunk_data.split(b"\x00", 1)
                    if name == target and len(rest) > 1 and rest[0] == 0:
                        try:
                            return zlib.decompress(rest[1:]).decode("latin-1")
                        except Exception:
                            return None
            elif chunk_type == b"iTXt":
                if b"\x00" in chunk_data:
                    name, rest = chunk_data.split(b"\x00", 1)
                    if name == target and len(rest) >= 2:
                        comp_flag = rest[0]
                        rest2 = rest[2:]
                        if b"\x00" in rest2:
                            _lang, rest3 = rest2.split(b"\x00", 1)
                            if b"\x00" in rest3:
                                _translated, value = rest3.split(b"\x00", 1)
                                try:
                                    if comp_flag == 1:
                                        value = zlib.decompress(value)
                                    return value.decode("utf-8")
                                except Exception:
                                    return None

            if chunk_type == b"IEND":
                break
            offset = end
        return None

    def read_map_data_from_image(self, file_path: str,
                                 reconstruct: bool = True,
                                 progress=None,
                                 raise_on_error: bool = False):
        """Recupera os dados de um mapa embutidos num PNG exportado.

        Quando o PNG não tem os metadados do Amarelo Mind e reconstruct é
        True, reconstrói o mapa pela análise visual da imagem (nós, cores,
        texto por OCR e conexões). Mantém compatibilidade com o caminho
        rápido por metadados.
        """
        text = self.read_png_metadata(file_path)
        data = None
        if text:
            try:
                payload = json.loads(text)
            except Exception:
                payload = None
            if isinstance(payload, dict) and \
                    payload.get("format") == self.PNG_MAP_FORMAT and \
                    str(payload.get("version", "")) == self.FILE_VERSION:
                candidate = payload.get("map")
                if isinstance(candidate, dict):
                    nodes = candidate.get("nodes")
                    connections = candidate.get("connections")
                    valid = (
                        isinstance(nodes, list)
                        and isinstance(connections, list)
                        and bool(nodes)
                        and all(isinstance(node, dict)
                                and "x" in node and "y" in node
                                for node in nodes)
                        and all(isinstance(conn, dict)
                                for conn in connections)
                    )
                    if valid:
                        data = candidate

        if data is not None:
            return data
        if not reconstruct:
            return None

        from core.image_import import (
            ImageImportError, reconstruct_map_from_image)
        try:
            return reconstruct_map_from_image(
                file_path, progress=progress)
        except ImageImportError:
            if raise_on_error:
                raise
            return None
        except Exception:
            if raise_on_error:
                raise
            return None

    @staticmethod
    def _apply_node_geometry(node, node_data):
        """Restaura a geometria exata salva/detectada do nó.

        Definir o texto/HTML dispara _adjust_rect_to_text; em seguida
        reaplicamos o retângulo original (inclusive em títulos) para manter
        fielmente o layout do mapa importado.
        """
        from PySide6.QtCore import QRectF
        width = max(1.0, float(node_data.get("w", node.rect().width())))
        height = max(1.0, float(node_data.get("h", node.rect().height())))
        node.prepareGeometryChange()
        node.setRect(QRectF(0.0, 0.0, width, height))
        node.width = width
        node.height = height
        if getattr(node, "_is_title", False):
            side = min(width, height)
            inscribed = side / 1.414
            node.text.setTextWidth(max(20.0, inscribed - 20.0))
            node._original_rect = QRectF(0.0, 0.0, width, height)
        else:
            node.text.setTextWidth(max(20.0, width - 20.0))
        node._center_text_vertical()
        node._update_handle_positions()
        node.update_color()

    def _build_node(self, node_data):
        """Cria um StyledNode a partir dos dados do arquivo (sem adicionar à cena)."""
        from items.shapes import StyledNode
        node = StyledNode(
            node_data["x"],
            node_data["y"],
            int(node_data.get("w", 200)),
            int(node_data.get("h", 100)),
            node_data.get("type", "Normal")
        )
        # Usar HTML se disponível para preservar formatação
        html_content = node_data.get("html")
        if html_content:
            from core.font_utils import normalize_html_fonts
            html_content = normalize_html_fonts(html_content)
            node.text.setHtml(html_content)
            # Forçar atualização da fonte do widget baseada no HTML
            self._update_font_from_html(node, html_content)
        else:
            node.set_text(node_data.get("text", ""))
        node.update_color()

        custom_color = node_data.get("custom_color")
        if custom_color:
            node.set_background(QColor(custom_color))

        if not node_data.get("shadow", True):
            node.toggle_shadow()

        if node_data.get("is_title"):
            node.set_is_title(True)

        self._apply_node_geometry(node, node_data)
        return node

    def load_from_file(self, file_path: str, scene, window=None) -> bool:
        """
        Limpa a cena e reconstrói o mapa a partir do arquivo
        
        Args:
            file_path: Caminho do arquivo para carregar
            scene: Cena onde adicionar os objetos
            window: Janela principal (opcional) para conectar sinais
        
        Returns:
            bool: True se carregado com sucesso
        """
        try:
            from items.shapes import StyledNode
            from core.connection import SmartConnection
            
            if not os.path.exists(file_path):
                print(f"Arquivo não encontrado: {file_path}")
                return False
            
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            scene.clear()
            self.nodes_map = {}
            
            # Reconstruir nós primeiro
            nodes_list = data.get("nodes", [])
            print(f"DEBUG: Carregando {len(nodes_list)} nós")

            for node_data in nodes_list:
                print(f"DEBUG: Criando nó ID {node_data.get('id')} em ({node_data.get('x')}, {node_data.get('y')})")
                node = self._build_node(node_data)
                scene.addItem(node)
                self.nodes_map[node_data["id"]] = node
                
                # Conectar sinais de seleção de texto se houver janela
                if window and hasattr(node.text, 'selectionChanged'):
                    node.text.selectionChanged.connect(window.update_button_states)
            
            # Reconstruir conexões usando o estilo global do aplicativo.
            # O estilo é uma preferência única para todos os arquivos: ao
            # abrir qualquer mapa, todas as conexões usam o estilo atual.
            connections_list = data.get("connections", [])
            target_style = getattr(
                window, "connection_style",
                getattr(SmartConnection, "DEFAULT_STYLE",
                        DEFAULT_CONNECTION_STYLE))
            if target_style not in SmartConnection.STYLES:
                target_style = DEFAULT_CONNECTION_STYLE
            print(f"DEBUG: Carregando {len(connections_list)} conexões")
            
            for conn_data in connections_list:
                source_id = conn_data.get("source_id")
                target_id = conn_data.get("target_id")
                print(f"DEBUG: Conectando {source_id} -> {target_id}")
                
                if source_id in self.nodes_map and target_id in self.nodes_map:
                    source = self.nodes_map[source_id]
                    target = self.nodes_map[target_id]
                    connection = SmartConnection(source, target, target_style)
                    scene.addItem(connection)
                    print(f"DEBUG: Conexão criada com sucesso")
                else:
                    print(f"DEBUG: ERRO - Nós não encontrados: {source_id}, {target_id}")

            if window is not None:
                window.connection_style = target_style
            return True
        except Exception as e:
            print(f"Erro ao carregar projeto: {e}")
            return False

    def import_from_data(self, data, offset=None, connection_style=None):
        """Reconstrói nós/conexões a partir de um dicionário JSON.

        Usado tanto para importar arquivos quanto para colar objetos vindos
        da área de transferência (inclusive de outra instância do app).
        """
        try:
            from core.connection import SmartConnection

            nodes_list = data.get("nodes", [])
            nodes = [self._build_node(node_data) for node_data in nodes_list]

            if nodes and offset is not None:
                min_x = min(n.pos().x() for n in nodes)
                min_y = min(n.pos().y() for n in nodes)
                dx = offset.x() - min_x
                dy = offset.y() - min_y
                if dx or dy:
                    for n in nodes:
                        n.setPos(n.pos().x() + dx, n.pos().y() + dy)

            nodes_map = {}
            for index, (node_data, node) in enumerate(zip(nodes_list, nodes)):
                node_key = node_data.get("id", index)
                nodes_map[node_key] = node

            connections_list = []
            target_style = (connection_style or
                            getattr(SmartConnection, "DEFAULT_STYLE",
                                    DEFAULT_CONNECTION_STYLE))
            if target_style not in SmartConnection.STYLES:
                target_style = DEFAULT_CONNECTION_STYLE
            for conn_data in data.get("connections", []):
                source_id = conn_data.get("source_id")
                target_id = conn_data.get("target_id")
                if source_id in nodes_map and target_id in nodes_map:
                    connections_list.append(
                        SmartConnection(
                            nodes_map[source_id], nodes_map[target_id],
                            target_style)
                    )

            return nodes_map, connections_list
        except Exception:
            return None, None

    def import_from_file(self, file_path: str, offset=None,
                         connection_style=None):
        """Importa nós/conexões de um arquivo sem limpar a cena.

        Args:
            file_path: Caminho do arquivo .amind para importar.
            offset: Ponto (QPointF) onde o canto superior-esquerdo da caixa
                do mapa importado será posicionado. Se None, mantém as
                coordenadas originais do arquivo.

        Returns:
            tuple: (nodes_map, connections) onde nodes_map mapeia os IDs do
            arquivo para os novos objetos criados. Retorna (None, None) em caso de erro.
        """
        try:
            if not os.path.exists(file_path):
                print(f"Arquivo não encontrado: {file_path}")
                return None, None

            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            return self.import_from_data(
                data, offset=offset, connection_style=connection_style)
        except Exception as e:
            print(f"Erro ao importar projeto: {e}")
            return None, None
