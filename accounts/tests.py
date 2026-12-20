from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import StudentProfile

User = get_user_model()


class AccountsFlowTests(TestCase):
    def test_student_registration_login_and_profile_update(self):
        resp = self.client.post(
            reverse("accounts:register"),
            {
                "full_name": "Priya Nair",
                "email": "priya.nair@college.edu",
                "college_id": "1cg24cs100",
                "department": "Computer Science & Engineering",
                "semester": "5",
                "phone_number": "+91 98765 43210",
                "password1": "CampusSecure#2026",
                "password2": "CampusSecure#2026",
            },
        )
        self.assertRedirects(resp, reverse("dashboard:user_dashboard"))
        user = User.objects.get(email="priya.nair@college.edu")
        self.assertTrue(StudentProfile.objects.filter(user=user, college_id="1CG24CS100").exists())
        # Ensure password is hashed, not plaintext
        self.assertNotEqual(user.password, "CampusSecure#2026")
        self.assertTrue(user.check_password("CampusSecure#2026"))

        # Logout via POST
        logout_resp = self.client.post(reverse("accounts:logout"))
        self.assertRedirects(logout_resp, reverse("dashboard:landing"))

        # Login with student email
        login_resp = self.client.post(
            reverse("accounts:login"),
            {
                "identifier": "priya.nair@college.edu",
                "password": "CampusSecure#2026",
                "remember_me": "on",
            },
        )
        self.assertRedirects(login_resp, reverse("dashboard:user_dashboard"))

        # Update profile
        prof_resp = self.client.post(
            reverse("accounts:profile"),
            {
                "full_name": "Priya K Nair",
                "department": "Information Science & Engineering",
                "semester": "6",
                "phone_number": "+91 99999 00000",
                "bio": "Available near CS Block",
            },
        )
        self.assertRedirects(prof_resp, reverse("accounts:profile"))
        user.profile.refresh_from_db()
        self.assertEqual(user.profile.full_name, "Priya K Nair")
        self.assertEqual(user.profile.semester, 6)

    @override_settings(ALLOWED_COLLEGE_EMAIL_DOMAINS=["college.edu"])
    def test_configurable_college_email_domain_validation(self):
        resp = self.client.post(
            reverse("accounts:register"),
            {
                "full_name": "Test User",
                "email": "test@gmail.com",
                "college_id": "1CG24CS999",
                "department": "Computer Science & Engineering",
                "semester": "3",
                "phone_number": "9876543210",
                "password1": "CampusSecure#2026",
                "password2": "CampusSecure#2026",
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "@college.edu")
        self.assertFalse(User.objects.filter(email="test@gmail.com").exists())

    def test_protected_pages_require_authentication(self):
        for route in [
            reverse("dashboard:user_dashboard"),
            reverse("items:report_lost"),
            reverse("items:report_found"),
            reverse("items:my_reports"),
            reverse("claims:my_claims"),
            reverse("notifications:list"),
            reverse("accounts:profile"),
        ]:
            r = self.client.get(route)
            self.assertEqual(r.status_code, 302)
            self.assertIn(reverse("accounts:login"), r.url)
