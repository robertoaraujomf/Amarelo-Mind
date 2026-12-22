from PySide6.QtWidgets import QGraphicsPathItem, QStyle
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QPen, QColor, QPainterPath, QPainter
import heapq
import math


class SmartConnection(QGraphicsPathItem):
    """Conexão entre dois objetos, com roteamento que desvia de terceiros."""

    STYLE_FREE = "free"
    STYLE_ORTHOGONAL = "orthogonal"
    STYLE_CURVED = "curved"

    STYLES = (STYLE_FREE, STYLE_ORTHOGONAL, STYLE_CURVED)
    STYLE_LABELS = {
        STYLE_FREE: "Retas livres",
        STYLE_ORTHOGONAL: "Retas, com curvas de 90 graus",
        STYLE_CURVED: "Curvas leves",
    }

    # Margem mínima entre a linha e os objetos que ela contorna.
    ROUTE_MARGIN = 14.0
    ORTH_RADIUS = 10.0
    CURVE_RADIUS = 26.0

    def __init__(self, source, target, style_mode=STYLE_FREE):
        super().__init__()
        self.source = source
        self.target = target
        if style_mode not in self.STYLES:
            style_mode = self.STYLE_FREE
        self.style_mode = style_mode
        # Azul conforme solicitado para o ícone de conexão
        self.setPen(QPen(QColor("#0078d4"), 3, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        self.setZValue(-1)  # Garante que a linha fique por baixo dos nós
        self.setAcceptHoverEvents(True)
        self.update_path()

    def mouseDoubleClickEvent(self, event):
        """Permite selecionar a linha apenas com duplo clique."""
        self.setFlag(QGraphicsPathItem.ItemIsSelectable, True)
        self.setSelected(True)
        event.accept()

    def set_style(self, style_mode):
        """Define o estilo visual da linha e recalcula o trajeto."""
        if style_mode not in self.STYLES:
            style_mode = self.STYLE_FREE
        if style_mode != self.style_mode:
            self.style_mode = style_mode
            self.update_path()
        else:
            self.update_path()

    # ------------------------------------------------------------------
    # ROTEAMENTO
    # ------------------------------------------------------------------
    def update_path(self, moving_node=None):
        """Atualiza o trajeto mais curto entre origem e destino.

        Qualquer estilo escolhido respeita o mesmo princípio: primeiro tenta o
        menor trajeto possível; se ele cruzar outro objeto, procura o menor
        desvio (com quantos vértices forem necessários) que não passe por cima
        nem por baixo de terceiros.
        """
        if not self.source or not self.target:
            return
        if not self.source.scene() or not self.target.scene():
            return

        source_rect = self.source.sceneBoundingRect()
        target_rect = self.target.sceneBoundingRect()

        points = self._compute_shortest_route(source_rect, target_rect)
        if self.style_mode == self.STYLE_ORTHOGONAL:
            orth_points = self._compute_orthogonal_route(source_rect, target_rect)
            if orth_points and len(orth_points) >= 2:
                points = orth_points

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
            points, source_rect, target_rect, obstacle_rects)
        self.setPath(path)

    def _build_path(self, points, source_rect, target_rect, obstacle_rects):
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
                        path, source_rect, target_rect, obstacle_rects):
                    return path
            return self._rounded_polyline_path(points, 0.0)

        # STYLE_CURVED
        if len(points) == 2:
            return self._gentle_curve_path(
                points[0], points[1], source_rect, target_rect,
                obstacle_rects)

        for radius in (self.CURVE_RADIUS, 20.0, 14.0, 9.0, 5.0, 2.0, 0.0):
            path = self._rounded_polyline_path(points, radius)
            if self._path_is_clear(
                    path, source_rect, target_rect, obstacle_rects):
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
                           obstacle_rects):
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

        best_path = None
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
                        path, source_rect, target_rect, obstacle_rects):
                    return path
            if best_path is None and factor == 0.0:
                break

        path = QPainterPath()
        path.moveTo(start)
        path.lineTo(end)
        return path

    def _path_is_clear(self, path, source_rect, target_rect, obstacle_rects):
        """Amostra o caminho para garantir que não cruza objetos terceiros."""
        length = path.length()
        samples = max(10, min(400, int(length / 5.0) + 1))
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
        return True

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
    def _segment_intersects_rect_interior(p1, p2, rect):
        """True se o segmento p1-p2 atravessa o interior do retângulo."""
        eps = 1e-9
        dx = p2.x() - p1.x()
        dy = p2.y() - p1.y()
        t_min, t_max = 0.0, 1.0

        for coord, delta, lo, hi in (
            (p1.x(), dx, rect.left(), rect.right()),
            (p1.y(), dy, rect.top(), rect.bottom()),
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

    @classmethod
    def _point_in_rect_interior(cls, point, rect):
        return (rect.left() < point.x() < rect.right() and
                rect.top() < point.y() < rect.bottom())

    def _segment_clear(self, p1, p2, source_rect, target_rect, obstacles):
        """Verifica se o segmento não cruza nenhum objeto (nem origem/destino)."""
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

    def _compute_shortest_route(self, source_rect, target_rect):
        """Retorna a lista de pontos do caminho poligonal mais curto."""
        margin = self.ROUTE_MARGIN
        source_anchors = self._side_center_anchors(source_rect)
        target_anchors = self._side_center_anchors(target_rect)
        base_bounds = source_rect.united(target_rect)

        # 1) Caminho direto: escolhe o par de âncoras com a menor distância
        #    que não cruze nenhum outro objeto.
        query_bounds = base_bounds.adjusted(-margin, -margin, margin, margin)
        obstacles = self._collect_obstacle_rects(query_bounds, margin)

        best = None
        for start in source_anchors:
            for end in target_anchors:
                if not self._anchor_exits_outward(start, end, source_rect):
                    continue
                if not self._anchor_exits_outward(end, start, target_rect):
                    continue
                if not self._segment_clear(
                        start, end, source_rect, target_rect, obstacles):
                    continue
                distance = math.hypot(end.x() - start.x(), end.y() - start.y())
                if best is None or distance < best[0] - 1e-6:
                    best = (distance, start, end)

        if best is not None:
            return [best[1], best[2]]

        # 2) Sem caminho direto: menor poligonal que contorna os obstáculos.
        for extra in (120.0, 400.0):
            bounds = base_bounds.adjusted(
                -(margin + extra), -(margin + extra),
                margin + extra, margin + extra)
            obstacles = self._collect_obstacle_rects(bounds, margin)
            route = self._shortest_visibility_path(
                source_rect, target_rect,
                source_anchors, target_anchors, obstacles)
            if route:
                return route

        obstacles = self._collect_obstacle_rects(None, margin)
        route = self._shortest_visibility_path(
            source_rect, target_rect,
            source_anchors, target_anchors, obstacles)
        if route:
            return route

        # 3) Fallback: menor segmento direto entre as bordas (caso extremo
        #    de objetos sobrepostos, em que nenhum trajeto livre existe).
        best_any = None
        for start in source_anchors:
            for end in target_anchors:
                distance = math.hypot(end.x() - start.x(), end.y() - start.y())
                if best_any is None or distance < best_any[0]:
                    best_any = (distance, start, end)
        if best_any is not None:
            return [best_any[1], best_any[2]]
        return None

    def _shortest_visibility_path(self, source_rect, target_rect,
                                  source_anchors, target_anchors, obstacles):
        """Menor caminho poligonal usando grafo de visibilidade."""
        vertices = []
        kinds = []

        for point in source_anchors:
            vertices.append((point.x(), point.y()))
            kinds.append('s')
        for point in target_anchors:
            vertices.append((point.x(), point.y()))
            kinds.append('t')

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
                vertices.append(corner)
                kinds.append('o')

        n = len(vertices)
        if n < 2:
            return None

        def point(index):
            return QPointF(vertices[index][0], vertices[index][1])

        adjacency = [[] for _ in range(n)]
        for i in range(n):
            for j in range(i + 1, n):
                if kinds[i] == 's' and kinds[j] == 's':
                    continue
                if kinds[i] == 't' and kinds[j] == 't':
                    continue
                p1 = point(i)
                p2 = point(j)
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
                if not self._segment_clear(p1, p2, source_rect,
                                           target_rect, obstacles):
                    continue
                weight = math.hypot(p2.x() - p1.x(), p2.y() - p1.y()) + 0.001
                adjacency[i].append((j, weight))
                adjacency[j].append((i, weight))

        dist = [math.inf] * n
        prev = [None] * n
        heap = []
        for i, kind in enumerate(kinds):
            if kind == 's':
                dist[i] = 0.0
                heapq.heappush(heap, (0.0, i))

        goal = None
        while heap:
            current_dist, current = heapq.heappop(heap)
            if current_dist > dist[current] + 1e-9:
                continue
            if kinds[current] == 't':
                goal = current
                break
            for neighbor, weight in adjacency[current]:
                candidate = current_dist + weight
                if candidate < dist[neighbor] - 1e-9:
                    dist[neighbor] = candidate
                    prev[neighbor] = current
                    heapq.heappush(heap, (candidate, neighbor))

        if goal is None:
            return None

        indices = []
        current = goal
        while current is not None:
            indices.append(current)
            current = prev[current]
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
    def _compute_orthogonal_route(self, source_rect, target_rect):
        """Menor caminho ortogonal (somente horizontal/vertical) livre.

        Usa uma grade de Hanan (coordenadas das bordas dos obstáculos e das
        âncoras) com busca A*. As arestas são geradas sob demanda entre
        coordenadas vizinhas válidas, mantendo o custo próximo de uma
        visibilidade ortogonal.
        """
        margin = self.ROUTE_MARGIN
        source_anchors = self._side_center_anchors(source_rect)
        target_anchors = self._side_center_anchors(target_rect)
        obstacles = self._collect_obstacle_rects(None, margin)

        def rnd(v):
            return round(float(v), 6)

        xs = set()
        ys = set()
        for rect in obstacles:
            xs.add(rnd(rect.left()))
            xs.add(rnd(rect.right()))
            ys.add(rnd(rect.top()))
            ys.add(rnd(rect.bottom()))
        for p in source_anchors + target_anchors:
            xs.add(rnd(p.x()))
            ys.add(rnd(p.y()))

        xs = sorted(xs)
        ys = sorted(ys)
        if not xs or not ys:
            return None

        x_idx = {v: i for i, v in enumerate(xs)}
        y_idx = {v: i for i, v in enumerate(ys)}

        start_nodes = []
        for p in source_anchors:
            key = (x_idx[rnd(p.x())], y_idx[rnd(p.y())])
            if key not in start_nodes:
                start_nodes.append(key)
        goal_nodes = set()
        for p in target_anchors:
            goal_nodes.add((x_idx[rnd(p.x())], y_idx[rnd(p.y())]))

        anchor_points = set()
        for p in source_anchors + target_anchors:
            anchor_points.add((rnd(p.x()), rnd(p.y())))

        validity_cache = {}

        def point_valid(xi, yi):
            key = (xi, yi)
            cached = validity_cache.get(key)
            if cached is not None:
                return cached
            x = xs[xi]
            y = ys[yi]
            if (x, y) in anchor_points:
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

        def neighbors(xi, yi):
            x = xs[xi]
            y = ys[yi]
            result = []
            # Horizontal (esquerda/direita): para na primeira coordenada
            # inválida, pois a partir dela o segmento entraria no obstáculo.
            for step in (-1, 1):
                j = xi + step
                while 0 <= j < len(xs):
                    if not point_valid(j, yi):
                        break
                    p2 = QPointF(xs[j], y)
                    if self._segment_clear(
                            QPointF(x, y), p2, source_rect, target_rect,
                            obstacles):
                        result.append(((j, yi), abs(xs[j] - x)))
                    break
            # Vertical (cima/baixo)
            for step in (-1, 1):
                j = yi + step
                while 0 <= j < len(ys):
                    if not point_valid(xi, j):
                        break
                    p2 = QPointF(x, ys[j])
                    if self._segment_clear(
                            QPointF(x, y), p2, source_rect, target_rect,
                            obstacles):
                        result.append(((xi, j), abs(ys[j] - y)))
                    break
            return result

        def heuristic(xi, yi):
            x = xs[xi]
            y = ys[yi]
            best = math.inf
            for p in target_anchors:
                d = abs(p.x() - x) + abs(p.y() - y)
                if d < best:
                    best = d
            return best

        counter = 0
        heap = []
        g_score = {}
        came_from = {}
        for node in start_nodes:
            g_score[node] = 0.0
            f = heuristic(node[0], node[1])
            heapq.heappush(heap, (f, counter, node))
            counter += 1

        goal = None
        while heap:
            current_f, _, current = heapq.heappop(heap)
            current_g = g_score.get(current)
            if current_g is None:
                continue
            if current_f > current_g + heuristic(current[0], current[1]) + 1e-9:
                continue
            if current in goal_nodes:
                goal = current
                break
            x, y = current
            for neighbor, weight in neighbors(x, y):
                tentative = current_g + weight
                if tentative < g_score.get(neighbor, math.inf) - 1e-9:
                    g_score[neighbor] = tentative
                    came_from[neighbor] = current
                    f = tentative + heuristic(neighbor[0], neighbor[1])
                    heapq.heappush(heap, (f, counter, neighbor))
                    counter += 1

        if goal is None:
            return None

        coords = []
        current = goal
        while current is not None:
            coords.append(current)
            current = came_from.get(current)
        coords.reverse()
        points = [QPointF(xs[xi], ys[yi]) for xi, yi in coords]
        simplified = self._simplify_polyline(points)
        # A simplificação colinear mantém o formato ortogonal.
        return simplified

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
