from django.http import Http404
from django.shortcuts import render
from django.views.decorators.clickjacking import xframe_options_exempt

from .models import EMBEDDABLE_TYPES, CalculatorPage


@xframe_options_exempt  # other sites may frame this page; nothing else is exempt
def embed(request, slug):
    """Compact, framable copy of a calculator for other websites."""
    page = CalculatorPage.objects.live().filter(slug=slug, calculator_type__in=EMBEDDABLE_TYPES).first()
    if not page:
        raise Http404
    context = page.get_context(request)
    context["page_url"] = page.get_full_url(request)
    response = render(request, "calculators/embed.html", context)
    response["X-Robots-Tag"] = "noindex, follow"
    return response
