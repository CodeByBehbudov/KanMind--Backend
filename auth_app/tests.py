from django.contrib.auth import get_user_model

from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase


User = get_user_model()


class AuthenticationTests(APITestCase):
    """Test registration, login and email verification."""

    def setUp(self):
        self.password = 'ExampleTest2026!'

        self.user = User.objects.create_user(
            email='existing@example.com',
            fullname='Existing User',
            password=self.password,
        )

        self.token = Token.objects.create(user=self.user)

        self.registration_data = {
            'fullname': 'New Test User',
            'email': 'new@example.com',
            'password': self.password,
            'repeated_password': self.password,
        }

    def authenticate(self):
        self.client.credentials(
            HTTP_AUTHORIZATION=f'Token {self.token.key}'
        )

    def test_registration_success(self):
        response = self.client.post(
            '/api/registration/',
            self.registration_data,
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )
        self.assertIn('token', response.data)
        self.assertEqual(
            response.data['email'],
            'new@example.com',
        )
        self.assertTrue(
            User.objects.filter(
                email='new@example.com'
            ).exists()
        )

    def test_registration_duplicate_email(self):
        self.registration_data['email'] = self.user.email

        response = self.client.post(
            '/api/registration/',
            self.registration_data,
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_registration_password_mismatch(self):
        self.registration_data['repeated_password'] = (
            'DifferentPassword2026!'
        )

        response = self.client.post(
            '/api/registration/',
            self.registration_data,
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_registration_invalid_email(self):
        self.registration_data['email'] = 'invalid'

        response = self.client.post(
            '/api/registration/',
            self.registration_data,
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_registration_missing_field(self):
        self.registration_data.pop('fullname')

        response = self.client.post(
            '/api/registration/',
            self.registration_data,
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_login_success(self):
        response = self.client.post(
            '/api/login/',
            {
                'email': self.user.email,
                'password': self.password,
            },
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(
            response.data['token'],
            self.token.key,
        )
        self.assertEqual(
            response.data['user_id'],
            self.user.id,
        )

    def test_login_wrong_password(self):
        response = self.client.post(
            '/api/login/',
            {
                'email': self.user.email,
                'password': 'WrongPassword!',
            },
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_login_unknown_user(self):
        response = self.client.post(
            '/api/login/',
            {
                'email': 'unknown@example.com',
                'password': self.password,
            },
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_login_missing_password(self):
        response = self.client.post(
            '/api/login/',
            {'email': self.user.email},
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_email_check_success(self):
        self.authenticate()

        response = self.client.get(
            '/api/email-check/',
            {'email': self.user.email},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(
            response.data['id'],
            self.user.id,
        )
        self.assertEqual(
            response.data['email'],
            self.user.email,
        )

    def test_email_check_unknown_user(self):
        self.authenticate()

        response = self.client.get(
            '/api/email-check/',
            {'email': 'unknown@example.com'},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_email_check_invalid_email(self):
        self.authenticate()

        response = self.client.get(
            '/api/email-check/',
            {'email': 'invalid'},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_email_check_missing_email(self):
        self.authenticate()

        response = self.client.get('/api/email-check/')

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_email_check_unauthorized(self):
        response = self.client.get(
            '/api/email-check/',
            {'email': self.user.email},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
