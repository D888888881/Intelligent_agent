"""V3.1：内部职责与可见文案隔离 + 卖点语义占用 + 主题绑定展示文案。

internal_role / buyer_question / display_copy_es_MX 三者分离：
禁止把「购买决策图」「细节图」等内部任务名翻译成上图标题。
"""

from __future__ import annotations

import re
from typing import Any

# 内部角色元文案：禁止出现在图上（含万能营销占位句）
_META_HEADLINE_BANNED = frozenset(
    {
        "lo esencial para decidir",
        "detalle que se nota",
        "así se usa de verdad",
        "se nota en el día a día",
        "resultado que se nota",
        "lo esencial de un vistazo",
        "lo que promete, se ve",
        "lo que promete se ve",
        "el beneficio que ya está escrito",
        "claridad al elegir",
        "tu razón para elegirlo",
        "elegirlo tiene sentido",
        "hecho para tu rutina",
        "para disfrutarlo cada día",
        "el beneficio que buscas",
        "diferencia al usarlo",
        "listo para tu día",
        "listo para comprar",
        # 内部职责/空泛占位直接上图
        "beneficio real",
        "dato concreto",
        "resultado del uso",
        "beneficio concreto",
        "calidad visible",
        "elige con claridad",
        "beneficio principal",
        "efecto que buscas",
        "resultado cotidiano",
        "cuidado que se siente",
        "beneficio que buscas",
        "sensación de cuidado",
        "uso cotidiano",
        "se nota al usarlo",
        "dato clave",
        "cuidado diario",
    }
)

# 包装消费品话术：tools/电器等禁止（牙膏管体/净含量/盖子印刷）
_PACKAGING_CONSUMABLE_LEAK_RE = re.compile(
    r"\b("
    r"tubo|tapa\b|empaque|orificio|pasta\b|contenido\s*neto|cantidad\s*por\s*tubo|"
    r"impresión\s+n[ií]tida|sellado|envase|extrui[rs]|cepillar"
    r")\b|管体|净含量|膏体|瓶盖",
    re.I,
)

# 语义簇：同一簇全套最多占 1 帧的 display_copy
_CLAIM_CLUSTERS: list[tuple[str, re.Pattern[str]]] = [
    ("probiotic", re.compile(r"probiotic|probi[oó]tico|益生菌", re.I)),
    ("whitening", re.compile(r"white|whitening|brighten|blanque|manchas|美白|亮白", re.I)),
    ("fresh_breath", re.compile(r"aliento|fresco|fresh|frescura|breath|menta|mint|清新|口气", re.I)),
    ("texture", re.compile(r"textura|texture|paste|pasta|膏体|质地", re.I)),
    ("usage", re.compile(r"modo de uso|paso|how to|使用|步骤", re.I)),
    ("spec", re.compile(r"contenido neto|net content|\d+\s*(?:g|ml|oz)|净含量|规格", re.I)),
]

_THEME_BUYER_Q: dict[str, str] = {
    "hero_click": "这是什么商品？为什么要点开？",
    "product_truth": "真实售卖单位长什么样？",
    "core_benefit": "这款与同类的核心差异是什么？",
    "correct_use": "平时怎么正确使用？",
    "verified_ingredient": "有哪些已确认的成分？",
    "paste_orifice": "膏体真实颜色和质地如何？",
    "texture_macro": "质地细节是什么样？",
    "structure_macro": "结构上有什么可核对的细节？",
    "felt_benefit": "用后能感受到什么变化？",
    "audience_scene": "适合什么样的日常使用人群？",
    "usage_steps": "完整使用步骤是什么？",
    "spec_decision": "规格/参数是多少？",
    "conversion_close": "还有什么未解决的购买顾虑？",
    "kit_contents": "套装里包含什么？",
    "operate_hands": "如何握持和操作？",
    "capacity_load": "能装多少？",
    "job_result": "实际使用场景是什么？",
    "ports_controls": "屏幕和按键怎么用？",
}

# 口腔兜底（仅 oral 族使用）
_THEME_FALLBACK_ORAL_ES: dict[str, str] = {
    "hero_click": "Cuidado bucal diario",
    "core_benefit": "Limpieza que se nota",
    "correct_use": "Sonrisa más limpia",
    "verified_ingredient": "Ingredientes clave",
    "paste_orifice": "Textura real",
    "texture_macro": "Textura real",
    "structure_macro": "Acabado del tubo",
    "felt_benefit": "Boca más cómoda",
    "audience_scene": "Para tu mañana",
    "usage_steps": "Modo de uso",
    "spec_decision": "Contenido neto",
    "conversion_close": "Listo para el carrito",
    "kit_contents": "Incluye",
    "operate_hands": "Manejo práctico",
    "capacity_load": "Gran capacidad",
    "job_result": "Se nota al usarlo",
}

# 工具/电器等非包装消费品兜底
_THEME_FALLBACK_TOOLS_ES: dict[str, str] = {
    "hero_click": "Masajeador portátil",
    "core_benefit": "Agarre firme",
    "correct_use": "Uso sobre el cuerpo",
    "verified_ingredient": "Materiales clave",
    "paste_orifice": "Detalle de superficie",
    "texture_macro": "Detalle de superficie",
    "structure_macro": "Detalle estructural",
    "felt_benefit": "Contacto al cuerpo",
    "audience_scene": "En tu rutina",
    "usage_steps": "Modo de uso",
    "spec_decision": "Especificaciones",
    "conversion_close": "Elige tu color",
    "kit_contents": "Lo que recibes",
    "operate_hands": "Agarre a dos manos",
    "capacity_load": "Capacidad real",
    "job_result": "Uso sobre el cuerpo",
    "ports_controls": "Pantalla y controles",
}

# 通用非口腔兜底（禁止 tubo / Contenido neto 默认）
_THEME_FALLBACK_ES: dict[str, str] = {
    "hero_click": "Producto destacado",
    "core_benefit": "Función principal",
    "correct_use": "Así se usa",
    "verified_ingredient": "Lo que declara",
    "paste_orifice": "Detalle de cerca",
    "texture_macro": "Detalle de cerca",
    "structure_macro": "Detalle estructural",
    "felt_benefit": "En el uso diario",
    "audience_scene": "En tu rutina",
    "usage_steps": "Modo de uso",
    "spec_decision": "Especificaciones",
    "conversion_close": "Listo para el carrito",
    "kit_contents": "Lo que recibes",
    "operate_hands": "Manejo práctico",
    "capacity_load": "Capacidad real",
    "job_result": "En el uso real",
    "ports_controls": "Controles claros",
}

# 每主题多句轮换，避免跨任务九句固定不变（刻意拉开与「Sonrisa blanca / Aliento fresco」的距离）
_THEME_POOLS_ES: dict[str, list[str]] = {
    "hero_click": [
        "Cuidado bucal diario",
        "Tu pasta del día",
        "Sonrisa con confianza",
        "Higiene que se elige",
        "El esencial de tu baño",
        "Brillo al sonreír",
        "Rutina que se nota",
        "Pasta con propósito",
    ],
    "core_benefit": [
        "Limpieza que se nota",
        "Cuidado al usarlo",
        "Beneficio principal",
        "Sensación de cuidado",
        "Resultado cotidiano",
        "Efecto que buscas",
    ],
    "correct_use": [
        "Cambio al usarlo",
        "Resultado visible",
        "Brillo después del uso",
        "Diferencia al aplicarlo",
        "Se nota al usarlo",
    ],
    "paste_orifice": [
        "Textura de la pasta",
        "Consistencia real",
        "Color de la pasta",
        "Sale suave al extruir",
        "Detalle del orificio",
        "Pasta cremosa al salir",
    ],
    "texture_macro": [
        "Textura de cerca",
        "Acabado de la pasta",
        "Cremosa al tacto",
        "Detalle de textura",
        "Suave entre cerdas",
    ],
    "structure_macro": [
        "Acabado del tubo",
        "Tapa y sellado firmes",
        "Impresión nítida",
        "Cuerpo bien terminado",
        "Calidad del empaque",
        "Sellado que se nota",
    ],
    "felt_benefit": [
        "Sensación al terminar",
        "Se siente cuidado",
        "Confort después",
        "Resultado suave",
        "Sensación agradable",
    ],
    "audience_scene": [
        "Para tu mañana",
        "Rutina familiar",
        "Listo para el día",
        "En tu lavabo",
        "Para toda la casa",
    ],
    "usage_steps": [
        "Modo de uso",
        "Paso a paso",
        "Cómo aplicarlo",
        "Tres pasos claros",
    ],
    "spec_decision": [
        "Contenido neto",
        "Cantidad por tubo",
        "Formato de venta",
        "Lo que recibes",
    ],
    "conversion_close": [
        "Elige con claridad",
        "Listo para el carrito",
        "Decisión sencilla",
        "Vale la pena",
        "Llévalo hoy",
    ],
    "verified_ingredient": [
        "Ingredientes clave",
        "Fórmula destacada",
        "Activos del envase",
        "Lo que declara",
    ],
}

# 工具/按摩器/小电器主题池（禁止管体/净含量）
_THEME_POOLS_TOOLS_ES: dict[str, list[str]] = {
    "hero_click": [
        "Masajeador portátil",
        "Doble agarre",
        "Uso sobre el cuerpo",
        "Diseño a dos manos",
        "Listo para tu rutina",
    ],
    "core_benefit": [
        "Pantalla visible",
        "Agarre firme",
        "Contacto al cuerpo",
        "Control sencillo",
        "Estructura de doble anillo",
    ],
    "operate_hands": [
        "Agarre a dos manos",
        "Sujeción estable",
        "Control a dos manos",
        "Agarre ergonómico",
    ],
    "structure_macro": [
        "Detalle estructural",
        "Doble anillo",
        "Acabado del cuerpo",
        "Uniones firmes",
        "Textura de agarre",
        "Pantalla y botones",
    ],
    "ports_controls": [
        "Pantalla y controles",
        "Botones claros",
        "Modo en pantalla",
        "Panel de control",
    ],
    "job_result": [
        "Uso sobre el cuerpo",
        "Contacto real",
        "En la rutina",
        "Aplicación práctica",
    ],
    "audience_scene": [
        "En tu rutina",
        "Uso diario",
        "Para casa",
        "Cuidado personal",
    ],
    "usage_steps": [
        "Modo de uso",
        "Paso a paso",
        "Cómo usarlo",
        "Tres pasos claros",
    ],
    "spec_decision": [
        "Especificaciones",
        "Datos del producto",
        "Lo que recibes",
        "Formato de venta",
    ],
    "kit_contents": [
        "Incluye",
        "Lo que recibes",
        "Contenido del paquete",
    ],
    "conversion_close": [
        "Elige tu color",
        "Listo para el carrito",
        "Decisión sencilla",
        "Tu opción de color",
    ],
    "felt_benefit": [
        "Contacto al cuerpo",
        "Sensación de uso",
        "En la práctica",
    ],
    "correct_use": [
        "Uso sobre el cuerpo",
        "Postura correcta",
        "Contacto real",
    ],
}

# 通用非口腔池（默认不再用 tubo / Contenido neto）
_THEME_POOLS_GENERIC_ES: dict[str, list[str]] = {
    "hero_click": [
        "Producto destacado",
        "Diseño real",
        "Listo para elegir",
        "Lo esencial del SKU",
    ],
    "core_benefit": [
        "Función principal",
        "Beneficio concreto",
        "Uso diario",
        "Diseño pensado",
    ],
    "structure_macro": [
        "Detalle estructural",
        "Acabado del cuerpo",
        "Uniones firmes",
        "Superficie nítida",
        "Calidad visible",
    ],
    "spec_decision": [
        "Especificaciones",
        "Datos del producto",
        "Lo que recibes",
        "Formato de venta",
    ],
    "job_result": [
        "En el uso real",
        "Resultado práctico",
        "Uso cotidiano",
    ],
    "operate_hands": [
        "Manejo práctico",
        "Fácil de usar",
        "Control sencillo",
    ],
    "audience_scene": [
        "En tu rutina",
        "Uso diario",
        "Para casa",
    ],
    "usage_steps": [
        "Modo de uso",
        "Paso a paso",
        "Cómo usarlo",
    ],
    "kit_contents": [
        "Incluye",
        "Lo que recibes",
    ],
    "conversion_close": [
        "Listo para el carrito",
        "Decisión sencilla",
        "Elige con datos",
    ],
    "felt_benefit": [
        "En el uso diario",
        "Sensación al usarlo",
    ],
    "correct_use": [
        "Así se usa",
        "Uso correcto",
    ],
    "texture_macro": [
        "Detalle de cerca",
        "Superficie real",
    ],
    "paste_orifice": [
        "Detalle de cerca",
        "Superficie real",
    ],
}

# —— 类目文案族：禁止把口腔包套到护发/护肤等 ——
_ORAL_LEAK_RE = re.compile(
    r"\b("
    r"dientes?|sonrisa|aliento|boca\b|cepill(?:ar|ado|o)?|pasta\b|probi[oó]tic|"
    r"enc[ií]as?|bucal|oral|blanqueamient|halitosis|mentolada?"
    r")\b|"
    r"牙膏|口气|牙齿|刷牙|益生菌",
    re.I,
)

# 通用（非口腔）主题包
_THEME_RICH_PACKS_GENERIC: dict[str, list[dict[str, Any]]] = {
    "hero_click": [
        {
            "sub": "El cuidado que buscas, con un beneficio claro desde el primer uso.",
            "bullets": ["Resultado cotidiano", "Fórmula cuidada", "Fácil de usar"],
        },
        {
            "sub": "Elige un producto que se ve y se siente distinto en tu rutina.",
            "bullets": ["Beneficio concreto", "Uso diario", "Calidad visible"],
        },
    ],
    "core_benefit": [
        {
            "sub": "El beneficio principal se nota en el uso diario, sin promesas vacías.",
            "bullets": ["Efecto claro", "Sensación agradable", "Uso sencillo"],
        },
        {
            "sub": "Diseñado para un cuidado concreto que acompaña tu rutina.",
            "bullets": ["Cuidado real", "Resultado suave", "Día a día"],
        },
    ],
    "correct_use": [
        {
            "sub": "Compara el antes y el después: el mismo sujeto, con un aspecto más cuidado.",
            "bullets": ["Antes", "Después", "Mismo producto"],
        },
        {
            "sub": "Una diferencia visual al usarlo: más cuidado, mismo producto.",
            "bullets": ["Cambio visible", "Misma persona", "Sin etiquetas"],
        },
    ],
    "paste_orifice": [
        {
            "sub": "Mira el color y la textura reales al salir del envase.",
            "bullets": ["Color real", "Sale uniforme", "Sin filtros"],
        },
    ],
    "texture_macro": [
        {
            "sub": "Acercamiento a la textura: superficie suave y acabado cremoso al tacto.",
            "bullets": ["Macro real", "Acabado limpio", "Se ve de cerca"],
        },
    ],
    "structure_macro": [
        {
            "sub": "Revisa bordes, uniones y acabado: la estructura se ve como en la venta real.",
            "bullets": ["Bordes limpios", "Unión firme", "Acabado nítido"],
        },
    ],
    "operate_hands": [
        {
            "sub": "Así se sujeta y se controla el producto en uso real, sin pose vacía.",
            "bullets": ["Agarre claro", "Control sencillo", "Postura natural"],
        },
    ],
    "job_result": [
        {
            "sub": "Muestra el producto en una acción real de uso, no solo sostenido a cámara.",
            "bullets": ["Uso real", "Contacto visible", "Resultado práctico"],
        },
    ],
    "kit_contents": [
        {
            "sub": "Confirma qué incluye el paquete antes de comprar.",
            "bullets": ["Piezas incluidas", "Accesorios", "Unidad de venta"],
        },
    ],
    "felt_benefit": [
        {
            "sub": "Después de usarlo, se nota una sensación más cómoda y cuidada.",
            "bullets": ["Sensación agradable", "Confort diario", "Se siente bien"],
        },
        {
            "sub": "Una sensación duradera que acompaña tu día después del uso.",
            "bullets": ["Se siente cuidado", "Resultado suave", "Rutina fácil"],
        },
    ],
    "audience_scene": [
        {
            "sub": "Para tu rutina diaria: fácil de integrar mañana y noche.",
            "bullets": ["Uso diario", "Para casa", "Rutina simple"],
        },
    ],
    "usage_steps": [
        {
            "sub": "Sigue tres pasos claros para un uso completo y efectivo.",
            "bullets": ["Preparar", "Aplicar", "Terminar"],
        },
    ],
    "spec_decision": [
        {
            "sub": "Confirma medidas, peso y lo incluido antes de añadir al carrito.",
            "bullets": ["Dato verificable", "Formato de venta", "Lo que recibes"],
        },
    ],
    "conversion_close": [
        {
            "sub": "Una decisión sencilla con los datos que ya viste en las fotos anteriores.",
            "bullets": ["Coincide con el SKU", "Uso claro", "Añadir al carrito"],
        },
    ],
    "verified_ingredient": [
        {
            "sub": "Los datos destacados del producto se muestran aquí con claridad.",
            "bullets": ["Lo que declara", "Dato clave", "Sin inventar"],
        },
    ],
}

# 工具/按摩器专属富文案
_THEME_RICH_PACKS_TOOLS: dict[str, list[dict[str, Any]]] = {
    **{k: list(v) for k, v in _THEME_RICH_PACKS_GENERIC.items()},
    "hero_click": [
        {
            "sub": "Forma de doble anillo portátil: se reconoce al instante al sujetarlo.",
            "bullets": ["Anillo doble", "Cuerpo compacto", "Diseño a dos manos"],
        },
        {
            "sub": "Estructura pensada para sujetar con ambas manos sin perder el control.",
            "bullets": ["Agarre firme", "Perfil compacto", "Listo para llevar"],
        },
    ],
    "core_benefit": [
        {
            "sub": "El panel y los botones quedan a la vista para cambiar de modo sin adivinar.",
            "bullets": ["Panel digital", "Botones claros", "Cambio de modo"],
        },
        {
            "sub": "Agarre estable al acercar el anillo al cuerpo durante el uso.",
            "bullets": ["Agarre firme", "Contacto al cuerpo", "Control cercano"],
        },
    ],
    "operate_hands": [
        {
            "sub": "Sujeción estable a dos manos para acercar el anillo al tejido con control.",
            "bullets": ["Agarre firme", "Dos puntos de apoyo", "Control cercano"],
        },
    ],
    "structure_macro": [
        {
            "sub": "Doble anillo, uniones y textura de agarre visibles tal como en el SKU real.",
            "bullets": ["Anillo doble", "Unión firme", "Textura antideslizante"],
        },
        {
            "sub": "Pantalla, botones y acabado del cuerpo sin piezas inventadas.",
            "bullets": ["Panel digital", "Botones táctiles", "Cuerpo mate"],
        },
    ],
    "job_result": [
        {
            "sub": "Contacto directo sobre el cuerpo en una escena de uso real, no solo sostenido a cámara.",
            "bullets": ["Contacto al tejido", "Ángulo de uso", "Escena práctica"],
        },
    ],
    "audience_scene": [
        {
            "sub": "Encaja en el cuidado personal en casa, sin promesas médicas ni resultados inventados.",
            "bullets": ["Uso en casa", "Rutina personal", "Sin promesas médicas"],
        },
    ],
    "spec_decision": [
        {
            "sub": "Medidas, alimentación y contenido de caja solo con datos verificables del SKU.",
            "bullets": ["Medidas", "Alimentación", "Lo incluido"],
        },
    ],
    "kit_contents": [
        {
            "sub": "Una unidad de venta; colores negro y morado son opciones, no un set de dos.",
            "bullets": ["Una unidad", "Color opcional", "Sin kit inventado"],
        },
    ],
    "conversion_close": [
        {
            "sub": "Negro o morado: elige el color real disponible para una sola unidad.",
            "bullets": ["Color negro", "Color morado", "Una unidad"],
        },
    ],
    "usage_steps": [
        {
            "sub": "Sujeta, elige el modo en pantalla y aplica el anillo sobre el cuerpo.",
            "bullets": ["Sujetar", "Elegir modo", "Aplicar"],
        },
    ],
}

_THEME_RICH_PACKS_HAIR: dict[str, list[dict[str, Any]]] = {
    **{k: list(v) for k, v in _THEME_RICH_PACKS_GENERIC.items()},
    "hero_click": [
        {
            "sub": "Un cuidado para tu cabello que se nota en brillo y suavidad.",
            "bullets": ["Cabello más suave", "Brillo natural", "Rutina fácil"],
        },
        {
            "sub": "Elige un acondicionador pensado para tu melena del día a día.",
            "bullets": ["Suavidad al tacto", "Menos frizz", "Fácil de peinar"],
        },
    ],
    "core_benefit": [
        {
            "sub": "El beneficio principal se nota en la suavidad y el brillo después del lavado.",
            "bullets": ["Cabello sedoso", "Brillo sano", "Peinado fácil"],
        },
        {
            "sub": "Diseñado para dejar el cabello más manejable, sin apelmazar.",
            "bullets": ["Menos enredo", "Tacto suave", "Acabado ligero"],
        },
    ],
    "correct_use": [
        {
            "sub": "Compara el antes y el después: el mismo cabello, con más brillo y suavidad.",
            "bullets": ["Antes opaco", "Después más brillante", "Mismo producto"],
        },
    ],
    "felt_benefit": [
        {
            "sub": "Después del enjuague, el cabello se siente más suave y fácil de peinar.",
            "bullets": ["Suavidad al tacto", "Menos frizz", "Brillo ligero"],
        },
        {
            "sub": "Una sensación cuidada que acompaña tu día después del lavado.",
            "bullets": ["Cabello cómodo", "Peinado sencillo", "Acabado sano"],
        },
    ],
    "usage_steps": [
        {
            "sub": "Sigue tres pasos claros para acondicionar el cabello con buen resultado.",
            "bullets": ["Aplicar en hebras", "Masajear", "Enjuagar"],
        },
        {
            "sub": "Aplicación sencilla: cantidad justa, masaje suave y enjuague completo.",
            "bullets": ["Cabello húmedo", "De medios a puntas", "Enjuague final"],
        },
    ],
    "conversion_close": [
        {
            "sub": "Si buscas suavidad y brillo diario, este cuidado encaja en tu rutina.",
            "bullets": ["Beneficio claro", "Uso cotidiano", "Listo para pedir"],
        },
    ],
}

_THEME_RICH_PACKS_SKIN: dict[str, list[dict[str, Any]]] = {
    **{k: list(v) for k, v in _THEME_RICH_PACKS_GENERIC.items()},
    "hero_click": [
        {
            "sub": "Un cuidado para tu piel que se siente desde el primer uso.",
            "bullets": ["Piel más cómoda", "Textura agradable", "Rutina diaria"],
        },
    ],
    "core_benefit": [
        {
            "sub": "El beneficio principal se nota en la suavidad e hidratación al aplicarlo.",
            "bullets": ["Hidratación", "Tacto suave", "Absorción ligera"],
        },
    ],
    "felt_benefit": [
        {
            "sub": "Después de aplicarlo, la piel se siente más suave y cuidada.",
            "bullets": ["Piel cómoda", "Sensación fresca", "Acabado suave"],
        },
    ],
    "usage_steps": [
        {
            "sub": "Sigue tres pasos claros para aplicar el producto correctamente.",
            "bullets": ["Limpiar", "Aplicar", "Extender"],
        },
    ],
}

_THEME_RICH_PACKS_ORAL: dict[str, list[dict[str, Any]]] = {
    "hero_click": [
        {
            "sub": "Una pasta pensada para tu rutina diaria y una sonrisa más confiada.",
            "bullets": ["Limpieza al cepillar", "Sensación fresca", "Uso cada mañana"],
        },
        {
            "sub": "El cuidado bucal que buscas, con un beneficio claro desde el primer uso.",
            "bullets": ["Brillo al sonreír", "Boca más cómoda", "Hábito sencillo"],
        },
    ],
    "core_benefit": [
        {
            "sub": "El beneficio principal se nota en la limpieza y el frescor después de cepillar.",
            "bullets": ["Limpieza profunda", "Aliento más neutro", "Dientes más limpios"],
        },
        {
            "sub": "Diseñada para dejar una sensación limpia que dura más que un simple enjuague.",
            "bullets": ["Frescura residual", "Cepillado cómodo", "Sonrisa de cerca"],
        },
    ],
    "correct_use": [
        {
            "sub": "Compara el antes y el después: la misma sonrisa, con un aspecto más limpio.",
            "bullets": ["Antes opaco", "Después más limpio", "Mismo producto"],
        },
    ],
    "paste_orifice": [
        {
            "sub": "Mira el color y la textura reales al salir por el orificio del tubo.",
            "bullets": ["Color real", "Sale uniforme", "Sin filtros"],
        },
    ],
    "texture_macro": [
        {
            "sub": "Acercamiento a la pasta: superficie suave y acabado cremoso al tacto.",
            "bullets": ["Macro real", "Acabado limpio", "Se ve de cerca"],
        },
    ],
    "structure_macro": [
        {
            "sub": "Revisa bordes, tapa e impresión: el envase se ve como en la venta real.",
            "bullets": ["Bordes limpios", "Tapa firme", "Texto legible"],
        },
    ],
    "felt_benefit": [
        {
            "sub": "Después de cepillar, la boca se siente limpia y el aliento más neutro.",
            "bullets": ["Sensación limpia", "Frescura residual", "Confort oral"],
        },
        {
            "sub": "Una sensación duradera que acompaña tu día después del cepillado.",
            "bullets": ["Se siente fresco", "Boca cómoda", "Confianza al hablar"],
        },
    ],
    "audience_scene": list(_THEME_RICH_PACKS_GENERIC["audience_scene"]),
    "usage_steps": [
        {
            "sub": "Sigue tres pasos claros para un cepillado completo y efectivo.",
            "bullets": ["Extruir pasta", "Cepillar bien", "Enjuagar"],
        },
    ],
    "spec_decision": [
        {
            "sub": "Confirma el contenido neto y el formato antes de añadir al carrito.",
            "bullets": ["Dato en el envase", "Formato de venta", "Cantidad clara"],
        },
    ],
    "conversion_close": [
        {
            "sub": "Si buscas limpieza diaria y una sonrisa más confiada, este tubo encaja.",
            "bullets": ["Beneficio claro", "Uso cotidiano", "Listo para pedir"],
        },
    ],
    "verified_ingredient": list(_THEME_RICH_PACKS_GENERIC["verified_ingredient"]),
}

_THEME_RICH_BY_FAMILY: dict[str, dict[str, list[dict[str, Any]]]] = {
    "oral": _THEME_RICH_PACKS_ORAL,
    "hair": _THEME_RICH_PACKS_HAIR,
    "skin": _THEME_RICH_PACKS_SKIN,
    "body_bath": _THEME_RICH_PACKS_SKIN,
    "tools": _THEME_RICH_PACKS_TOOLS,
    "generic": _THEME_RICH_PACKS_GENERIC,
}

# 口腔专用卖点簇（非口腔品类禁止使用）
_CLUSTER_RICH_ORAL: dict[str, list[dict[str, Any]]] = {
    "probiotic": [
        {
            "sub": "Cuidado con probióticos para una higiene bucal que se siente distinta.",
            "bullets": ["Fórmula probiótica", "Equilibrio bucal", "Uso diario"],
        },
    ],
    "whitening": [
        {
            "sub": "Ayuda a una sonrisa más luminosa con el cepillado de cada día.",
            "bullets": ["Aspecto más blanco", "Manchas menos visibles", "Brillo suave"],
        },
    ],
    "fresh_breath": [
        {
            "sub": "Deja un aliento más fresco para hablar y sonreír con confianza.",
            "bullets": ["Aliento más neutro", "Frescura mentolada", "Sensación limpia"],
        },
    ],
}

_CLUSTER_RICH_HAIR: dict[str, list[dict[str, Any]]] = {
    "whitening": [  # 护发语境：亮泽，不是美白牙
        {
            "sub": "Ayuda a un cabello con más brillo y aspecto sano día a día.",
            "bullets": ["Brillo sano", "Suavidad", "Acabado ligero"],
        },
    ],
}

_PLACEHOLDER_BULLET = re.compile(
    r"^(beneficio|claro|real|útil|diario|visible|sentido|premium|calidad)s?$",
    re.I,
)


def _fallback_for_family(family: str, theme: str) -> str:
    if family == "oral":
        return _THEME_FALLBACK_ORAL_ES.get(theme) or _THEME_FALLBACK_ES.get(theme, "Producto destacado")
    if family == "tools":
        return _THEME_FALLBACK_TOOLS_ES.get(theme) or _THEME_FALLBACK_ES.get(theme, "Producto destacado")
    return _THEME_FALLBACK_ES.get(theme, "Producto destacado")


def _pool_line(theme: str, salt: int, occupied_texts: set[str], *, family: str = "generic") -> str:
    if family == "oral":
        pool = list(_THEME_POOLS_ES.get(theme) or [_fallback_for_family(family, theme)])
        oral_extra = {
            "hero_click": ["Sonrisa con confianza", "Cuidado bucal diario"],
            "core_benefit": ["Dientes más limpios", "Boca fresca al instante", "Limpieza al cepillar"],
            "correct_use": ["Sonrisa más limpia", "Se nota al sonreír"],
            "felt_benefit": ["Boca más cómoda", "Aliento más neutro", "Frescura residual"],
        }
        pool = list(oral_extra.get(theme) or []) + pool
    elif family == "tools":
        pool = list(_THEME_POOLS_TOOLS_ES.get(theme) or [_fallback_for_family(family, theme)])
    elif family == "hair":
        pool = list(_THEME_POOLS_GENERIC_ES.get(theme) or _THEME_POOLS_ES.get(theme) or [_fallback_for_family(family, theme)])
        hair_extra = {
            "hero_click": ["Cabello con brillo", "Suavidad al peinar"],
            "core_benefit": ["Cabello más suave", "Brillo sano", "Menos frizz"],
            "correct_use": ["Cabello más brillante", "Suavidad visible"],
            "felt_benefit": ["Cabello sedoso", "Fácil de peinar"],
        }
        pool = list(hair_extra.get(theme) or []) + pool
    else:
        pool = list(
            _THEME_POOLS_GENERIC_ES.get(theme)
            or [_fallback_for_family(family, theme)]
        )
    for i in range(max(1, len(pool)) * 2):
        cand = pool[(salt + i) % len(pool)]
        if family != "oral" and contains_oral_leak(cand):
            continue
        if _family_blocks_packaging_leak(family) and contains_packaging_consumable_leak(cand):
            continue
        if is_meta_headline(cand):
            continue
        if _norm(cand) not in occupied_texts:
            return cand
    base = _fallback_for_family(family, theme)
    if family != "oral" and contains_oral_leak(base):
        base = {"hair": "Cabello más suave", "skin": "Piel más cómoda", "tools": "Producto real"}.get(
            family, "Producto destacado"
        )
    if _family_blocks_packaging_leak(family) and contains_packaging_consumable_leak(base):
        base = "Detalle estructural" if theme == "structure_macro" else "Especificaciones"
    return f"{base}"[:56]

def _rewrite_short_vision_headline(text: str, *, salt: int = 0) -> str:
    raw = (text or "").strip()
    if not raw:
        return raw
    for pat, options in _VISION_HEADLINE_REWRITE:
        if pat.search(raw):
            return options[salt % len(options)]
    return raw[:56]


def _sync_shot_frame_plan(shot: dict) -> None:
    """把定稿文案写回 frame_plan / lock，避免生图仍读到 Beneficio real。"""
    if not isinstance(shot, dict):
        return
    try:
        idx = int(shot.get("index") or 0)
    except (TypeError, ValueError):
        idx = 0
    theme = (shot.get("info_theme_id") or "").strip()
    is_white = idx == 2 or theme == "product_truth" or (shot.get("role") or "") == "white_bg_catalog"
    fp = shot.get("frame_plan") if isinstance(shot.get("frame_plan"), dict) else {}
    if is_white:
        hl = sub = ""
        bullets: list[str] = []
    else:
        hl = (shot.get("display_copy_es_MX") or shot.get("headline_es") or "").strip()[:56]
        sub = (shot.get("subhead_es") or "").strip()[:110]
        bullets = [str(b).strip()[:42] for b in (shot.get("icon_bullets_es") or []) if str(b).strip()][:3]
    if fp:
        fp["headline_es"] = hl
        fp["subhead_es"] = sub
        fp["icon_bullets_es"] = bullets
        shot["frame_plan"] = fp
        try:
            from generation.services.listing_frame_plan import frame_plan_lock_en

            shot["frame_plan_lock_en"] = frame_plan_lock_en(fp, shot)
        except Exception:
            pass


def _is_placeholder_bullet(text: str) -> bool:
    t = (text or "").strip()
    if not t or len(t) < 4:
        return True
    if _PLACEHOLDER_BULLET.match(t):
        return True
    n = _norm(t)
    if n in {
        "el beneficio principal de este producto",
        "el beneficio que importa después de usarlo",
        "pensado para el uso diario",
        "beneficio principal visible",
        "beneficio real",
        "dato concreto",
        "beneficio concreto",
        "calidad visible",
        "uso cotidiano",
        "uso diario",
        "se nota al usarlo",
        "cuidado real",
        "resultado suave",
        "día a día",
        "fácil de usar",
        "seguro de usar",
        "mejora tu bienestar",
        "cuida tu cuerpo",
        "resultado del uso",
        "elige con claridad",
    }:
        return True
    try:
        from generation.services.listing_llm_display_copy import is_universal_filler

        if is_universal_filler(t):
            return True
    except Exception:
        pass
    return False


def _clean_bullets(bullets: list[str] | None) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for b in bullets or []:
        s = str(b or "").strip()
        if not s or _is_placeholder_bullet(s):
            continue
        n = _norm(s)
        if n in seen:
            continue
        seen.add(n)
        out.append(s[:42])
        if len(out) >= 3:
            break
    return out


def resolve_copy_family(analysis: dict | None, user_prompt: str = "") -> str:
    """文案族：oral / hair / skin / body_bath / tools / generic。"""
    analysis = analysis if isinstance(analysis, dict) else {}
    zone = str(analysis.get("application_zone") or "").strip().lower()
    if zone in ("body_care_device", "handheld_tool", "device", "tool"):
        return "tools"
    if zone in ("oral", "hair", "skin_face", "skin_body", "body_bath", "body_hand"):
        if zone == "oral":
            return "oral"
        if zone == "hair":
            return "hair"
        if zone in ("skin_face", "skin_body", "body_hand"):
            return "skin"
        if zone == "body_bath":
            return "body_bath"
    try:
        from generation.services.listing_v2_purchase_path import resolve_category_route_id

        cat = resolve_category_route_id(analysis, user_prompt)
    except Exception:
        cat = str(
            analysis.get("product_category_route")
            or analysis.get("category")
            or ""
        ).lower()
    cat = (cat or "").strip().lower()
    if cat in ("tools", "small_appliance", "tool", "appliance"):
        return "tools"
    if cat in ("oral_care", "toothpaste", "oral"):
        return "oral"
    if cat in ("hair", "haircare", "shampoo", "conditioner"):
        return "hair"
    if cat in ("skincare", "beauty_makeup", "skin"):
        return "skin"
    if cat in ("body_wash", "bath", "body_bath"):
        return "body_bath"
    blob = " ".join(
        [
            user_prompt or "",
            str(analysis.get("product_name_en") or ""),
            str(analysis.get("product_name_es") or ""),
            str(analysis.get("category") or ""),
            str(analysis.get("label_text_exact") or ""),
            str(analysis.get("primary_function") or ""),
        ]
    ).lower()
    if re.search(
        r"筋膜|按摩器|按摩枪|fascia|massager|massage\s*gun|双环|grip\s*ring|"
        r"工具|电钻|扳手|支架|appliance|handheld\s*tool",
        blob,
    ):
        return "tools"
    if re.search(r"toothpaste|tooth\s*paste|oral|牙膏|漱口水|dentífric", blob):
        return "oral"
    if re.search(r"conditioner|acondicionador|shampoo|shampoo|hair\s*oil|护发|护发素|洗发水|发油", blob):
        return "hair"
    if re.search(r"serum|moisturizer|cream|护肤|面霜|精华|lotion", blob):
        return "skin"
    if re.search(r"body\s*wash|shower\s*gel|沐浴", blob):
        return "body_bath"
    return "generic"


def contains_oral_leak(text: str) -> bool:
    return bool(_ORAL_LEAK_RE.search(text or ""))


def contains_packaging_consumable_leak(text: str) -> bool:
    """管体/净含量/盖子印刷等包装消费品话术。"""
    return bool(_PACKAGING_CONSUMABLE_LEAK_RE.search(text or ""))


def _family_blocks_packaging_leak(family: str) -> bool:
    return family in ("tools", "generic")


def _usage_steps_for_family(family: str, analysis: dict) -> tuple[str, list[str]]:
    raw = analysis.get("correct_usage_steps_en") or []
    defaults = {
        "oral": (
            "Sigue tres pasos claros para un cepillado completo y efectivo.",
            ["Paso 1: extruir pasta", "Paso 2: cepillar", "Paso 3: enjuagar"],
        ),
        "hair": (
            "Sigue tres pasos claros para acondicionar el cabello con buen resultado.",
            ["Paso 1: aplicar en hebras", "Paso 2: masajear", "Paso 3: enjuagar"],
        ),
        "skin": (
            "Sigue tres pasos claros para aplicar el producto correctamente.",
            ["Paso 1: limpiar", "Paso 2: aplicar", "Paso 3: extender"],
        ),
        "body_bath": (
            "Sigue tres pasos claros para un lavado completo y efectivo.",
            ["Paso 1: mojar", "Paso 2: aplicar", "Paso 3: enjuagar"],
        ),
        "generic": (
            "Sigue tres pasos claros para un uso completo y efectivo.",
            ["Paso 1: preparar", "Paso 2: aplicar", "Paso 3: terminar"],
        ),
    }
    sub, steps_es = defaults.get(family) or defaults["generic"]
    if isinstance(raw, list) and raw:
        mapped = []
        for i, step in enumerate(raw[:3]):
            s = str(step or "").strip()
            low = s.lower()
            if family == "oral":
                if "squeez" in low or "pea" in low or "挤" in s:
                    mapped.append("Paso 1: extruir pasta")
                elif "brush" in low or "刷" in s:
                    mapped.append("Paso 2: cepillar")
                elif "rinse" in low or "漱" in s:
                    mapped.append("Paso 3: enjuagar")
                else:
                    mapped.append(f"Paso {i + 1}: {s[:28]}")
            elif family == "hair":
                if "wet" in low or "apply" in low or "涂" in s or "涂抹" in s:
                    mapped.append(f"Paso {i + 1}: {s[:28]}" if s else steps_es[i])
                elif "massage" in low or "梳" in s or "揉" in s:
                    mapped.append(f"Paso {i + 1}: masajear")
                elif "rinse" in low or "冲" in s:
                    mapped.append(f"Paso {i + 1}: enjuagar")
                else:
                    mapped.append(f"Paso {i + 1}: {s[:28]}")
            else:
                mapped.append(f"Paso {i + 1}: {s[:28]}")
        while len(mapped) < 3:
            mapped.append(steps_es[len(mapped)])
        # 非口腔：清洗误映射的牙膏步骤
        if family != "oral":
            mapped = [
                steps_es[i] if contains_oral_leak(m) else m for i, m in enumerate(mapped[:3])
            ]
        return sub, mapped[:3]
    return sub, steps_es[:3]


def build_rich_copy_pack(
    theme: str,
    headline: str,
    *,
    salt: int = 0,
    cluster: str | None = None,
    analysis: dict | None = None,
    user_prompt: str = "",
    family: str | None = None,
) -> tuple[str, list[str]]:
    """为可见标题生成完整副句 + 三条具体要点（按类目族隔离）。"""
    analysis = analysis if isinstance(analysis, dict) else {}
    family = family or resolve_copy_family(analysis, user_prompt)
    if theme == "usage_steps":
        return _usage_steps_for_family(family, analysis)

    packs: list[dict[str, Any]] = []
    # 口腔簇只给口腔；护发可用护发版 whitening(=亮泽)
    if cluster:
        if family == "oral" and cluster in _CLUSTER_RICH_ORAL:
            packs.extend(_CLUSTER_RICH_ORAL[cluster])
        elif family == "hair" and cluster in _CLUSTER_RICH_HAIR:
            packs.extend(_CLUSTER_RICH_HAIR[cluster])
        elif family != "oral" and cluster in ("probiotic", "fresh_breath", "whitening"):
            # 非口腔禁止口腔簇文案
            pass
    family_packs = _THEME_RICH_BY_FAMILY.get(family) or _THEME_RICH_PACKS_GENERIC
    packs.extend(family_packs.get(theme) or _THEME_RICH_PACKS_GENERIC.get(theme) or [])
    if not packs:
        if family == "tools":
            packs = [
                {
                    "sub": f"{headline}: estructura y manejo reales según el SKU."[:90],
                    "bullets": ["Agarre firme", "Control visible", "Uso sobre el cuerpo"],
                }
            ]
        else:
            packs = [
                {
                    "sub": f"{headline}: un detalle verificable del producto en venta."[:90],
                    "bullets": ["Hecho verificable", "Detalle del SKU", "Uso real"],
                }
            ]
    # 非口腔：过滤口腔泄漏；tools/generic 再过滤包装消费品泄漏
    if family != "oral":
        safe = []
        for p in packs:
            sub_t = str(p.get("sub") or "")
            bullets_t = [str(b) for b in (p.get("bullets") or [])]
            if contains_oral_leak(sub_t) or any(contains_oral_leak(b) for b in bullets_t):
                continue
            if _family_blocks_packaging_leak(family) and (
                contains_packaging_consumable_leak(sub_t)
                or any(contains_packaging_consumable_leak(b) for b in bullets_t)
            ):
                continue
            safe.append(p)
        if safe:
            packs = safe
        else:
            fam_packs = _THEME_RICH_BY_FAMILY.get(family) or _THEME_RICH_PACKS_GENERIC
            packs = list(fam_packs.get(theme) or _THEME_RICH_PACKS_GENERIC.get(theme) or packs[:1])
    pack = packs[salt % len(packs)]
    sub = str(pack.get("sub") or "").strip()[:110]
    # 丢掉指令口吻 / 万能副句；要点不得复读标题
    try:
        from generation.services.listing_llm_display_copy import is_universal_filler

        if is_universal_filler(sub):
            sub = ""
    except Exception:
        pass
    bullets = _clean_bullets(list(pack.get("bullets") or []))
    hl_tokens = set(re.findall(r"[a-záéíóúñü]{4,}", _norm(headline)))
    if hl_tokens:
        bullets = [
            b
            for b in bullets
            if len(set(re.findall(r"[a-záéíóúñü]{4,}", _norm(b))) & hl_tokens) < max(1, len(hl_tokens))
            or len(set(re.findall(r"[a-záéíóúñü]{4,}", _norm(b)))) > len(hl_tokens) + 1
        ]
    while len(bullets) < 3:
        filler = (
            ["Uso real", "Agarre firme", "Dato verificable", "Control sencillo"]
            if family == "tools"
            else ["Uso diario", "Resultado claro", "Fácil de notar", "Cuidado real"]
        )
        cand = filler[len(bullets) % len(filler)]
        if _norm(cand) not in {_norm(b) for b in bullets}:
            bullets.append(cand)
        else:
            bullets.append(f"Detalle {len(bullets) + 1}")
    if family != "oral" and (contains_oral_leak(sub) or any(contains_oral_leak(b) for b in bullets)):
        fam_packs = _THEME_RICH_BY_FAMILY.get(family) or _THEME_RICH_PACKS_GENERIC
        fallback = (fam_packs.get(theme) or _THEME_RICH_PACKS_GENERIC.get(theme) or _THEME_RICH_PACKS_GENERIC["core_benefit"])[0]
        sub = str(fallback.get("sub") or "")[:110]
        bullets = _clean_bullets(list(fallback.get("bullets") or [])) or ["Uso diario", "Resultado claro", "Cuidado real"]
    if _family_blocks_packaging_leak(family) and (
        contains_packaging_consumable_leak(sub) or any(contains_packaging_consumable_leak(b) for b in bullets)
    ):
        tools_packs = _THEME_RICH_BY_FAMILY.get("tools") or _THEME_RICH_PACKS_GENERIC
        fallback = (tools_packs.get(theme) or _THEME_RICH_PACKS_GENERIC.get(theme) or _THEME_RICH_PACKS_GENERIC["core_benefit"])[0]
        sub = str(fallback.get("sub") or "")[:110]
        bullets = _clean_bullets(list(fallback.get("bullets") or [])) or ["Uso real", "Agarre firme", "Dato verificable"]
    return sub, bullets[:3]

def scrub_oral_leak_from_shot(shot: dict, *, family: str, analysis: dict, user_prompt: str = "") -> None:
    """非口腔品类：清掉误入的牙膏/口气文案并重填类目包。"""
    if family == "oral" or not isinstance(shot, dict):
        return
    try:
        idx = int(shot.get("index") or 0)
    except (TypeError, ValueError):
        idx = 0
    if idx in (0, 2):
        return
    theme = (shot.get("info_theme_id") or "").strip() or "core_benefit"
    hl = (shot.get("display_copy_es_MX") or shot.get("headline_es") or "").strip()
    sub = (shot.get("subhead_es") or "").strip()
    bullets = [str(b) for b in (shot.get("icon_bullets_es") or [])]
    dirty = contains_oral_leak(hl) or contains_oral_leak(sub) or any(contains_oral_leak(b) for b in bullets)
    if not dirty:
        return
    if contains_oral_leak(hl):
        hl = _pool_line(theme, idx * 5, set(), family=family)
        if contains_oral_leak(hl):
            hl = {
                "hair": "Cabello más suave",
                "skin": "Piel más cómoda",
                "body_bath": "Piel limpia y fresca",
                "tools": "Producto real",
            }.get(family, "Producto destacado")
        shot["headline_es"] = hl[:56]
        shot["display_copy_es_MX"] = hl[:56]
    sub2, bullets2 = build_rich_copy_pack(
        theme,
        hl or _fallback_for_family(family, theme),
        salt=idx * 11,
        analysis=analysis,
        user_prompt=user_prompt,
        family=family,
    )
    shot["subhead_es"] = sub2
    shot["icon_bullets_es"] = bullets2
    shot["display_subhead_es_MX"] = sub2
    shot["display_bullets_es_MX"] = bullets2


def scrub_packaging_leak_from_shot(shot: dict, *, family: str, analysis: dict, user_prompt: str = "") -> None:
    """tools/generic：清掉管体/净含量/盖子印刷等包装消费品话术。"""
    if not _family_blocks_packaging_leak(family) or not isinstance(shot, dict):
        return
    try:
        idx = int(shot.get("index") or 0)
    except (TypeError, ValueError):
        idx = 0
    if idx in (0, 2):
        return
    theme = (shot.get("info_theme_id") or "").strip() or "core_benefit"
    hl = (shot.get("display_copy_es_MX") or shot.get("headline_es") or "").strip()
    sub = (shot.get("subhead_es") or "").strip()
    bullets = [str(b) for b in (shot.get("icon_bullets_es") or [])]
    dirty = (
        contains_packaging_consumable_leak(hl)
        or contains_packaging_consumable_leak(sub)
        or any(contains_packaging_consumable_leak(b) for b in bullets)
        or is_meta_headline(hl)
    )
    if not dirty:
        return
    if contains_packaging_consumable_leak(hl) or is_meta_headline(hl):
        if theme == "spec_decision":
            hl = extract_net_content_label(analysis, user_prompt, family=family)
        else:
            hl = _pool_line(theme, idx * 7, set(), family=family)
        if contains_packaging_consumable_leak(hl) or is_meta_headline(hl):
            hl = _fallback_for_family(family, theme)
        shot["headline_es"] = hl[:56]
        shot["display_copy_es_MX"] = hl[:56]
        shot["assigned_primary_message_es"] = hl[:56]
    sub2, bullets2 = build_rich_copy_pack(
        theme,
        hl or _fallback_for_family(family, theme),
        salt=idx * 13,
        analysis=analysis,
        user_prompt=user_prompt,
        family=family,
    )
    shot["subhead_es"] = sub2
    shot["icon_bullets_es"] = bullets2
    shot["display_subhead_es_MX"] = sub2
    shot["display_bullets_es_MX"] = bullets2


def format_rich_copy_pin_en(shot: dict | None, plan: dict | None = None) -> str:
    """钉在提示词最前的短文案块（抗 8k 截断）；白底图返回空。"""
    shot = shot if isinstance(shot, dict) else {}
    plan = plan if isinstance(plan, dict) else {}
    try:
        idx = int(shot.get("index") or 0)
    except (TypeError, ValueError):
        idx = 0
    if idx == 2 or (shot.get("role") or "") == "white_bg_catalog":
        return ""
    if (shot.get("info_theme_id") or "") == "product_truth":
        return ""
    hl = (
        (shot.get("display_copy_es_MX") or shot.get("headline_es") or "")
        or ((shot.get("frame_plan") or {}).get("headline_es") if isinstance(shot.get("frame_plan"), dict) else "")
        or ""
    ).strip()
    if not hl:
        return ""
    sub = (shot.get("display_subhead_es_MX") or shot.get("subhead_es") or "").strip()
    bullets = list(shot.get("display_bullets_es_MX") or shot.get("icon_bullets_es") or [])
    bullets = [str(b).strip() for b in bullets if str(b).strip()][:3]
    analysis = plan.get("product_analysis") if isinstance(plan.get("product_analysis"), dict) else {}
    user_prompt = (plan.get("user_prompt") or "")[:2000]
    family = (plan.get("copy_family") or "").strip() or resolve_copy_family(analysis, user_prompt)
    if not sub or len(sub) < 12:
        sub, bullets = build_rich_copy_pack(
            (shot.get("info_theme_id") or "").strip() or "core_benefit",
            hl,
            salt=idx * 7,
            analysis=analysis,
            user_prompt=user_prompt,
            family=family,
        )
    if len(bullets) < 2:
        _, bullets = build_rich_copy_pack(
            (shot.get("info_theme_id") or "").strip() or "core_benefit",
            hl,
            salt=idx * 9,
            analysis=analysis,
            user_prompt=user_prompt,
            family=family,
        )
    proof = " · ".join(bullets[:3])
    return (
        "【RICH COPY PIN】 "
        "CRITICAL ON-IMAGE SPANISH — render ALL three layers large and readable (headline alone = FAILED): "
        f"Headline «{hl[:56]}». "
        f"Subhead «{sub[:110]}». "
        f"Proof chips: {proof}. "
        "Place typography in a clear info panel (~25% of frame). "
        "【/RICH COPY PIN】"
    )


def ensure_marketing_route_for_rich_copy(shot: dict) -> None:
    """避免卖点帧被材质/duty 短路径抢走导致只有标题。"""
    theme = (shot.get("info_theme_id") or "").strip()
    if not theme or theme == "product_truth":
        return
    # 核心卖点/转化帧禁止材质整图
    if theme in ("core_benefit", "hero_click", "felt_benefit", "conversion_close", "audience_scene"):
        shot["material_composition_only"] = False
        if (shot.get("layout_subtype") or "") == "material_composition":
            shot["layout_subtype"] = "benefit_solve_visual"
        if (shot.get("visual_subject") or "") in ("material", "pack_surface"):
            shot["visual_subject"] = "benefit_visual"
    # 膏体/结构特写：保留 macro 视觉，但禁止 core_functions duty（该路径只有标题）
    if theme in ("paste_orifice", "texture_macro", "structure_macro"):
        if (shot.get("frame5_variant") or "") == "core_functions":
            shot["frame5_variant"] = "detail_macro"
        if (shot.get("layout_subtype") or "") == "core_functions":
            shot["layout_subtype"] = "detail_macro"
        shot["material_composition_only"] = False
    # 成分帧：强制 ingredient_composition，禁止被 detail_macro / 材质路径抢走
    if theme == "verified_ingredient":
        shot["ingredient_composition_only"] = True
        shot["material_composition_only"] = False
        shot["visual_subject"] = "ingredient"
        try:
            idx = int(shot.get("index") or 0)
        except (TypeError, ValueError):
            idx = 0
        if idx == 3:
            shot["frame3_variant"] = "ingredient_composition"
        else:
            shot["frame5_variant"] = "ingredient_composition"
        shot["layout_subtype"] = "ingredient_composition"
    if theme == "usage_steps":
        shot["frame5_variant"] = "usage_steps"
    if theme == "spec_decision":
        shot["material_composition_only"] = False

# 中文/英文卖点 → 西语短标题（有证据才用；多选项打散跨任务重复）
_USP_TO_ES: list[tuple[re.Pattern[str], list[str]]] = [
    (
        re.compile(r"probiotic|probi[oó]tico|益生菌", re.I),
        ["Pasta con probióticos", "Con probióticos", "Cuidado probiótico", "Fórmula probiótica", "Higiene con probióticos"],
    ),
    (
        re.compile(r"white|whitening|brighten|blanque|美白|亮白", re.I),
        [
            "Blanqueamiento visible",
            "Sonrisa más luminosa",
            "Blancura que se nota",
            "Dientes más brillantes",
            "Brillo al sonreír",
            "Aspecto más blanco",
        ],
    ),
    (
        re.compile(r"fresh|aliento|清新|口气|breath", re.I),
        ["Boca fresca al hablar", "Frescor que dura", "Aliento más neutro", "Sensación mentolada", "Frescura residual"],
    ),
    (
        re.compile(r"clean|干净|清洁|limpia", re.I),
        ["Limpieza que se nota", "Dientes más limpios", "Limpieza diaria", "Boca limpia al instante"],
    ),
    (
        re.compile(r"hydrat|moistur|补水|滋润|humect", re.I),
        ["Hidratación real", "Piel más cómoda", "Humecta al instante"],
    ),
    (re.compile(r"foam|泡沫", re.I), ["Espuma generosa", "Limpieza con espuma", "Espuma suave"]),
]

# 识图短标题过短/过滥时映射到更具体的展示句
_VISION_HEADLINE_REWRITE: list[tuple[re.Pattern[str], list[str]]] = [
    (
        re.compile(r"^sonrisa\s+blanca$", re.I),
        ["Sonrisa más luminosa", "Blancura que se nota", "Brillo al sonreír", "Dientes más brillantes"],
    ),
    (
        re.compile(r"^aliento\s+fresco$", re.I),
        ["Boca fresca al hablar", "Frescor que dura", "Aliento más neutro", "Sensación mentolada"],
    ),
    (
        re.compile(r"^textura\s+real$", re.I),
        ["Textura de la pasta", "Consistencia cremosa", "Pasta suave al tacto"],
    ),
    (
        re.compile(r"^uso\s+diario(\s+correcto)?$", re.I),
        ["Sonrisa más limpia", "Cambio al usarlo", "Brillo después del uso"],
    ),
]

# 主题优先占用的卖点 id（分发层参考）
THEME_PREFERRED_POINT_IDS: dict[str, tuple[str, ...]] = {
    "hero_click": ("core_benefit_hero", "stated_claim_1", "stated_claim_2", "hero_look"),
    "core_benefit": ("stated_claim_1", "stated_claim_2", "core_benefit_hero", "everyday_benefit"),
    "correct_use": ("in_use_demo", "everyday_benefit"),
    "paste_orifice": ("material_surface", "structure_detail"),
    "texture_macro": ("material_surface", "structure_detail"),
    "structure_macro": ("structure_detail", "material_surface"),
    "verified_ingredient": ("stated_claim_2", "stated_claim_1", "material_surface"),
    "felt_benefit": ("everyday_benefit", "stated_claim_2"),
    "usage_steps": ("in_use_demo",),
    "spec_decision": ("purchase_support",),
    "conversion_close": ("purchase_payoff", "target_lifestyle"),
    "audience_scene": ("target_lifestyle", "purchase_payoff"),
    "kit_contents": ("purchase_support",),
}


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip().casefold())


def is_meta_headline(text: str) -> bool:
    n = _norm(text)
    if not n:
        return True
    if n in _META_HEADLINE_BANNED:
        return True
    try:
        from generation.services.listing_llm_display_copy import is_universal_filler

        if is_universal_filler(text):
            return True
    except Exception:
        pass
    # 空泛「que se nota / para decidir / concreto / real」族
    if re.search(
        r"\b(para decidir|que se nota|de un vistazo|al instante|beneficio real|dato concreto|"
        r"resultado del uso|elige con claridad)\b",
        n,
    ) and len(n) < 40:
        if not re.search(
            r"probi|contenido\s*neto\s*:|modo de uso|ingrediente|textura|blanque|"
            r"agarre|pantalla|masaje|especific",
            n,
        ):
            return True
    return False


def looks_like_english_headline(text: str) -> bool:
    """MX 上图禁止纯英文标题（如 Probiotic toothpaste）。"""
    raw = (text or "").strip()
    if not raw:
        return False
    if re.search(r"[áéíóúñüÁÉÍÓÚÑÜ]", raw):
        return False
    if re.search(
        r"\b(contenido|modo de uso|pasta|sonrisa|aliento|dientes|frescura|textura|probiótico|blanqueamiento)\b",
        raw,
        re.I,
    ):
        return False
    return bool(
        re.search(
            r"\b(probiotic|toothpaste|brightening|whitening|fresh breath|oral care|net content|how to use)\b",
            raw,
            re.I,
        )
    )


def claim_cluster_id(text: str) -> str | None:
    raw = text or ""
    for cid, pat in _CLAIM_CLUSTERS:
        if pat.search(raw):
            return cid
    return None


def extract_net_content_label(analysis: dict | None, user_prompt: str = "", *, family: str | None = None) -> str:
    """规格帧标题：口腔/包装消费品用净含量；tools 用 Especificaciones（无证据不写净含量）。"""
    analysis = analysis if isinstance(analysis, dict) else {}
    fam = (family or "").strip() or resolve_copy_family(analysis, user_prompt)
    blob = " ".join(
        [
            str(analysis.get("net_content") or ""),
            str(analysis.get("net_weight") or ""),
            str(analysis.get("label_text_exact") or ""),
            str(analysis.get("package_ocr_text") or ""),
            str(analysis.get("product_name_en") or ""),
            user_prompt or "",
        ]
    )
    m = re.search(
        r"(?:contenido\s*neto|net\s*content|净含量|净重)?\s*[:=]?\s*(\d+[.,]?\d*)\s*(g|gr|gramos|ml|oz)\b",
        blob,
        re.I,
    )
    if not m:
        m = re.search(r"\b(\d+[.,]?\d*)\s*(g|gr|gramos|ml|oz)\b", blob, re.I)
    if m and fam in ("oral", "hair", "skin", "body_bath"):
        num, unit = m.group(1).replace(",", "."), m.group(2).lower()
        if unit in ("gr", "gramos"):
            unit = "g"
        return f"Contenido neto: {num} {unit}"
    if fam == "tools":
        # 已确认的尺寸/供电/重量优先
        for key, label in (
            ("dimensions", "Medidas"),
            ("weight", "Peso"),
            ("power_source", "Alimentación"),
            ("battery", "Batería"),
        ):
            val = str(analysis.get(key) or "").strip()
            if val and len(val) <= 40:
                return f"{label}: {val}"[:56]
        return "Especificaciones"
    if fam in ("oral", "hair", "skin", "body_bath"):
        return "Contenido neto"
    return "Especificaciones"


_TOOLS_ZH_USP_TO_ES: list[tuple[re.Pattern[str], list[str]]] = [
    (re.compile(r"双握|握孔|握持|双环|agarre|doble", re.I), ["Doble agarre", "Agarre firme", "Agarre a dos manos"]),
    (re.compile(r"屏显|显示|数显|pantalla|screen", re.I), ["Pantalla visible", "Modo en pantalla", "Controles claros"]),
    (re.compile(r"震动|按摩|贴身|masaje|vibr", re.I), ["Uso sobre el cuerpo", "Contacto al cuerpo", "Masaje portátil"]),
    (re.compile(r"便携|portable", re.I), ["Diseño portátil", "Compacto", "Fácil de llevar"]),
]


def _usp_to_display_es(text: str, *, salt: int = 0) -> str | None:
    raw = str(text or "").strip()
    if not raw:
        return None
    for pat, options in _USP_TO_ES:
        if pat.search(raw):
            return options[salt % len(options)]
    for pat, options in _TOOLS_ZH_USP_TO_ES:
        if pat.search(raw):
            return options[salt % len(options)]
    # 已是西语短句
    if re.search(r"[áéíóúñüÁÉÍÓÚÑÜ]", raw) and 3 <= len(raw) <= 48:
        return raw[:56]
    # 短中文卖点：尽量映射，否则不输出空泛西语
    if re.search(r"[\u4e00-\u9fff]", raw) and len(raw) <= 24:
        return None
    return None


def extract_differentiator_claims(analysis: dict | None, user_prompt: str = "", *, salt: int = 0) -> list[dict[str, str]]:
    """优先包装标示 + 识图西语标题 + 真实卖点；无证据不写死益生菌。"""
    analysis = analysis if isinstance(analysis, dict) else {}
    family = resolve_copy_family(analysis, user_prompt)
    # 证据池：包装/品名；用户提示里的模板套话不单独当作「益生菌证据」
    evidence_blob = " ".join(
        [
            str(analysis.get("product_name_en") or ""),
            str(analysis.get("product_name_es") or ""),
            str(analysis.get("label_text_exact") or ""),
            str(analysis.get("package_ocr_text") or ""),
            str(analysis.get("identity_lock_en") or ""),
            " ".join(str(x) for x in (analysis.get("key_selling_points") or [])),
            " ".join(str(x) for x in (analysis.get("spanish_headlines") or [])),
        ]
    )
    # 用户提示仅在明确写了卖点时计入（避免模板「牙膏」误触）
    prompt = user_prompt or ""
    if re.search(r"probiotic|益生菌|美白|亮白|whitening|brightening", prompt, re.I):
        evidence_blob = f"{evidence_blob} {prompt}"

    out: list[dict[str, str]] = []
    # 口腔专用差异点：非口腔绝不注入牙膏簇
    if family == "oral" and re.search(r"probiotic|probi[oó]tico|益生菌", evidence_blob, re.I):
        opts = _USP_TO_ES[0][1]
        out.append(
            {
                "claim_en": "Probiotic toothpaste",
                "display_es": opts[salt % len(opts)],
                "cluster": "probiotic",
                "evidence": "visible_package_label",
            }
        )
    if family == "oral" and re.search(r"brightening|whitening|white\s+toothpaste|blanque|美白|亮白", evidence_blob, re.I):
        opts = _USP_TO_ES[1][1]
        out.append(
            {
                "claim_en": "Brightening white",
                "display_es": opts[(salt + 2) % len(opts)],
                "cluster": "whitening",
                "evidence": "package_or_name",
            }
        )
    if family == "hair" and re.search(r"soft|suave|shine|brillo|frizz|acondicion|conditioner", evidence_blob, re.I):
        hair_opts = ["Cabello más suave", "Brillo sano", "Menos frizz", "Fácil de peinar"]
        out.append(
            {
                "claim_en": "Hair softness/shine",
                "display_es": hair_opts[salt % len(hair_opts)],
                "cluster": "hair_care",
                "evidence": "package_or_name",
            }
        )

    # 识图西语标题优先占用（过短滥句改写，避免全套 Sonrisa blanca / Aliento fresco）
    for i, item in enumerate(analysis.get("spanish_headlines") or []):
        text = str(item or "").strip()
        if not text or is_meta_headline(text):
            continue
        display = _rewrite_short_vision_headline(text, salt=salt + i)
        if is_meta_headline(display):
            continue
        if family != "oral" and contains_oral_leak(display):
            continue
        cid = claim_cluster_id(display) or claim_cluster_id(text) or f"es_{i}"
        if family != "oral" and cid in ("probiotic", "whitening", "fresh_breath"):
            continue
        if any(c["cluster"] == cid for c in out):
            continue
        out.append(
            {
                "claim_en": text[:80],
                "display_es": display[:56],
                "cluster": cid,
                "evidence": "vision_spanish_headline",
            }
        )

    for i, item in enumerate(analysis.get("key_selling_points") or []):
        text = str(item or "").strip()
        if not text:
            continue
        cid = claim_cluster_id(text) or f"usp_{i}"
        if family != "oral" and cid in ("probiotic", "whitening", "fresh_breath"):
            # 护发/护肤不吃牙膏美白/口气簇；护发走 hair_care
            if family == "hair":
                cid = "hair_care"
            else:
                continue
        if any(c["cluster"] == cid for c in out):
            continue
        display = _usp_to_display_es(text, salt=salt + i)
        if not display:
            continue
        if family != "oral" and contains_oral_leak(display):
            if family == "hair":
                display = ["Cabello más suave", "Brillo sano", "Menos frizz"][salt % 3]
            else:
                continue
        out.append(
            {
                "claim_en": text[:80],
                "display_es": display[:56],
                "cluster": cid,
                "evidence": "seller_or_analysis",
            }
        )
    return out


def _theme_display_es(
    theme: str,
    *,
    analysis: dict,
    user_prompt: str,
    differentiators: list[dict[str, str]],
    occupied: set[str],
    occupied_texts: set[str],
    salt: int = 0,
    frame4_is_ba: bool = False,
    family: str = "generic",
) -> tuple[str, str | None]:
    """返回 (display_copy_es, cluster_id|None)。"""

    def _pl(th: str, s: int = salt) -> str:
        return _pool_line(th, s, occupied_texts, family=family)

    if theme == "product_truth":
        return "", None
    if theme == "usage_steps":
        return _pl("usage_steps"), "usage"
    if theme == "spec_decision":
        label = extract_net_content_label(analysis, user_prompt, family=family)
        if family != "oral" and contains_packaging_consumable_leak(label) and ":" not in label:
            label = _pl("spec_decision")
        if _norm(label) not in occupied_texts and not is_meta_headline(label):
            return label, "spec"
        return _pl("spec_decision"), "spec"
    if theme in ("paste_orifice", "texture_macro"):
        if family == "tools":
            return _pl("structure_macro"), "structure"
        return _pl(theme), "texture"
    if theme == "structure_macro":
        return _pl("structure_macro"), "structure"
    if theme == "operate_hands":
        return _pl("operate_hands"), "usage"
    if theme == "job_result":
        return _pl("job_result"), "result"
    if theme == "kit_contents":
        return _pl("kit_contents"), "spec"
    if theme == "ports_controls":
        return _pl("ports_controls"), "structure"
    if theme == "verified_ingredient":
        ings = analysis.get("ingredients_en") or analysis.get("ingredients") or []
        if isinstance(ings, list) and ings:
            first = str(ings[0]).strip()
            if first and _norm(first) not in occupied_texts:
                if family != "oral" and contains_oral_leak(first):
                    return _pl(theme), None
                return (first[:40] if re.search(r"[A-Za-zÁÉÍÓÚáéíóú]", first) else _pl(theme)), None
        return _pl(theme), None
    if theme in ("hero_click", "core_benefit"):
        for d in differentiators:
            cid = d["cluster"]
            if cid in occupied:
                continue
            if _norm(d["display_es"]) in occupied_texts:
                continue
            if family != "oral" and contains_oral_leak(d["display_es"]):
                continue
            if family != "oral" and cid in ("probiotic", "whitening", "fresh_breath"):
                continue
            if cid in ("probiotic", "whitening", "hair_care") or theme == "core_benefit":
                return d["display_es"], cid
        for d in differentiators:
            if d["cluster"] not in occupied and _norm(d["display_es"]) not in occupied_texts:
                if family != "oral" and contains_oral_leak(d["display_es"]):
                    continue
                return d["display_es"], d["cluster"]
        return _pl(theme), None
    if theme == "felt_benefit":
        for d in differentiators:
            if d["cluster"] not in occupied and d["cluster"] != "fresh_breath":
                if family != "oral" and contains_oral_leak(d["display_es"]):
                    continue
                if _norm(d["display_es"]) not in occupied_texts:
                    return d["display_es"], d["cluster"]
        return _pl(theme), None
    if theme == "conversion_close":
        for d in differentiators:
            if d["cluster"] not in occupied and _norm(d["display_es"]) not in occupied_texts:
                if family != "oral" and contains_oral_leak(d["display_es"]):
                    continue
                return d["display_es"], d["cluster"]
        return _pl(theme), None
    if theme == "correct_use":
        if frame4_is_ba:
            allow = ("whitening", "fresh_breath", "probiotic") if family == "oral" else ("hair_care",)
            for d in differentiators:
                if d["cluster"] in allow and d["cluster"] not in occupied:
                    if family != "oral" and contains_oral_leak(d["display_es"]):
                        continue
                    if _norm(d["display_es"]) not in occupied_texts:
                        return d["display_es"], d["cluster"]
            return _pl("correct_use"), "result"
        return _pl("correct_use", salt + 3), "usage"
    if theme == "audience_scene":
        return _pl(theme), "audience"
    if theme in _THEME_POOLS_ES or theme in _THEME_POOLS_TOOLS_ES or theme in _THEME_POOLS_GENERIC_ES:
        return _pl(theme), None
    return _fallback_for_family(family, theme), None



def _rewrite_point_visual_for_theme(theme: str, shot: dict, analysis: dict, *, family: str = "generic") -> None:
    if theme == "usage_steps":
        steps = analysis.get("correct_usage_steps_en") or []
        if not isinstance(steps, list) or not steps:
            if family == "oral":
                steps = ["Apply paste on brush", "Brush thoroughly", "Rinse to finish"]
            elif family == "hair":
                steps = ["Apply on wet hair", "Massage through lengths", "Rinse thoroughly"]
            else:
                steps = ["Prepare the product", "Apply as directed", "Finish the routine"]
        seq = " | ".join(f"Paso {i}: {str(s)[:40]}" for i, s in enumerate(steps[:3], 1))
        shot["frame5_variant"] = "usage_steps"
        shot["product_pose_theme"] = "step_row"
        shot["placement_lock"] = (
            "PLACEMENT — USAGE STEPS: one unified frame with three continuous actions "
            f"({seq}). NOT a single squeeze close-up. NOT a smiling hold portrait."
        )
        if family == "oral":
            shot["product_pose_lock_en"] = (
                "PRODUCT POSE — continuous step sequence in ONE frame (squeeze → brush → rinse). "
                "Product appears only where the step needs it."
            )
        elif family == "hair":
            shot["product_pose_lock_en"] = (
                "PRODUCT POSE — continuous step sequence in ONE frame (apply → massage → rinse). "
                "Hair care product appears only where the step needs it. FORBIDDEN: teeth/toothbrush."
            )
        else:
            shot["product_pose_lock_en"] = (
                "PRODUCT POSE — continuous step sequence in ONE frame. "
                "Product appears only where the step needs it."
            )
    elif theme == "spec_decision":
        if family == "tools":
            shot["placement_lock"] = (
                "PLACEMENT — SPEC decision for tools/device: show verified size/power/kit callouts only. "
                "FORBIDDEN: toothpaste net-content / tube packaging layout. "
                "NOT a random remake of the white catalog."
            )
        else:
            shot["placement_lock"] = (
                "PLACEMENT — SPEC decision: packaging with readable net content / quantity callout. "
                "NOT a random angle remake of the white catalog. NOT a craft macro without numbers."
            )
    elif theme in ("paste_orifice", "texture_macro"):
        if family == "tools":
            shot["placement_lock"] = (
                "PLACEMENT — STRUCTURE macro for device: rings/controls/surface ≥60% of frame. "
                "FORBIDDEN: cream/gel/tube paste still-life."
            )
            shot["product_pose_theme"] = shot.get("product_pose_theme") or "detail_macro"
        else:
            shot["placement_lock"] = (
                "PLACEMENT — MACRO detail: paste/orifice/texture ≥60% of frame. "
                "Full tube optional. NOT bathroom lifestyle. NOT mint leaves unless verified."
            )
            shot["product_pose_theme"] = shot.get("product_pose_theme") or "macro_orifice"
    elif theme == "structure_macro" and family == "tools":
        shot["placement_lock"] = (
            "PLACEMENT — STRUCTURE macro: dual-ring body, seams, grip texture, or controls close-up. "
            "FORBIDDEN: packaging tube finish / cap print / net-content still-life."
        )
        shot["product_pose_theme"] = shot.get("product_pose_theme") or "detail_macro"
    elif theme in ("operate_hands", "job_result") and family == "tools":
        shot["placement_lock"] = (
            "PLACEMENT — real use: product contacting body / hands operating controls. "
            "FORBIDDEN: smiling model only holding SKU to camera with no contact."
        )
    elif theme == "hero_click":
        shot["human_budget"] = "none"
        shot["human_cast_mode"] = "none"
        shot["human_cast_mandatory"] = False
        shot.pop("human_cast_mandatory_en", None)


def apply_listing_display_copy(plan: dict, *, job=None) -> dict:
    """按主题重写每镜可见文案，执行 claim 占用，隔离内部职责名。"""
    if not isinstance(plan, dict):
        return plan
    if (plan.get("plan_template") or "").strip() not in ("tk_mx_ecommerce_9", "tk_br_ecommerce_9"):
        return plan

    analysis = plan.get("product_analysis") if isinstance(plan.get("product_analysis"), dict) else {}
    user_prompt = (plan.get("user_prompt") or "")[:2000]
    if job is not None and not user_prompt:
        user_prompt = (getattr(job, "prompt", None) or "")[:2000]

    # 用任务种子打散同模板文案（避免 #393/#394/#395 九句完全一致）
    seed_src = f"{plan.get('job_id') or ''}|{user_prompt[:80]}|{analysis.get('label_text_exact') or ''}|{analysis.get('product_name_en') or ''}"
    salt = sum(ord(c) for c in seed_src) % 97
    family = resolve_copy_family(analysis, user_prompt)
    plan["copy_family"] = family
    # 优先：大模型基于真实卖点写逐帧文案（模板仅兜底；同 plan 缓存避免重复打 LLM）
    llm_by_idx: dict[int, dict[str, Any]] = {}
    try:
        from generation.services.listing_llm_display_copy import apply_llm_display_copy_to_plan

        cached = plan.get("llm_display_copy") if isinstance(plan.get("llm_display_copy"), dict) else {}
        if not (
            cached.get("ok")
            and cached.get("family") == family
            and isinstance(cached.get("frames"), dict)
            and cached.get("frames")
        ):
            plan = apply_llm_display_copy_to_plan(plan, family=family)
        raw_frames = (plan.get("llm_display_copy") or {}).get("frames") or {}
        for k, v in raw_frames.items():
            try:
                llm_by_idx[int(k)] = v if isinstance(v, dict) else {}
            except (TypeError, ValueError):
                continue
    except Exception:
        llm_by_idx = {}
    differentiators = extract_differentiator_claims(analysis, user_prompt, salt=salt)
    occupied: set[str] = set()
    occupied_texts: set[str] = set()
    frame4_is_ba = (
        (plan.get("frame4_variant_id") or "") == "before_after_visual"
        or any(
            isinstance(s, dict)
            and int(s.get("index") or 0) == 4
            and (s.get("frame4_variant") or "") == "before_after_visual"
            for s in (plan.get("shots") or [])
        )
    )
    # 先让图1/3 优先占用 probiotic / whitening
    priority_order = [1, 3, 5, 8, 7, 4, 6, 9]
    shots_by = {int(s.get("index") or 0): s for s in plan.get("shots") or [] if isinstance(s, dict)}

    frame_reports: list[dict[str, Any]] = []

    def _apply_one(idx: int) -> None:
        nonlocal occupied
        shot = shots_by.get(idx)
        if not shot:
            return
        theme = (shot.get("info_theme_id") or "").strip() or f"theme_{idx}"
        if idx == 2 or theme == "product_truth" or (shot.get("role") or "") == "white_bg_catalog":
            shot["internal_role"] = "product_truth"
            shot["buyer_question"] = _THEME_BUYER_Q.get("product_truth", "")
            # 白底合规图：零营销文案硬闸
            for key in (
                "display_copy_es_MX",
                "headline_es",
                "subhead_es",
                "assigned_primary_message_es",
                "key_message_es",
                "prompt_es",
                "display_subhead_es_MX",
                "rich_copy_pin_en",
                "on_image_text_required_en",
                "on_image_text_non_negotiable_en",
                "usp_message_lock",
            ):
                shot[key] = ""
            shot["icon_bullets_es"] = []
            shot["display_bullets_es_MX"] = []
            _sync_shot_frame_plan(shot)
            frame_reports.append(
                {
                    "index": idx,
                    "internal_role": "product_truth",
                    "buyer_question": shot["buyer_question"],
                    "display_copy_es_MX": "",
                    "claim_cluster": None,
                    "copy_source": "white_zero",
                }
            )
            return

        # —— LLM 卖点文案优先（具体事实）；模板池仅兜底 ——
        llm_item = llm_by_idx.get(idx) or {}
        llm_hl = str(llm_item.get("headline_es") or "").strip()
        llm_sub = str(llm_item.get("subhead_es") or "").strip()
        llm_bullets = _clean_bullets(list(llm_item.get("icon_bullets_es") or []))
        use_llm = bool(
            llm_hl
            and not is_meta_headline(llm_hl)
            and not _is_placeholder_bullet(llm_hl)
            and llm_sub
            and len(llm_bullets) >= 2
            and not (family != "oral" and contains_oral_leak(llm_hl))
            and not (
                _family_blocks_packaging_leak(family)
                and contains_packaging_consumable_leak(llm_hl)
            )
            and _norm(llm_hl) not in occupied_texts
        )
        if use_llm:
            display = llm_hl[:56]
            cluster = claim_cluster_id(display) or f"llm_{theme}"
            if cluster:
                occupied.add(cluster)
            occupied_texts.add(_norm(display))
            buyer_q = _THEME_BUYER_Q.get(theme, "买家还想了解什么？")
            shot["internal_role"] = theme
            shot["buyer_question"] = buyer_q
            shot["consumer_question"] = buyer_q
            shot["display_copy_es_MX"] = display
            shot["headline_es"] = display
            shot["assigned_primary_message_es"] = display
            shot["key_message_es"] = display
            shot["prompt_es"] = display
            shot["subhead_es"] = llm_sub[:110]
            shot["icon_bullets_es"] = llm_bullets[:3]
            shot["display_subhead_es_MX"] = llm_sub[:110]
            shot["display_bullets_es_MX"] = llm_bullets[:3]
            ensure_marketing_route_for_rich_copy(shot)
            pin = format_rich_copy_pin_en(shot, plan)
            if pin:
                shot["rich_copy_pin_en"] = pin
            task = shot.get("marketing_task") if isinstance(shot.get("marketing_task"), dict) else None
            if task is not None:
                task["headline_es"] = display
                task["display_copy_es_MX"] = display
                task["subhead_es"] = llm_sub[:110]
                task["icon_bullets_es"] = llm_bullets[:3]
                task["internal_role"] = theme
                task["buyer_question"] = buyer_q
                shot["marketing_task"] = task
            from generation.services.listing_tk_frame_role import MEDIUM_RICH_LAYOUT_EN

            proof = " · ".join(llm_bullets[:3])
            req = (
                f"MANDATORY RICH TYPOGRAPHY — MUST render ALL three layers, not headline alone. "
                f"Headline «{display}». "
                f"Subhead sentence EXACTLY: «{llm_sub[:110]}». "
                f"Three proof lines EXACTLY: {proof}. "
                f"{MEDIUM_RICH_LAYOUT_EN} "
                "FORBIDDEN: blank text; FORBIDDEN: meta/universal filler titles; "
                "FORBIDDEN: Beneficio real / Dato concreto / Resultado del uso."
            )
            shot["on_image_text_required_en"] = req
            shot["on_image_text_non_negotiable_en"] = req
            shot["usp_message_lock"] = (
                f"USP MESSAGE LOCK — Primary line: «{display}». "
                f"Subhead «{llm_sub[:80]}» and proof [{proof}]. "
                "Must be a concrete product fact from SKU evidence, not a template filler."
            )
            _rewrite_point_visual_for_theme(theme, shot, analysis, family=family)
            _sync_shot_frame_plan(shot)
            frame_reports.append(
                {
                    "index": idx,
                    "internal_role": theme,
                    "buyer_question": buyer_q,
                    "display_copy_es_MX": display,
                    "subhead_es": llm_sub[:110],
                    "icon_bullets_es": llm_bullets[:3],
                    "claim_cluster": cluster,
                    "copy_source": "llm_usp",
                }
            )
            return

        display, cluster = _theme_display_es(
            theme,
            analysis=analysis,
            user_prompt=user_prompt,
            differentiators=differentiators,
            occupied=occupied,
            occupied_texts=occupied_texts,
            salt=salt + idx * 3,
            frame4_is_ba=frame4_is_ba and idx == 4,
            family=family,
        )
        # 已有非 meta 标题且不撞簇时可保留（但图7/8 强制主题文案）
        existing = (shot.get("headline_es") or "").strip()
        if theme in ("usage_steps", "spec_decision", "paste_orifice", "texture_macro", "hero_click", "core_benefit"):
            pass  # always rewrite
        elif existing and not is_meta_headline(existing) and not (
            family != "oral" and contains_oral_leak(existing)
        ) and not _is_placeholder_bullet(existing):
            ec = claim_cluster_id(existing)
            if not ec or ec not in occupied:
                display = existing[:56]
                cluster = ec

        if cluster and cluster in occupied and theme not in ("usage_steps", "spec_decision"):
            display = _pool_line(theme, salt + idx * 5, occupied_texts, family=family)
            cluster = claim_cluster_id(display) or f"theme_{theme}"

        if looks_like_english_headline(display):
            rewritten = _usp_to_display_es(display, salt=salt + idx)
            if rewritten and family != "oral" and contains_oral_leak(rewritten):
                rewritten = None
            display = rewritten or _pool_line(theme, salt + idx * 9, occupied_texts, family=family)
            cluster = claim_cluster_id(display) or cluster
        if family != "oral" and contains_oral_leak(display or ""):
            display = _pool_line(theme, salt + idx * 11, occupied_texts, family=family)
            cluster = claim_cluster_id(display) or f"theme_{theme}"
        if is_meta_headline(display) or _is_placeholder_bullet(display or "") or (
            _norm(display) in occupied_texts and theme not in ("usage_steps", "spec_decision")
        ):
            display = _pool_line(theme, salt + idx * 7, occupied_texts, family=family)
            if theme == "spec_decision":
                display = extract_net_content_label(analysis, user_prompt, family=family)
                cluster = "spec"
            elif theme == "usage_steps":
                display = _pool_line("usage_steps", salt + idx, occupied_texts, family=family)
                cluster = "usage"
        if family != "oral" and _family_blocks_packaging_leak(family) and contains_packaging_consumable_leak(display or ""):
            display = _pool_line(theme, salt + idx * 17, occupied_texts, family=family)
            cluster = claim_cluster_id(display) or f"theme_{theme}"

        if cluster:
            occupied.add(cluster)
        if display:
            occupied_texts.add(_norm(display))

        buyer_q = _THEME_BUYER_Q.get(theme, "买家还想了解什么？")
        if theme == "correct_use" and frame4_is_ba and idx == 4:
            buyer_q = "用了以后有什么看得见的变化？"
        shot["internal_role"] = theme
        shot["buyer_question"] = buyer_q
        shot["consumer_question"] = buyer_q
        shot["display_copy_es_MX"] = display
        if display:
            shot["headline_es"] = display[:56]
            shot["assigned_primary_message_es"] = display[:56]
            shot["key_message_es"] = display[:56]
            shot["prompt_es"] = display[:56]
            # 规格帧：有数字净含量才用 Contenido neto；tools 用 Especificaciones
            if theme == "spec_decision":
                numbered = extract_net_content_label(analysis, user_prompt, family=family)
                if numbered and (":" in numbered or family == "tools"):
                    display = numbered[:56]
                    shot["display_copy_es_MX"] = display
                    shot["headline_es"] = display[:56]
            # 结构帧：禁止包装消费品标题
            if theme == "structure_macro" and (
                _norm(display) in {
                    "detalle del envase",
                    "detalle del tubo",
                    "detalle de envase",
                    "acabado del tubo",
                }
                or (_family_blocks_packaging_leak(family) and contains_packaging_consumable_leak(display))
            ):
                display = _pool_line("structure_macro", salt + idx * 13, occupied_texts, family=family)
                shot["display_copy_es_MX"] = display
                shot["headline_es"] = display[:56]
            # 始终覆盖副标题/要点：清掉 selling_point 的 Beneficio/Claro/Real 占位
            sub, bullets = build_rich_copy_pack(
                theme,
                display,
                salt=salt + idx * 11,
                cluster=cluster if isinstance(cluster, str) else None,
                analysis=analysis,
                user_prompt=user_prompt,
                family=family,
            )
            shot["subhead_es"] = sub
            shot["icon_bullets_es"] = bullets
            shot["display_subhead_es_MX"] = sub
            shot["display_bullets_es_MX"] = bullets
            ensure_marketing_route_for_rich_copy(shot)
            # 钉前短块：供 prompt_builder / compiler 抗截断
            pin = format_rich_copy_pin_en(shot, plan)
            if pin:
                shot["rich_copy_pin_en"] = pin
            task = shot.get("marketing_task") if isinstance(shot.get("marketing_task"), dict) else None
            if task is not None:
                task["headline_es"] = display[:56]
                task["display_copy_es_MX"] = display[:56]
                task["subhead_es"] = sub
                task["icon_bullets_es"] = bullets
                task["internal_role"] = theme
                task["buyer_question"] = buyer_q
                # 禁止把 goal 当可见标题
                task["goal_zh"] = task.get("goal_zh") or ""
                shot["marketing_task"] = task
            # 刷新强制排版句（含图4：对比帧也要标题+副句，避免只剩一个词）
            if idx != 2:
                from generation.services.listing_tk_frame_role import MEDIUM_RICH_LAYOUT_EN

                proof = " · ".join(bullets[:3])
                if idx == 4 and frame4_is_ba:
                    req = (
                        f"MANDATORY FRAME-4 COPY — Headline «{display[:56]}». "
                        f"Supporting sentence EXACTLY: «{sub}». "
                        f"Two short proof chips outside the split: {proof}. "
                        "Typography sits OUTSIDE the LEFT/RIGHT comparison halves. "
                        "FORBIDDEN: blank caption; FORBIDDEN: only a 2-word title with empty body."
                    )
                else:
                    req = (
                        f"MANDATORY RICH TYPOGRAPHY — MUST render ALL three layers, not headline alone. "
                        f"Headline «{display[:56]}». "
                        f"Subhead sentence EXACTLY: «{sub}». "
                        f"Three proof lines EXACTLY: {proof}. "
                        f"{MEDIUM_RICH_LAYOUT_EN} "
                        "FORBIDDEN: blank text; FORBIDDEN: meta titles; "
                        "FORBIDDEN: rendering only the headline while dropping subhead/bullets."
                    )
                shot["on_image_text_required_en"] = req
                shot["on_image_text_non_negotiable_en"] = req
                shot["usp_message_lock"] = (
                    f"USP MESSAGE LOCK — Primary line for this frame only: «{display[:56]}». "
                    f"Also render subhead «{sub[:80]}» and proof lines [{proof}]. "
                    "Must be a concrete product fact, not an internal frame-role label."
                )

        _rewrite_point_visual_for_theme(theme, shot, analysis, family=family)
        _sync_shot_frame_plan(shot)
        frame_reports.append(
            {
                "index": idx,
                "internal_role": theme,
                "buyer_question": buyer_q,
                "display_copy_es_MX": display,
                "subhead_es": shot.get("subhead_es") or "",
                "icon_bullets_es": list(shot.get("icon_bullets_es") or []),
                "claim_cluster": cluster,
                "copy_source": "template_fallback",
            }
        )

    for idx in priority_order:
        _apply_one(idx)
    # 其余 index
    for idx in sorted(shots_by.keys()):
        if idx not in priority_order:
            _apply_one(idx)

    # 完成度标记
    completeness: dict[str, Any] = {"ok": True, "failures": []}
    for shot in plan.get("shots") or []:
        if not isinstance(shot, dict):
            continue
        theme = (shot.get("info_theme_id") or "").strip()
        hl = (shot.get("display_copy_es_MX") or shot.get("headline_es") or "").strip()
        idx = int(shot.get("index") or 0)
        if theme == "usage_steps":
            if _norm(hl) != _norm("Modo de uso") and "modo de uso" not in _norm(hl):
                completeness["failures"].append({"index": idx, "reason": "usage_steps_bad_copy"})
                completeness["ok"] = False
            if (shot.get("frame5_variant") or "") != "usage_steps":
                shot["frame5_variant"] = "usage_steps"
        if theme == "spec_decision":
            n = _norm(hl)
            if family in ("oral", "hair", "skin", "body_bath"):
                if "contenido" not in n:
                    completeness["failures"].append({"index": idx, "reason": "spec_missing_contenido"})
                    completeness["ok"] = False
            else:
                if not any(k in n for k in ("especific", "medida", "peso", "incluye", "dato", "formato", "alimentación", "bater")):
                    if contains_packaging_consumable_leak(hl):
                        completeness["failures"].append({"index": idx, "reason": "spec_packaging_leak"})
                        completeness["ok"] = False
        if theme == "structure_macro" and family != "oral" and contains_packaging_consumable_leak(hl):
            completeness["failures"].append({"index": idx, "reason": "structure_packaging_leak"})
            completeness["ok"] = False
        if theme in ("hero_click", "core_benefit") and is_meta_headline(hl):
            completeness["failures"].append({"index": idx, "reason": "meta_headline"})
            completeness["ok"] = False
        # 营销帧必须有完整文案包（白底图除外）；tools 允许 2 条要点
        if idx not in (0, 2) and theme and theme != "product_truth":
            sub = (shot.get("subhead_es") or "").strip()
            bullets = _clean_bullets(list(shot.get("icon_bullets_es") or []))
            if not sub or _is_placeholder_bullet(sub) or len(sub) < 24:
                completeness["failures"].append({"index": idx, "reason": "sparse_subhead"})
                completeness["ok"] = False
            min_bullets = 2
            if len(bullets) < min_bullets:
                completeness["failures"].append({"index": idx, "reason": "sparse_bullets"})
                completeness["ok"] = False

    # 标题语义去重（完全相同）
    seen_hl: dict[str, int] = {}
    for shot in plan.get("shots") or []:
        if not isinstance(shot, dict):
            continue
        idx = int(shot.get("index") or 0)
        if idx in (0, 2):
            continue
        hl = _norm(shot.get("display_copy_es_MX") or shot.get("headline_es") or "")
        if not hl:
            continue
        if hl in seen_hl:
            theme = (shot.get("info_theme_id") or "").strip()
            alt = _THEME_FALLBACK_ES.get(theme, f"Beneficio {idx}")
            if _norm(alt) == hl:
                alt = f"Dato clave {idx}"
            if family != "oral" and contains_oral_leak(alt):
                alt = {"hair": "Cabello más suave", "skin": "Piel más cómoda", "tools": "Producto real"}.get(
                    family, f"Detalle {idx}"
                )
            if _family_blocks_packaging_leak(family) and contains_packaging_consumable_leak(alt):
                alt = _fallback_for_family(family, theme or "core_benefit")
            shot["headline_es"] = alt[:56]
            shot["display_copy_es_MX"] = alt[:56]
            completeness["failures"].append(
                {"index": idx, "reason": "duplicate_headline", "dup_of": seen_hl[hl]}
            )
            completeness["ok"] = False
        else:
            seen_hl[hl] = idx

    # 跨类目泄漏硬闸：护发素等不得残留 dientes/aliento/cepillar；tools 不得残留 tubo/净含量
    if family != "oral":
        for shot in plan.get("shots") or []:
            if isinstance(shot, dict):
                scrub_oral_leak_from_shot(shot, family=family, analysis=analysis, user_prompt=user_prompt)
                if _family_blocks_packaging_leak(family):
                    scrub_packaging_leak_from_shot(
                        shot, family=family, analysis=analysis, user_prompt=user_prompt
                    )

    plan["listing_display_copy"] = {
        "version": "display_copy_v34_llm_usp",
        "copy_family": family,
        "llm_ok": bool((plan.get("llm_display_copy") or {}).get("ok")),
        "differentiators": differentiators,
        "occupied_clusters": sorted(occupied),
        "frames": frame_reports,
        "completeness": completeness,
    }
    plan["listing_display_copy_en"] = (
        f"DISPLAY COPY V3.4 — copy_family={family}; prefer LLM USP copy over templates. "
        "FORBIDDEN: universal fillers (Beneficio real / Dato concreto / Resultado del uso). "
        "FORBIDDEN: oral/tubo/Contenido neto on tools. Index 2 = ZERO marketing text. "
        "Headlines must be concrete product facts from analysis."
    )
    return plan
