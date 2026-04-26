import json

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import UserDetail


User = get_user_model()


class ApiTests(TestCase):
    def post_json(self, url, payload):
        return self.client.post(
            url,
            data=json.dumps(payload),
            content_type="application/json",
        )

    def delete_json(self, url):
        return self.client.delete(url, content_type="application/json")

    def test_user_can_register_and_password_is_hashed(self):
        response = self.post_json(
            reverse("register"),
            {
                "full_name": "Asha Juma",
                "email": "asha@example.com",
                "password": "strongpass123",
            },
        )

        self.assertEqual(response.status_code, 201)
        user = User.objects.get(email="asha@example.com")
        self.assertEqual(user.first_name, "Asha Juma")
        self.assertNotEqual(user.password, "strongpass123")
        self.assertTrue(user.check_password("strongpass123"))

    def test_duplicate_email_is_rejected(self):
        User.objects.create_user(
            username="asha@example.com",
            email="asha@example.com",
            password="strongpass123",
        )

        response = self.post_json(
            reverse("register"),
            {
                "full_name": "Asha Juma",
                "email": "asha@example.com",
                "password": "strongpass123",
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("email", response.json()["errors"])

    def test_authenticated_user_can_create_and_view_own_details(self):
        user = User.objects.create_user(
            username="asha@example.com",
            email="asha@example.com",
            password="strongpass123",
        )
        other_user = User.objects.create_user(
            username="other@example.com",
            email="other@example.com",
            password="strongpass123",
        )
        UserDetail.objects.create(
            user=other_user,
            title="Other title",
            description="Other description",
        )

        self.client.login(username=user.username, password="strongpass123")
        response = self.post_json(
            reverse("details"),
            {"title": "My title", "description": "My description"},
        )
        self.assertEqual(response.status_code, 201)

        response = self.client.get(reverse("details"))
        self.assertEqual(response.status_code, 200)
        details = response.json()["details"]
        self.assertEqual(len(details), 1)
        self.assertEqual(details[0]["title"], "My title")

    def test_unauthenticated_user_cannot_access_details(self):
        response = self.client.get(reverse("details"))

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()["error"], "Authentication required.")

    def test_authenticated_user_can_view_registered_users(self):
        user = User.objects.create_user(
            username="asha@example.com",
            email="asha@example.com",
            password="strongpass123",
            first_name="Asha Juma",
        )
        User.objects.create_user(
            username="zuwena@example.com",
            email="zuwena@example.com",
            password="strongpass123",
            first_name="Zuwena Ali",
        )

        self.client.login(username=user.username, password="strongpass123")
        response = self.client.get(reverse("users"))

        self.assertEqual(response.status_code, 200)
        users = response.json()["users"]
        self.assertEqual(len(users), 2)
        self.assertIn("date_joined", users[0])
        self.assertNotIn("password", users[0])

    def test_user_cannot_delete_another_users_detail(self):
        owner = User.objects.create_user(
            username="owner@example.com",
            email="owner@example.com",
            password="strongpass123",
        )
        other_user = User.objects.create_user(
            username="other@example.com",
            email="other@example.com",
            password="strongpass123",
        )
        detail = UserDetail.objects.create(
            user=owner,
            title="Private",
            description="Owner only",
        )

        self.client.login(username=other_user.username, password="strongpass123")
        response = self.delete_json(reverse("detail-delete", args=[detail.id]))

        self.assertEqual(response.status_code, 404)
        self.assertTrue(UserDetail.objects.filter(id=detail.id).exists())
