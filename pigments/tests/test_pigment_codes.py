"""Parsing and normalising Colour Index pigment codes, and the Paint lookups built on them."""
import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse

from pigments.factories import BrandFactory, PaintFactory
from pigments.models import Paint
from pigments.pigment_codes import normalize_pigment_codes, parse_pigment_codes


@pytest.mark.parametrize('text, expected', [
    ('', ''),
    ('   ', ''),
    ('PY3, PW6, PG7', 'PG7, PW6, PY3'),
    ('py3,pw6 pg7', 'PG7, PW6, PY3'),
    ('PBR7, pbk6', 'PBk6, PBr7'),
    ('PY138, PY74', 'PY74, PY138'),           # sorted by number, not as text
    ('PV2,PV 3', 'PV2, PV3'),                 # space inside a code (W&N's Light Purple)
    ('PR101,PY74 PR9', 'PR9, PR101, PY74'),   # missing comma (W&N's Venetian Red)
    ('PW6, PW6', 'PW6'),
    ('PR48:2; PR48', 'PR48, PR48:2'),
    ('NR9 / PW6 + PB29 & PY3', 'NR9, PB29, PW6, PY3'),
    ('PY03', 'PY3'),
])
def test_normalize(text, expected):
    assert normalize_pigment_codes(text) == expected


def test_parse_returns_list():
    assert parse_pigment_codes('PO72, PR9, PW6, PY42') == ['PO72', 'PR9', 'PW6', 'PY42']


@pytest.mark.parametrize('text', ['#1B3A8C', 'PW6, titanium', 'Phthalo green', 'PW'])
def test_rejects_non_codes(text):
    with pytest.raises(ValueError, match='Not a Colour Index pigment code'):
        normalize_pigment_codes(text)


@pytest.mark.django_db
class TestPaint:
    def test_save_normalises(self):
        paint = PaintFactory(pigment_code='py3, PW6,pg7')
        paint.refresh_from_db()
        assert paint.pigment_code == 'PG7, PW6, PY3'
        assert paint.pigment_codes == ['PG7', 'PW6', 'PY3']

    def test_no_codes(self):
        assert PaintFactory(pigment_code='').pigment_codes == []

    def test_save_rejects_non_codes(self):
        with pytest.raises(ValueError):
            PaintFactory(pigment_code='green')

    def test_clean_reports_field_error(self):
        paint = PaintFactory.build(brand=BrandFactory(), pigment_code='PW6, green')
        with pytest.raises(ValidationError) as error:
            paint.full_clean()
        assert 'pigment_code' in error.value.message_dict

    def test_with_pigments_matches_whole_codes(self):
        PaintFactory(name='PB15 only', pigment_code='PB15')
        PaintFactory(name='PB1 first', pigment_code='PB1, PW6')
        PaintFactory(name='PB1 middle', pigment_code='PB1, PB15, PW6')
        PaintFactory(name='PB1 last', pigment_code='PB1')
        PaintFactory(name='PB1 at end', pigment_code='PB1:2, PW6, PY3')
        names = sorted(p.name for p in Paint.objects.with_pigments('pb1'))
        assert names == ['PB1 first', 'PB1 last', 'PB1 middle']

    def test_with_pigments_needs_all(self):
        PaintFactory(name='Both', pigment_code='PG7, PW6, PY3')
        PaintFactory(name='One', pigment_code='PG7, PY3')
        assert [p.name for p in Paint.objects.with_pigments('PW6, PG7')] == ['Both']

    def test_with_pigments_at_the_end(self):
        PaintFactory(name='End', pigment_code='PG7, PW6, PY3')
        assert [p.name for p in Paint.objects.with_pigments('PY3')] == ['End']

    def test_with_exact_pigments(self):
        PaintFactory(name='Same', pigment_code='PG7, PW6, PY3')
        PaintFactory(name='Superset', pigment_code='PB29, PG7, PW6, PY3')
        assert [p.name for p in Paint.objects.with_exact_pigments('PY3, PW6, PG7')] == ['Same']

    def test_equivalents(self):
        brand_a, brand_b = BrandFactory(name='A'), BrandFactory(name='B')
        paint = PaintFactory(brand=brand_a, pigment_code='PG7, PW6, PY3')
        twin = PaintFactory(brand=brand_b, name='Twin', pigment_code='PY3, PW6, PG7')
        sibling = PaintFactory(brand=brand_a, name='Sibling', pigment_code='PG7, PW6, PY3')
        PaintFactory(brand=brand_b, pigment_code='PG7, PY3')
        assert list(paint.equivalents()) == [sibling, twin]

    def test_no_codes_has_no_equivalents(self):
        paint = PaintFactory(pigment_code='')
        PaintFactory(pigment_code='')
        assert list(paint.equivalents()) == []

    def test_with_equivalent_in(self):
        brand_a, brand_b = BrandFactory(), BrandFactory()
        PaintFactory(brand=brand_b, pigment_code='PG7, PW6, PY3')
        PaintFactory(brand=brand_b, pigment_code='')
        match = PaintFactory(brand=brand_a, pigment_code='PG7, PW6, PY3')
        PaintFactory(brand=brand_a, pigment_code='PG7')
        PaintFactory(brand=brand_a, pigment_code='')
        assert list(Paint.objects.with_equivalent_in(brand_b)) == [match]


LIST_URL = reverse('wagtailsnippets_pigments_paint:list')


def _listed(admin_client, **params):
    response = admin_client.get(LIST_URL, params)
    assert response.status_code == 200
    return sorted(p.name for p in response.context['object_list'])


@pytest.mark.django_db
class TestAdminListing:
    @pytest.fixture
    def paints(self):
        self.wn, self.other = BrandFactory(name='W&N'), BrandFactory(name='Other')
        PaintFactory(brand=self.wn, name='Brilliant Green', pigment_code='PG7, PW6, PY3')
        PaintFactory(brand=self.wn, name='Winsor Green', pigment_code='PG7')
        PaintFactory(brand=self.wn, name='Zinc White', pigment_code='PW5')
        PaintFactory(brand=self.other, name='Light Green', pigment_code='PY3, PW6, PG7')
        PaintFactory(brand=self.other, name='Phthalo Green', pigment_code='PG7')
        PaintFactory(brand=self.other, name='Titanium White', pigment_code='PW6')

    def test_lists_pigment_codes(self, admin_client, paints):
        assert 'PG7, PW6, PY3' in admin_client.get(LIST_URL).content.decode()

    def test_brand(self, admin_client, paints):
        assert _listed(admin_client, brand=self.other.pk) == [
            'Light Green', 'Phthalo Green', 'Titanium White']

    def test_brand_a_with_equivalent_in_brand_b(self, admin_client, paints):
        assert _listed(admin_client, brand=self.wn.pk, has_equivalent_in=self.other.pk) == [
            'Brilliant Green', 'Winsor Green']

    def test_contains_pigments(self, admin_client, paints):
        assert _listed(admin_client, pigments='pw6') == [
            'Brilliant Green', 'Light Green', 'Titanium White']

    def test_exact_pigments(self, admin_client, paints):
        assert _listed(admin_client, exact_pigments='PW6 PY3 PG7') == [
            'Brilliant Green', 'Light Green']

    def test_invalid_codes_show_an_error(self, admin_client, paints):
        response = admin_client.get(LIST_URL, {'pigments': 'green'})
        assert response.status_code == 200
        assert 'Not a Colour Index pigment code' in response.content.decode()


@pytest.mark.django_db
class TestEquivalentPaintsPanel:
    def _edit_page(self, admin_client, paint):
        url = reverse('wagtailsnippets_pigments_paint:edit', args=[paint.pk])
        return admin_client.get(url).content.decode()

    def test_lists_equivalents_with_links(self, admin_client):
        paint = PaintFactory(pigment_code='PG7, PW6, PY3')
        twin = PaintFactory(name='Twin green', pigment_code='PY3, PW6, PG7')
        html = self._edit_page(admin_client, paint)
        assert 'Equivalent paints' in html
        assert 'Twin green' in html
        assert reverse('wagtailsnippets_pigments_paint:edit', args=[twin.pk]) in html

    def test_none_found(self, admin_client):
        html = self._edit_page(admin_client, PaintFactory(pigment_code='PG7'))
        assert 'No other paint is made from exactly these pigments.' in html

    def test_without_codes(self, admin_client):
        html = self._edit_page(admin_client, PaintFactory(pigment_code=''))
        assert 'Save this paint with its pigment codes' in html

    def test_create_form(self, admin_client):
        html = admin_client.get(reverse('wagtailsnippets_pigments_paint:add')).content.decode()
        assert 'Save this paint with its pigment codes' in html

    def test_saving_through_the_admin_normalises(self, admin_client):
        brand = BrandFactory()
        response = admin_client.post(reverse('wagtailsnippets_pigments_paint:add'), {
            'brand': brand.pk, 'name': 'New', 'pigment_code': 'py3 pw6 pg7', 'abbreviation': 'G'})
        assert response.status_code == 302
        assert Paint.objects.get(name='New').pigment_code == 'PG7, PW6, PY3'

    def test_admin_rejects_non_codes(self, admin_client):
        brand = BrandFactory()
        response = admin_client.post(reverse('wagtailsnippets_pigments_paint:add'), {
            'brand': brand.pk, 'name': 'New', 'pigment_code': 'green', 'abbreviation': 'G'})
        assert response.status_code == 200
        assert 'Not a Colour Index pigment code' in response.content.decode()
        assert not Paint.objects.filter(name='New').exists()


def test_variant_zero_is_distinct_from_no_variant():
    assert normalize_pigment_codes('PR48:0, PR48') == 'PR48, PR48:0'


@pytest.mark.django_db
def test_clean_rejects_codes_too_long_once_normalised():
    # 100 characters as typed, but ", " between codes makes it longer.
    text = ','.join(f'PB{n}' for n in range(10, 35))[:100].rstrip(',')
    assert len(text) <= 100
    paint = PaintFactory.build(brand=BrandFactory(), pigment_code=text)
    with pytest.raises(ValidationError) as error:
        paint.full_clean()
    assert 'pigment_code' in error.value.message_dict



@pytest.mark.django_db
def test_panel_uses_saved_codes_after_a_failed_save(admin_client):
    paint = PaintFactory(pigment_code='PG7')
    PaintFactory(name='Twin', pigment_code='PG7')
    response = admin_client.post(reverse('wagtailsnippets_pigments_paint:edit', args=[paint.pk]), {
        'brand': paint.brand.pk, 'name': paint.name, 'pigment_code': 'green', 'abbreviation': 'G'})
    assert response.status_code == 200
    assert 'Twin' in response.content.decode()
