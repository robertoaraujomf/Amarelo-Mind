"""Reconstrói um mapa mental do Amarelo Mind a partir de uma imagem exportada.

O caminho preferencial de importação continua sendo os metadados embutidos no
PNG.  Quando a imagem não os possui (exports antigos ou imagens reeditadas),
este módulo identifica visualmente:

* os nós (retângulos e o título circular), com posição e tamanho;
* o gradiente de preenchimento (estilos predefinidos ou cor personalizada);
* o texto de cada nó via Tesseract OCR (modelo português);
* as conexões azuis, seguindo o esqueleto das linhas e resolvendo cruzamentos.
"""

from __future__ import annotations

import collections
import math
import os
import re
import shutil
import subprocess
import sys
from typing import Callable, Dict, List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image, UnidentifiedImageError
from PySide6.QtGui import QColor
from scipy import ndimage

from items.node_styles import NODE_COLORS

DEFAULT_CONNECTION_STYLE = "orthogonal"
TESSERACT_LANGUAGE = "por"
TESSERACT_DPI = 300

# Cor das conexões desenhadas pelo SmartConnection (QColor("#0078d4")).
CONNECTION_RGB = (0, 120, 212)


class ImageImportError(Exception):
    """Falha de reconstrução com mensagem adequada para exibir ao usuário."""


ProgressCallback = Callable[[str, float], None]


def _notify(progress: Optional[ProgressCallback], message: str,
            fraction: float) -> None:
    if progress is None:
        return
    try:
        progress(message, max(0.0, min(1.0, float(fraction))))
    except Exception:
        pass


# ----------------------------------------------------------------------
# CARREGAMENTO E DETECÇÃO DE NÓS
# ----------------------------------------------------------------------
def _load_rgba(file_path: str) -> np.ndarray:
    try:
        with Image.open(file_path) as img:
            img.load()
            return np.array(img.convert("RGBA"))
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ImageImportError(
            "O arquivo selecionado não é uma imagem válida."
        ) from exc


def _node_candidates(im: np.ndarray, kernel_size: int) -> List[dict]:
    alpha = im[..., 3]
    has_transparency = bool((alpha < 250).any())

    if has_transparency:
        mask = (alpha >= 250).astype(np.uint8)
    else:
        # Imagens opacas (por exemplo, JPEG ou PNG achatado sobre fundo
        # branco): remove a cor dominante das bordas como fundo.
        border = np.concatenate([
            im[0, :, :3], im[-1, :, :3],
            im[:, 0, :3], im[:, -1, :3],
        ]).astype(np.int16)
        background = np.median(border, axis=0)
        rgb = im[..., :3].astype(np.int16)
        diff = np.abs(rgb - background).max(axis=2)
        mask = (diff > 24).astype(np.uint8)

    kernel = cv2.getStructuringElement(
        cv2.MORPH_RECT, (kernel_size, kernel_size))
    opened = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    count, labels, stats, _centroids = cv2.connectedComponentsWithStats(
        opened, 8)

    nodes: List[dict] = []
    for label in range(1, count):
        x, y, w, h, area = (int(stats[label, 0]), int(stats[label, 1]),
                            int(stats[label, 2]), int(stats[label, 3]),
                            int(stats[label, 4]))
        if area < 300 or w < 30 or h < 20:
            continue

        component = (labels[y:y + h, x:x + w] == label).astype(np.uint8)
        filled = ndimage.binary_fill_holes(component).astype(bool)
        filled_area = int(filled.sum())
        if filled_area <= 0:
            continue
        fill_ratio = filled_area / float(w * h)
        # Linhas/ruídos que tenham sobrevivido à abertura não preenchem o
        # retângulo delimitador.
        if fill_ratio < 0.5:
            continue

        nodes.append({
            "x": x,
            "y": y,
            "w": w,
            "h": h,
            "area": filled_area,
            "fill_ratio": fill_ratio,
            "mask": filled,
        })
    return nodes


def _detect_nodes(im: np.ndarray) -> Tuple[List[dict], np.ndarray]:
    nodes: List[dict] = []
    for kernel_size in (5, 3, 7):
        nodes = _node_candidates(im, kernel_size)
        if nodes:
            break
    if not nodes:
        return [], np.zeros(im.shape[:2], dtype=bool)

    # Ordem estável (de cima para baixo, da esquerda para a direita).
    nodes.sort(key=lambda n: (n["y"], n["x"]))

    node_mask = np.zeros(im.shape[:2], dtype=bool)
    for node in nodes:
        x, y, w, h = node["x"], node["y"], node["w"], node["h"]
        mask = node["mask"]
        node_mask[y:y + h, x:x + w] |= mask
        # O título é desenhado como elipse; nós comuns são retângulos.
        aspect = max(w, h) / float(max(1, min(w, h)))
        node["is_title"] = (0.68 <= node["fill_ratio"] <= 0.88
                            and aspect <= 1.15)
    return nodes, node_mask


# ----------------------------------------------------------------------
# CORES E ESTILOS
# ----------------------------------------------------------------------
def _gradient_color(color: QColor, t: float) -> np.ndarray:
    """Cor do gradiente claro->escuro do StyledNode na posição t (0..1)."""
    light = np.array(color.lighter(115).getRgb()[:3], dtype=np.float32)
    dark = np.array(color.darker(110).getRgb()[:3], dtype=np.float32)
    t = max(0.0, min(1.0, float(t)))
    return light * (1.0 - t) + dark * t


def _sample_node_gradient(node: dict, im: np.ndarray
                          ) -> Tuple[np.ndarray, np.ndarray, float, float]:
    mask = node["mask"]
    h, w = mask.shape
    x, y = node["x"], node["y"]
    crop = im[y:y + h, x:x + w, :3].astype(np.float32)

    def row_median(row: int) -> np.ndarray:
        return np.median(crop[row][mask[row]], axis=0)

    top_rows = [r for r in range(min(6, h)) if mask[r].any()]
    bottom_rows = [r for r in range(max(0, h - 6), h) if mask[r].any()]
    if not top_rows or not bottom_rows:
        sample = np.median(crop[mask], axis=0)
        return sample, sample, 0.0, 1.0

    top = np.median([row_median(r) for r in top_rows], axis=0)
    bottom = np.median([row_median(r) for r in bottom_rows], axis=0)
    denominator = max(1, h - 1)
    t_top = (sum(top_rows) / float(len(top_rows))) / denominator
    t_bottom = (sum(bottom_rows) / float(len(bottom_rows))) / denominator
    return top, bottom, t_top, t_bottom


def _classify_node_color(node: dict, im: np.ndarray) -> None:
    top, bottom, t_top, t_bottom = _sample_node_gradient(node, im)
    gray_top = 0.299 * top[0] + 0.587 * top[1] + 0.114 * top[2]
    gray_bottom = 0.299 * bottom[0] + 0.587 * bottom[1] + 0.114 * bottom[2]
    node["_gray_range"] = abs(float(gray_top) - float(gray_bottom))

    best_name = None
    best_distance = None
    for name, colors in NODE_COLORS.items():
        light = np.array(QColor(colors["light"]).getRgb()[:3],
                         dtype=np.float32)
        dark = np.array(QColor(colors["dark"]).getRgb()[:3],
                        dtype=np.float32)
        expected_top = light * (1.0 - t_top) + dark * t_top
        expected_bottom = light * (1.0 - t_bottom) + dark * t_bottom
        distance = (
            np.abs(top - expected_top).mean()
            + np.abs(bottom - expected_bottom).mean()) / 2.0
        if best_distance is None or distance < best_distance:
            best_distance = float(distance)
            best_name = name

    if best_distance is not None and best_distance < 8.0:
        node["type"] = best_name
        node["custom_color"] = None
        return

    # Cor personalizada: o gradiente é calculado por lighter(115) e
    # darker(110). Estimamos a cor-base e refinamos com busca coordenada
    # usando as mesmas operações do Qt, para reproduzir o gradiente.
    bottom_color = QColor(int(round(bottom[0])), int(round(bottom[1])),
                          int(round(bottom[2])))
    hue, sat, value, alpha = bottom_color.getHsv()
    if hue < 0:
        hue = 0
    estimate = QColor.fromHsv(
        hue, sat, min(255, int(round(value * 1.1))), alpha)

    def error(color: QColor) -> float:
        expected_top = _gradient_color(color, t_top)
        expected_bottom = _gradient_color(color, t_bottom)
        return float(
            (np.abs(top - expected_top).mean()
             + np.abs(bottom - expected_bottom).mean()) / 2.0)

    base = estimate
    best_error = error(base)
    for step in (16, 8, 4, 2, 1):
        for _pass in range(4):
            improved = False
            for channel in range(3):
                for delta in (step, -step):
                    rgb = list(base.getRgb()[:3])
                    rgb[channel] = max(0, min(255, rgb[channel] + delta))
                    candidate = QColor(*rgb)
                    candidate_error = error(candidate)
                    if candidate_error < best_error - 1e-9:
                        best_error = candidate_error
                        base = candidate
                        improved = True
            if not improved:
                break

    node["type"] = "Normal"
    node["custom_color"] = base.name()


def _detect_shadow(node: dict, im: np.ndarray) -> bool:
    """Detecta sombra translúcida deslocada para baixo/direita."""
    alpha = im[..., 3]
    if not (alpha < 200).any():
        return True
    h, w = alpha.shape
    x, y = node["x"], node["y"]
    nw, nh = node["w"], node["h"]
    # Faixa na parte inferior e à direita, onde a sombra (deslocada 6px)
    # aparece fora do preenchimento opaco do nó.
    translucent = (alpha > 8) & (alpha < 200)
    y1, y2 = min(h, y + nh + 1), min(h, y + nh + 14)
    x1, x2 = min(w, x + nw + 1), min(w, x + nw + 14)
    count = 0
    if y1 < y2:
        count += int(translucent[y1:y2, max(0, x + 6):min(w, x + nw + 8)].sum())
    if x1 < x2:
        count += int(translucent[max(0, y + 6):min(h, y + nh + 8), x1:x2].sum())
    return count > 24


# ----------------------------------------------------------------------
# OCR
# ----------------------------------------------------------------------
def _find_tessdata_dir() -> Optional[str]:
    candidates: List[str] = []
    env_dir = os.environ.get("AMARELO_TESSDATA")
    if env_dir:
        candidates.append(env_dir)

    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    candidates.append(os.path.join(root, "assets", "tessdata"))
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        candidates.append(os.path.join(meipass, "assets", "tessdata"))
    candidates.append("/usr/share/amarelo-mind/assets/tessdata")

    for candidate in candidates:
        if os.path.isfile(os.path.join(candidate, "por.traineddata")):
            return candidate
    return None


def _available_tesseract_language(tesseract: str) -> str:
    try:
        result = subprocess.run(
            [tesseract, "--list-langs"], capture_output=True, text=True,
            timeout=15)
        langs = {line.strip() for line in result.stdout.splitlines()}
    except Exception:
        langs = set()
    if TESSERACT_LANGUAGE in langs:
        return TESSERACT_LANGUAGE
    if "eng" in langs:
        return "eng"
    raise ImageImportError(
        "O modelo de reconhecimento de texto em português não está "
        "disponível. Reinstale o Amarelo Mind ou instale o pacote "
        "tesseract-ocr-por.")


def _prepare_ocr_mask(node: dict, im: np.ndarray
                      ) -> Tuple[np.ndarray, str, bool]:
    mask = node["mask"]
    h, w = mask.shape
    x, y = node["x"], node["y"]
    crop = im[y:y + h, x:x + w, :3]

    eroded = cv2.erode(
        mask.astype(np.uint8), np.ones((9, 9), dtype=np.uint8)) > 0
    if int(eroded.sum()) < 20:
        eroded = mask

    gray = cv2.cvtColor(crop, cv2.COLOR_RGB2GRAY).astype(np.float32)

    # Em gradientes suaves (a maioria dos estilos amarelos), o fundo global
    # dá bordas de texto mais fiéis ao original. Em gradientes com grande
    # variação de luminância (Azul, Preto, etc.), estima o fundo linha a
    # linha pelas laterais do nó, fora da margem do texto.
    gray_range = float(node.get("_gray_range", 0.0))
    if gray_range <= 45.0:
        background = float(np.median(gray[eroded]))
        diff = gray - background
    else:
        row_bg = np.zeros(h, dtype=np.float32)
        valid_rows = np.zeros(h, dtype=bool)
        for row in range(h):
            cols = np.where(eroded[row])[0]
            if len(cols) == 0:
                continue
            if len(cols) <= 12:
                band = cols
            else:
                band = np.concatenate([cols[:4], cols[-4:]])
            row_bg[row] = float(np.median(gray[row, band]))
            valid_rows[row] = True

        if valid_rows.any():
            indices = np.arange(h)
            row_bg = np.interp(
                indices, indices[valid_rows], row_bg[valid_rows])
        else:
            row_bg[:] = float(np.median(gray[eroded]))
        diff = gray - row_bg[:, None]
    bright_count = int(((diff > 40) & eroded).sum())
    dark_count = int(((diff < -40) & eroded).sum())
    light_text = bright_count > dark_count

    if light_text:
        text_mask = ((diff > 25) & eroded).astype(np.uint8) * 255
    else:
        text_mask = ((diff < -25) & eroded).astype(np.uint8) * 255

    # Remove ruído isolado de 1-2 pixels sem afetar acentos e pontuação.
    num_labels, labels_cc, stats_cc, _ = cv2.connectedComponentsWithStats(
        text_mask, 8)
    for label in range(1, num_labels):
        if int(stats_cc[label, cv2.CC_STAT_AREA]) <= 2:
            text_mask[labels_cc == label] = 0

    rows = (text_mask > 0).sum(axis=1)
    in_line = rows > 2
    line_count = 0
    previous = False
    for value in in_line:
        if value and not previous:
            line_count += 1
        previous = bool(value)
    psm = "7" if line_count <= 1 else "6"

    output = 255 - text_mask
    upscaled = cv2.resize(
        output, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC)
    return upscaled, psm, light_text


def _clean_ocr_text(raw: str) -> str:
    lines: List[str] = []
    for line in raw.replace("\f", "").splitlines():
        line = re.sub(r"[ \t]+", " ", line).strip()
        if line:
            lines.append(line)
    return "\n".join(lines)


def _run_tesseract(tesseract: str, image: np.ndarray, psm: str,
                   tessdata_dir: Optional[str], language: str) -> str:
    success, encoded = cv2.imencode(".png", image)
    if not success:
        return ""
    command = [tesseract, "stdin", "stdout",
               "-l", language, "--psm", psm, "--dpi", str(TESSERACT_DPI)]
    if tessdata_dir:
        command += ["--tessdata-dir", tessdata_dir]
    env = os.environ.copy()
    env.setdefault("OMP_THREAD_LIMIT", "1")
    try:
        result = subprocess.run(
            command, input=encoded.tobytes(), capture_output=True,
            timeout=60, env=env)
    except Exception:
        return ""
    if result.returncode != 0:
        return ""
    return _clean_ocr_text(result.stdout.decode("utf-8", errors="replace"))


def _recognize_texts(nodes: List[dict], im: np.ndarray,
                     progress: Optional[ProgressCallback] = None
                     ) -> List[Tuple[str, bool]]:
    tesseract = shutil.which("tesseract")
    if not tesseract:
        raise ImageImportError(
            "O reconhecimento de texto (Tesseract OCR) não está instalado "
            "neste sistema. Instale o pacote 'tesseract-ocr' e tente "
            "novamente.")

    tessdata_dir = _find_tessdata_dir()
    language = TESSERACT_LANGUAGE if tessdata_dir else \
        _available_tesseract_language(tesseract)

    results: List[Tuple[str, bool]] = []
    total = len(nodes)
    for index, node in enumerate(nodes):
        _notify(progress, f"Reconhecendo texto ({index + 1}/{total})...",
                0.20 + 0.80 * (index / float(max(1, total))))
        image, psm, light_text = _prepare_ocr_mask(node, im)
        text = _run_tesseract(
            tesseract, image, psm, tessdata_dir, language)
        results.append((text, light_text))
    _notify(progress, "Reconhecendo texto...", 1.0)
    return results


# ----------------------------------------------------------------------
# CONEXÕES
# ----------------------------------------------------------------------
def _zhang_suen_thinning(binary: np.ndarray) -> np.ndarray:
    """Afinamento Zhang-Suen para obter o esqueleto de 1 pixel das linhas."""
    image = binary.astype(np.uint8).copy()
    changed = True
    iteration = 0
    height, width = image.shape
    while changed and iteration < 20:
        changed = False
        iteration += 1
        for step in (0, 1):
            padded = np.pad(image, 1)
            p2 = padded[:-2, 1:-1]
            p3 = padded[:-2, 2:]
            p4 = padded[1:-1, 2:]
            p5 = padded[2:, 2:]
            p6 = padded[2:, 1:-1]
            p7 = padded[2:, :-2]
            p8 = padded[1:-1, :-2]
            p9 = padded[:-2, :-2]
            neighbours = p2 + p3 + p4 + p5 + p6 + p7 + p8 + p9
            transitions = (
                ((p2 == 0) & (p3 == 1)).astype(np.uint8)
                + ((p3 == 0) & (p4 == 1))
                + ((p4 == 0) & (p5 == 1))
                + ((p5 == 0) & (p6 == 1))
                + ((p6 == 0) & (p7 == 1))
                + ((p7 == 0) & (p8 == 1))
                + ((p8 == 0) & (p9 == 1))
                + ((p9 == 0) & (p2 == 1))
            )
            condition = (
                (image == 1) & (neighbours >= 2) & (neighbours <= 6)
                & (transitions == 1)
            )
            if step == 0:
                condition &= ((p2 * p4 * p6) == 0) & ((p4 * p6 * p8) == 0)
            else:
                condition &= ((p2 * p4 * p8) == 0) & ((p2 * p6 * p8) == 0)
            if condition.any():
                image[condition] = 0
                changed = True
    return image.astype(bool)


def _extract_connections(im: np.ndarray, nodes: List[dict],
                         node_mask: np.ndarray) -> List[Tuple[int, int]]:
    if not nodes:
        return []

    rgb = im[..., :3].astype(np.int16)
    alpha = im[..., 3]
    red, green, blue = rgb[..., 0], rgb[..., 1], rgb[..., 2]

    # Linhas azuis (#0078d4) exportadas pelo app. Exigir alpha>=250 evita
    # capturar o antisserrilhado das bordas de nós azuis.
    blue = (
        (alpha >= 250)
        & (blue > 120)
        & (blue > red + 60)
        & (blue > green + 25)
        & (green > 40)
        & (red < 130)
    )
    # Remove também uma pequena margem ao redor dos nós para não restar
    # nenhum pixel de borda de nós com preenchimento azul.
    exclusion = cv2.dilate(
        node_mask.astype(np.uint8), np.ones((3, 3), dtype=np.uint8),
        iterations=2) > 0
    line = blue & ~exclusion
    if not line.any():
        return []

    ys, xs = np.where(line)
    y0 = max(0, int(ys.min()) - 2)
    y1 = min(line.shape[0], int(ys.max()) + 3)
    x0 = max(0, int(xs.min()) - 2)
    x1 = min(line.shape[1], int(xs.max()) + 3)
    skeleton = _zhang_suen_thinning(line[y0:y1, x0:x1])
    height, width = skeleton.shape

    padded = np.pad(skeleton, 1).astype(np.uint8)
    neighbour_count = np.zeros(skeleton.shape, dtype=np.uint8)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dx or dy:
                neighbour_count += padded[
                    1 + dy:1 + dy + height, 1 + dx:1 + dx + width]
    degree = neighbour_count * skeleton
    junction = degree >= 3
    junc_labels, _junc_count = ndimage.label(
        junction, structure=np.ones((3, 3)))
    branch_labels, branch_count = ndimage.label(
        skeleton & ~junction, structure=np.ones((3, 3)))

    def neighbours(y: int, x: int, radius: int = 1):
        for dy in range(-radius, radius + 1):
            for dx in range(-radius, radius + 1):
                if dx or dy:
                    yy, xx = y + dy, x + dx
                    if 0 <= yy < height and 0 <= xx < width:
                        yield yy, xx

    branches: Dict[int, dict] = {}
    for branch_id in range(1, branch_count + 1):
        points = list(map(tuple, np.argwhere(branch_labels == branch_id)))
        point_set = set(points)

        def branch_neighbours(point):
            return [q for q in neighbours(*point) if q in point_set]

        ends = [p for p in points if len(branch_neighbours(p)) <= 1]
        start = ends[0] if ends else points[0]
        path = [start]
        seen = {start}
        previous = None
        current = start
        while True:
            next_points = [
                q for q in branch_neighbours(current)
                if q != previous and q not in seen
            ]
            if not next_points:
                break
            nxt = next_points[0]
            path.append(nxt)
            seen.add(nxt)
            previous, current = current, nxt

        end_infos: List[Tuple[str, Optional[int]]] = []
        positions = ([(0, path[0]), (-1, path[-1])]
                     if len(path) > 1 else [(0, path[0])])
        for end_index, point in positions:
            y, x = point
            adjacent_junctions = set()
            for yy, xx in neighbours(y, x, 2):
                if junction[yy, xx]:
                    adjacent_junctions.add(int(junc_labels[yy, xx]))
            if degree[y, x] == 1 and not adjacent_junctions:
                end_infos.append(("port", None))
            elif adjacent_junctions:
                end_infos.append(("junction", min(adjacent_junctions)))
            else:
                end_infos.append(("dead", None))
        branches[branch_id] = {"path": path, "ends": end_infos}

    boxes = {
        index: (node["x"], node["y"], node["w"], node["h"])
        for index, node in enumerate(nodes)
    }

    def assign_node(point) -> Optional[int]:
        global_y = int(point[0]) + y0
        global_x = int(point[1]) + x0
        best = None
        best_distance = None
        for index, (bx, by, bw, bh) in boxes.items():
            dx = max(bx - global_x, 0, global_x - (bx + bw - 1))
            dy = max(by - global_y, 0, global_y - (by + bh - 1))
            distance = math.hypot(dx, dy)
            if best_distance is None or distance < best_distance:
                best_distance = distance
                best = index
        if best_distance is not None and best_distance <= 30:
            return best
        return None

    for branch_id, branch in branches.items():
        path = branch["path"]
        for end_index in range(len(branch["ends"])):
            kind, _value = branch["ends"][end_index]
            if kind != "port":
                continue
            point = path[0] if end_index == 0 else path[-1]
            node_index = assign_node(point)
            if node_index is None:
                branch["ends"][end_index] = ("dead", None)
            else:
                branch["ends"][end_index] = ("port", node_index)

    # Em cada cruzamento, une os ramos que continuam na direção mais reta.
    junction_stubs: Dict[int, List[Tuple[int, int, np.ndarray]]] = \
        collections.defaultdict(list)
    for branch_id, branch in branches.items():
        path = branch["path"]
        length = len(path)
        for end_index, (kind, value) in enumerate(branch["ends"]):
            if kind != "junction" or value is None:
                continue
            # Pequenos esporões de 1 pixel criados pelo afinamento em
            # junções não representam ramos reais e não devem participar
            # do pareamento.
            if length <= 1:
                continue
            if length > 1:
                if end_index == 0:
                    end_point = np.array(path[0], dtype=float)
                    far_point = np.array(
                        path[min(12, length - 1)], dtype=float)
                else:
                    end_point = np.array(path[-1], dtype=float)
                    far_point = np.array(
                        path[max(0, length - 13)], dtype=float)
                vector = far_point - end_point
                norm = float(np.linalg.norm(vector))
                vector = vector / norm if norm > 1e-9 else np.zeros(2)
            else:
                vector = np.zeros(2)
            junction_stubs[value].append((branch_id, end_index, vector))

    paired_stubs: Dict[Tuple[int, int], Tuple[int, int]] = {}
    for stubs in junction_stubs.values():
        remaining = list(range(len(stubs)))
        while len(remaining) >= 2:
            best_pair = None
            for first_pos in range(len(remaining)):
                for second_pos in range(first_pos + 1, len(remaining)):
                    first = remaining[first_pos]
                    second = remaining[second_pos]
                    score = float(np.dot(stubs[first][2], stubs[second][2]))
                    if best_pair is None or score < best_pair[0]:
                        best_pair = (score, first_pos, second_pos)
            if best_pair is None:
                break
            _score, first_pos, second_pos = best_pair
            first = remaining[first_pos]
            second = remaining[second_pos]
            stub_a = (int(stubs[first][0]), int(stubs[first][1]))
            stub_b = (int(stubs[second][0]), int(stubs[second][1]))
            paired_stubs[stub_a] = stub_b
            paired_stubs[stub_b] = stub_a
            remaining.pop(second_pos)
            remaining.pop(first_pos)

    port_ends: List[Tuple[int, int]] = []
    for branch_id, branch in branches.items():
        for end_index, (kind, _value) in enumerate(branch["ends"]):
            if kind == "port":
                port_ends.append((int(branch_id), int(end_index)))

    used = set()
    edges: List[Tuple[int, int]] = []
    remaining_ports = set(port_ends)
    while remaining_ports:
        start = next(iter(remaining_ports))
        remaining_ports.discard(start)
        current = start
        node_a = branches[start[0]]["ends"][start[1]][1]
        steps = 0
        while steps < 1000:
            steps += 1
            branch_id, end_index = current
            branch = branches[branch_id]
            if (branch_id, end_index) in used:
                break
            used.add((branch_id, end_index))
            if len(branch["ends"]) > 1:
                other_index = 1 - end_index
                used.add((branch_id, other_index))
                other_end = branch["ends"][other_index]
            else:
                other_index = end_index
                other_end = ("dead", None)
            kind, value = other_end
            if kind == "port":
                node_b = value
                if node_b is not None:
                    edges.append((int(node_a), int(node_b)))
                remaining_ports.discard((branch_id, other_index))
                break
            if kind == "junction":
                stub = (branch_id, other_index)
                if stub not in paired_stubs:
                    break
                next_stub = paired_stubs[stub]
                current = next_stub
            else:
                break

    unique_edges: List[Tuple[int, int]] = []
    seen_edges = set()
    for a, b in edges:
        if a == b:
            continue
        key = frozenset((a, b))
        if key in seen_edges:
            continue
        seen_edges.add(key)
        unique_edges.append((a, b))
    return unique_edges


# ----------------------------------------------------------------------
# API PRINCIPAL
# ----------------------------------------------------------------------
def reconstruct_map_from_image(file_path: str,
                               progress: Optional[ProgressCallback] = None
                               ) -> Dict[str, object]:
    """Lê uma imagem exportada e devolve dados compatíveis com import_from_data."""
    _notify(progress, "Analisando a imagem...", 0.02)
    im = _load_rgba(file_path)
    if im.size == 0 or im.shape[0] < 10 or im.shape[1] < 10:
        raise ImageImportError(
            "A imagem selecionada não tem dimensões válidas.")

    _notify(progress, "Detectando os nós...", 0.06)
    nodes, node_mask = _detect_nodes(im)
    if not nodes:
        raise ImageImportError(
            "Não foi possível reconhecer nós de mapa mental na imagem. "
            "Selecione uma imagem exportada pelo Amarelo Mind.")

    _notify(progress, "Identificando cores e estilos...", 0.10)
    for node in nodes:
        _classify_node_color(node, im)
        node["shadow"] = _detect_shadow(node, im)

    _notify(progress, "Reconstruindo as conexões...", 0.15)
    connections = _extract_connections(im, nodes, node_mask)

    _notify(progress, "Reconhecendo o texto dos nós...", 0.20)
    ocr_results = _recognize_texts(nodes, im, progress=progress)

    data_nodes: List[Dict[str, object]] = []
    for index, (node, (text, light_text)) in enumerate(
            zip(nodes, ocr_results)):
        node_type = node["type"]
        custom_color = node["custom_color"]
        # Uma cor personalizada normalmente mantém o tipo do nó; se o texto
        # exportado era claro, ele precisa de um estilo com texto branco.
        if custom_color and light_text and node_type not in (
                "Preto", "Azul", "Refutar"):
            node_type = "Azul"
        data_nodes.append({
            "id": index,
            "x": node["x"],
            "y": node["y"],
            "w": node["w"],
            "h": node["h"],
            "text": text,
            "type": node_type,
            "shadow": bool(node.get("shadow", True)),
            "custom_color": custom_color,
            "is_title": bool(node.get("is_title", False)),
            "preserve_geometry": True,
        })

    data_connections = [{
        "source_id": a,
        "target_id": b,
        "style": DEFAULT_CONNECTION_STYLE,
    } for a, b in connections]

    _notify(progress, "Finalizando a reconstrução...", 0.99)
    return {
        "version": "1.0",
        "connection_style": DEFAULT_CONNECTION_STYLE,
        "nodes": data_nodes,
        "connections": data_connections,
    }
