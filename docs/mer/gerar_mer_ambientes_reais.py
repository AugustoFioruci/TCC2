import argparse
from pathlib import Path
from xml.sax.saxutils import escape


FILE_NAME = "MER_TCC2_Augusto_Fioruci_Pinto_AMBIENTES_REAIS.svg"
parser = argparse.ArgumentParser(description="Gera o MER do sistema RFID em SVG.")
parser.add_argument(
    "--output-dir",
    type=Path,
    default=Path(__file__).resolve().parent,
    help="Diretório de saída; por padrão, usa a pasta deste gerador.",
)
args = parser.parse_args()
OUT = args.output_dir.resolve() / FILE_NAME
OUT.parent.mkdir(parents=True, exist_ok=True)
WIDTH = 2950
HEIGHT = 2190


def text(x, y, value, *, size=17, weight=400, fill="#172033", anchor="start", rotate=None):
    transform = f' transform="rotate({rotate} {x} {y})"' if rotate is not None else ""
    return (
        f'<text x="{x}" y="{y}" fill="{fill}" font-family="Arial, sans-serif" '
        f'font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" '
        f'dominant-baseline="middle"{transform}>{escape(value)}</text>'
    )


def relation(points, label, cards, label_pos, card_positions, rotate_label=None):
    joined = " ".join(f"{x},{y}" for x, y in points)
    result = [
        f'<polyline points="{joined}" fill="none" stroke="#55657F" '
        'stroke-width="3" stroke-linejoin="round"/>'
    ]
    for x, y in (points[0], points[-1]):
        result.append(
            f'<circle cx="{x}" cy="{y}" r="5" fill="#FFFFFF" '
            'stroke="#55657F" stroke-width="3"/>'
        )
    result.append(text(*label_pos, label, fill="#556074", anchor="middle", rotate=rotate_label))
    for value, position in zip(cards, card_positions):
        result.append(text(*position, value, weight=700, anchor="middle"))
    return result


def entity(x, y, title, fields, *, header="#244F73", row_height=38, font_size=18):
    width = 470
    header_height = 68
    height = header_height + len(fields) * row_height
    right = x + width
    lines = [
        f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="14" '
        'fill="#FFFFFF" stroke="#6B7890" stroke-width="2"/>',
        f'<path d="M {x + 14} {y} H {right - 14} Q {right} {y} {right} {y + 14} '
        f'V {y + header_height} H {x} V {y + 14} Q {x} {y} {x + 14} {y} Z" fill="{header}"/>',
        text(x + width / 2, y + 35, title, size=22, weight=700, fill="#FFFFFF", anchor="middle"),
    ]
    badge_colors = {
        "PK": ("#FFF1C7", "#6D4C00"),
        "FK": ("#DCEAF7", "#214D70"),
        "UQ": ("#E6E2F5", "#4F4778"),
    }
    for index, (kinds, name) in enumerate(fields):
        row_y = y + header_height + index * row_height
        if index % 2 == 1:
            lines.append(
                f'<rect x="{x + 2}" y="{row_y}" width="{width - 4}" '
                f'height="{row_height}" fill="#F8FAFD"/>'
            )
        lines.append(
            f'<line x1="{x + 18}" y1="{row_y + row_height}" x2="{right - 18}" '
            f'y2="{row_y + row_height}" stroke="#E6EAF0"/>'
        )
        center_y = row_y + row_height / 2
        normalized = () if not kinds else ((kinds,) if isinstance(kinds, str) else tuple(kinds))
        badge_x = x + 20
        for kind in normalized:
            badge_fill, badge_ink = badge_colors[kind]
            lines.append(
                f'<rect x="{badge_x}" y="{center_y - 12.5}" width="48" height="25" '
                f'rx="7" fill="{badge_fill}"/>'
            )
            lines.append(text(badge_x + 24, center_y, kind, size=16, weight=700, fill=badge_ink, anchor="middle"))
            badge_x += 54
        label_x = badge_x + 8 if normalized else x + 24
        lines.append(text(label_x, center_y, name, size=font_size))
    return lines, height


svg = [
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}">',
    f'<rect width="{WIDTH}" height="{HEIGHT}" fill="#F5F7FA"/>',
    text(1475, 55, "MODELO ENTIDADE-RELACIONAMENTO", size=38, weight=700, anchor="middle"),
    text(
        1475,
        105,
        "Sistema inteligente para controle de acesso RFID e detecção de anomalias",
        size=20,
        fill="#556074",
        anchor="middle",
    ),
]

# Relações são desenhadas antes das entidades para permanecerem ao fundo.
svg += relation([(530, 310), (650, 310)], "possui", ("1", "0..N"), (590, 266), ((545, 292), (625, 292)))
svg += relation(
    [(1120, 310), (1240, 310)],
    "alocado em",
    ("0..N", "0..1"),
    (1180, 266),
    ((1140, 292), (1215, 292)),
)
svg += relation(
    [(295, 180), (295, 145), (2655, 145), (2655, 180)],
    "recebe cartões",
    ("1", "0..N*"),
    (1475, 137),
    ((315, 165), (2625, 165)),
)
svg += relation(
    [(760, 568), (760, 670), (295, 670), (295, 780)],
    "usa perfil",
    ("0..N", "1"),
    (530, 658),
    ((780, 592), (312, 755)),
)
svg += relation(
    [(1475, 438), (1475, 625), (1950, 625), (1950, 780)],
    "administra",
    ("0..1", "0..N"),
    (1715, 605),
    ((1495, 462), (1968, 755)),
)
svg += relation(
    [(2065, 476), (2065, 780)],
    "contém",
    ("1", "0..N"),
    (2115, 628),
    ((2083, 500), (2083, 755)),
)
svg += relation([(530, 930), (650, 930)], "define", ("1", "0..N"), (590, 886), ((545, 912), (625, 912)))
svg += relation(
    [(1120, 930), (1240, 930)],
    "ocorre em",
    ("1", "1..N"),
    (1180, 886),
    ((1135, 912), (1215, 912)),
)
svg += relation(
    [(885, 1076), (885, 1245), (2000, 1245), (2000, 1168)],
    "autoriza",
    ("0..N", "1"),
    (1440, 1222),
    ((905, 1100), (2018, 1192)),
)
svg += relation(
    [(2300, 895), (2420, 895)],
    "origem",
    ("0..1", "0..N"),
    (2360, 858),
    ((2320, 878), (2400, 878)),
)
svg += relation(
    [(2300, 1045), (2420, 1045)],
    "destino",
    ("0..1", "0..N"),
    (2360, 1008),
    ((2320, 1028), (2400, 1028)),
)
svg += relation(
    [(2655, 1100), (2655, 1510)],
    "possui",
    ("1", "0..N"),
    (2710, 1305),
    ((2673, 1124), (2673, 1485)),
)
svg += relation(
    [(2300, 1660), (2420, 1660)],
    "registra",
    ("0..N", "1"),
    (2360, 1616),
    ((2320, 1642), (2400, 1642)),
)
svg += relation(
    [(2065, 1510), (2065, 1370), (885, 1370), (885, 1510)],
    "é analisado",
    ("1", "0..N"),
    (1475, 1347),
    ((2085, 1485), (905, 1485)),
)
svg += relation([(530, 1660), (650, 1660)], "é usado em", ("1", "0..N"), (590, 1616), ((545, 1642), (625, 1642)))
svg += relation(
    [(1120, 1660), (1240, 1660)],
    "pode gerar",
    ("1", "0..1"),
    (1180, 1616),
    ((1135, 1642), (1215, 1642)),
)
svg += relation(
    [(2890, 330), (2930, 330), (2930, 1950), (2065, 1950), (2065, 1884)],
    "identifica leitura",
    ("0..1", "0..N"),
    (2500, 1927),
    ((2865, 352), (2085, 1908)),
)


entities = [
    (
        60,
        180,
        "PESSOA",
        [("PK", "id_pessoa"), (None, "nome"), ("UQ", "documento"), (None, "email")],
        "#244F73",
        40,
        18,
    ),
    (
        650,
        180,
        "VINCULO",
        [
            ("PK", "id_vinculo"),
            ("FK", "id_pessoa"),
            ("FK", "id_unidade (opcional)"),
            ("FK", "id_perfil"),
            (None, "tipo_vinculo"),
            (None, "papel_funcao"),
            (None, "organizacao_origem"),
            (None, "data_inicio"),
            (None, "data_fim"),
            (None, "status"),
        ],
        "#244F73",
        32,
        17,
    ),
    (
        1240,
        180,
        "UNIDADE_ORGANIZACIONAL",
        [
            ("PK", "id_unidade"),
            (None, "nome"),
            (None, "tipo_unidade"),
            (None, "descricao"),
            (None, "ativo"),
        ],
        "#244F73",
        38,
        17,
    ),
    (
        1830,
        180,
        "LOCAL",
        [
            ("PK", "id_local"),
            (None, "nome"),
            (None, "tipo_local"),
            (None, "endereco"),
            (None, "cidade"),
            (None, "ativo"),
        ],
        "#244F73",
        38,
        18,
    ),
    (
        2420,
        180,
        "CARTAO_RFID",
        [
            ("PK", "id_cartao"),
            ("FK", "id_pessoa"),
            ("UQ", "codigo_tag"),
            (None, "status"),
            (None, "data_emissao"),
            (None, "data_bloqueio"),
        ],
        "#244F73",
        38,
        18,
    ),
    (
        60,
        780,
        "PERFIL_ACESSO",
        [("PK", "id_perfil"), (None, "nome"), (None, "descricao"), (None, "ativo")],
        "#244F73",
        38,
        18,
    ),
    (
        650,
        780,
        "PERMISSAO_ACESSO",
        [
            ("PK", "id_permissao"),
            ("FK", "id_perfil"),
            ("FK", "id_area"),
            (None, "hora_inicio"),
            (None, "hora_fim"),
            (None, "status"),
        ],
        "#244F73",
        38,
        18,
    ),
    (
        1240,
        780,
        "PERMISSAO_DIA",
        [
            (("PK", "FK"), "id_permissao"),
            ("PK", "dia_semana"),
        ],
        "#244F73",
        42,
        18,
    ),
    (
        1830,
        780,
        "AREA_ACESSO",
        [
            ("PK", "id_area"),
            ("FK", "id_local"),
            ("FK", "id_unidade (opcional)"),
            (None, "nome"),
            (None, "tipo_area"),
            (None, "nivel_restricao"),
            (None, "hora_inicio"),
            (None, "hora_fim"),
            (None, "ativo"),
        ],
        "#244F73",
        32,
        17,
    ),
    (
        2420,
        780,
        "PONTO_ACESSO",
        [
            ("PK", "id_ponto"),
            ("FK", "id_area_origem (opcional)"),
            ("FK", "id_area_destino (opcional)"),
            (None, "nome"),
            (None, "tipo"),
            (None, "sentido_controlado"),
            (None, "status"),
        ],
        "#244F73",
        36,
        17,
    ),
    (
        60,
        1510,
        "MODELO_DETECCAO",
        [
            ("PK", "id_modelo"),
            (None, "algoritmo"),
            (None, "versao"),
            (None, "hiperparametros"),
            (None, "metricas"),
            (None, "limiar_anomalia"),
            (None, "data_treinamento"),
            (None, "ativo"),
        ],
        "#55507D",
        34,
        17,
    ),
    (
        650,
        1510,
        "ANALISE_MODELO",
        [
            ("PK", "id_analise"),
            ("FK", "id_acesso"),
            ("FK", "id_modelo"),
            (None, "score_anomalia"),
            (None, "classificacao"),
            (None, "tempo_processamento_ms"),
            (None, "data_processamento"),
        ],
        "#55507D",
        36,
        17,
    ),
    (
        1240,
        1510,
        "ALERTA",
        [
            ("PK", "id_alerta"),
            (("FK", "UQ"), "id_analise"),
            (None, "nivel"),
            (None, "mensagem"),
            (None, "status"),
            (None, "data_hora"),
        ],
        "#A74B42",
        38,
        17,
    ),
    (
        1830,
        1510,
        "REGISTRO_ACESSO",
        [
            ("PK", "id_acesso"),
            ("FK", "id_cartao (opcional)"),
            ("FK", "id_leitor"),
            (None, "codigo_tag_lido"),
            (None, "data_hora"),
            (None, "tipo_acesso"),
            (None, "resultado_leitura"),
            (None, "motivo_regra"),
            (None, "origem"),
        ],
        "#1F6F78",
        34,
        17,
    ),
    (
        2420,
        1510,
        "LEITOR_RFID",
        [
            ("PK", "id_leitor"),
            ("FK", "id_ponto"),
            ("UQ", "identificador"),
            (None, "lado"),
            (None, "status"),
            (None, "ultimo_ping"),
        ],
        "#244F73",
        38,
        18,
    ),
]

for args in entities:
    lines, _ = entity(*args[:3], args[3], header=args[4], row_height=args[5], font_size=args[6])
    svg += lines

svg += [
    '<rect x="60" y="2025" width="2830" height="125" rx="12" fill="#FFFFFF" stroke="#D8DEE8"/>',
    text(92, 2054, "PK", size=18, weight=700, fill="#6D4C00"),
    text(134, 2054, "chave primária", size=15, fill="#556074"),
    text(315, 2054, "FK", size=18, weight=700, fill="#214D70"),
    text(357, 2054, "chave estrangeira", size=15, fill="#556074"),
    text(565, 2054, "UQ", size=18, weight=700, fill="#4F4778"),
    text(610, 2054, "valor único", size=15, fill="#556074"),
    text(805, 2048, "Vínculo preserva histórico; mudança de cargo, função ou unidade cria novo registro.", size=14, fill="#556074"),
    text(805, 2075, "* no máximo 1 cartão ATIVO por pessoa; id_cartao pode ser nulo para registrar TAG desconhecida.", size=14, fill="#556074"),
    text(805, 2102, "PONTO: ao menos uma área; origem diferente de destino; áreas no mesmo LOCAL; operacional exige leitor ativo; lado = ORIGEM/DESTINO.", size=14, fill="#556074"),
    text(805, 2129, "Controle tradicional independe da IA; UQ(id_acesso, id_modelo); PERMISSAO_DIA possui PK composta.", size=14, fill="#556074"),
    "</svg>",
]

OUT.write_text("\n".join(svg), encoding="utf-8")
print(OUT)
