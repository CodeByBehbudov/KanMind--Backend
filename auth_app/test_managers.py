from django.contrib.auth import get_user_model
from django.test import TestCase


User = get_user_model()


class UserManagerTests(TestCase):
    """Test user and superuser creation."""

    def test_create_user_without_email(self):
        with self.assertRaisesMessage(
            ValueError, 'Email is required.'
        ):
            User.objects.create_user(email='')

    def test_create_superuser(self):
        user = User.objects.create_superuser(
            email='admin@example.com',
            fullname='Test Admin',
            password='ExampleTest2026!',
        )

        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)
        self.assertTrue(user.is_active)
        self.assertTrue(
            user.check_password('ExampleTest2026!')
        )

    def test_superuser_without_staff_permission(self):
        with self.assertRaisesMessage(
            ValueError, 'Superuser must have is_staff=True.'
        ):
            User.objects.create_superuser(
                email='admin@example.com',
                password='ExampleTest2026!',
                is_staff=False,
            )

    def test_superuser_without_superuser_permission(self):
        with self.assertRaisesMessage(
            ValueError,
            'Superuser must have is_superuser=True.',
        ):
            User.objects.create_superuser(
                email='admin@example.com',
                password='ExampleTest2026!',
                is_superuser=False,
            )
