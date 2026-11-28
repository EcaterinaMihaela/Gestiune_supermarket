
from types import SimpleNamespace
from decimal import Decimal
from unittest.mock import patch, MagicMock

from django.test import SimpleTestCase, RequestFactory
from django.contrib.auth.models import AnonymousUser
from django.contrib.sessions.middleware import SessionMiddleware
from django.contrib.messages.storage.fallback import FallbackStorage
from django.http import HttpResponse
from django.urls import reverse

from supermarket_online import views


class TestAplicatie(SimpleTestCase):

    def setUp(self):
        self.factory = RequestFactory()

    def creeaza_request(self, path='/', method='get', data=None, user=None):
        if method.lower() == 'post':
            request = self.factory.post(path, data or {})
        else:
            request = self.factory.get(path)

        middleware = SessionMiddleware(lambda req: HttpResponse())
        middleware.process_request(request)
        request.session.save = lambda: None

        setattr(request, '_messages', FallbackStorage(request))
        request.user = user if user is not None else AnonymousUser()

        return request

    # T1 - Înregistrarea unui utilizator

    @patch('supermarket_online.views.Clienti.objects.create')
    @patch('supermarket_online.views.login')
    @patch('supermarket_online.views.UserCreationForm')
    @patch('supermarket_online.views.render')
    @patch('supermarket_online.views.transaction.atomic')
    def test_T1_inregistrare(
        self, mock_atomic, mock_render, mock_form,
        mock_login, mock_client_create
    ):
        mock_atomic.return_value.__enter__ = MagicMock()
        mock_atomic.return_value.__exit__ = MagicMock(return_value=False)

        user = SimpleNamespace(username='client_test')
        form = MagicMock()
        form.is_valid.return_value = True
        form.save.return_value = user
        mock_form.return_value = form

        request = self.creeaza_request(
            '/inregistrare/',
            'post',
            {'username': 'client_test', 'password1': 'Parola123!',
             'password2': 'Parola123!'}
        )

        response = views.inregistrare(request)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('lista_produse'))
        mock_client_create.assert_called_once_with(
            nume='client_test',
            user=user
        )
        mock_login.assert_called_once_with(request, user)

    # T2 - Autentificarea unui utilizator

    @patch('supermarket_online.views.render')
    @patch('django.contrib.auth.views.LoginView.dispatch')
    def test_T2_autentificare(self, mock_dispatch, mock_render):
        # Verificăm configurația rutei de login.
        from django.urls import resolve

        match = resolve('/login/')
        self.assertEqual(match.url_name, 'login')

    # T3 - Accesarea unei pagini protejate fără autentificare

    def test_T3_pagina_protejata(self):
        request = self.creeaza_request(
            '/contul-meu/',
            user=AnonymousUser()
        )

        response = views.contul_meu(request)

        self.assertEqual(response.status_code, 302)
        self.assertIn('login', response.url)

    # T4 - Afișarea produselor din catalog

    @patch('supermarket_online.views.render')
    @patch('supermarket_online.views.obtine_detalii_pret')
    @patch('supermarket_online.views.Produse.objects.exclude')
    @patch('supermarket_online.views.Produse.objects.select_related')
    def test_T4_afisare_produse(
        self, mock_select, mock_exclude,
        mock_pret, mock_render
    ):
        produs = SimpleNamespace(
            pk=10,
            id_categorie=SimpleNamespace(denumire='Lactate'),
            id_raion=None
        )

        mock_select.return_value.all.return_value = [produs]
        mock_exclude.return_value.values.return_value.distinct.return_value.order_by.return_value = []

        mock_pret.return_value = {
            'pret_initial': Decimal('9.29'),
            'pret_final': Decimal('9.29'),
            'procent_reducere': None,
            'are_promotie': False,
            'oferta_minima': None,
        }

        mock_render.return_value = HttpResponse()

        request = self.creeaza_request('/produse/')

        response = views.lista_produse(request)

        self.assertEqual(response.status_code, 200)
        context = mock_render.call_args[0][2]
        self.assertEqual(len(context['produse']), 1)
        self.assertIn(10, [p.pk for p in context['produse']])

    # T5 - Adăugarea unui produs disponibil în coș

    @patch('supermarket_online.views.get_object_or_404')
    @patch('supermarket_online.views.ProduseFurnizori.objects.filter')
    def test_T5_adaugare_cos(self, mock_filter, mock_get):
        produs = SimpleNamespace(
            pk=10,
            stoc=10,
            denumire='Lapte'
        )

        furnizor = SimpleNamespace(nume='Furnizor test')
        oferta = SimpleNamespace(id_furnizor=furnizor)

        mock_get.return_value = produs
        mock_filter.return_value.select_related.return_value.first.return_value = oferta

        request = self.creeaza_request(
            '/cos/adauga/10/',
            'post',
            {'cantitate': '2', 'id_furnizor': '5'}
        )

        response = views.adauga_in_cos(request, 10)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(request.session['cos'], {'10:5': 2})

    # T6 - Actualizarea cantității din coș

    @patch('supermarket_online.views.get_object_or_404')
    def test_T6_actualizare_cos(self, mock_get):
        produs = SimpleNamespace(pk=10, stoc=10)
        mock_get.return_value = produs

        request = self.creeaza_request(
            '/cos/actualizeaza/10/5/',
            'post',
            {'cantitate': '4'}
        )
        request.session['cos'] = {'10:5': 2}

        response = views.actualizare_cos(request, 10, 5)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(request.session['cos']['10:5'], 4)

    # T7 - Eliminarea unui produs din coș

    def test_T7_eliminare_cos(self):
        request = self.creeaza_request(
            '/cos/elimina/10/5/',
            'post'
        )
        request.session['cos'] = {
            '10:5': 2,
            '20:6': 1
        }

        response = views.elimina_din_cos(request, 10, 5)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(request.session['cos'], {'20:6': 1})

    # T8 - Adăugarea și eliminarea unui produs din favorite

    @patch('supermarket_online.views.get_object_or_404')
    def test_T8_adaugare_favorite(self, mock_get):
        mock_get.return_value = SimpleNamespace(
            pk=10,
            denumire='Lapte'
        )

        request = self.creeaza_request(
            '/favorite/toggle/10/',
            'post',
            {'next': '/produse/'}
        )

        response = views.toggle_favorite(request, 10)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(request.session['favorite'], [10])

    @patch('supermarket_online.views.get_object_or_404')
    def test_T8_eliminare_favorite(self, mock_get):
        mock_get.return_value = SimpleNamespace(
            pk=10,
            denumire='Lapte'
        )

        request = self.creeaza_request(
            '/favorite/toggle/10/',
            'post',
            {'next': '/produse/'}
        )
        request.session['favorite'] = [10, 20]

        response = views.toggle_favorite(request, 10)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(request.session['favorite'], [20])

    # T9 - Plasarea unei comenzi

    @patch('supermarket_online.views.Plati.objects.create')
    @patch('supermarket_online.views.ProduseComenzi.objects.create')
    @patch('supermarket_online.views.Comenzi.objects.create')
    @patch('supermarket_online.views.obtine_oferte_furnizori')
    @patch('supermarket_online.views.Produse.objects.select_for_update')
    @patch('supermarket_online.views.Clienti.objects.get_or_create')
    @patch('supermarket_online.views.FinalizareComandaForm')
    @patch('supermarket_online.views.transaction.atomic')
    def test_T9_plasare_comanda(
        self, mock_atomic, mock_form, mock_client,
        mock_produse, mock_oferte, mock_comanda,
        mock_linie, mock_plata
    ):
        mock_atomic.return_value.__enter__ = MagicMock()
        mock_atomic.return_value.__exit__ = MagicMock(return_value=False)

        client = MagicMock()
        client.telefon = ''
        client.adresa = ''

        mock_client.return_value = (client, False)

        produs = MagicMock()
        produs.pk = 10
        produs.stoc = 10
        produs.denumire = 'Lapte'

        mock_produse.return_value.filter.return_value = [produs]

        furnizor = SimpleNamespace(pk=5)

        mock_oferte.return_value = [{
            'furnizor': furnizor,
            'pret_final': Decimal('9.29')
        }]

        comanda = SimpleNamespace(id_comanda=100)
        mock_comanda.return_value = comanda

        form = MagicMock()
        form.is_valid.return_value = True
        form.cleaned_data = {
            'telefon': '0712345678',
            'adresa': 'Strada Test 10'
        }
        mock_form.return_value = form

        user = SimpleNamespace(
            username='client_test',
            is_authenticated=True
        )

        request = self.creeaza_request(
            '/finalizare-comanda/',
            'post',
            {'telefon': '0712345678', 'adresa': 'Strada Test 10'},
            user=user
        )
        request.session['cos'] = {'10:5': 2}

        response = views.finalizare_comanda.__wrapped__(request)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            response.url,
            reverse('confirmare_comanda', kwargs={'id_comanda': 100})
        )
        self.assertEqual(request.session['cos'], {})
        mock_comanda.assert_called_once()
        mock_linie.assert_called_once()
        mock_plata.assert_called_once()
        self.assertEqual(produs.stoc, 8)

    # T10 - Vizualizarea istoricului comenzilor

    @patch('supermarket_online.views.render')
    @patch('supermarket_online.views.Clienti.objects.filter')
    @patch('supermarket_online.views.Comenzi.objects.filter')
    def test_T10_istoric_comenzi(
        self, mock_comenzi, mock_client, mock_render
    ):
        client = SimpleNamespace(pk=1)
        mock_client.return_value.first.return_value = client

        comenzi = [SimpleNamespace(id_comanda=1), SimpleNamespace(id_comanda=2)]

        mock_queryset = MagicMock()
        mock_queryset.order_by.return_value.prefetch_related.return_value = comenzi
        mock_comenzi.return_value = mock_queryset

        mock_render.return_value = HttpResponse()

        user = SimpleNamespace(is_authenticated=True)

        request = self.creeaza_request(
            '/istoric-comenzi/',
            user=user
        )

        response = views.istoric_comenzi.__wrapped__(request)

        self.assertEqual(response.status_code, 200)
        context = mock_render.call_args[0][2]
        self.assertEqual(len(context['comenzi']), 2)
