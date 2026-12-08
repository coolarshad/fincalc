import shutil
import unittest

from django.test import Client, SimpleTestCase, TestCase
from django.urls import reverse
from wagtail.models import Page, Site
from home.models import HomePage
from categories.models import CategoryIndexPage
from calculators.models import CALCULATOR_CHOICES, CalculatorPage, load_default_results
from core.management.commands.seo_content import CALCULATORS, CATEGORIES, HOME
from core.management.commands.snapshot_results import build_snapshot, run_engine


class CalculatorEngineTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.root_page = Page.objects.get(id=1)

        # Setup Home
        self.home = HomePage(
            title="FinCalc",
            slug="home-test",
            hero_title="Smart Financial Calculators"
        )
        self.root_page.add_child(instance=self.home)

        # Update Default Site to point to self.home
        site = Site.objects.filter(is_default_site=True).first()
        if site:
            site.root_page = self.home
            site.save()
        else:
            Site.objects.create(
                hostname="localhost",
                port=80,
                root_page=self.home,
                is_default_site=True,
                site_name="FinCalc"
            )

        # Setup Category
        self.category = CategoryIndexPage(
            title="Personal Finance",
            slug="finance-test",
            category_slug_name="finance",
            icon_name="banknote",
            badge_color="blue",
            description="Personal finance tools"
        )
        self.home.add_child(instance=self.category)

        # Setup Calculator
        self.calc = CalculatorPage(
            title="Loan Calculator",
            slug="loan-test",
            calculator_type="loan",
            badge_tag="Popular",
            short_summary="Calculate monthly payment and interest",
            body=[
                (
                    "faqs",
                    {
                        "heading": "Frequently Asked Questions",
                        "faqs": [
                            {"question": "How is loan interest calculated?", "answer": "<p>Using standard amortized compound formulas.</p>"}
                        ]
                    }
                )
            ]
        )
        self.category.add_child(instance=self.calc)

    def test_calculator_page_renders_200(self):
        response = self.client.get(self.calc.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Loan Calculator")
        self.assertContains(response, "WebApplication")
        self.assertContains(response, "FAQPage")
        self.assertContains(response, "BreadcrumbList")

    def test_embed_is_frameable_noindexed_and_attributed(self):
        r = self.client.get(f"/embed/{self.calc.slug}/")
        self.assertEqual(r.status_code, 200)
        self.assertNotIn("X-Frame-Options", r.headers)
        self.assertEqual(r["X-Robots-Tag"], "noindex, follow")
        self.assertContains(r, '<meta name="robots" content="noindex, follow">')
        self.assertContains(r, 'data-calculator-type="loan"')
        self.assertContains(r, "by FinanceToolsLab.com</a>")
        self.assertNotContains(r, "site-header")

    def test_full_page_still_not_frameable(self):
        self.assertEqual(self.client.get(self.calc.url)["X-Frame-Options"], "DENY")

    def test_page_offers_embed_code(self):
        r = self.client.get(self.calc.url)
        self.assertContains(r, 'id="embed-code"')
        self.assertContains(r, f"/embed/{self.calc.slug}/")

    def test_embed_404_for_unknown_or_non_embeddable(self):
        self.assertEqual(self.client.get("/embed/no-such-calculator/").status_code, 404)
        self.calc.calculator_type = "bmi"
        self.calc.save_revision().publish()
        self.assertEqual(self.client.get(f"/embed/{self.calc.slug}/").status_code, 404)
        self.assertNotContains(self.client.get(self.calc.url), 'id="embed-code"')

    def test_legacy_flat_url_redirects(self):
        response = self.client.get(f"/{self.calc.slug}/")
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response["Location"], self.calc.url)

    def test_other_top_level_pages_still_served(self):
        self.assertEqual(self.client.get(self.category.url).status_code, 200)

    def test_www_and_http_redirect_to_canonical(self):
        with self.settings(CANONICAL_HOST="financetoolslab.com", ALLOWED_HOSTS=["*"]):
            r = self.client.get(self.calc.url, HTTP_HOST="www.financetoolslab.com")
            self.assertEqual((r.status_code, r["Location"]), (301, f"https://financetoolslab.com{self.calc.url}"))
            r = self.client.get(self.calc.url, HTTP_HOST="financetoolslab.com", HTTP_X_FORWARDED_PROTO="http")
            self.assertEqual(r.status_code, 301)
            r = self.client.get(self.calc.url, HTTP_HOST="financetoolslab.com", HTTP_X_FORWARDED_PROTO="https")
            self.assertEqual(r.status_code, 200)

    def test_sitemap_renders_200(self):
        response = self.client.get("/sitemap.xml")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["content-type"], "application/xml")

    def test_robots_txt_renders_200(self):
        response = self.client.get("/robots.txt")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "User-agent: *")
        self.assertContains(response, "Sitemap:")


@unittest.skipUnless(shutil.which("node"), "Node.js is needed to run the calculator engine")
class WorkedExampleTests(TestCase):
    """Run the real JS engine with each published example's inputs."""

    # (type, inputs, {result id: value printed on the page})
    CASES = [
        ("loan", {"input-amount": 30000, "input-rate": 6.5, "input-term": 5}, {"res-primary": "$586.98", "res-stat-2": "$5,219.07", "res-stat-3": "$35,219.07"}),
        ("loan", {"input-amount": 30000, "input-rate": 6.5, "input-term": 3}, {"res-primary": "$919.47", "res-stat-2": "$3,100.92"}),
        ("loan", {"input-amount": 30000, "input-rate": 6.5, "input-term": 4}, {"res-primary": "$711.45", "res-stat-2": "$4,149.53"}),
        ("loan", {"input-amount": 30000, "input-rate": 6.5, "input-term": 7}, {"res-primary": "$445.48", "res-stat-2": "$7,420.58"}),
        ("mortgage", {"input-home-price": 400000, "input-down-pct": 20, "input-rate": 6.75, "input-tax": 4800, "input-insurance": 1200, "input-hoa": 0}, {"res-primary": "$2,575.51", "res-stat-1": "$2,075.51"}),
        ("sip", {"input-monthly": 500, "input-rate": 12, "input-years": 15, "input-step-up": 0}, {"res-primary": "₹252,288.00", "res-stat-3": "₹162,288.00"}),
        ("fd", {"input-fd-amount": 25000, "input-fd-rate": 7.25, "input-fd-years": 5, "select-fd-freq": 4}, {"res-primary": "₹35,806.51", "res-stat-2": "₹10,806.51"}),
        ("salary", {"input-wage": 35, "input-hours": 40}, {"res-primary": "$72,800.00", "res-stat-1": "$6,066.67", "res-stat-2": "$2,800.00"}),
        ("interest", {"input-principal": 10000, "input-contrib": 0, "input-rate": 6, "input-years": 5, "select-freq": 12}, {"res-primary": "$13,488.50"}),
        ("interest", {"input-principal": 10000, "input-contrib": 0, "input-rate": 6, "input-years": 5, "select-freq": 4}, {"res-primary": "$13,468.55"}),
        ("interest", {"input-principal": 10000, "input-contrib": 0, "input-rate": 6, "input-years": 5, "select-freq": 1}, {"res-primary": "$13,382.26"}),
        ("investment", {"input-initial": 10000, "input-monthly-inv": 500, "input-inv-years": 20, "input-return-rate": 8, "input-inflation": 0}, {"res-primary": "$343,778.24", "res-stat-3": "$213,778.24"}),
        ("credit_card", {"input-balance": 5000, "input-apr": 21.99, "input-payment": 150}, {"res-primary": "52 Months", "res-stat-2": "$2,795.69"}),
        ("credit_card", {"input-balance": 5000, "input-apr": 21.99, "input-payment": 200}, {"res-primary": "34 Months", "res-stat-2": "$1,748.69"}),
        ("credit_card", {"input-balance": 5000, "input-apr": 21.99, "input-payment": 300}, {"res-primary": "21 Months", "res-stat-2": "$1,021.00"}),
        ("currency", {"input-amount": 1000, "input-rate": 0.92, "input-fee": 0.5}, {"res-primary": "915.40"}),
        ("inflation", {"input-amount": 50000, "input-rate": 3, "input-years": 20}, {"res-primary": "$90,305.56"}),
        ("loan_eligibility", {"select-loan-preset": "custom", "input-income": 8000, "input-existing-debts": 800, "input-foir": 45, "input-elig-rate": 6.5, "input-elig-tenure": 20}, {"res-primary": "$375,550.01", "res-stat-1": "$2,800.00"}),
        ("cagr", {"input-start-val": 20000, "input-end-val": 45000, "input-years": 6}, {"res-primary": "14.47% CAGR", "res-stat-3": "+125.0%"}),
        ("bmi", {"input-height": 175, "input-weight": 72}, {"res-primary": "23.5", "res-stat-2": "56.7 - 76.3 kg", "res-stat-3": "0.94"}),
        ("calorie", {"select-gender": "male", "input-age": 28, "input-height": 178, "input-weight": 78, "select-activity": 1.55}, {"res-primary": "2,724 kcal/day", "res-stat-2": "2,224 kcal"}),
        ("calorie", {"select-gender": "female", "input-age": 30, "input-height": 165, "input-weight": 62, "select-activity": 1.55}, {"res-primary": "2,077 kcal/day", "res-stat-1": "1,340 kcal"}),
        ("body_fat", {"select-gender": "male", "input-height": 180, "input-weight": 80, "input-neck": 38, "input-waist": 84}, {"res-primary": "15.3%", "res-stat-3": "12.3 kg", "res-stat-1": "67.7 kg"}),
        ("pregnancy", {"input-lmp": "2026-01-15", "input-cycle-len": 28}, {"res-primary": "October 22, 2026"}),
        ("pregnancy", {"input-lmp": "2026-01-15", "input-cycle-len": 32}, {"res-primary": "October 26, 2026"}),
        ("margin", {"input-cost": 60, "input-revenue": 100}, {"res-primary": "40.00%", "res-stat-2": "$40.00", "res-stat-3": "66.67%"}),
        ("gst", {"input-amount": 10000, "input-rate": 18}, {"res-primary": "₹11,800.00", "res-stat-2": "₹1,800.00"}),
        ("gst", {"input-amount": 11800, "input-rate": 18, "select-type": "inclusive"}, {"res-stat-1": "₹10,000.00", "res-stat-2": "₹1,800.00"}),
        ("break_even", {"input-fixed-costs": 15000, "input-unit-price": 50, "input-var-cost": 20}, {"res-primary": "500 Units", "res-stat-1": "$25,000.00"}),
        ("interest", {"select-interest-type": "simple", "input-principal": 10000, "input-contrib": 0, "input-rate": 6, "input-years": 5}, {"res-primary": "$13,000.00", "res-stat-2": "$3,000.00", "res-stat-1": "$1.64"}),
        ("interest", {"input-principal": 10000, "input-contrib": 0, "input-rate": 6, "input-years": 1, "select-freq": 12}, {"res-stat-2": "$616.78"}),
        ("credit_card", {"select-cc-mode": "monthly", "input-balance": 5000, "input-apr": 21.99, "input-cycle-days": 30}, {"res-primary": "$90.37", "res-stat-2": "0.06025%", "res-stat-1": "$5,000.00"}),
        ("cash_flow", {"select-cf-mode": "statement", "input-net-income": 60000, "input-da": 8000, "input-wc-change": 5000, "input-capex": 15000, "input-financing": -10000}, {"res-primary": "$48,000.00", "res-stat-2": "$63,000.00", "res-stat-3": "$38,000.00", "res-breakdown-interest": "−$15,000.00"}),
        ("cash_flow", {"input-inflows": 45000, "input-operating-exp": 28000, "input-debt-exp": 5000}, {"res-primary": "$12,000.00", "res-stat-2": "$33,000.00"}),
    ]

    def test_every_calculator_has_a_case(self):
        self.assertEqual({c[0] for c in self.CASES}, {t for t, _ in CALCULATOR_CHOICES})

    def test_examples_match_engine(self):
        results = run_engine([(t, i) for t, i, _ in self.CASES])
        for (calc, inputs, expected), res in zip(self.CASES, results):
            with self.subTest(calc=calc, inputs=inputs):
                self.assertEqual({k: res["text"].get(k) for k in expected}, expected)
                self.assertEqual(res["missing"], [], "engine reads ids the template does not have")

    def test_default_results_are_current(self):
        self.assertEqual(load_default_results(), build_snapshot(), "run: manage.py snapshot_results")


class SeoContentTests(SimpleTestCase):
    def test_meta_descriptions_fit(self):
        for group in (CALCULATORS, CATEGORIES, {"home": HOME}):
            for slug, data in group.items():
                with self.subTest(slug=slug):
                    self.assertLessEqual(len(data["search_description"]), 160)


@unittest.skipUnless(shutil.which("node"), "Node.js is needed to run the calculator engine")
class PayoffTableTests(TestCase):
    """The payoff tables page must agree with the credit card calculator."""

    def test_fixed_payment_tables_match_engine(self):
        from core.payoff_data import build_tables

        cases, expected = [], []
        for table in build_tables()["fixed"]:
            for row in table["rows"]:
                for cell in row["cells"]:
                    cases.append(("credit_card", {"input-balance": row["balance"], "input-apr": table["apr"], "input-payment": cell["payment"]}))
                    expected.append(cell)
        for (calc, inputs), cell, res in zip(cases, expected, run_engine(cases)):
            with self.subTest(**inputs):
                if cell["months"] is None:
                    self.assertEqual(res["text"]["res-primary"], "Payment Too Low")
                else:
                    self.assertEqual(res["text"]["res-primary"], f"{cell['months']} Months")
                    self.assertEqual(res["text"]["res-stat-2"], f"${cell['interest']:,.2f}")

    def test_debt_free_payment_actually_clears_balance(self):
        from core.payoff_data import FOCUS_APR, build_tables, fixed_payment_payoff

        for row in build_tables()["debt_free"]:
            for cell in row["cells"]:
                months, _ = fixed_payment_payoff(row["balance"], FOCUS_APR, cell["payment"] + 0.005)
                self.assertEqual(months, cell["months"])


class PayoffPageTests(CalculatorEngineTests):
    """Page, CSV and link (reuses the site fixture from CalculatorEngineTests)."""

    def setUp(self):
        super().setUp()
        from core.models import PAYOFF_SLUG, StandardPage
        self.payoff = StandardPage(title="Credit Card Payoff Tables", slug=PAYOFF_SLUG, intro="Intro")
        self.category.add_child(instance=self.payoff)

    def test_page_renders_tables_and_dataset(self):
        r = self.client.get(self.payoff.url)
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, '"@type": "Dataset"')
        self.assertContains(r, "Key findings")
        self.assertContains(r, "at 22% APR")
        self.assertContains(r, "Never pays off")

    def test_csv_download(self):
        r = self.client.get("/finance/credit-card-payoff-table.csv")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r["Content-Type"].startswith("text/csv"))
        lines = r.content.decode().strip().splitlines()
        self.assertTrue(lines[0].startswith("table,apr_percent"))
        self.assertEqual(len(lines), 1 + 60 + 10 + 20)

    def test_credit_card_page_links_to_tables(self):
        self.calc.calculator_type = "credit_card"
        self.calc.save_revision().publish()
        self.assertContains(self.client.get(self.calc.url), "/finance/credit-card-payoff-table/")

    # Inherited tests already ran in the parent class.
    test_calculator_page_renders_200 = test_sitemap_renders_200 = test_robots_txt_renders_200 = None
    test_embed_is_frameable_noindexed_and_attributed = test_full_page_still_not_frameable = None
    test_page_offers_embed_code = test_embed_404_for_unknown_or_non_embeddable = None
    test_legacy_flat_url_redirects = test_other_top_level_pages_still_served = None
    test_www_and_http_redirect_to_canonical = None
