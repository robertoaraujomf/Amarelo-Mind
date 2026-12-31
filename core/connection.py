from PySide6.QtWidgets import QGraphicsPathItem, QGraphicsItem, QStyle
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import (
    QPen, QColor, QPainterPath, QPainterPathStroker, QPainter)
import heapq
import math


class SmartConnection(QGraphicsPathItem):
    """Conexão entre dois objetos, com roteamento que desvia de terceiros."""

    STYLE_FREE = "free"
    STYLE_ORTHOGONAL = "orthogonal"
    STYLE_CURVED = "curved"

    STYLES = (STYLE_FREE, STYLE_ORTHOGONAL, STYLE_CURVED)
    DEFAULT_STYLE = STYLE_ORTHOGONAL
    STYLE_LABELS = {
        STYLE_FREE: "Retas livres",
        STYLE_ORTHOGONAL: "Retas, com curvas de 90 graus",
        STYLE_CURVED: "Curvas leves",
    }

    # Margem mínima entre a linha e os objetos que ela contorna.
    ROUTE_MARGIN = 14.0
    # Folga mínima entre duas linhas de conexão. Evita que fiquem justapostas
    # ou sobrepostas, mesmo que apenas em um trecho.
    LINE_CLEARANCE = 12.0
    # Ângulo máximo (graus) para considerar dois trechos como paralelos.
    # Cruzamentos em ângulo maior não são considerados justaposição.
    PARALLEL_ANGLE_DEG = 20.0
    PARALLEL_ANGLE_COS = math.cos(math.radians(PARALLEL_ANGLE_DEG))
    # Custo equivalente a uma curva/quina. Favorece trajetos com menos curvas
    # em vez de apenas o menor comprimento geométrico.
    BEND_PENALTY = 45.0
    # Pequeno custo para ancorar fora do centro de cada lado (usado apenas
    # quando é necessário desviar de outras linhas/objetos).
    SECONDARY_ANCHOR_PENALTY = 30.0
    # Folga extra usada para gerar vértices de contorno ao redor de outras
    # linhas durante a busca de rota.
    CONNECTION_OFFSET = LINE_CLEARANCE + 5.0
    # Limites de segurança de expansões do A* ortogonal para nunca travar a UI.
    ORTH_MAX_EXPANSIONS = 8000
    ORTH_TOTAL_EXPANSIONS = 16000

    ORTH_RADIUS = 10.0
    CURVE_RADIUS = 26.0

    def __init__(self, source, target, style_mode=DEFAULT_STYLE):
        super().__init__()
        self.source = source
        self.target = target
        if style_mode not in self.STYLES:
            style_mode = self.DEFAULT_STYLE
        self.style_mode = style_mode
        # Azul conforme solicitado para o ícone de conexão
        self.setPen(QPen(QColor("#0078d4"), 3, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        self.setZValue(-1)  # Garante que a linha fique por baixo dos nós
        self.setAcceptHoverEvents(True)
        # Seleção de conexões: somente por clique duplo preciso sobre a linha.
        # Programaticamente (setSelected) a seleção é permitida; interações
        # internas da cena (clique simples, laço, etc.) são bloqueadas.
        self._allow_selection = False
        self._hit_shape = None
        self._hit_shape_key = None
        # Cache do caminho atual, usado para manter outras conexões afastadas.
        self._collider_segments = []
        self._collider_polyline = []
        self._route_points = []
        self.update_path()

    def setPath(self, path):
        super().setPath(path)
        self._hit_shape = None
        self._hit_shape_key = None

    def _stroke_shape(self):
        """Forma de acerto restrita à espessura real da linha desenhada."""
        path = self.path()
        if path.isEmpty():
            return QPainterPath()
        pen = self.pen()
        key = (
            pen.widthF(), pen.capStyle(), pen.joinStyle(), pen.miterLimit())
        if self._hit_shape is None or self._hit_shape_key != key:
            stroker = QPainterPathStroker()
            # Largura real da caneta: o ponteiro precisa estar sobre o traço.
            stroker.setWidth(max(1.0, pen.widthF()))
            stroker.setCapStyle(pen.capStyle())
            stroker.setJoinStyle(pen.joinStyle())
            stroker.setMiterLimit(pen.miterLimit())
            self._hit_shape = stroker.createStroke(path)
            self._hit_shape_key = key
        return self._hit_shape

    def shape(self):
        return self._stroke_shape()

    def is_point_on_stroke(self, scene_pos):
        """True apenas se o ponto da cena estiver sobre o traço da linha."""
        if self.path().isEmpty():
            return False
        local_pos = self.mapFromScene(scene_pos)
        return self._stroke_shape().contains(local_pos)

    def itemChange(self, change, value):
        # Impede que mecanismos automáticos da cena (clique simples, seleção
        # retangular etc.) selecionem a conexão. A seleção explícita feita por
        # setSelected() ativa _allow_selection temporariamente.
        if (change == QGraphicsItem.ItemSelectedChange and value and
                not self._allow_selection):
            return False
        return super().itemChange(change, value)

    def setSelected(self, selected):
        if selected:
            if not (self.flags() & QGraphicsItem.ItemIsSelectable):
                self.setFlag(QGraphicsItem.ItemIsSelectable, True)
            self._allow_selection = True
            try:
                super().setSelected(True)
            finally:
                self._allow_selection = False
        else:
            super().setSelected(False)

    def mousePressEvent(self, event):
        # Clique simples nunca seleciona nem destaca a conexão.
        event.accept()

    def mouseDoubleClickEvent(self, event):
        """Seleciona a linha somente com duplo clique sobre o traço."""
        if (event.button() == Qt.LeftButton and
                self.is_point_on_stroke(event.scenePos())):
            self.setSelected(True)
        event.accept()

    def set_style(self, style_mode):
        """Define o estilo visual da linha e recalcula o trajeto."""
        if style_mode not in self.STYLES:
            style_mode = self.DEFAULT_STYLE
        if style_mode == self.style_mode:
            return
        self.style_mode = style_mode
        self.update_path()

    # ------------------------------------------------------------------
    # ROTEAMENTO
    # ------------------------------------------------------------------
    def update_path(self, moving_node=None):
        """Atualiza o trajeto entre origem e destino.

        Qualquer estilo escolhido respeita o mesmo princípio: procura o
        trajeto mais simples possível, evitando objetos e também outras
        linhas de conexão (sem trechos justapostos). Quando é preciso
        contornar algo, usa tantos vértices quantos forem necessários,
        mas com preferência por menos curvas.
        """
        if not self.source or not self.target:
            return
        if not self.source.scene() or not self.target.scene():
            return

        source_rect = self.source.sceneBoundingRect()
        target_rect = self.target.sceneBoundingRect()

        connection_segments, _ = self._collect_connection_data(None)

        points = None
        if self.style_mode == self.STYLE_ORTHOGONAL:
            points = self._compute_orthogonal_route(source_rect, target_rect)
            if not points or len(points) < 2:
                # Mesmo em situações extremas (objetos sobrepostos, por
                # exemplo), o estilo ortogonal nunca deve cair em uma linha
                # diagonal: usa uma rota de emergência com curvas de 90°.
                points = self._compute_orthogonal_fallback_route(
                    source_rect, target_rect)

        if not points or len(points) < 2:
            points = self._compute_shortest_route(source_rect, target_rect)

        if not points or len(points) < 2:
            return
        if not all(self._is_valid_point(p) for p in points):
            return

        # Evita conexões absurdamente longas (mesma proteção original).
        min_x = min(p.x() for p in points)
        max_x = max(p.x() for p in points)
        min_y = min(p.y() for p in points)
        max_y = max(p.y() for p in points)
        if math.hypot(max_x - min_x, max_y - min_y) > 10000:
            return

        obstacle_rects = self._collect_obstacle_rects(None, 0.0)
        path = self._build_path(
            points, source_rect, target_rect, obstacle_rects,
            connection_segments)
        self.setPath(path)
        self._route_points = [QPointF(p) for p in points]
        self._refresh_collider_cache()

    def update_preview_path(self):
        """Atualiza a linha com um trajeto leve durante arrastes/redimensões.

        Não faz busca A* nem verificação de colisões: o trajeto definitivo é
        recalculado uma única vez ao soltar o objeto. Isso evita que mover um
        nó com muitas conexões ortogonais trave a interface.
        """
        if not self.source or not self.target:
            return
        if not self.source.scene() or not self.target.scene():
            return

        source_rect = self.source.sceneBoundingRect()
        target_rect = self.target.sceneBoundingRect()
        points = self._compute_preview_route(source_rect, target_rect)
        if not points or len(points) < 2:
            return
        path = self._build_preview_path(points)
        self.setPath(path)
        self._route_points = [QPointF(p) for p in points]
        self._refresh_collider_cache()

    def _compute_preview_route(self, source_rect, target_rect):
        """Trajeto simples (sem busca) para acompanhar o arraste."""
        sc = source_rect.center()
        tc = target_rect.center()
        dx = tc.x() - sc.x()
        dy = tc.y() - sc.y()

        horizontal = abs(dx) >= abs(dy)
        if horizontal:
            if dx >= 0:
                start = QPointF(source_rect.right(), sc.y())
                end = QPointF(target_rect.left(), tc.y())
            else:
                start = QPointF(source_rect.left(), sc.y())
                end = QPointF(target_rect.right(), tc.y())
        else:
            if dy >= 0:
                start = QPointF(sc.x(), source_rect.bottom())
                end = QPointF(tc.x(), target_rect.top())
            else:
                start = QPointF(sc.x(), source_rect.top())
                end = QPointF(tc.x(), target_rect.bottom())

        if self.style_mode != self.STYLE_ORTHOGONAL:
            return [start, end]

        if abs(start.x() - end.x()) < 1e-6 or abs(start.y() - end.y()) < 1e-6:
            return [start, end]

        if horizontal:
            mid_x = (start.x() + end.x()) / 2.0
            return [
                start,
                QPointF(mid_x, start.y()),
                QPointF(mid_x, end.y()),
                end,
            ]
        mid_y = (start.y() + end.y()) / 2.0
        return [
            start,
            QPointF(start.x(), mid_y),
            QPointF(end.x(), mid_y),
            end,
        ]

    def _build_preview_path(self, points):
        """Caminho leve para o modo interativo, sem checagens caras."""
        pts = self._simplify_polyline([QPointF(p) for p in points])
        if len(pts) < 2:
            pts = [QPointF(p) for p in points]

        if self.style_mode == self.STYLE_ORTHOGONAL:
            return self._rounded_polyline_path(pts, self.ORTH_RADIUS)

        path = QPainterPath()
        path.moveTo(pts[0])
        if self.style_mode == self.STYLE_CURVED and len(pts) == 2:
            start, end = pts[0], pts[1]
            dx = end.x() - start.x()
            dy = end.y() - start.y()
            distance = math.hypot(dx, dy)
            if distance >= 20:
                perp_x = -dy / distance
                perp_y = dx / distance
                offset = min(distance * 0.14, 32.0)
                c1 = QPointF(start.x() + dx * 0.30 + perp_x * offset,
                             start.y() + dy * 0.30 + perp_y * offset)
                c2 = QPointF(start.x() + dx * 0.70 + perp_x * offset,
                             start.y() + dy * 0.70 + perp_y * offset)
                path.cubicTo(c1, c2, end)
                return path
        for point in pts[1:]:
            path.lineTo(point)
        return path

    def _build_path(self, points, source_rect, target_rect, obstacle_rects,
                    connection_segments=None):
        if self.style_mode == self.STYLE_FREE:
            path = QPainterPath()
            path.moveTo(points[0])
            for point in points[1:]:
                path.lineTo(point)
            return path

        if self.style_mode == self.STYLE_ORTHOGONAL:
            for radius in (self.ORTH_RADIUS, 6.0, 3.0, 0.0):
                path = self._rounded_polyline_path(points, radius)
                if self._path_is_clear(
                        path, source_rect, target_rect, obstacle_rects,
                        connection_segments):
                    return path
            return self._rounded_polyline_path(points, 0.0)

        # STYLE_CURVED
        if len(points) == 2:
            return self._gentle_curve_path(
                points[0], points[1], source_rect, target_rect,
                obstacle_rects, connection_segments)

        for radius in (self.CURVE_RADIUS, 20.0, 14.0, 9.0, 5.0, 2.0, 0.0):
            path = self._rounded_polyline_path(points, radius)
            if self._path_is_clear(
                    path, source_rect, target_rect, obstacle_rects,
                    connection_segments):
                return path
        return self._rounded_polyline_path(points, 0.0)

    @staticmethod
    def _rounded_polyline_path(points, radius):
        """Polilinha com vértices arredondados (curvas quadráticas)."""
        path = QPainterPath()
        if not points:
            return path
        path.moveTo(points[0])
        if len(points) == 2:
            path.lineTo(points[1])
            return path

        for i in range(1, len(points) - 1):
            prev = points[i - 1]
            cur = points[i]
            nxt = points[i + 1]
            v1x = cur.x() - prev.x()
            v1y = cur.y() - prev.y()
            v2x = nxt.x() - cur.x()
            v2y = nxt.y() - cur.y()
            len1 = math.hypot(v1x, v1y)
            len2 = math.hypot(v2x, v2y)
            if len1 < 1e-6 or len2 < 1e-6 or radius <= 0:
                path.lineTo(cur)
                continue
            r = min(radius, len1 * 0.45, len2 * 0.45)
            if r < 0.5:
                path.lineTo(cur)
                continue
            p_in = QPointF(
                cur.x() - v1x / len1 * r,
                cur.y() - v1y / len1 * r)
            p_out = QPointF(
                cur.x() + v2x / len2 * r,
                cur.y() + v2y / len2 * r)
            path.lineTo(p_in)
            path.quadTo(cur, p_out)

        path.lineTo(points[-1])
        return path

    def _gentle_curve_path(self, start, end, source_rect, target_rect,
                           obstacle_rects, connection_segments=None):
        """Curva suave entre dois pontos, reduzindo a curvatura se preciso."""
        dx = end.x() - start.x()
        dy = end.y() - start.y()
        distance = math.hypot(dx, dy)
        if distance < 20:
            path = QPainterPath()
            path.moveTo(start)
            path.lineTo(end)
            return path

        perp_x = -dy / distance
        perp_y = dx / distance
        base_offset = min(distance * 0.14, 32.0)

        for factor in (1.0, 0.75, 0.5, 0.25, 0.0):
            offset = base_offset * factor
            for sign in (1.0, -1.0):
                off = offset * sign
                c1 = QPointF(
                    start.x() + dx * 0.30 + perp_x * off,
                    start.y() + dy * 0.30 + perp_y * off)
                c2 = QPointF(
                    start.x() + dx * 0.70 + perp_x * off,
                    start.y() + dy * 0.70 + perp_y * off)
                path = QPainterPath()
                path.moveTo(start)
                path.cubicTo(c1, c2, end)
                if self._path_is_clear(
                        path, source_rect, target_rect, obstacle_rects,
                        connection_segments):
                    return path

        path = QPainterPath()
        path.moveTo(start)
        path.lineTo(end)
        return path

    def _path_is_clear(self, path, source_rect, target_rect, obstacle_rects,
                       connection_segments=None):
        """Amostra o caminho para garantir que não cruza objetos/linhas."""
        length = path.length()
        samples = max(10, min(500, int(length / 4.0) + 1))
        connection_segments = connection_segments or ()
        if connection_segments:
            margin = self.LINE_CLEARANCE + 2.0
            path_bounds = path.boundingRect().adjusted(
                -margin, -margin, margin, margin)
            relevant = []
            for q1, q2 in connection_segments:
                if (max(q1.x(), q2.x()) < path_bounds.left() or
                        min(q1.x(), q2.x()) > path_bounds.right() or
                        max(q1.y(), q2.y()) < path_bounds.top() or
                        min(q1.y(), q2.y()) > path_bounds.bottom()):
                    continue
                relevant.append((q1, q2))
            connection_segments = relevant
        previous = None
        for i in range(samples + 1):
            t = i / samples
            pt = path.pointAtPercent(t)
            if (self._point_in_rect_interior(pt, source_rect) or
                    self._point_in_rect_interior(pt, target_rect)):
                return False
            for rect in obstacle_rects:
                # Pequena folga para não encostar visualmente no objeto.
                r = rect.adjusted(-1.0, -1.0, 1.0, 1.0)
                if self._point_in_rect_interior(pt, r):
                    return False
            if connection_segments and previous is not None:
                for q1, q2 in connection_segments:
                    if self._segments_conflict(
                            previous, pt, q1, q2, self.LINE_CLEARANCE):
                        return False
            previous = pt
        return True

    # ------------------------------------------------------------------
    # GEOMETRIA / COLISÃO
    # ------------------------------------------------------------------
    @staticmethod
    def _point_segment_distance(point, a, b):
        dx = b.x() - a.x()
        dy = b.y() - a.y()
        l2 = dx * dx + dy * dy
        if l2 < 1e-12:
            return math.hypot(point.x() - a.x(), point.y() - a.y())
        t = ((point.x() - a.x()) * dx + (point.y() - a.y()) * dy) / l2
        t = max(0.0, min(1.0, t))
        proj = QPointF(a.x() + t * dx, a.y() + t * dy)
        return math.hypot(point.x() - proj.x(), point.y() - proj.y())

    @staticmethod
    def _segments_intersect(a, b, c, d):
        def cross(o, p, q):
            return ((p.x() - o.x()) * (q.y() - o.y()) -
                    (p.y() - o.y()) * (q.x() - o.x()))

        eps = 1e-9
        o1 = cross(a, b, c)
        o2 = cross(a, b, d)
        o3 = cross(c, d, a)
        o4 = cross(c, d, b)
        if ((o1 > eps and o2 < -eps) or (o1 < -eps and o2 > eps)):
            if ((o3 > eps and o4 < -eps) or (o3 < -eps and o4 > eps)):
                return True
        # Casos colineares / toque na ponta.
        for p, q, r in ((a, b, c), (a, b, d), (c, d, a), (c, d, b)):
            if abs((q.x() - p.x()) * (r.y() - p.y()) -
                   (q.y() - p.y()) * (r.x() - p.x())) <= eps:
                if (min(p.x(), q.x()) - eps <= r.x() <= max(p.x(), q.x()) + eps and
                        min(p.y(), q.y()) - eps <= r.y() <= max(p.y(), q.y()) + eps):
                    return True
        return False

    @classmethod
    def _segments_distance(cls, a, b, c, d):
        if cls._segments_intersect(a, b, c, d):
            return 0.0
        return min(
            cls._point_segment_distance(a, c, d),
            cls._point_segment_distance(b, c, d),
            cls._point_segment_distance(c, a, b),
            cls._point_segment_distance(d, a, b),
        )

    @staticmethod
    def _segments_intersect_num(ax, ay, bx, by, cx, cy, dx, dy):
        def cross(ox, oy, px, py, qx, qy):
            return ((px - ox) * (qy - oy) - (py - oy) * (qx - ox))

        eps = 1e-9
        o1 = cross(ax, ay, bx, by, cx, cy)
        o2 = cross(ax, ay, bx, by, dx, dy)
        o3 = cross(cx, cy, dx, dy, ax, ay)
        o4 = cross(cx, cy, dx, dy, bx, by)
        if ((o1 > eps and o2 < -eps) or (o1 < -eps and o2 > eps)):
            if ((o3 > eps and o4 < -eps) or (o3 < -eps and o4 > eps)):
                return True
        for px, py, qx, qy, rx, ry in (
                (ax, ay, bx, by, cx, cy),
                (ax, ay, bx, by, dx, dy),
                (cx, cy, dx, dy, ax, ay),
                (cx, cy, dx, dy, bx, by)):
            if abs((qx - px) * (ry - py) - (qy - py) * (rx - px)) <= eps:
                if (min(px, qx) - eps <= rx <= max(px, qx) + eps and
                        min(py, qy) - eps <= ry <= max(py, qy) + eps):
                    return True
        return False

    @staticmethod
    def _point_segment_distance_num(px, py, ax, ay, bx, by):
        dx = bx - ax
        dy = by - ay
        l2 = dx * dx + dy * dy
        if l2 < 1e-12:
            return math.hypot(px - ax, py - ay)
        t = ((px - ax) * dx + (py - ay) * dy) / l2
        if t < 0.0:
            t = 0.0
        elif t > 1.0:
            t = 1.0
        return math.hypot(px - (ax + t * dx), py - (ay + t * dy))

    @classmethod
    def _segments_distance_num(cls, ax, ay, bx, by, cx, cy, dx, dy):
        if cls._segments_intersect_num(
                ax, ay, bx, by, cx, cy, dx, dy):
            return 0.0
        return min(
            cls._point_segment_distance_num(ax, ay, cx, cy, dx, dy),
            cls._point_segment_distance_num(bx, by, cx, cy, dx, dy),
            cls._point_segment_distance_num(cx, cy, ax, ay, bx, by),
            cls._point_segment_distance_num(dx, dy, ax, ay, bx, by),
        )

    @classmethod
    def _prepare_generic_segments(cls, connection_segments):
        prepared = []
        for q1, q2 in connection_segments or ():
            x1 = q1.x()
            y1 = q1.y()
            x2 = q2.x()
            y2 = q2.y()
            vx = x2 - x1
            vy = y2 - y1
            length = math.hypot(vx, vy)
            if length < 1e-9:
                continue
            prepared.append((
                x1, y1, x2, y2,
                min(x1, x2), max(x1, x2),
                min(y1, y2), max(y1, y2),
                vx, vy, length,
            ))
        return prepared

    @classmethod
    def _fast_generic_edge_clear(cls, p1, p2, rect_data, prepared_segments,
                                 clearance=None):
        """Checagem numérica de colisão para arestas em qualquer ângulo."""
        ax = p1.x()
        ay = p1.y()
        bx = p2.x()
        by = p2.y()
        vx = bx - ax
        vy = by - ay
        length = math.hypot(vx, vy)
        if length < 1e-9:
            return False
        min_x = ax if ax < bx else bx
        max_x = bx if ax < bx else ax
        min_y = ay if ay < by else by
        max_y = by if ay < by else ay

        for left, top, right, bottom in rect_data:
            if (right < min_x or left > max_x or
                    bottom < min_y or top > max_y):
                continue
            if cls._segment_intersects_rect_interior_xy(
                    ax, ay, bx, by, left, top, right, bottom):
                return False

        if clearance is None:
            clearance = cls.LINE_CLEARANCE
        cos_limit = cls.PARALLEL_ANGLE_COS
        sq_limit = 1e-12
        for (x1, y1, x2, y2, seg_min_x, seg_max_x,
             seg_min_y, seg_max_y, svx, svy, seg_len) in prepared_segments:
            if (min_x - seg_max_x >= clearance or
                    seg_min_x - max_x >= clearance or
                    min_y - seg_max_y >= clearance or
                    seg_min_y - max_y >= clearance):
                continue
            if ((ax - x1) ** 2 + (ay - y1) ** 2 < sq_limit or
                    (ax - x2) ** 2 + (ay - y2) ** 2 < sq_limit or
                    (bx - x1) ** 2 + (by - y1) ** 2 < sq_limit or
                    (bx - x2) ** 2 + (by - y2) ** 2 < sq_limit):
                return False
            if abs(vx * svx + vy * svy) < cos_limit * length * seg_len:
                continue
            if cls._segments_distance_num(
                    ax, ay, bx, by, x1, y1, x2, y2) < clearance:
                return False
        return True

    @classmethod
    def _segments_conflict(cls, p1, p2, q1, q2, clearance):
        """True se os trechos são justapostos/paralelos e próximos demais.

        Cruzamentos em ângulo significativo não são considerados
        justaposição; apenas trechos quase paralelos (inclusive sobrepostos).
        """
        v1x = p2.x() - p1.x()
        v1y = p2.y() - p1.y()
        v2x = q2.x() - q1.x()
        v2y = q2.y() - q1.y()
        l1 = math.hypot(v1x, v1y)
        l2 = math.hypot(v2x, v2y)
        if l1 < 1e-9 or l2 < 1e-9:
            return False

        # Rejeição rápida por caixa delimitadora (feita antes das demais
        # verificações por ser o caso mais comum e mais barato).
        if (min(p1.x(), p2.x()) - max(q1.x(), q2.x()) >= clearance or
                min(q1.x(), q2.x()) - max(p1.x(), p2.x()) >= clearance or
                min(p1.y(), p2.y()) - max(q1.y(), q2.y()) >= clearance or
                min(q1.y(), q2.y()) - max(p1.y(), p2.y()) >= clearance):
            return False

        # Duas linhas não devem partir/chegar exatamente no mesmo ponto de
        # encosto: mesmo divergindo depois, ficariam sobrepostas na origem.
        if (min(math.hypot(p1.x() - q1.x(), p1.y() - q1.y()),
                math.hypot(p1.x() - q2.x(), p1.y() - q2.y()),
                math.hypot(p2.x() - q1.x(), p2.y() - q1.y()),
                math.hypot(p2.x() - q2.x(), p2.y() - q2.y())) < 1e-6):
            return True

        dot = abs(v1x * v2x + v1y * v2y)
        if dot < cls.PARALLEL_ANGLE_COS * l1 * l2:
            return False

        return cls._segments_distance(p1, p2, q1, q2) < clearance

    @staticmethod
    def _side_center_anchors(rect):
        """Pontos de ancoragem no centro de cada uma das quatro bordas."""
        cx = rect.center().x()
        cy = rect.center().y()
        return [
            QPointF(rect.right(), cy),
            QPointF(rect.left(), cy),
            QPointF(cx, rect.bottom()),
            QPointF(cx, rect.top()),
        ]

    @classmethod
    def _anchor_candidates(cls, rect):
        """Âncoras principais + âncoras extras para desafogar conexões."""
        primary = cls._side_center_anchors(rect)
        candidates = [(point, 0.0) for point in primary]
        extra = []
        for frac in (1.0 / 3.0, 2.0 / 3.0):
            y = rect.top() + rect.height() * frac
            extra.append(QPointF(rect.right(), y))
            extra.append(QPointF(rect.left(), y))
        for frac in (1.0 / 3.0, 2.0 / 3.0):
            x = rect.left() + rect.width() * frac
            extra.append(QPointF(x, rect.bottom()))
            extra.append(QPointF(x, rect.top()))
        for point in extra:
            if any(abs(point.x() - p.x()) < 1e-6 and
                   abs(point.y() - p.y()) < 1e-6 for p in primary):
                continue
            candidates.append((point, cls.SECONDARY_ANCHOR_PENALTY))
        return candidates

    @staticmethod
    def _anchor_exits_outward(anchor, other, rect):
        """True se a direção anchor->other sai para fora da borda do objeto."""
        eps = 1e-6
        if abs(anchor.x() - rect.right()) < eps:
            return other.x() > anchor.x() + eps
        if abs(anchor.x() - rect.left()) < eps:
            return other.x() < anchor.x() - eps
        if abs(anchor.y() - rect.bottom()) < eps:
            return other.y() > anchor.y() + eps
        if abs(anchor.y() - rect.top()) < eps:
            return other.y() < anchor.y() - eps
        return True

    @staticmethod
    def _segment_intersects_rect_interior_xy(x1, y1, x2, y2,
                                             left, top, right, bottom):
        """Versão numérica de _segment_intersects_rect_interior."""
        eps = 1e-9
        dx = x2 - x1
        dy = y2 - y1
        t_min, t_max = 0.0, 1.0

        for coord, delta, lo, hi in (
            (x1, dx, left, right),
            (y1, dy, top, bottom),
        ):
            if abs(delta) < eps:
                if not (lo < coord < hi):
                    return False
                continue
            t1 = (lo - coord) / delta
            t2 = (hi - coord) / delta
            if t1 > t2:
                t1, t2 = t2, t1
            if t1 > t_min:
                t_min = t1
            if t2 < t_max:
                t_max = t2
            if t_max <= t_min + eps:
                return False

        return (t_max - t_min) > eps and t_max > eps and t_min < 1.0 - eps

    @staticmethod
    def _segment_intersects_rect_interior(p1, p2, rect):
        """True se o segmento p1-p2 atravessa o interior do retângulo."""
        return SmartConnection._segment_intersects_rect_interior_xy(
            p1.x(), p1.y(), p2.x(), p2.y(),
            rect.left(), rect.top(), rect.right(), rect.bottom())

    @classmethod
    def _point_in_rect_interior(cls, point, rect):
        return (rect.left() < point.x() < rect.right() and
                rect.top() < point.y() < rect.bottom())

    def _segment_clear(self, p1, p2, source_rect, target_rect, obstacles,
                       connection_segments=None):
        """Verifica se o segmento não cruza objetos/linhas próximas."""
        if abs(p2.x() - p1.x()) < 1e-9 and abs(p2.y() - p1.y()) < 1e-9:
            return False

        seg_left = min(p1.x(), p2.x()) - 1e-6
        seg_right = max(p1.x(), p2.x()) + 1e-6
        seg_top = min(p1.y(), p2.y()) - 1e-6
        seg_bottom = max(p1.y(), p2.y()) + 1e-6

        for rect in obstacles:
            if (rect.right() < seg_left or rect.left() > seg_right or
                    rect.bottom() < seg_top or rect.top() > seg_bottom):
                continue
            if self._segment_intersects_rect_interior(p1, p2, rect):
                return False

        for rect in (source_rect, target_rect):
            if self._segment_intersects_rect_interior(p1, p2, rect):
                return False

        if connection_segments:
            for q1, q2 in connection_segments:
                if self._segments_conflict(
                        p1, p2, q1, q2, self.LINE_CLEARANCE):
                    return False
        return True

    def _collect_obstacle_rects(self, bounds, margin):
        """Coleta retângulos dos objetos que podem obstruir a conexão."""
        if not self.source.scene():
            return []

        from items.shapes import StyledNode
        from items.base_node import MindMapNode
        from items.media import MediaItem

        if bounds is None:
            items = self.source.scene().items()
        else:
            items = self.source.scene().items(bounds)

        obstacles = []
        for item in items:
            if item in (self, self.source, self.target):
                continue
            if isinstance(item, (StyledNode, MindMapNode, MediaItem)):
                if not item.isVisible():
                    continue
                rect = item.sceneBoundingRect().adjusted(
                    -margin, -margin, margin, margin)
                obstacles.append(rect)
        return obstacles

    # ------------------------------------------------------------------
    # CACHE DAS OUTRAS CONEXÕES
    # ------------------------------------------------------------------
    def _refresh_collider_cache(self):
        path = self.path()
        if path.isEmpty():
            self._collider_segments = []
            self._collider_polyline = []
            return

        # Nos estilos retos/ortogonais a geometria real é a própria polilinha
        # da rota. Amostrar os cantos arredondados criava pequenos trechos
        # diagonais que podiam ser confundidos com linhas paralelas próximas
        # perto de um cruzamento perpendicular (falso positivo).
        if (self.style_mode in (self.STYLE_ORTHOGONAL, self.STYLE_FREE)
                and len(self._route_points) >= 2):
            simplified = [QPointF(p) for p in self._route_points]
        else:
            length = path.length()
            if length < 1e-6:
                self._collider_segments = []
                self._collider_polyline = []
                return
            samples = max(2, min(400, int(length / 4.0) + 1))
            points = [path.pointAtPercent(i / samples)
                      for i in range(samples + 1)]
            simplified = self._simplify_rdp(points, 1.0)
        segments = []
        for a, b in zip(simplified, simplified[1:]):
            if math.hypot(b.x() - a.x(), b.y() - a.y()) > 1e-7:
                segments.append((a, b))
        self._collider_segments = segments
        self._collider_polyline = simplified

    @staticmethod
    def _simplify_rdp(points, epsilon):
        """Simplificação Ramer-Douglas-Peucker para gerar contornos leves."""
        if len(points) <= 2:
            return list(points)
        keep = [False] * len(points)
        keep[0] = keep[-1] = True
        stack = [(0, len(points) - 1)]
        while stack:
            start, end = stack.pop()
            if end <= start + 1:
                continue
            a = points[start]
            b = points[end]
            max_dist = -1.0
            max_index = -1
            for i in range(start + 1, end):
                dist = SmartConnection._point_segment_distance(
                    points[i], a, b)
                if dist > max_dist:
                    max_dist = dist
                    max_index = i
            if max_dist > epsilon and max_index >= 0:
                keep[max_index] = True
                stack.append((start, max_index))
                stack.append((max_index, end))
        return [p for p, flag in zip(points, keep) if flag]

    def _collect_connection_data(self, bounds):
        """Retorna (segmentos, polilinhas) das outras conexões da cena."""
        segments = []
        polylines = []
        if not self.source or not self.source.scene():
            return segments, polylines

        scene = self.source.scene()
        padding = (self.LINE_CLEARANCE + self.CONNECTION_OFFSET + 4.0)
        for item in scene.items():
            if item is self or not isinstance(item, SmartConnection):
                continue
            if not item.isVisible():
                continue
            if bounds is not None:
                # QRectF de um segmento perfeitamente horizontal/vertical tem
                # altura/largura zero e é considerado vazio por intersects();
                # por isso a pequena folga garante uma caixa não vazia.
                bbox = item.path().boundingRect().adjusted(
                    -0.5, -0.5, 0.5, 0.5)
                if not bbox.intersects(bounds.adjusted(
                        -padding, -padding, padding, padding)):
                    continue
            item_segments = getattr(item, "_collider_segments", None)
            if item_segments is None or (
                    not item_segments and not item.path().isEmpty()):
                item._refresh_collider_cache()
                item_segments = item._collider_segments
            if not item_segments:
                continue
            segments.extend(item_segments)
            poly = getattr(item, "_collider_polyline", None) or []
            if len(poly) >= 2:
                polylines.append(poly)
        return segments, polylines

    def _connection_barrier_points(self, polylines):
        """Gera vértices de desvio ao redor das outras linhas."""
        points = []
        offset = self.CONNECTION_OFFSET
        for poly in polylines:
            if len(poly) < 2:
                continue
            for a, b in zip(poly, poly[1:]):
                dx = b.x() - a.x()
                dy = b.y() - a.y()
                length = math.hypot(dx, dy)
                if length < 1e-6:
                    continue
                ux = dx / length
                uy = dy / length
                nx = -uy
                ny = ux
                for p in (a, b):
                    points.append(QPointF(p.x() + nx * offset,
                                          p.y() + ny * offset))
                    points.append(QPointF(p.x() - nx * offset,
                                          p.y() - ny * offset))
                # Pontas além dos extremos ajudam a contornar a linha.
                points.append(QPointF(a.x() - ux * offset,
                                      a.y() - uy * offset))
                points.append(QPointF(b.x() + ux * offset,
                                      b.y() + uy * offset))

        unique = []
        seen = set()
        for point in points:
            key = (round(point.x(), 2), round(point.y(), 2))
            if key in seen:
                continue
            seen.add(key)
            unique.append(point)
        return unique

    # ------------------------------------------------------------------
    # MENOR CAMINHO COM VISIBILIDADE
    # ------------------------------------------------------------------
    def _compute_shortest_route(self, source_rect, target_rect):
        """Retorna a lista de pontos do caminho mais simples possível."""
        margin = self.ROUTE_MARGIN
        primary_s = self._side_center_anchors(source_rect)
        primary_t = self._side_center_anchors(target_rect)
        src_candidates = self._anchor_candidates(source_rect)
        tgt_candidates = self._anchor_candidates(target_rect)
        src_all = [p for p, _ in src_candidates]
        tgt_all = [p for p, _ in tgt_candidates]
        src_penalties = [pen for _, pen in src_candidates]
        tgt_penalties = [pen for _, pen in tgt_candidates]

        base_bounds = source_rect.united(target_rect)
        query_bounds = base_bounds.adjusted(
            -(margin + self.CONNECTION_OFFSET),
            -(margin + self.CONNECTION_OFFSET),
            margin + self.CONNECTION_OFFSET,
            margin + self.CONNECTION_OFFSET)

        # 1a) Caminho direto usando as âncoras padrão (centro dos lados).
        obstacles = self._collect_obstacle_rects(query_bounds, margin)
        conn_segs, _ = self._collect_connection_data(query_bounds)
        best = None
        for start in primary_s:
            for end in primary_t:
                if not self._anchor_exits_outward(start, end, source_rect):
                    continue
                if not self._anchor_exits_outward(end, start, target_rect):
                    continue
                if not self._segment_clear(
                        start, end, source_rect, target_rect, obstacles,
                        conn_segs):
                    continue
                distance = math.hypot(end.x() - start.x(), end.y() - start.y())
                if best is None or distance < best[0] - 1e-6:
                    best = (distance, start, end)
        if best is not None:
            return [best[1], best[2]]

        # 1b) Caminho direto usando também âncoras extras.
        best = None
        for start, s_pen in src_candidates:
            for end, t_pen in tgt_candidates:
                if not self._anchor_exits_outward(start, end, source_rect):
                    continue
                if not self._anchor_exits_outward(end, start, target_rect):
                    continue
                if not self._segment_clear(
                        start, end, source_rect, target_rect, obstacles,
                        conn_segs):
                    continue
                distance = math.hypot(end.x() - start.x(), end.y() - start.y())
                cost = distance + s_pen + t_pen
                if best is None or cost < best[0] - 1e-6:
                    best = (cost, start, end)
        if best is not None:
            return [best[1], best[2]]

        # 1c) Se todos os pontos de encosto de um dos lados estiverem dentro
        # de outro objeto (objetos sobrepostos, por exemplo), não há caminho
        # livre possível: evita montar o grafo de visibilidade inteiro.
        all_obstacles = self._collect_obstacle_rects(None, margin)
        if (not any(not self._anchor_blocked_by_rects(p, all_obstacles)
                    for p, _ in src_candidates) or
                not any(not self._anchor_blocked_by_rects(p, all_obstacles)
                        for p, _ in tgt_candidates)):
            best_any = None
            for start in primary_s:
                for end in primary_t:
                    distance = math.hypot(
                        end.x() - start.x(), end.y() - start.y())
                    if best_any is None or distance < best_any[0]:
                        best_any = (distance, start, end)
            if best_any is not None:
                return [best_any[1], best_any[2]]
            return None

        # 2) Caminho com desvios: grafo de visibilidade com cantos dos
        #    objetos, contornos das outras linhas e âncoras.
        for extra in (120.0, 400.0):
            bounds = base_bounds.adjusted(
                -(margin + extra), -(margin + extra),
                margin + extra, margin + extra)
            obstacles = self._collect_obstacle_rects(bounds, margin)
            conn_segs, conn_polys = self._collect_connection_data(bounds)
            barriers = self._connection_barrier_points(conn_polys)
            route = self._shortest_visibility_path(
                source_rect, target_rect,
                src_all, tgt_all, obstacles,
                conn_segs, barriers,
                src_penalties, tgt_penalties)
            if route:
                return route

        obstacles = self._collect_obstacle_rects(None, margin)
        conn_segs, conn_polys = self._collect_connection_data(None)
        barriers = self._connection_barrier_points(conn_polys)
        route = self._shortest_visibility_path(
            source_rect, target_rect,
            src_all, tgt_all, obstacles,
            conn_segs, barriers,
            src_penalties, tgt_penalties)
        if route:
            return route

        # 3) Último recurso: desviar apenas dos objetos (caso extremo em que
        #    não existe trajeto livre em relação às outras linhas).
        route = self._shortest_visibility_path(
            source_rect, target_rect,
            src_all, tgt_all, obstacles,
            None, None,
            src_penalties, tgt_penalties)
        if route:
            return route

        # 4) Fallback: menor segmento direto entre as bordas.
        best_any = None
        for start in primary_s:
            for end in primary_t:
                distance = math.hypot(end.x() - start.x(), end.y() - start.y())
                if best_any is None or distance < best_any[0]:
                    best_any = (distance, start, end)
        if best_any is not None:
            return [best_any[1], best_any[2]]
        return None

    def _shortest_visibility_path(self, source_rect, target_rect,
                                  source_anchors, target_anchors, obstacles,
                                  connection_segments=None,
                                  barrier_points=None,
                                  source_penalties=None,
                                  target_penalties=None):
        """Menor caminho poligonal usando grafo de visibilidade com curvas
        penalizadas (para evitar curvas desnecessárias)."""
        vertices = []
        kinds = []
        penalties = []
        seen = set()

        if source_penalties is None:
            source_penalties = [0.0] * len(source_anchors)
        if target_penalties is None:
            target_penalties = [0.0] * len(target_anchors)

        def add_vertex(x, y, kind, penalty=0.0, dedup=False):
            if dedup:
                key = (round(x, 4), round(y, 4))
                if key in seen:
                    return
                seen.add(key)
            vertices.append((x, y))
            kinds.append(kind)
            penalties.append(penalty)

        for point, penalty in zip(source_anchors, source_penalties):
            add_vertex(point.x(), point.y(), 's', penalty)
            seen.add((round(point.x(), 4), round(point.y(), 4)))
        for point, penalty in zip(target_anchors, target_penalties):
            add_vertex(point.x(), point.y(), 't', penalty)
            seen.add((round(point.x(), 4), round(point.y(), 4)))

        for rect in obstacles:
            for corner in (
                (rect.left(), rect.top()),
                (rect.right(), rect.top()),
                (rect.right(), rect.bottom()),
                (rect.left(), rect.bottom()),
            ):
                point = QPointF(corner[0], corner[1])
                if any(self._point_in_rect_interior(point, other)
                       for other in obstacles):
                    continue
                if (self._point_in_rect_interior(point, source_rect) or
                        self._point_in_rect_interior(point, target_rect)):
                    continue
                add_vertex(corner[0], corner[1], 'o', 0.0, dedup=True)

        for point in barrier_points or ():
            if any(self._point_in_rect_interior(point, other)
                   for other in obstacles):
                continue
            if (self._point_in_rect_interior(point, source_rect) or
                    self._point_in_rect_interior(point, target_rect)):
                continue
            add_vertex(point.x(), point.y(), 'b', 0.0, dedup=True)

        n = len(vertices)
        if n < 2:
            return None

        def point(index):
            return QPointF(vertices[index][0], vertices[index][1])

        def direction_bucket(p1, p2):
            angle = math.atan2(p2.y() - p1.y(), p2.x() - p1.x())
            return int(round(angle / (math.pi / 8.0))) % 16

        rect_data = [
            (rect.left(), rect.top(), rect.right(), rect.bottom())
            for rect in obstacles
        ]
        rect_data.append((source_rect.left(), source_rect.top(),
                          source_rect.right(), source_rect.bottom()))
        rect_data.append((target_rect.left(), target_rect.top(),
                          target_rect.right(), target_rect.bottom()))
        prepared_segments = self._prepare_generic_segments(
            connection_segments)
        point_cache = [QPointF(v[0], v[1]) for v in vertices]

        adjacency = [[] for _ in range(n)]
        for i in range(n):
            for j in range(i + 1, n):
                if kinds[i] == 's' and kinds[j] == 's':
                    continue
                if kinds[i] == 't' and kinds[j] == 't':
                    continue
                p1 = point_cache[i]
                p2 = point_cache[j]
                if kinds[i] == 's' and not self._anchor_exits_outward(
                        p1, p2, source_rect):
                    continue
                if kinds[j] == 's' and not self._anchor_exits_outward(
                        p2, p1, source_rect):
                    continue
                if kinds[i] == 't' and not self._anchor_exits_outward(
                        p1, p2, target_rect):
                    continue
                if kinds[j] == 't' and not self._anchor_exits_outward(
                        p2, p1, target_rect):
                    continue
                if not self._fast_generic_edge_clear(
                        p1, p2, rect_data, prepared_segments):
                    continue
                weight = math.hypot(p2.x() - p1.x(), p2.y() - p1.y()) + 0.001
                dir_ij = direction_bucket(p1, p2)
                dir_ji = (dir_ij + 8) % 16
                adjacency[i].append((j, weight, dir_ij))
                adjacency[j].append((i, weight, dir_ji))

        target_points = [point(i) for i, kind in enumerate(kinds) if kind == 't']

        def heuristic(index):
            x, y = vertices[index]
            best = math.inf
            for target in target_points:
                d = math.hypot(target.x() - x, target.y() - y)
                if d < best:
                    best = d
            return best

        # Estado: (vértice, direção de chegada 0..15 ou 16 = inicial).
        dist = [[math.inf] * 17 for _ in range(n)]
        previous = {}
        heap = []
        counter = 0
        for i, kind in enumerate(kinds):
            if kind != 's':
                continue
            initial_cost = penalties[i]
            dist[i][16] = initial_cost
            f = initial_cost + heuristic(i)
            heapq.heappush(heap, (f, counter, i, 16))
            counter += 1

        goal = None
        while heap:
            f, _, u, incoming = heapq.heappop(heap)
            g = dist[u][incoming]
            if f > g + heuristic(u) + 1e-6:
                continue
            if kinds[u] == 't':
                goal = (u, incoming)
                break
            for v, weight, dir_uv in adjacency[u]:
                bend = self.BEND_PENALTY if (
                    incoming != 16 and dir_uv != incoming) else 0.0
                extra = penalties[v] if kinds[v] == 't' else 0.0
                candidate = g + weight + bend + extra
                if candidate < dist[v][dir_uv] - 1e-9:
                    dist[v][dir_uv] = candidate
                    previous[(v, dir_uv)] = (u, incoming)
                    f_new = candidate + heuristic(v)
                    heapq.heappush(heap, (f_new, counter, v, dir_uv))
                    counter += 1

        if goal is None:
            return None

        indices = []
        state = goal
        while state is not None:
            indices.append(state[0])
            state = previous.get(state)
        indices.reverse()
        points = [point(i) for i in indices]
        return self._simplify_polyline(points)

    @staticmethod
    def _simplify_polyline(points):
        """Remove pontos repetidos e vértices colineares do caminho."""
        cleaned = []
        for point in points:
            if (not cleaned or
                    abs(point.x() - cleaned[-1].x()) > 1e-6 or
                    abs(point.y() - cleaned[-1].y()) > 1e-6):
                cleaned.append(point)
        if len(cleaned) <= 2:
            return cleaned
        result = [cleaned[0]]
        for index in range(1, len(cleaned) - 1):
            a = result[-1]
            b = cleaned[index]
            c = cleaned[index + 1]
            cross = ((b.x() - a.x()) * (c.y() - b.y()) -
                     (b.y() - a.y()) * (c.x() - b.x()))
            dot = ((b.x() - a.x()) * (c.x() - b.x()) +
                   (b.y() - a.y()) * (c.y() - b.y()))
            if abs(cross) < 1e-6 and dot >= 0:
                continue
            result.append(b)
        result.append(cleaned[-1])
        return result

    # ------------------------------------------------------------------
    # ROTEAMENTO ORTOGONAL (RETAS COM CURVAS DE 90 GRAUS)
    # ------------------------------------------------------------------
    @classmethod
    def _prepare_fast_segments(cls, connection_segments):
        """Pré-processa segmentos para checagem rápida em rotas ortogonais."""
        prepared = []
        cos_limit = cls.PARALLEL_ANGLE_COS
        for q1, q2 in connection_segments or ():
            x1 = q1.x()
            y1 = q1.y()
            x2 = q2.x()
            y2 = q2.y()
            vx = x2 - x1
            vy = y2 - y1
            length = math.hypot(vx, vy)
            if length < 1e-9:
                continue
            prepared.append((
                x1, y1, x2, y2,
                min(x1, x2), max(x1, x2),
                min(y1, y2), max(y1, y2),
                abs(vx) >= cos_limit * length,
                abs(vy) >= cos_limit * length,
            ))
        return prepared

    @classmethod
    def _fast_orthogonal_edge_clear(cls, p1, p2, rect_data,
                                    prepared_segments):
        """Versão numérica de _segment_clear para arestas horizontais/verticais."""
        ax = p1.x()
        ay = p1.y()
        bx = p2.x()
        by = p2.y()
        if abs(bx - ax) < 1e-9 and abs(by - ay) < 1e-9:
            return False

        horizontal = abs(by - ay) < 1e-9
        min_x = ax if ax < bx else bx
        max_x = bx if ax < bx else ax
        min_y = ay if ay < by else by
        max_y = by if ay < by else ay
        eps = 1e-9

        for left, top, right, bottom in rect_data:
            if horizontal:
                if not (top < ay < bottom):
                    continue
                if min(max_x, right) - max(min_x, left) > eps:
                    return False
            else:
                if not (left < ax < right):
                    continue
                if min(max_y, bottom) - max(min_y, top) > eps:
                    return False

        clearance = cls.LINE_CLEARANCE
        sq_limit = 1e-12
        for (x1, y1, x2, y2, seg_min_x, seg_max_x,
             seg_min_y, seg_max_y, near_horizontal,
             near_vertical) in prepared_segments:
            if (min_x - seg_max_x >= clearance or
                    seg_min_x - max_x >= clearance or
                    min_y - seg_max_y >= clearance or
                    seg_min_y - max_y >= clearance):
                continue
            # Encostos exatamente no mesmo ponto continuam proibidos,
            # independentemente do ângulo entre os trechos.
            if ((ax - x1) ** 2 + (ay - y1) ** 2 < sq_limit or
                    (ax - x2) ** 2 + (ay - y2) ** 2 < sq_limit or
                    (bx - x1) ** 2 + (by - y1) ** 2 < sq_limit or
                    (bx - x2) ** 2 + (by - y2) ** 2 < sq_limit):
                return False
            if horizontal:
                if not near_horizontal:
                    continue
            elif not near_vertical:
                continue
            if cls._segments_distance(
                    p1, p2, QPointF(x1, y1), QPointF(x2, y2)) < clearance:
                return False
        return True

    def _orthogonal_barrier_coords(self, conn_polys, bounds):
        """Coordenadas úteis para desviar de outras linhas em rotas ortogonais.

        Em vez de cruzar todos os pontos de barreira em ambos os eixos (o que
        gerava uma grade gigantesca), adiciona apenas os afastamentos no eixo
        perpendicular relevante para trechos quase horizontais/verticais.
        Segmentos diagonais não conflitam com trechos ortogonais (cruzam em
        ângulo significativo), então não precisam gerar coordenadas.
        """
        xs = set()
        ys = set()
        offset = self.CONNECTION_OFFSET
        pad = offset + self.LINE_CLEARANCE + 4.0
        axis_limit = math.tan(math.radians(self.PARALLEL_ANGLE_DEG))

        def add_x(value):
            if bounds is None or (bounds.left() - 1e-6 <= value <=
                                  bounds.right() + 1e-6):
                xs.add(round(float(value), 6))

        def add_y(value):
            if bounds is None or (bounds.top() - 1e-6 <= value <=
                                  bounds.bottom() + 1e-6):
                ys.add(round(float(value), 6))

        for poly in conn_polys or ():
            if len(poly) < 2:
                continue
            for a, b in zip(poly, poly[1:]):
                dx = b.x() - a.x()
                dy = b.y() - a.y()
                if math.hypot(dx, dy) < 1e-6:
                    continue
                min_x = min(a.x(), b.x())
                max_x = max(a.x(), b.x())
                min_y = min(a.y(), b.y())
                max_y = max(a.y(), b.y())
                if bounds is not None and (
                        max_x + pad < bounds.left() or
                        min_x - pad > bounds.right() or
                        max_y + pad < bounds.top() or
                        min_y - pad > bounds.bottom()):
                    continue

                near_horizontal = abs(dy) <= abs(dx) * axis_limit
                near_vertical = abs(dx) <= abs(dy) * axis_limit
                if near_horizontal:
                    for y in (a.y() - offset, a.y() + offset,
                              b.y() - offset, b.y() + offset):
                        add_y(y)
                    for x in (a.x() - offset, a.x() + offset,
                              b.x() - offset, b.x() + offset):
                        add_x(x)
                if near_vertical:
                    for x in (a.x() - offset, a.x() + offset,
                              b.x() - offset, b.x() + offset):
                        add_x(x)
                    for y in (a.y() - offset, a.y() + offset,
                              b.y() - offset, b.y() + offset):
                        add_y(y)
        return xs, ys

    @classmethod
    def _quick_orthogonal_route(cls, source_candidates, target_candidates,
                                source_rect, target_rect, rect_data,
                                prepared_segments):
        """Tenta rotas ortogonais simples (retas, L ou Z) antes do A*.

        A grande maioria das conexões tem um trajeto óbvio de 0 a 2 curvas;
        resolvê-lo numericamente evita construir e explorar a grade do A*.
        """
        def prepare(raw_points):
            pts = cls._simplify_polyline(
                [QPointF(p) for p in raw_points])
            if len(pts) < 2:
                return None
            if not cls._anchor_exits_outward(
                    pts[0], pts[1], source_rect):
                return None
            if not cls._anchor_exits_outward(
                    pts[-1], pts[-2], target_rect):
                return None
            for a, b in zip(pts, pts[1:]):
                if (abs(a.x() - b.x()) > 1e-9 and
                        abs(a.y() - b.y()) > 1e-9):
                    return None
                if not cls._fast_orthogonal_edge_clear(
                        a, b, rect_data, prepared_segments):
                    return None
            return pts

        pairs = []
        for source_point, source_pen in source_candidates:
            for target_point, target_pen in target_candidates:
                cost = (source_pen + target_pen +
                        abs(target_point.x() - source_point.x()) +
                        abs(target_point.y() - source_point.y()))
                pairs.append((cost, source_point, target_point))
        pairs.sort(key=lambda entry: entry[0])

        # 1) Segmento reto alinhado horizontal/verticalmente.
        for _, start, end in pairs:
            if (abs(start.x() - end.x()) < 1e-9 or
                    abs(start.y() - end.y()) < 1e-9):
                pts = prepare([start, end])
                if pts:
                    return pts

        # 2) Caminho em L (uma curva).
        for _, start, end in pairs:
            for corner in (QPointF(end.x(), start.y()),
                           QPointF(start.x(), end.y())):
                pts = prepare([start, corner, end])
                if pts:
                    return pts

        # 3) Caminho em Z (duas curvas), horizontal ou vertical, incluindo
        # desvios por fora das âncoras (necessário quando as duas âncoras
        # apontam para o mesmo lado, por exemplo topo com topo).
        detour = cls.ROUTE_MARGIN + cls.LINE_CLEARANCE + 4.0
        for _, start, end in pairs:
            if abs(start.y() - end.y()) >= 1e-9:
                mid_xs = (
                    (start.x() + end.x()) / 2.0,
                    min(start.x(), end.x()) - detour,
                    max(start.x(), end.x()) + detour,
                )
                for mid_x in mid_xs:
                    pts = prepare([
                        start,
                        QPointF(mid_x, start.y()),
                        QPointF(mid_x, end.y()),
                        end,
                    ])
                    if pts:
                        return pts
            if abs(start.x() - end.x()) >= 1e-9:
                mid_ys = (
                    (start.y() + end.y()) / 2.0,
                    min(start.y(), end.y()) - detour,
                    max(start.y(), end.y()) + detour,
                )
                for mid_y in mid_ys:
                    pts = prepare([
                        start,
                        QPointF(start.x(), mid_y),
                        QPointF(end.x(), mid_y),
                        end,
                    ])
                    if pts:
                        return pts
        return None

    @staticmethod
    def _anchor_blocked_by_rects(anchor, rects):
        """True se a âncora está estritamente dentro de algum obstáculo."""
        x = anchor.x()
        y = anchor.y()
        for rect in rects:
            if (rect.left() + 1e-6 < x < rect.right() - 1e-6 and
                    rect.top() + 1e-6 < y < rect.bottom() - 1e-6):
                return True
        return False

    def _compute_orthogonal_fallback_route(self, source_rect, target_rect):
        """Rota ortogonal de emergência quando não há caminho totalmente livre.

        Escolhe, entre caminhos em L/Z formados pelas âncoras, o que menos
        colide com objetos/outras linhas. Garante que o estilo ortogonal nunca
        degrade para uma linha diagonal.
        """
        source_candidates = self._anchor_candidates(source_rect)
        target_candidates = self._anchor_candidates(target_rect)
        obstacles = self._collect_obstacle_rects(None, self.ROUTE_MARGIN)
        conn_segs, _ = self._collect_connection_data(None)
        rect_data = [
            (rect.left(), rect.top(), rect.right(), rect.bottom())
            for rect in obstacles
        ]
        rect_data.append((source_rect.left(), source_rect.top(),
                          source_rect.right(), source_rect.bottom()))
        rect_data.append((target_rect.left(), target_rect.top(),
                          target_rect.right(), target_rect.bottom()))
        prepared_segments = self._prepare_fast_segments(conn_segs)

        def blocked_edge(a, b):
            if (abs(a.x() - b.x()) < 1e-9 and
                    abs(a.y() - b.y()) < 1e-9):
                return 1
            return 0 if self._fast_orthogonal_edge_clear(
                a, b, rect_data, prepared_segments) else 1

        def score(raw_points):
            pts = self._simplify_polyline(
                [QPointF(p) for p in raw_points])
            if len(pts) < 2:
                return None
            if not self._anchor_exits_outward(
                    pts[0], pts[1], source_rect):
                return None
            if not self._anchor_exits_outward(
                    pts[-1], pts[-2], target_rect):
                return None
            blocked = 0
            length = 0.0
            for a, b in zip(pts, pts[1:]):
                if (abs(a.x() - b.x()) > 1e-9 and
                        abs(a.y() - b.y()) > 1e-9):
                    return None
                blocked += blocked_edge(a, b)
                length += abs(b.x() - a.x()) + abs(b.y() - a.y())
            bends = max(0, len(pts) - 2)
            total = blocked * 100000.0 + bends * self.BEND_PENALTY + length
            return total, pts

        # Avalia primeiro os pares mais próximos (e âncoras principais antes
        # das extras); isso mantém o custo do fallback baixo mesmo em mapas
        # com muitos objetos.
        pairs = []
        for start, start_pen in source_candidates:
            for end, end_pen in target_candidates:
                cost = (start_pen + end_pen +
                        abs(end.x() - start.x()) + abs(end.y() - start.y()))
                pairs.append((cost, start, end, start_pen, end_pen))
        pairs.sort(key=lambda entry: entry[0])

        best = None
        detour = self.ROUTE_MARGIN + self.LINE_CLEARANCE + 4.0
        for _, start, end, start_pen, end_pen in pairs[:24]:
            raw_candidates = [
                [start, end],
                [start, QPointF(end.x(), start.y()), end],
                [start, QPointF(start.x(), end.y()), end],
            ]
            if abs(start.y() - end.y()) > 1e-9:
                for mid_x in (
                    (start.x() + end.x()) / 2.0,
                    min(start.x(), end.x()) - detour,
                    max(start.x(), end.x()) + detour,
                ):
                    raw_candidates.append([
                        start,
                        QPointF(mid_x, start.y()),
                        QPointF(mid_x, end.y()),
                        end,
                    ])
            if abs(start.x() - end.x()) > 1e-9:
                for mid_y in (
                    (start.y() + end.y()) / 2.0,
                    min(start.y(), end.y()) - detour,
                    max(start.y(), end.y()) + detour,
                ):
                    raw_candidates.append([
                        start,
                        QPointF(start.x(), mid_y),
                        QPointF(end.x(), mid_y),
                        end,
                    ])
            for raw in raw_candidates:
                result = score(raw)
                if result is None:
                    continue
                total = result[0] + start_pen + end_pen
                if best is None or total < best[0] - 1e-6:
                    best = (total, result[1])
        if best is not None:
            return best[1]

        # Último recurso garantido: L simples entre as âncoras voltadas uma
        # para a outra (sempre ortogonal).
        sc = source_rect.center()
        tc = target_rect.center()
        if abs(tc.x() - sc.x()) >= abs(tc.y() - sc.y()):
            start = QPointF(
                source_rect.right() if tc.x() >= sc.x()
                else source_rect.left(), sc.y())
            end = QPointF(
                target_rect.left() if tc.x() >= sc.x()
                else target_rect.right(), tc.y())
        else:
            start = QPointF(
                sc.x(), source_rect.bottom() if tc.y() >= sc.y()
                else source_rect.top())
            end = QPointF(
                tc.x(), target_rect.top() if tc.y() >= sc.y()
                else target_rect.bottom())
        if abs(start.x() - end.x()) < 1e-6 or abs(start.y() - end.y()) < 1e-6:
            return [start, end]
        return [
            start,
            QPointF(end.x(), start.y()),
            end,
        ]

    def _compute_orthogonal_route(self, source_rect, target_rect):
        """Menor caminho ortogonal livre, com preferência por menos curvas."""
        margin = self.ROUTE_MARGIN
        src_candidates = self._anchor_candidates(source_rect)
        tgt_candidates = self._anchor_candidates(target_rect)
        base_bounds = source_rect.united(target_rect)

        # Se todos os pontos de encosto de um dos lados estiverem dentro de
        # outro objeto (objetos sobrepostos, por exemplo), não existe rota
        # ortogonal livre: evita explorar a grade inteira do A* à toa.
        all_obstacles = self._collect_obstacle_rects(None, margin)
        if not any(not self._anchor_blocked_by_rects(p, all_obstacles)
                   for p, _ in src_candidates):
            return None
        if not any(not self._anchor_blocked_by_rects(p, all_obstacles)
                   for p, _ in tgt_candidates):
            return None

        budget = [self.ORTH_TOTAL_EXPANSIONS]

        def attempt(bounds, obstacles, conn_segs, conn_polys):
            # Mantém a precisão original das âncoras/bordas: arredondar podia
            # deslocar um ponto de encosto para dentro do nó, fazendo o
            # segmento ser rejeitado como se atravessasse o próprio objeto.
            def rnd(v):
                return float(v)

            xs = set()
            ys = set()
            for rect in obstacles:
                xs.add(rnd(rect.left()))
                xs.add(rnd(rect.right()))
                ys.add(rnd(rect.top()))
                ys.add(rnd(rect.bottom()))
            for p, _ in src_candidates:
                xs.add(rnd(p.x()))
                ys.add(rnd(p.y()))
            for p, _ in tgt_candidates:
                xs.add(rnd(p.x()))
                ys.add(rnd(p.y()))
            barrier_xs, barrier_ys = self._orthogonal_barrier_coords(
                conn_polys, bounds)
            xs.update(barrier_xs)
            ys.update(barrier_ys)
            # Coordenadas logo fora das bordas dos próprios objetos ligados.
            # Sem elas a grade não tinha como sair de uma âncora para fora e
            # contornar o outro objeto (ex.: topo -> topo).
            detour = self.CONNECTION_OFFSET
            for rect in (source_rect, target_rect):
                xs.add(rnd(rect.left() - detour))
                xs.add(rnd(rect.right() + detour))
                ys.add(rnd(rect.top() - detour))
                ys.add(rnd(rect.bottom() + detour))

            xs = sorted(xs)
            ys = sorted(ys)
            if not xs or not ys:
                return None

            x_idx = {v: i for i, v in enumerate(xs)}
            y_idx = {v: i for i, v in enumerate(ys)}
            nx = len(xs)
            ny = len(ys)
            rect_data = [
                (rect.left(), rect.top(), rect.right(), rect.bottom())
                for rect in obstacles
            ]
            rect_data.append((source_rect.left(), source_rect.top(),
                              source_rect.right(), source_rect.bottom()))
            rect_data.append((target_rect.left(), target_rect.top(),
                              target_rect.right(), target_rect.bottom()))
            prepared_segments = self._prepare_fast_segments(conn_segs)

            quick = self._quick_orthogonal_route(
                src_candidates, tgt_candidates, source_rect, target_rect,
                rect_data, prepared_segments)
            if quick:
                return quick

            anchor_points = set()
            start_pen = {}
            for p, pen in src_candidates:
                key = (rnd(p.x()), rnd(p.y()))
                anchor_points.add(key)
                if key not in start_pen or pen < start_pen[key]:
                    start_pen[key] = pen
            goal_pen = {}
            for p, pen in tgt_candidates:
                key = (rnd(p.x()), rnd(p.y()))
                anchor_points.add(key)
                if key not in goal_pen or pen < goal_pen[key]:
                    goal_pen[key] = pen

            target_coords = [(rnd(p.x()), rnd(p.y()))
                             for p, _ in tgt_candidates]
            validity_cache = {}
            heuristic_cache = {}
            edge_cache = {}

            def point_valid(xi, yi):
                key = (xi, yi)
                cached = validity_cache.get(key)
                if cached is not None:
                    return cached
                x = xs[xi]
                y = ys[yi]
                coord_key = (rnd(x), rnd(y))
                if coord_key in anchor_points:
                    validity_cache[key] = True
                    return True
                ok = True
                for rect in obstacles:
                    if (rect.left() + 1e-6 < x < rect.right() - 1e-6 and
                            rect.top() + 1e-6 < y < rect.bottom() - 1e-6):
                        ok = False
                        break
                if ok:
                    for rect in (source_rect, target_rect):
                        if (rect.left() - 1e-6 <= x <= rect.right() + 1e-6 and
                                rect.top() - 1e-6 <= y <= rect.bottom() + 1e-6):
                            ok = False
                            break
                validity_cache[key] = ok
                return ok

            def heuristic(xi, yi):
                key = (xi, yi)
                cached = heuristic_cache.get(key)
                if cached is not None:
                    return cached
                x = xs[xi]
                y = ys[yi]
                best = math.inf
                for tx, ty in target_coords:
                    d = abs(tx - x) + abs(ty - y)
                    if d < best:
                        best = d
                heuristic_cache[key] = best
                return best

            # Estado: (xi, yi, direção 0=direita, 1=esquerda, 2=baixo,
            # 3=cima, 4=inicial).
            g_score = {}
            came_from = {}
            heap = []
            counter = 0
            for key, pen in start_pen.items():
                xi = x_idx[key[0]]
                yi = y_idx[key[1]]
                state = (xi, yi, 4)
                g_score[state] = pen
                heapq.heappush(
                    heap, (pen + heuristic(xi, yi), counter, state))
                counter += 1

            goal = None
            expanded = 0
            max_expansions = self.ORTH_MAX_EXPANSIONS
            while heap:
                if (expanded >= max_expansions or budget[0] <= 0):
                    return None
                expanded += 1
                budget[0] -= 1
                f, _, state = heapq.heappop(heap)
                current_g = g_score.get(state)
                if current_g is None:
                    continue
                if f > current_g + heuristic(state[0], state[1]) + 1e-6:
                    continue
                xi, yi, incoming = state
                cur_key = (rnd(xs[xi]), rnd(ys[yi]))
                if incoming != 4 and cur_key in goal_pen:
                    goal = state
                    break

                cur_pt = QPointF(xs[xi], ys[yi])
                current_is_start = incoming == 4 and cur_key in start_pen
                cell_id = yi * nx + xi

                # Movimentos possíveis: apenas coordenadas vizinhas da grade.
                moves = []
                if xi > 0:
                    moves.append((xi - 1, yi, 1, xs[xi] - xs[xi - 1]))
                if xi + 1 < nx:
                    moves.append((xi + 1, yi, 0, xs[xi + 1] - xs[xi]))
                if yi > 0:
                    moves.append((xi, yi - 1, 3, ys[yi] - ys[yi - 1]))
                if yi + 1 < ny:
                    moves.append((xi, yi + 1, 2, ys[yi + 1] - ys[yi]))

                for nxi, nyi, new_dir, dist_step in moves:
                    if not point_valid(nxi, nyi):
                        continue
                    nxt_key = (rnd(xs[nxi]), rnd(ys[nyi]))
                    nxt_pt = None
                    if current_is_start or nxt_key in goal_pen:
                        nxt_pt = QPointF(xs[nxi], ys[nyi])
                        if current_is_start and not self._anchor_exits_outward(
                                cur_pt, nxt_pt, source_rect):
                            continue
                        if nxt_key in goal_pen:
                            if not self._anchor_exits_outward(
                                    nxt_pt, cur_pt, target_rect):
                                continue
                    elif nxt_key in start_pen:
                        continue

                    next_id = nyi * nx + nxi
                    edge_key = ((cell_id, next_id) if cell_id < next_id
                                else (next_id, cell_id))
                    clear = edge_cache.get(edge_key)
                    if clear is None:
                        if nxt_pt is None:
                            nxt_pt = QPointF(xs[nxi], ys[nyi])
                        clear = self._fast_orthogonal_edge_clear(
                            cur_pt, nxt_pt, rect_data, prepared_segments)
                        edge_cache[edge_key] = clear
                    if not clear:
                        continue

                    bend = self.BEND_PENALTY if (
                        incoming != 4 and new_dir != incoming) else 0.0
                    extra = goal_pen[nxt_key] if nxt_key in goal_pen else 0.0
                    tentative = current_g + dist_step + bend + extra
                    next_state = (nxi, nyi, new_dir)
                    if tentative < g_score.get(next_state, math.inf) - 1e-9:
                        g_score[next_state] = tentative
                        came_from[next_state] = state
                        f_new = tentative + heuristic(nxi, nyi)
                        heapq.heappush(heap, (f_new, counter, next_state))
                        counter += 1

            if goal is None:
                return None

            coords = []
            state = goal
            while state is not None:
                xi, yi, _ = state
                coords.append(QPointF(xs[xi], ys[yi]))
                state = came_from.get(state)
            coords.reverse()
            return self._simplify_polyline(coords)

        for extra in (60.0, 180.0, 500.0, None):
            if extra is None:
                bounds = None
            else:
                bounds = base_bounds.adjusted(
                    -(margin + extra), -(margin + extra),
                    margin + extra, margin + extra)
            obstacles = self._collect_obstacle_rects(bounds, margin)
            conn_segs, conn_polys = self._collect_connection_data(bounds)
            route = attempt(bounds, obstacles, conn_segs, conn_polys)
            if route:
                return route
        return None

    def _is_valid_point(self, point):
        """Verifica se um ponto tem coordenadas válidas."""
        return (isinstance(point.x(), (int, float)) and
                isinstance(point.y(), (int, float)) and
                not math.isnan(point.x()) and
                not math.isnan(point.y()) and
                not math.isinf(point.x()) and
                not math.isinf(point.y()))

    def paint(self, painter, option, widget=None):
        painter.setRenderHint(QPainter.Antialiasing)
        pen = QPen(self.pen())
        if option.state & QStyle.State_Selected:
            pen.setColor(QColor("#ff6b35"))
            pen.setWidth(max(5, int(pen.widthF()) + 2))
        pen.setCapStyle(Qt.RoundCap)
        pen.setJoinStyle(Qt.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        painter.drawPath(self.path())
