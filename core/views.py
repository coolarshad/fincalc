from django.http import HttpResponse


def robots_txt(request):
    """
    Generate dynamic robots.txt with search crawler permissions
    and direct reference to dynamic sitemap.xml.
    """
    sitemap_url = request.build_absolute_uri('/sitemap.xml')
    lines = [
        "User-agent: *",
        "Allow: /",
        "Disallow: /admin/",
        "Disallow: /django-admin/",
        "Disallow: /documents/",
        "",
        f"Sitemap: {sitemap_url}",
    ]
    return HttpResponse("\n".join(lines), content_type="text/plain")


def legacy_or_page(request, slug):
    """
    Old flat URLs (/sip-calculator/) from the previous site 301 to the
    calculator's current URL; anything else is served by Wagtail as usual.
    """
    from django.http import HttpResponsePermanentRedirect
    from wagtail.views import serve
    from calculators.models import CalculatorPage

    page = CalculatorPage.objects.live().filter(slug=slug).first()
    if page:
        return HttpResponsePermanentRedirect(page.get_url(request))
    return serve(request, f"{slug}/")


def payoff_table_csv(request):
    """All figures from the credit card payoff tables page, as CSV."""
    from .payoff_data import tables_csv
    response = HttpResponse(tables_csv(), content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'inline; filename="credit-card-payoff-tables.csv"'
    return response
