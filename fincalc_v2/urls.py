from django.conf import settings
from django.urls import include, path
from django.contrib import admin

from wagtail.admin import urls as wagtailadmin_urls
from wagtail import urls as wagtail_urls
from wagtail.documents import urls as wagtaildocs_urls
from wagtail.contrib.sitemaps.views import sitemap

from search import views as search_views
from calculators.views import embed as calculator_embed
from core.views import legacy_or_page, payoff_table_csv, robots_txt

urlpatterns = [
    path("django-admin/", admin.site.urls),
    path("admin/", include(wagtailadmin_urls)),
    path("documents/", include(wagtaildocs_urls)),
    path("search/", search_views.search, name="search"),
    path("embed/<slug:slug>/", calculator_embed, name="calculator_embed"),
    path("finance/credit-card-payoff-table.csv", payoff_table_csv, name="payoff_table_csv"),
    
    # Dynamic SEO Endpoints
    path("sitemap.xml", sitemap, name="sitemap"),
    path("robots.txt", robots_txt, name="robots_txt"),
]


if settings.DEBUG:
    from django.conf.urls.static import static
    from django.contrib.staticfiles.urls import staticfiles_urlpatterns

    # Serve static and media files from development server
    urlpatterns += staticfiles_urlpatterns()
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

urlpatterns = urlpatterns + [
    # Old flat calculator URLs -> current URL (other top-level pages pass through)
    path("<slug:slug>/", legacy_or_page),
    # Catch-all for Wagtail page routing
    path("", include(wagtail_urls)),
]
