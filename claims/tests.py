from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import StudentProfile
from claims.models import Claim, ClaimStatus
from items.models import FoundItem, ItemCategory, ItemStatus
from notifications.models import Notification

User = get_user_model()


class ClaimVerificationTests(TestCase):
    def setUp(self):
        self.finder = User.objects.create_user(username="finder", email="finder@college.edu", password="Password@123")
        StudentProfile.objects.create(
            user=self.finder,
            full_name="Diya Nair",
            college_id="1CG24EC010",
            department="Electronics & Communication",
            semester=4,
            phone_number="+91 9000011111",
        )
        self.claimant = User.objects.create_user(username="claimant", email="claimant@college.edu", password="Password@123")
        StudentProfile.objects.create(
            user=self.claimant,
            full_name="Rohan Verma",
            college_id="1CG24ME011",
            department="Mechanical Engineering",
            semester=6,
            phone_number="+91 9000022222",
        )
        self.bystander = User.objects.create_user(username="bystander", email="bystander@college.edu", password="Password@123")
        StudentProfile.objects.create(
            user=self.bystander,
            full_name="Sneha Rao",
            college_id="1CG24CS012",
            department="Computer Science & Engineering",
            semester=2,
            phone_number="+91 9000033333",
        )
        self.found_item = FoundItem.objects.create(
            reporter=self.finder,
            item_name="Blue Leather Wallet",
            category=ItemCategory.objects.get(name="Accessories"),
            description="Found near auditorium lobby",
            found_location="Auditorium",
            date_found=timezone.localdate(),
        )

    def test_claim_submission_does_not_auto_return_and_only_owner_can_approve(self):
        # Owner cannot claim their own report
        self.client.force_login(self.finder)
        self_claim = self.client.post(
            reverse("claims:submit_claim", args=["found", self.found_item.pk]),
            {
                "claim_description": "Testing self claim prevention here.",
                "proof_of_ownership": "Testing proof validation.",
            },
        )
        self.assertRedirects(self_claim, self.found_item.get_absolute_url())
        self.assertEqual(Claim.objects.count(), 0)

        # Claimant submits valid claim
        self.client.force_login(self.claimant)
        resp = self.client.post(
            reverse("claims:submit_claim", args=["found", self.found_item.pk]),
            {
                "claim_description": "I dropped my wallet outside the auditorium after the seminar.",
                "proof_of_ownership": "Contains a metro card and a sticky note inside the coin pocket.",
            },
        )
        self.assertRedirects(resp, reverse("claims:my_claims"))
        claim = Claim.objects.get(claimant=self.claimant, found_item=self.found_item)
        self.assertEqual(claim.status, ClaimStatus.PENDING)

        # Item must NOT be marked returned/claimed on submission
        self.found_item.refresh_from_db()
        self.assertEqual(self.found_item.status, ItemStatus.ACTIVE)

        # Finder receives notification
        self.assertTrue(Notification.objects.filter(recipient=self.finder).exists())

        # Bystander CANNOT approve or reject claim
        self.client.force_login(self.bystander)
        forbid = self.client.post(reverse("claims:review_claim", args=[claim.pk]), {"decision": "approve"})
        self.assertEqual(forbid.status_code, 403)

        # Bystander CANNOT see sensitive proof of ownership on item detail
        detail_bystander = self.client.get(self.found_item.get_absolute_url())
        self.assertNotContains(detail_bystander, "metro card")

        # Finder approves claim
        self.client.force_login(self.finder)
        approve_resp = self.client.post(
            reverse("claims:review_claim", args=[claim.pk]),
            {"decision": "approve", "decision_notes": "Verified! Meet at Room 104."},
        )
        self.assertRedirects(approve_resp, self.found_item.get_absolute_url())
        claim.refresh_from_db()
        self.found_item.refresh_from_db()
        self.assertEqual(claim.status, ClaimStatus.APPROVED)
        self.assertEqual(self.found_item.status, ItemStatus.CLAIMED)

        # Approved claimant receives notification and sees handover contact details
        self.assertTrue(Notification.objects.filter(recipient=self.claimant, title__icontains="approved").exists())
        self.client.force_login(self.claimant)
        detail_claimant = self.client.get(self.found_item.get_absolute_url())
        self.assertContains(detail_claimant, "finder@college.edu")

        # Finder marks item as returned
        self.client.force_login(self.finder)
        ret_resp = self.client.post(reverse("items:mark_returned", args=["found", self.found_item.pk]))
        self.assertRedirects(ret_resp, self.found_item.get_absolute_url())
        self.found_item.refresh_from_db()
        self.assertEqual(self.found_item.status, ItemStatus.RETURNED)
