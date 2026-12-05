import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import doi_card


FIXTURE = {
    "DOI": "10.1234/example.2024.1",
    "title": ["A study of <i>something</i> small"],
    "container-title": ["Journal of Small Things"],
    "issued": {"date-parts": [[2024, 5, 2]]},
    "author": [
        {"family": "El-Saadony", "given": "Mohamed T."},
        {"family": "Saad", "given": "Ahmed M."},
        {"family": "Ragab", "given": "Reda"},
        {"name": "Something Consortium"},
    ],
    "volume": "12",
    "issue": "3",
    "page": "101-110",
    "type": "journal-article",
    "publisher": "Example Press",
    "is-referenced-by-count": 7,
    "license": [{"URL": "https://creativecommons.org/licenses/by/4.0/"}],
    "abstract": "<jats:p>We looked at  small  things.</jats:p>",
}


class CardTests(unittest.TestCase):
    def setUp(self):
        self.card = doi_card.build_card("10.1234/example.2024.1", FIXTURE)

    def test_title_tags_are_stripped(self):
        self.assertEqual(self.card["title"], "A study of something small")

    def test_year_comes_from_issued(self):
        self.assertEqual(self.card["year"], "2024")

    def test_apa_author_list(self):
        self.assertEqual(
            self.card["apa"],
            "El-Saadony, M. T., Saad, A. M., Ragab, R., & Something Consortium",
        )

    def test_vancouver_author_list(self):
        self.assertEqual(
            self.card["vancouver"],
            "El-Saadony MT, Saad AM, Ragab R, Something Consortium",
        )

    def test_licence_is_named(self):
        self.assertEqual(self.card["license"], "CC BY 4.0")

    def test_abstract_whitespace_is_collapsed(self):
        self.assertEqual(self.card["abstract"], "We looked at small things.")

    def test_markdown_contains_the_reference(self):
        text = doi_card.render_markdown(self.card)
        self.assertIn("**APA:**", text)
        self.assertIn("https://doi.org/10.1234/example.2024.1", text)
        self.assertIn("Journal of Small Things", text)

    def test_short_line(self):
        self.assertEqual(
            doi_card.short_line(self.card),
            "Source: El-Saadony et al. (2024), Journal of Small Things. "
            "https://doi.org/10.1234/example.2024.1",
        )

    def test_missing_year(self):
        work = dict(FIXTURE)
        work.pop("issued")
        card = doi_card.build_card("10.1234/example.2024.1", work)
        self.assertEqual(card["year"], "n.d.")


if __name__ == "__main__":
    unittest.main()
