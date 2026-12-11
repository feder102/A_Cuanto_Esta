"""
Reglas que emparejan un artículo del INDEC con productos de los supermercados.

Cada regla dice, sobre `normalized_name` (minúsculas, sin tildes), qué productos
equivalen al artículo del INDEC. Se prefiere NO emparejar a emparejar mal: el
nombre debe EMPEZAR con el artículo (así "azúcar" no trae "gaseosa sin azúcar")
y se excluyen variantes que el INDEC no mide (orgánico, light, integral...).

Criterio para sumar un artículo: producto homogéneo (poca diferencia entre marcas) y,
al evaluarlo con datos reales, al menos 4 productos equivalentes en 3 o más
supermercados. Si el INDEC mide una variedad que no se puede recuperar del nombre
de los productos, la comparación engañaría y se deja afuera.

Artículos del INDEC SIN regla, y por qué (revisado el 2026-12-01):
- Carnes (revisado el 2026-12-01 con datos reales; solo la nalga cumple el criterio):
  asado (4 supermercados pero con precios de $13.000 a $32.000/kg: mezcla cortes), cuadril
  (solo 3 ofertas), carne picada (2 supermercados), paleta (se confunde con fiambre), pollo
  entero (Coto lo vende por unidad de 4 kg y el kilo sale 3 veces más caro) y fiambres y
  merluza (el catálogo trae envases chicos y empanados: +33% a +40%).
- Zapallo anco (casi todo el zapallo online es "inglés", otra variedad: daba -33%).
- Café molido (el catálogo es de marcas premium: +87% frente al INDEC) y sal fina (el
  mismo producto de 500 g aparece a $1.800 y a $4.390: precios inconsistentes).
- Con marcas muy diferenciadas, donde el INDEC no informa cuál mide: cerveza, champú,
  desodorante, jabón de tocador, pañales y detergente (el catálogo trae concentrados y
  geles, no el detergente básico); agua (mezcla envases de 591 ml a 6 L y aguas premium).
- Reevaluados el 2026-12-01 con las ofertas frescas de la base, ninguno llega al mínimo:
  hamburguesas (solo 3 supermercados, y envases de 2 y de 4 unidades con distinto peso),
  pategrás y sardo (cortes fraccionados de 170 a 300 g con precios por kilo de $22.000 a
  $76.000: dispersión que anula la mediana), yogur (el INDEC mide 195 cc y el catálogo viene en
  gramos; no se convierten masa y volumen), salchichas y café molido (sin productos que
  coincidan), sal fina (1 supermercado), jabón en polvo (2) y leche en polvo (el catálogo trae
  leche líquida; la de polvo casi no aparece).
- Resto: frutas y verduras no listadas, legumbres y tomate en conserva (el catálogo trae
  perita fresca y cubos de 400 g), pan francés, fiambres.

Las frutas, verduras, huevos, yerba y pan dependen de que los scrapers los busquen: sus
términos están en `scripts/populate_common.py`. Si se quitan de ahí, el cruce los pierde.

Para sumar un artículo: agregar una `ReferenceRule` con el código del INDEC
(columna `series_code` de `indec_observations`, indicador "Precio promedio").
"""
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class ReferenceRule:
    indec_code: str
    label: str
    include: re.Pattern
    exclude: re.Pattern | None = None

    def matches(self, normalized_name: str) -> bool:
        if not self.include.search(normalized_name):
            return False
        return not (self.exclude and self.exclude.search(normalized_name))


def _rule(code: str, label: str, include: str, exclude: str | None = None) -> ReferenceRule:
    return ReferenceRule(
        indec_code=code,
        label=label,
        include=re.compile(include),
        exclude=re.compile(exclude) if exclude else None,
    )


# Frutas y verduras frescas: el nombre debe traer una marca de kilo ("x kg", "por kg",
# "granel"); sin ella el precio es por unidad o por bolsa y no es comparable con el precio
# por kilo del INDEC.
_KG = r"(?=.*\b(?:kg|kilo|kilos|granel)\b)"
# Variedades premium que el INDEC no mide y nombres que ya traen el precio POR KILO aunque
# mencionen otro peso ("bolsa fraccionada por 2 kg, precio por kg"): dividirlo por los 2 kg
# del nombre lo subestimaría a la mitad.
_PRODUCE_OUT = r"huella|organic|premium|gourmet|precio (?:por|x) ?k"


RULES: tuple[ReferenceRule, ...] = (
    _rule("01.1.8.1.01", "Azúcar", r"^azucar\b",
          r"organic|eritritol|sucralosa|dietetic|light|rubi|mascab|mascav|impalpable|glas|stevia|edulcor|vainilla|sobre|saquit|cubo|terron|\bsin\b|negra|morena|\bcon\b"),
    _rule("01.1.1.3.01", "Arroz blanco (largo fino)", r"^arroz\b.*(largo fino|l\.? ?fino|\bfino\b)",
          r"yaman|integral|sushi|parb|parboil|inflado|basmati|salvaje|carolina|arborio|risotto|instant|alfajor|galleta|snack|chips|tortita|leche|polenta|saboriz|\bcon\b|cocid|vaporiz|doble|negro|jazmin|mix|premezcla"),
    _rule("01.1.1.3.11", "Harina de trigo", r"^harina( de)? (trigo|0000|000)\b|^harina (0000|000)\b",
          r"leudante|integral|pizza|maiz|almendra|arroz|avena|garbanzo|mezcla|preparad|sin tacc|reposteria|coco|centeno|soja|lenteja|espelta"),
    _rule("01.1.1.4.04", "Fideos secos", r"^(fideos|tirabuzon|tirabuzones|mostachol|tallarin|tallarines|spaghetti|espagueti|codito|municion|monito|rigatoni|fusilli|penne)\b",
          r"instant|sopa|sin tacc|integral|rellen|arroz|ramen|noodle|huevo|verdura|espinaca|tomate|remolacha|zanahoria|lentej|soja|quinoa|avena|vegetal|fresco|ravioles|sorrentino|capeletti"),
    _rule("01.1.4.1.01", "Leche entera", r"^leche (entera|fresca)\b|^leche .*\bentera\b",
          r"polvo|descremad|deslactos|sin lactosa|chocolat|cabra|avena|almendra|soja|coco|vegetal|condensad|evaporad|maternizad|infantil|crema|fortificad|cacao|vainilla|frutilla|dulce|bebida|barista|\bcon\b"),
    _rule("01.1.5.1.02", "Aceite de girasol", r"^aceite (de )?girasol\b",
          r"mezcla|oliva|alto oleico|spray|aerosol|ozono|cosmet|bebe|sabor|capsula|corporal|capilar|\bcon\b"),
    _rule("01.1.5.3.01", "Manteca", r"^manteca\b",
          r"mani|mantecol|cacao|chocolat|vegetal|karite|cerdo|ghee|light|sin lactosa|untable|cobertura|galleta|\bcon\b"),
    _rule("01.1.4.3.05", "Dulce de leche", r"^dulce de leche\b",
          r"alfajor|helado|galleta|postre|barra|snack|light|dietetic|chocolat|mini|sobre|sachet|pastelero|reposter|cobertura|bombon|\bsin\b|\bcon\b"),
    _rule("05.6.1.1.12", "Lavandina", r"^lavandina\b", r"\bgel\b|pastilla|tableta|polvo"),
    _rule("01.2.2.1.04", "Gaseosa cola (Coca-Cola y Pepsi)", r"^(gaseosa )?(coca[ -]?cola|pepsi)\b",
          r"zero|liviano|light|sin azucar|diet|vainilla|cherry|cereza|limon|lima|\blata\b|mini|\bx ?(6|12)\b|pack|\bsin\b|mix|sabor"),
    _rule("01.1.1.2.04", "Galletitas de agua", r"^galletit\w* (de )?agua\b|^galletit\w* crackers?\b",
          r"integral|sin tacc|light|salvado|sabor|queso|semilla|dulce|kesitas|cerealitas"),
    _rule("01.1.1.2.05", "Galletitas dulces", r"^galletit\w* (dulces?|vainilla|maizena)\b",
          r"integral|sin tacc|light|rellen|chocolate|obleas|surtid|crackers"),
    _rule("01.1.4.2.03", "Queso cremoso", r"^queso cremoso\b",
          r"light|untable|rallado|barra|fundido|mozzarella|port salut|\bcon\b"),

    # --- Frutas y verduras frescas -------------------------------------------------
    _rule("01.1.6.1.02", "Banana", r"^bananas?\b" + _KG,
          r"chips|deshidrat|seca|snack|cereal|pure|licuad|saboriz|galleta|barra|budin|torta|helado|mermelada|" + _PRODUCE_OUT),
    _rule("01.1.6.1.11", "Manzana roja", r"^manzanas? (roja|deliciosa|red)\b" + _KG,
          r"verde|jugo|pure|compota|deshidrat|chips|aroma|sidra|vinagre|mermelada|gelatina|yogur|snack|barra|" + _PRODUCE_OUT),
    _rule("01.1.6.1.13", "Naranja", r"^naranjas?\b" + _KG,
          r"pure|mermelada|esencia|aroma|saboriz|gaseosa|dulce|cascara|confitad|deshidrat|licor|gelatina|gomitas|" + _PRODUCE_OUT),
    _rule("01.1.6.1.09", "Limón", r"^limon(es)?\b" + _KG,
          r"jugo|saboriz|pure|esencia|aroma|gaseosa|exprimid|concentrad|detergente|limpiador|infusion|polvo|helado|gelatina|galleta|chocolate|crema|" + _PRODUCE_OUT),
    _rule("01.1.7.1.08", "Batata", r"^batatas?\b" + _KG,
          r"pure|congelad|chips|snack|dulce|cubos|bastones|frita|preparad|harina|enlatad|cocid|rellen|" + _PRODUCE_OUT),
    _rule("01.1.7.1.10", "Cebolla", r"^cebollas?\b" + _KG,
          r"morada|verdeo|frita|polvo|deshidrat|encurtid|perlita|snack|aros|conserva|salsa|congelad|pure|chips|crocante|" + _PRODUCE_OUT),
    # Papa a granel (cepillada, lavada, negra): las variedades mini/colorada, las bolsas
    # en malla y las papas procesadas no son lo que mide el INDEC.
    _rule("01.1.7.1.19", "Papa", r"^papas?\b" + _KG,
          r"fritas|frita|pay|pure|congelad|mc ?cain|bastones|noisette|rejilla|snack|chips|rusticas|smile|instantane|gnocchi|noqui|harina|fecula|almidon|cubos|deshidrat|enlatad|salsa|salteadas|horneable|air fryer|crispers|crocante|cocida|vapor|tubo|lata|mini|colorada|baston|swift|malla|andina|baby|" + _PRODUCE_OUT),
    _rule("01.1.7.1.26", "Tomate redondo", r"^tomates?\b" + _KG,
          r"cherry|perita|seco|deshid|pelado|triturad|pure|salsa|conserva|lata|cubeteado|extracto|sopa|ketchup|jugo|raf|racimo|cocktail|rocky|glaceado|malla|comercial|plaza vea|baby|" + _PRODUCE_OUT),

    # --- Envasados -------------------------------------------------------------------
    # Se compara por unidad (docena = 12): los cartones de 6 y de 12 normalizan igual.
    _rule("01.1.4.4.01", "Huevos", r"^huevos?\b",
          r"pascua|chocolate|kinder|sorpresa|pintar|codorniz|cocido|pasteuriz|liquid|polvo|clara|yema|sustituto|vegano|dulce|relleno|galleta|fideos|pasta|libre|pastoril|organic|omega|enriquec"),
    # "con palo" y "sin palo" son yerba común; se excluyen las mezclas con hierbas.
    _rule("01.2.1.1.12", "Yerba mate", r"^yerba( mate)?\b",
          r"cocid|compuesta|saquit|bolsit|\bte\b|agua|energi|soluble|hierba|digestiva|menta|boldo|jengibre|limon|naranja|tonica|saboriz|bombilla|kit|set\b|cedron|burrito|poleo|mix|cafe"),
    _rule("01.1.2.1.17", "Nalga", r"^nalga\b" + _KG,
          r"pollo|cerdo|milanesa|congelad|premium|angus|marmol|novillito|ternera|rebozad|simil|empanad|marinad|medallon|" + _PRODUCE_OUT),
    _rule("01.1.7.1.17", "Lechuga", r"^lechuga\b" + _KG,
          r"hidropon|baby|mix|ensalada|salsa|snack|lavada|congelad|bandeja|" + _PRODUCE_OUT),
    _rule("01.1.1.1.03", "Pan lactal", r"^pan (lactal|de mesa|blanco)\b",
          r"integral|sin tacc|salvado|multicereal|hamburguesa|pancho|hot dog|rallado|dulce|brioche|semilla|centeno|light|molde|cerea|artesanal|sandwich|miga"),
)
