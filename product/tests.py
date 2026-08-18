from django.test import TestCase

# Create your tests here.
from decimal import Decimal
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from .models import Product


class ProductAPITests(APITestCase):
    def setUp(self):
        self.product = Product.objects.create(
            name="Wireless Mouse",
            description="A basic wireless mouse",
            price=Decimal("19.99"),
            stock=10
        )
        self.list_url = reverse('product-list')

    def test_create_product(self):
        data = {"name": "Keyboard", "description": "Mechanical keyboard", "price": "49.99", "stock": 5}
        response = self.client.post(self.list_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Product.objects.count(), 2)

    def test_list_products(self):
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_get_product_by_id(self):
        url = reverse('product-detail', args=[self.product.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], "Wireless Mouse")

    def test_update_product_patch(self):
        url = reverse('product-detail', args=[self.product.id])
        response = self.client.patch(url, {"price": "24.99"}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.product.refresh_from_db()
        self.assertEqual(self.product.price, Decimal("24.99"))

    def test_delete_product(self):
        url = reverse('product-detail', args=[self.product.id])
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Product.objects.count(), 0)

    def test_search_by_partial_name(self):
        response = self.client.get(self.list_url, {'search': 'wireless'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data.get('results', response.data)
        self.assertTrue(any('Wireless' in p['name'] for p in results))

    def test_filter_by_price_range(self):
        Product.objects.create(name="Expensive Item", description="x", price=Decimal("999.99"), stock=1)
        response = self.client.get(self.list_url, {'min_price': 10, 'max_price': 30})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        names = [p['name'] for p in response.data.get('results', response.data)]
        self.assertIn("Wireless Mouse", names)
        self.assertNotIn("Expensive Item", names)

    def test_purchase_success(self):
        url = reverse('product-purchase', args=[self.product.id])
        response = self.client.post(url, {"quantity": 2}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 8)

    def test_purchase_insufficient_stock(self):
        url = reverse('product-purchase', args=[self.product.id])
        response = self.client.post(url, {"quantity": 999}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 10)

    def test_purchase_invalid_quantity(self):
        url = reverse('product-purchase', args=[self.product.id])
        response = self.client.post(url, {"quantity": -1}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)