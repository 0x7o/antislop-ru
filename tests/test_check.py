"""Regression cases for the local Russian copy checker."""
import unittest

from scripts.check import review


class ReviewTests(unittest.TestCase):
    def assert_notices(self, before, after, *expected):
        result = "\n".join(review(before, after))
        for fragment in expected:
            self.assertIn(fragment, result)

    def test_spacing(self):
        self.assertEqual(list(review("2 990 ₽", "2 990₽")), [])

    def test_time_unit(self):
        self.assert_notices("Осталось 2 минуты", "Осталось 2 часа", "2 минуты", "2 часа")

    def test_discount_limit(self):
        self.assert_notices("до 30%", "30%", "до 30%")

    def test_month(self):
        self.assert_notices("До 10 января", "До 11 января", "до 10 января", "до 11 января")

    def test_time(self):
        self.assert_notices("до 10:15", "до 10:51", "10:15", "10:51")

    def test_date(self):
        self.assert_notices("03.04.2026", "03.04.2027", "03.04.2026")

    def test_sign(self):
        self.assert_notices("Доля −5,5%", "Доля +5,5%", "−5,5%", "+5,5%")

    def test_repeated_amount(self):
        self.assert_notices("349 ₽, затем 349 ₽", "349 ₽", "349₽")

    def test_placeholders(self):
        self.assert_notices(
            "Попробуйте {action} {{count}} ${user} %1$s",
            "Попробуйте {action} {{sum}}",
            "{{count}}", "{{sum}}", "${user}", "%1$s",
        )

    def test_relative_link(self):
        self.assert_notices("Детали [тут](/buy)", "Детали [здесь](/terms)", "/buy", "/terms")

    def test_email(self):
        self.assert_notices(
            "Напишите на contact@example.com.", "Напишите на contact@example.org.",
            "contact@example.com", "contact@example.org",
        )

    def test_link_parentheses(self):
        url = "https://example.org/ref(2)"
        self.assertEqual(list(review(url, f"[сайт]({url})")), [])

    def test_code_change(self):
        self.assert_notices("Откройте `data50`.", "Откройте `data60`.", "data50", "data60")

    def test_conditional_plan(self):
        self.assert_notices(
            "Мы планируем открыть магазин, если потеплеет.",
            "Мы откроем магазин.", "планируем", "если",
        )

    def test_negation(self):
        self.assert_notices("Платить не нужно.", "Платить нужно.", "'не'")

    def test_unchanged(self):
        line = "До отправления — 7 минут. Поезд уже у платформы"
        self.assertEqual(list(review(line, line)), [])

    def test_bureaucratic_phrase(self):
        self.assert_notices(None, "Было принято решение о подключении гостей.", "глаголом")

    def test_line_number(self):
        self.assert_notices(None, "Вчера.\nСтоит отметить, что всё прошло хорошо.", "Строка 2")

    def test_ignore_inline_code(self):
        self.assertEqual(list(review(None, "`стоит отметить`")), [])

    def test_chat_preface(self):
        self.assert_notices(None, "Вот готовый вариант текста", "реплика")

    def test_generic_intro(self):
        self.assert_notices(None, "В современном мире", "начать")

    def test_deliberate_pause(self):
        self.assertEqual(list(review(None, "я ждал. день. два.")), [])

    def test_copied_marker(self):
        self.assert_notices(None, "turn3search8", "следы копирования")

    def test_button(self):
        self.assertEqual(list(review(None, "Сохранить")), [])
