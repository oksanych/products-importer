from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.models.product import Product, SizeVariant
from src.normalizer.tags import join_tags
from src.normalizer.text import build_description, search_queries, title_for_size
from src.prom_contract import MAX_SEARCH_QUERIES_LENGTH, MAX_SEARCH_QUERY_WORD_LENGTH


class TextNormalizerTests(unittest.TestCase):
    def test_search_queries_generate_clean_base_queries_without_size_spam(self):
        product = _product(
            name="Купальник жіночий синій 48 50 52 розмір",
            description="Жіночий купальник для басейну.",
            characteristics={"Колір": "Синій"},
            sizes=["48", "50", "52"],
        )

        ru = _tags(search_queries(product, "ru"))
        uk = _tags(search_queries(product, "uk"))

        self.assertIn("купальник женский", ru)
        self.assertIn("женский купальник", ru)
        self.assertIn("купальник синий", ru)
        self.assertIn("купальник жіночий", uk)
        self.assertIn("жіночий купальник", uk)
        self.assertIn("купальник синій", uk)
        self.assertNotIn("купальник синій", ru)
        self.assertNotIn("купальник 48", ru)
        self.assertNotIn("купальник 50", uk)
        self.assertNotIn("купити купальник", uk)
        self.assertNotIn("купальники київ", uk)

    def test_search_queries_use_product_type_characteristics(self):
        product = _product(
            name="Роздільний купальник жіночий рожевий з пуш ап",
            description="Бюст на поролоні з пуш ап. Бретелі зав'язуються на шиї.",
            characteristics={
                "Тип": "Роздільний купальник",
                "Колір": "Рожевий",
                "Тип роздільного купальника": "Бікіні",
                "Тип бюстгальтера": "Бандо",
            },
        )

        ru = _tags(search_queries(product, "ru"))
        uk = _tags(search_queries(product, "uk"))

        self.assertIn("купальник раздельный", ru)
        self.assertIn("раздельный купальник", ru)
        self.assertIn("купальник женский бикини", ru)
        self.assertIn("купальник бандо", ru)
        self.assertIn("купальник пуш ап", ru)
        self.assertIn("купальник с бретелями", ru)
        self.assertIn("купальник роздільний", uk)
        self.assertIn("роздільний купальник", uk)
        self.assertIn("купальник жіночий бікіні", uk)
        self.assertIn("купальник бандо", uk)
        self.assertIn("купальник з пуш ап", uk)
        self.assertIn("купальник з бретелями", uk)

    def test_search_queries_use_one_piece_tankini_high_waist_and_cup_facts(self):
        product = _product(
            name="Злитий купальник танкіні чорний великих розмірів",
            description="Купальник на кісточках з твердою чашкою та високою талією.",
            characteristics={
                "Тип": "Злитий купальник",
                "Колір": "Чорний",
                "Тип злитного купальника": "Танк",
                "Тип роздільного купальника": "Танкіні",
                "Тип трусів": "З високою посадкою",
                "Тип бюстгальтера": "На кісточках",
            },
            sizes=["48", "50", "52", "54"],
        )

        ru = _tags(search_queries(product, "ru"))
        uk = _tags(search_queries(product, "uk"))

        self.assertIn("слитный купальник", ru)
        self.assertIn("купальник танкини", ru)
        self.assertIn("купальник с высокой талией", ru)
        self.assertIn("купальник на косточках", ru)
        self.assertIn("купальник с твердой чашкой", ru)
        self.assertIn("купальник больших размеров", ru)
        self.assertIn("купальник батал", ru)
        self.assertIn("купальник 52", ru)
        self.assertIn("злитий купальник", uk)
        self.assertIn("купальник танкіні", uk)
        self.assertIn("купальник з високою талією", uk)
        self.assertIn("купальник на кісточках", uk)
        self.assertIn("купальник з твердою чашкою", uk)
        self.assertIn("купальник великих розмірів", uk)
        self.assertIn("купальник батал", uk)
        self.assertIn("купальник 52", uk)

    def test_search_queries_use_print_and_flower_facts_only_when_present(self):
        product = _product(
            name="Білий купальник з квітковим принтом",
            description="Квітковий принт і рослинні візерунки.",
            characteristics={
                "Колір": "Білий",
                "Візерунки і принти": "Квітковий принт і рослинні візерунки",
            },
        )

        ru = _tags(search_queries(product, "ru"))
        uk = _tags(search_queries(product, "uk"))

        self.assertIn("купальник с принтом", ru)
        self.assertIn("купальник с цветами", ru)
        self.assertIn("белый купальник", ru)
        self.assertIn("купальник з принтом", uk)
        self.assertIn("купальник з квітами", uk)
        self.assertIn("білий купальник", uk)

    def test_search_queries_respect_prom_limits_and_deduplicate(self):
        product = _product(
            name="Роздільний роздільний купальник жіночий чорний з пуш ап та принтом",
            description="Пуш ап, пуш ап, бретелі, бретелі, квіти, квіти.",
            characteristics={
                "Тип": "Роздільний купальник",
                "Колір": "Чорний",
                "Візерунки і принти": "Квітковий принт і рослинні візерунки",
            },
            sizes=["48", "50", "52", "54", "56", "58", "60"],
        )

        for language in ["ru", "uk"]:
            with self.subTest(language=language):
                tags = _tags(search_queries(product, language))
                self.assertEqual(len(tags), len({tag.casefold() for tag in tags}))
                self.assertLessEqual(len(join_tags(tags)), MAX_SEARCH_QUERIES_LENGTH)
                self.assertTrue(
                    all(
                        len(word.strip(" ,.;:!?()[]{}")) <= MAX_SEARCH_QUERY_WORD_LENGTH
                        for tag in tags
                        for word in tag.split()
                    )
                )

    def test_search_queries_use_gsc_backed_clusters_only_when_facts_match(self):
        product = _product(
            name="Роздільний купальник жіночий чорний з шортами та топом",
            description="Купальник з шортами, топом, утяжкою живота та високою посадкою.",
            characteristics={
                "Тип": "Роздільний купальник",
                "Колір": "Чорний",
                "Тип трусів": "Шорти з високою посадкою",
                "Особливості": "Утяжка живота",
            },
            sizes=["50", "52", "54"],
        )

        ru = _tags(search_queries(product, "ru"))
        uk = _tags(search_queries(product, "uk"))

        self.assertIn("купальник з шортами", uk)
        self.assertIn("купальник з топом і шортами", uk)
        self.assertIn("купальник з утяжкою живота", uk)
        self.assertIn("купальник з високою посадкою", uk)
        self.assertIn("роздільний купальник з високою посадкою", uk)
        self.assertIn("купальник з шортами великих розмірів", uk)
        self.assertIn("купальник с шортами", ru)
        self.assertIn("купальник с шортами и топом", ru)
        self.assertIn("купальник с утяжкой живота", ru)
        self.assertIn("купальник с высокой посадкой", ru)
        self.assertIn("раздельный купальник с высокой талией", ru)
        self.assertIn("купальник с шортами больших размеров", ru)

    def test_search_queries_keep_general_shaping_separate_from_tummy_control(self):
        product = _product(
            name="Злитий купальник жіночий чорний великих розмірів",
            description="Купальник, що стягує і коригує фігуру.",
            characteristics={
                "Тип": "Злитий купальник",
                "Колір": "Чорний",
            },
            sizes=["52", "54", "56"],
        )

        ru = _tags(search_queries(product, "ru"))
        uk = _tags(search_queries(product, "uk"))

        self.assertIn("купальник з утяжкою", uk)
        self.assertIn("стягуючий купальник", uk)
        self.assertIn("утягуючий купальник", uk)
        self.assertIn("купальник с утяжкой", ru)
        self.assertIn("утягивающий купальник", ru)
        for tag in [*ru, *uk]:
            with self.subTest(tag=tag):
                self.assertNotIn("живот", tag)

    def test_search_queries_use_tummy_control_phrases_only_when_confirmed(self):
        product = _product(
            name="Злитий купальник жіночий чорний",
            description="Суцільний купальник з утяжкою живота та tummy control.",
            characteristics={
                "Тип": "Злитий купальник",
                "Особливості": "Утяжка живота",
            },
            sizes=["48", "50"],
        )

        ru = _tags(search_queries(product, "ru"))
        uk = _tags(search_queries(product, "uk"))

        self.assertIn("купальник з утяжкою живота", uk)
        self.assertIn("суцільний купальник з утяжкою живота", uk)
        self.assertIn("купальник с утяжкой живота", ru)
        self.assertIn("слитный купальник с утяжкой живота", ru)

    def test_search_queries_do_not_add_unconfirmed_feature_clusters(self):
        product = _product(
            name="Купальник жіночий чорний",
            description="Класична модель без пуш ап та без кісточок.",
            characteristics={
                "Колір": "Чорний",
                "Пуш-ап": "Немає",
            },
            sizes=["42", "44", "46"],
        )

        ru = _tags(search_queries(product, "ru"))
        uk = _tags(search_queries(product, "uk"))

        forbidden = [
            "пуш",
            "push",
            "кісточ",
            "косточ",
            "шорт",
            "утяж",
            "стяг",
            "висок",
            "высок",
            "батал",
            "велики",
            "больш",
            "повн",
            "полн",
            "платт",
            "плать",
        ]
        for tag in [*ru, *uk]:
            with self.subTest(tag=tag):
                self.assertFalse(any(token in tag for token in forbidden))

    def test_search_queries_use_one_piece_synonyms_and_block_raw_typos(self):
        product = _product(
            name="Злитий купальник жіночий чорний великих розмірів",
            description="Суцільний закритий купальник без пуш ап.",
            characteristics={
                "Тип": "Злитий купальник",
                "Колір": "Чорний",
            },
            sizes=["52", "54", "56", "58", "60"],
        )

        ru = _tags(search_queries(product, "ru"))
        uk = _tags(search_queries(product, "uk"))

        self.assertIn("сдельный купальник", ru)
        self.assertIn("цельный купальник", ru)
        self.assertIn("закрытый купальник", ru)
        self.assertIn("суцільний купальник", uk)
        self.assertIn("злитий купальник", uk)
        self.assertIn("закритий купальник", uk)
        for tag in [*ru, *uk]:
            with self.subTest(tag=tag):
                self.assertNotIn("здель", tag)
                self.assertNotIn("відряд", tag)
                self.assertNotIn("роздель", tag)
                self.assertNotIn("купальникк", tag)

    def test_search_queries_do_not_treat_closed_split_top_as_one_piece(self):
        product = _product(
            name="Роздільний купальник із закритим топом",
            description="Купальник з високим закритим верхом.",
            characteristics={
                "Тип": "Роздільний купальник",
                "Тип бюстгальтера": "Закритий топ",
            },
            sizes=["44", "46"],
        )

        ru = _tags(search_queries(product, "ru"))
        uk = _tags(search_queries(product, "uk"))

        self.assertIn("роздільний купальник", uk)
        self.assertIn("раздельный купальник", ru)
        for tag in [*ru, *uk]:
            with self.subTest(tag=tag):
                self.assertNotIn("суцільн", tag)
                self.assertNotIn("злит", tag)
                self.assertNotIn("слит", tag)
                self.assertNotIn("сдель", tag)
                self.assertNotIn("цельн", tag)

    def test_search_queries_respect_negative_characteristic_values(self):
        product = _product(
            name="Купальник жіночий чорний",
            characteristics={
                "Колір": "Чорний",
                "Пуш-ап": "Ні",
                "Push-up": "Нет",
            },
            sizes=["44", "46"],
        )

        ru = _tags(search_queries(product, "ru"))
        uk = _tags(search_queries(product, "uk"))

        for tag in [*ru, *uk]:
            with self.subTest(tag=tag):
                self.assertNotIn("пуш", tag)
                self.assertNotIn("push", tag)

    def test_search_queries_do_not_claim_hard_cup_for_soft_cup_products(self):
        product = _product(
            name="Злитий купальник жіночий синій з м'якими чашками",
            description="Жіночий злитий купальник з м'якими чашками.",
            characteristics={
                "Тип": "Злитий купальник",
                "Колір": "Синій",
            },
            sizes=["48", "50", "52", "54"],
        )

        ru = _tags(search_queries(product, "ru"))
        uk = _tags(search_queries(product, "uk"))

        self.assertIn("купальник с чашками", ru)
        self.assertIn("купальник з чашечками", uk)
        self.assertNotIn("купальник с твердой чашкой", ru)
        self.assertNotIn("купальник з твердою чашкою", uk)

    def test_search_queries_filter_noise_and_keep_gsc_clusters_before_broad_when_trimming(self):
        noisy_description = " ".join(
            [
                "купити ціна Київ Україна дроп опт шафа розетка олх дитячі мужские",
                "купальник з шортами",
                "утяжка живота",
                "висока посадка",
                "пуш ап",
                "на кісточках",
                "принт квіти бретелі басейн",
            ]
            * 12
        )
        product = _product(
            name="Роздільний купальник жіночий чорний з шортами пуш ап на кісточках",
            description=noisy_description,
            characteristics={
                "Тип": "Роздільний купальник",
                "Колір": "Чорний",
                "Тип трусів": "Шорти з високою посадкою",
                "Тип бюстгальтера": "На кісточках",
                "Пуш-ап": "Так",
                "Особливості": "Утяжка живота",
                "Візерунки і принти": "Квітковий принт",
            },
            sizes=["50", "52", "54", "56", "58", "60"],
        )

        for language, expected, broad in [
            ("uk", "купальник з шортами", "купальник жіночий"),
            ("ru", "купальник с шортами", "купальник женский"),
        ]:
            with self.subTest(language=language):
                tags = _tags(search_queries(product, language))
                joined = join_tags(tags)

                self.assertLessEqual(len(joined), MAX_SEARCH_QUERIES_LENGTH)
                self.assertIn(expected, tags)
                self.assertIn(broad, tags)
                self.assertLess(tags.index(expected), tags.index(broad))
                for token in [
                    "купити",
                    "купить",
                    "ціна",
                    "цена",
                    "київ",
                    "киев",
                    "україна",
                    "украина",
                    "дроп",
                    "опт",
                    "шафа",
                    "розетка",
                    "олх",
                    "дитяч",
                    "детск",
                    "мужск",
                    "чоловіч",
                ]:
                    self.assertNotIn(token, joined)

    def test_build_description_includes_centered_product_images_before_size_table(self):
        product = Product(
            url="https://modniy-shopping.com.ua/ua/p1-product.html",
            product_id="1",
            name="Злитий купальник Fuba 48 50 розмір",
            sku="25122",
            brand="Fuba",
            price="763.00",
            description="Жіночий купальник для басейну.",
            images=[
                "https://images.prom.ua/610000001_w640_h640_product-0.jpg",
                "https://images.prom.ua/610000002_w640_h640_product-1.jpg?fresh=1",
            ],
            size_table=[SizeVariant(ua_size="48"), SizeVariant(ua_size="50")],
        )

        description = build_description(product, "uk")

        self.assertEqual(description.count("<img"), 2)
        self.assertEqual(description.count('style="text-align:center"'), 2)
        self.assertIn(
            '<p style="text-align:center"><img alt="610000001_w640_h640_product-0.jpg" '
            'src="https://images.prom.ua/610000001_w640_h640_product-0.jpg" /></p>',
            description,
        )
        self.assertIn(
            '<p style="text-align:center"><img alt="610000002_w640_h640_product-1.jpg" '
            'src="https://images.prom.ua/610000002_w640_h640_product-1.jpg?fresh=1" /></p>',
            description,
        )
        self.assertLess(description.index("<img"), description.index("<table>"))

    def test_removes_visible_service_code_when_structured_brand_differs(self):
        product = Product(
            url="https://modniy-shopping.com.ua/ua/p3058885266-product.html",
            product_id="3058885266",
            name="Купальник цілисний Fuba 26069 зелений 52 54 56 58 60 розмір",
            sku="26069",
            brand="Z. Five",
            price="763.00",
            description="Купальник Fuba 26069 великих розмірів.",
            images=["https://images.prom.ua/610000001_w640_h640_product-0.jpg"],
            size_table=[SizeVariant(ua_size="52")],
        )

        title = title_for_size(product, "52", "uk")
        description = build_description(product, "uk")

        self.assertEqual(title, "Купальник цілисний зелений 52")
        self.assertNotIn("Fuba 26069", description)

    def test_build_description_escapes_dynamic_text_but_keeps_generated_html(self):
        product = Product(
            url="https://modniy-shopping.com.ua/ua/p1-product.html",
            product_id="1",
            name="Купальник <script>alert(1)</script>",
            sku="25122",
            brand="Fuba",
            price="763.00",
            description='Опис <img src=x onerror="alert(1)"> & деталі',
            images=["https://images.prom.ua/610000001_w640_h640_product-0.jpg"],
            size_table=[
                SizeVariant(
                    ua_size="48<script>",
                    intl_size="<XL>",
                    label_size='"48"',
                    hips="101<104",
                    cup="2B & 3C",
                )
            ],
        )

        description = build_description(product, "uk")

        self.assertIn("<h2>", description)
        self.assertIn("<p>", description)
        self.assertIn("<table>", description)
        self.assertIn("<td>", description)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", description)
        self.assertIn("&lt;img src=x onerror=&quot;alert(1)&quot;&gt; &amp; деталі", description)
        self.assertIn("&lt;XL&gt;", description)
        self.assertIn("&quot;48&quot;", description)
        self.assertIn("101&lt;104", description)
        self.assertIn("2B &amp; 3C", description)
        self.assertNotIn("<script>", description)
        self.assertNotIn("<img src=x", description)


def _product(
    *,
    name: str,
    description: str = "",
    characteristics: dict[str, str] | None = None,
    sizes: list[str] | None = None,
) -> Product:
    return Product(
        url="https://modniy-shopping.com.ua/ua/p1-product.html",
        product_id="1",
        name=name,
        sku="25122",
        brand="Fuba",
        price="763.00",
        description=description,
        images=["https://images.prom.ua/610000001_w640_h640_product-0.jpg"],
        characteristics=characteristics or {},
        size_table=[SizeVariant(ua_size=size) for size in (sizes or ["42", "44", "46"])],
    )


def _tags(value: str) -> list[str]:
    return [tag.strip() for tag in value.split(",") if tag.strip()]


if __name__ == "__main__":
    unittest.main()
