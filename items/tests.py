import io
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from accounts.models import StudentProfile
from items.models import FoundItem, ItemCategory, ItemStatus, LostItem
from notifications.models import Notification

User = get_user_model()


def _create_test_png(name="photo.png"):
    buf = io.BytesIO()
    Image.new("RGB", (60, 60), (37, 99, 235)).save(buf, format="PNG")
    return SimpleUploadedFile(name, buf.getvalue(), content_type="image/png")


class ItemsWorkflowTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="owner1", email="owner1@college.edu", password="Password@123")
        StudentProfile.objects.create(
            user=self.owner,
            full_name="Aarav Sharma",
            college_id="1CG24CS001",
            department="Computer Science & Engineering",
            semester=4,
            phone_number="+91 9876500001",
        )
        self.other = User.objects.create_user(username="other1", email="other1@college.edu", password="Password@123")
        StudentProfile.objects.create(
            user=self.other,
            full_name="Diya Nair",
            college_id="1CG24EC002",
            department="Electronics & Communication",
            semester=4,
            phone_number="+91 9876500002",
        )
        self.electronics = ItemCategory.objects.get(name="Electronics")
        self.books = ItemCategory.objects.get(name="Books")

    def test_report_lost_and_found_with_image_and_smart_match_notification(self):
        self.client.force_login(self.owner)
        lost_resp = self.client.post(
            reverse("items:report_lost"),
            {
                "item_name": "Sony WH-1000XM5 Headphones",
                "category": self.electronics.pk,
                "description": "Matte black wireless headphones in gray carrying case.",
                "last_seen_location": "Central Library",
                "date_lost": timezone.localdate().isoformat(),
                "image": _create_test_png("headphones.png"),
            },
        )
        self.assertEqual(lost_resp.status_code, 302)
        lost_item = LostItem.objects.get(item_name="Sony WH-1000XM5 Headphones")
        self.assertTrue(bool(lost_item.image))

        # Public privacy check: phone number, email, and college ID must NOT appear on public item detail
        self.client.logout()
        detail_resp = self.client.get(lost_item.get_absolute_url())
        self.assertEqual(detail_resp.status_code, 200)
        self.assertContains(detail_resp, "Aarav S.")
        self.assertNotContains(detail_resp, "+91 9876500001")
        self.assertNotContains(detail_resp, "owner1@college.edu")
        self.assertNotContains(detail_resp, "1CG24CS001")

        # Another student reports a matching Found item -> triggers notification to lost item owner
        self.client.force_login(self.other)
        found_resp = self.client.post(
            reverse("items:report_found"),
            {
                "item_name": "Black Sony Headphones",
                "category": self.electronics.pk,
                "description": "Found black Sony headphones in a gray case near study desks.",
                "found_location": "Central Library",
                "date_found": timezone.localdate().isoformat(),
                "image": _create_test_png("found_hp.png"),
            },
        )
        self.assertEqual(found_resp.status_code, 302)
        self.assertTrue(
            Notification.objects.filter(recipient=self.owner, title__icontains="Sony").exists()
        )

    def test_invalid_non_image_upload_rejected(self):
        self.client.force_login(self.owner)
        fake_img = SimpleUploadedFile("exploit.png", b"not-an-image-bytes", content_type="image/png")
        resp = self.client.post(
            reverse("items:report_lost"),
            {
                "item_name": "Test Item",
                "category": self.electronics.pk,
                "description": "Testing invalid upload validation",
                "last_seen_location": "Cafeteria",
                "date_lost": timezone.localdate().isoformat(),
                "image": fake_img,
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(LostItem.objects.filter(item_name="Test Item").exists())

    def test_owner_permissions_for_edit_and_delete(self):
        item = LostItem.objects.create(
            reporter=self.owner,
            item_name="Calculus Textbook",
            category=self.books,
            description="Blue cover calculus book",
            last_seen_location="Academic Block",
            date_lost=timezone.localdate() - timedelta(days=1),
        )
        # Non-owner cannot edit or delete
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(reverse("items:edit_lost", args=[item.pk])).status_code, 403)
        self.assertEqual(
            self.client.post(reverse("items:delete_item", args=["lost", item.pk])).status_code,
            403,
        )

        # Owner can edit and delete
        self.client.force_login(self.owner)
        edit_resp = self.client.post(
            reverse("items:edit_lost", args=[item.pk]),
            {
                "item_name": "Calculus Textbook (3rd Ed)",
                "category": self.books.pk,
                "description": "Blue cover calculus book updated",
                "last_seen_location": "Library",
                "date_lost": (timezone.localdate() - timedelta(days=1)).isoformat(),
            },
        )
        self.assertRedirects(edit_resp, item.get_absolute_url())
        item.refresh_from_db()
        self.assertEqual(item.item_name, "Calculus Textbook (3rd Ed)")

    def test_search_filtering_and_api_endpoints(self):
        LostItem.objects.create(
            reporter=self.owner,
            item_name="Silver Keychain",
            category=ItemCategory.objects.get(name="Keys"),
            description="Hostel keys",
            last_seen_location="Parking Area",
            date_lost=timezone.localdate(),
        )
        LostItem.objects.create(
            reporter=self.owner,
            item_name="MacBook Pro Charger",
            category=self.electronics,
            description="USB-C adapter",
            last_seen_location="Central Library",
            date_lost=timezone.localdate() - timedelta(days=5),
        )

        resp = self.client.get(reverse("items:lost_list"), {"q": "MacBook", "category": self.electronics.slug})
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "MacBook Pro Charger")
        self.assertNotContains(resp, "Silver Keychain")

        # DRF API checks
        api_lost = self.client.get("/api/lost/?q=MacBook")
        self.assertEqual(api_lost.status_code, 200)
        self.assertEqual(api_lost.json()["count"], 1)
        self.assertEqual(self.client.get("/api/stats/").status_code, 200)
