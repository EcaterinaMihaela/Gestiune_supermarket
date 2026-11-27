
from django.contrib import admin
from django.urls import path
from supermarket_online import views
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.auth import views as auth_views
from django.contrib.sitemaps.views import sitemap
from supermarket_online.sitemaps import (
    PaginiPubliceSitemap,
    ProduseSitemap,
)
sitemaps = {
    "pagini": PaginiPubliceSitemap,
    "produse": ProduseSitemap,
}

urlpatterns = [
    path(
        'sitemap.xml',
        sitemap,
        {'sitemaps': sitemaps},
        name='django.contrib.sitemaps.views.sitemap'
    ),
    path('favorite/', views.lista_favorite, name='lista_favorite'),
    path('favorite/toggle/<int:produs_id>/', views.toggle_favorite, name='toggle_favorite'),
    path('admin/', admin.site.urls),

    path('produse/', views.lista_produse, name='lista_produse'),

    path(
    'produs/<int:produs_id>/',
    views.detalii_produs,
    name='detalii_produs'
 ),
    path('cos/', views.vizualizare_cos, name='vizualizare_cos'),
    path(
        'cos/adauga/<int:produs_id>/',
        views.adauga_in_cos,
        name='adauga_in_cos'
    ),
    
    path(
        'cos/actualizeaza/<int:produs_id>/<int:furnizor_id>/',
        views.actualizare_cos,
        name='actualizare_cos'
    ),

    path(
        'cos/elimina/<int:produs_id>/<int:furnizor_id>/',
        views.elimina_din_cos,
        name='elimina_din_cos'
    ),
    path(
    'istoric-comenzi/',
    views.istoric_comenzi,
    name='istoric_comenzi'
),

    path(
    "inregistrare/",
    views.inregistrare,
    name="inregistrare"
    ),
    path(
        "login/",
        auth_views.LoginView.as_view(
            template_name="supermarket_online/login.html"
        ),
        name="login"
    ),
    path(
        "logout/",
        auth_views.LogoutView.as_view(),
        name="logout"
    ),
    path("contul-meu/", views.contul_meu, name="contul_meu"),
    path("despre-noi/", views.despre_noi, name="despre_noi"),
    path(
    'finalizare-comanda/',
    views.finalizare_comanda,
    name='finalizare_comanda'
    ),
    path(
    'confirmare-comanda/<int:id_comanda>/',
    views.confirmare_comanda,
    name='confirmare_comanda'
    ),
    path('robots.txt', views.robots_txt, name='robots_txt'),
]

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )
