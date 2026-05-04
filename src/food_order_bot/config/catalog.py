"""Static product catalog used by the order scenario."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ProductVariant:
    """Describe a selectable product variant inside a category.

    :param slug: Stable callback-safe variant identifier.
    :type slug: str
    :param title: Human-readable variant title shown to customers.
    :type title: str
    """

    slug: str
    title: str


@dataclass(frozen=True, slots=True)
class ProductCategory:
    """Describe a product category and its selectable variants.

    :param slug: Stable callback-safe category identifier.
    :type slug: str
    :param title: Human-readable category title shown to customers.
    :type title: str
    :param variants: Product variants available inside the category.
    :type variants: tuple[ProductVariant, ...]
    """

    slug: str
    title: str
    variants: tuple[ProductVariant, ...]


PRODUCT_CATALOG: tuple[ProductCategory, ...] = (
    ProductCategory(
        slug="hot-buuzy",
        title="Готовые буузы",
        variants=(
            ProductVariant(
                slug="classic",
                title="Классические, предзаказ, 130₽/шт, от 100 шт 125₽",
            ),
            ProductVariant(
                slug="beef",
                title="100% говядина, предзаказ, 140₽/шт, от 100 шт 135₽",
            ),
            ProductVariant(
                slug="lamb",
                title="100% баранина, предзаказ, 170₽/шт, от 100 шт 165₽",
            ),
        ),
    ),
    ProductCategory(
        slug="frozen-buuzy",
        title="Замороженные буузы",
        variants=(
            ProductVariant(
                slug="classic",
                title="Классические, 105₽/шт, от 100 шт 100₽",
            ),
            ProductVariant(
                slug="beef",
                title="100% говядина, 120₽/шт, от 100 шт 115₽",
            ),
            ProductVariant(
                slug="lamb",
                title="100% баранина, предзаказ, 150₽/шт, от 100 шт 145₽",
            ),
        ),
    ),
    ProductCategory(
        slug="semi-finished",
        title="Пельмени, котлеты, блины",
        variants=(
            ProductVariant(
                slug="dumplings",
                title="Пельмени говядина/свинина, 500 г, 750₽",
            ),
            ProductVariant(
                slug="cutlets-beef-pork",
                title="Котлеты говядина/свинина, 80 г/шт, 120₽/шт",
            ),
            ProductVariant(
                slug="beef-pancakes",
                title="Блинчики с говядиной, 100 г/шт, 120₽/шт",
            ),
            ProductVariant(
                slug="turkey-broccoli-cutlets",
                title="Котлеты из бедра индейки с брокколи, 100 г/шт, 150₽/шт",
            ),
        ),
    ),
    ProductCategory(
        slug="bird-cherry-cake",
        title="Черемуховый торт",
        variants=(
            ProductVariant(
                slug="regular",
                title="Торт 1-2 кг, 250₽ за 100 г",
            ),
            ProductVariant(
                slug="mini",
                title="Мини-торт 500 г - 1 кг, 270₽ за 100 г",
            ),
        ),
    ),
)

DELIVERY_TERMS = (
    "До двери в пределах МКАД: 600-950₽.",
    "До станции метро: 450-600₽.",
    "За МКАД и срочные заказы рассчитываются индивидуально.",
    "Самовывоз по договоренности: м. Ясенево, м. Новомосковская, м. Щукинская.",
)

BUTTON_ORDER_FIELDS = ("category", "product_variant")
TEXT_INPUT_ORDER_FIELDS = (
    "quantity",
    "address",
    "delivery_time",
    "phone",
    "comment",
)


def get_category(slug: str) -> ProductCategory | None:
    """Find a product category by its slug.

    :param slug: Category identifier from callback data.
    :type slug: str
    :returns: Matching category or ``None`` when the slug is unknown.
    :rtype: ProductCategory | None
    """

    return next(
        (category for category in PRODUCT_CATALOG if category.slug == slug),
        None,
    )


def get_variant(category: ProductCategory, slug: str) -> ProductVariant | None:
    """Find a product variant by slug inside the selected category.

    :param category: Product category that owns the variants.
    :type category: ProductCategory
    :param slug: Variant identifier from callback data.
    :type slug: str
    :returns: Matching variant or ``None`` when the slug is unknown.
    :rtype: ProductVariant | None
    """

    return next(
        (variant for variant in category.variants if variant.slug == slug),
        None,
    )
