from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import StudentProfile
from dashboard.models import ContactMessage, InappropriateReport
from items.models import ItemCategory, ItemStatus, LostItem
from notifications.models import Notification

User = get_user_model()


class DashboardAndAdminTests(TestCase):
    def setUp(self):
        self.student = User.objects.create_user(username="stud1", email="stud1@college.edu", password="Password@123")
        StudentProfile.objects.create(
            user=self.student,
            full_name="Student One",
            college_id="1CG24CS055",
            department="Computer Science & Engineering",
            semester=3,
            phone_number="+91 9111122222",
        )
        self.admin = User.objects.create_user(
            username="admin1",
            email="admin1@college.edu",
            password="Password@123",
            is_staff=True,
            is_superuser=True,
        )

    def test_landing_contact_and_notifications_pages(self):
        self.assertEqual(self.client.get(reverse("dashboard:landing")).status_code, 200)

        contact_resp = self.client.post(
            reverse("dashboard:contact"),
            {
                "name": "Student One",
                "email": "stud1@college.edu",
                "category": "GENERAL",
                "subject": "Question about desk hours",
                "message": "When is the campus lost and found desk open on Fridays?",
            },
        )
        self.assertRedirects(contact_resp, reverse("dashboard:contact"))
        self.assertEqual(ContactMessage.objects.count(), 1)

        # Notifications read/unread
        notif = Notification.objects.create(
            recipient=self.student,
            title="Test Alert",
            message="Test message body",
        )
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(reverse("dashboard:user_dashboard")).status_code, 200)
        self.assertEqual(self.client.get(reverse("notifications:list")).status_code, 200)

        self.client.post(reverse("notifications:mark_all_read"))
        notif.refresh_from_db()
        self.assertTrue(notif.is_read)

    def test_admin_dashboard_permissions_moderation_and_categories(self):
        lost = LostItem.objects.create(
            reporter=self.student,
            item_name="Suspicious Post",
            category=ItemCategory.objects.get(name="Other"),
            description="Spam text",
            last_seen_location="Block B",
            date_lost=timezone.localdate(),
        )

        # Student cannot access admin dashboard
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(reverse("dashboard:admin_dashboard")).status_code, 403)

        # Student can flag listing
        self.client.post(
            reverse("dashboard:flag_listing", args=["lost", lost.pk]),
            {"reason": "SPAM", "details": "Duplicate spam listing"},
        )
        self.assertEqual(InappropriateReport.objects.count(), 1)

        # Admin can access admin dashboard, moderate items, and add categories
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse("dashboard:admin_dashboard")).status_code, 200)

        self.client.post(
            reverse("dashboard:admin_moderate_item", args=["lost", lost.pk]),
            {"action": "remove"},
        )
        lost.refresh_from_db()
        self.assertEqual(lost.status, ItemStatus.REMOVED)
        self.assertFalse(lost.is_approved)

        self.client.post(
            reverse("dashboard:admin_manage_category"),
            {
                "action": "create",
                "name": "Sports Gear",
                "icon": "trophy",
                "description": "Rackets, balls, and gym gear",
                "is_active": "on",
            },
        )
        self.assertTrue(ItemCategory.objects.filter(name="Sports Gear").exists())

    def test_all_pages_and_admin_tabs_render_200(self):
        lost = LostItem.objects.create(
            reporter=self.student,
            item_name="Demo Backpack",
            category=ItemCategory.objects.get(name="Bags"),
            description="Navy backpack",
            last_seen_location="Central Library",
            date_lost=timezone.localdate(),
        )
        # Public pages
        for url in [
            reverse("dashboard:landing"),
            reverse("accounts:login"),
            reverse("accounts:register"),
            reverse("accounts:password_reset"),
            reverse("items:lost_list"),
            reverse("items:found_list"),
            lost.get_absolute_url(),
            reverse("dashboard:contact"),
        ]:
            self.assertEqual(self.client.get(url).status_code, 200, f"Failed on {url}")

        # Authenticated student pages
        self.client.force_login(self.student)
        for url in [
            reverse("dashboard:user_dashboard"),
            reverse("items:report_lost"),
            reverse("items:report_found"),
            reverse("items:edit_lost", args=[lost.pk]),
            reverse("items:my_reports"),
            reverse("claims:my_claims"),
            reverse("notifications:list"),
            reverse("accounts:profile"),
            reverse("accounts:password_change"),
        ]:
            self.assertEqual(self.client.get(url).status_code, 200, f"Failed on {url}")

        # Admin tabs + Django admin
        self.client.force_login(self.admin)
        for tab in ["reports", "claims", "flags", "users", "categories", "messages"]:
            url = f"{reverse('dashboard:admin_dashboard')}?tab={tab}"
            self.assertEqual(self.client.get(url).status_code, 200, f"Failed on {url}")
        self.assertEqual(self.client.get("/admin/").status_code, 200)
