"""Management command to populate realistic demonstration data for CampusFind."""

import io
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils import timezone
from PIL import Image, ImageDraw

from accounts.models import StudentProfile
from claims.models import Claim, ClaimStatus
from dashboard.models import ContactCategory, ContactMessage
from items.models import FoundItem, ItemCategory, ItemStatus, LostItem
from notifications.models import Notification, NotificationType

User = get_user_model()


def _make_sample_image(label: str, bg_color: tuple[int, int, int], filename: str) -> ContentFile:
    """Create a clean 640x420 PNG sample photo for demonstration listings."""
    img = Image.new("RGB", (640, 420), bg_color)
    draw = ImageDraw.Draw(img)
    draw.rectangle([36, 36, 604, 384], outline=(255, 255, 255), width=4)
    draw.text((64, 185), f"CampusFind Demo Photo", fill=(255, 255, 255))
    draw.text((64, 215), label, fill=(226, 232, 240))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return ContentFile(buf.getvalue(), name=filename)


class Command(BaseCommand):
    help = "Seed CampusFind with demo users, items, claims, and notifications."

    def handle(self, *args, **options):
        today = timezone.localdate()

        # 1. Create Demo Admin
        admin_user, created = User.objects.get_or_create(
            username="campus_admin",
            defaults={
                "email": "admin@campusfind.edu",
                "first_name": "Campus",
                "last_name": "Admin",
                "is_staff": True,
                "is_superuser": True,
            },
        )
        if created:
            admin_user.set_password("CampusAdmin@2026")
            admin_user.save()
        StudentProfile.objects.get_or_create(
            user=admin_user,
            defaults={
                "full_name": "Campus Security Admin",
                "college_id": "ADMIN-001",
                "department": "Campus Administration",
                "semester": 1,
                "phone_number": "+91 80000 11100",
            },
        )

        # 2. Create Demo Students
        demo_students = [
            ("aarav_cs", "aarav.sharma@campusfind.edu", "Aarav Sharma", "1CG24CS042", "Computer Science & Engineering", 5, "+91 98765 10001"),
            ("diya_ec", "diya.nair@campusfind.edu", "Diya Nair", "1CG24EC019", "Electronics & Communication", 4, "+91 98765 10002"),
            ("rohan_me", "rohan.verma@campusfind.edu", "Rohan Verma", "1CG23ME071", "Mechanical Engineering", 6, "+91 98765 10003"),
        ]
        users = {}
        for uname, email, full_name, cid, dept, sem, phone in demo_students:
            u, u_created = User.objects.get_or_create(
                username=uname,
                defaults={
                    "email": email,
                    "first_name": full_name.split()[0],
                    "last_name": full_name.split()[-1],
                },
            )
            if u_created:
                u.set_password("StudentPass@2026")
                u.save()
            StudentProfile.objects.get_or_create(
                user=u,
                defaults={
                    "full_name": full_name,
                    "college_id": cid,
                    "department": dept,
                    "semester": sem,
                    "phone_number": phone,
                },
            )
            users[uname] = u

        cats = {c.name: c for c in ItemCategory.objects.all()}

        # 3. Create Sample Lost Items
        lost_specs = [
            (
                "Apple AirPods Pro (2nd Gen)",
                "Electronics",
                "White charging case inside a navy silicone protective sleeve. Lost after Data Structures lecture.",
                "Computer Science Block",
                today - timedelta(days=1),
                users["aarav_cs"],
                ItemStatus.ACTIVE,
                (30, 58, 138),
                "airpods_lost.png",
            ),
            (
                "Casio FX-991EX Scientific Calculator",
                "Electronics",
                "Black ClassWiz calculator with a small blue label underneath the protective slide cover.",
                "Central Library",
                today - timedelta(days=2),
                users["diya_ec"],
                ItemStatus.ACTIVE,
                (15, 23, 42),
                "calc_lost.png",
            ),
            (
                "Hydro Flask Navy Water Bottle 32oz",
                "Water Bottles",
                "Matte navy insulated steel bottle with a black straw lid.",
                "Sports Complex",
                today - timedelta(days=4),
                users["rohan_me"],
                ItemStatus.RETURNED,
                (22, 101, 52),
                "bottle_lost.png",
            ),
            (
                "Canvas Laptop Backpack (Charcoal)",
                "Bags",
                "Medium gray backpack containing two spiral notebooks and a pen pouch.",
                "Student Cafeteria",
                today - timedelta(days=3),
                users["aarav_cs"],
                ItemStatus.ACTIVE,
                (51, 65, 85),
                "bag_lost.png",
            ),
        ]

        created_lost = []
        for name, cat_name, desc, loc, dt, rep, st, color, fname in lost_specs:
            item, item_created = LostItem.objects.get_or_create(
                item_name=name,
                reporter=rep,
                defaults={
                    "category": cats[cat_name],
                    "description": desc,
                    "last_seen_location": loc,
                    "date_lost": dt,
                    "status": st,
                },
            )
            if item_created:
                item.image.save(fname, _make_sample_image(name, color, fname), save=True)
            created_lost.append(item)

        # 4. Create Sample Found Items
        found_specs = [
            (
                "White Wireless Earbuds in Navy Sleeve",
                "Electronics",
                "Found near the front row charging outlets of Lecture Hall CS-204. Turned in safely.",
                "Computer Science Block",
                today - timedelta(days=1),
                "CS Department Front Desk",
                users["diya_ec"],
                ItemStatus.ACTIVE,
                (37, 99, 235),
                "earbuds_found.png",
            ),
            (
                "Student ID Card — Engineering Dept",
                "ID Cards",
                "Found on a study table near the reference section. Holder's name and ID verified on handover.",
                "Central Library",
                today - timedelta(days=2),
                "Central Library Security Desk",
                users["rohan_me"],
                ItemStatus.ACTIVE,
                (23, 37, 84),
                "idcard_found.png",
            ),
            (
                "Silver Keychain with Hostel & Bike Keys",
                "Keys",
                "Two brass keys and a blue tag attached to a stainless steel keyring.",
                "Parking Area",
                today - timedelta(days=3),
                "Main Gate Security Cabin",
                users["aarav_cs"],
                ItemStatus.ACTIVE,
                (180, 83, 9),
                "keys_found.png",
            ),
            (
                "Engineering Mechanics Textbook",
                "Books",
                "Hardcover textbook left on bench outside Auditorium Hall B.",
                "Auditorium",
                today - timedelta(days=5),
                "Student Union Room 104",
                users["diya_ec"],
                ItemStatus.RETURNED,
                (21, 128, 61),
                "book_found.png",
            ),
        ]

        created_found = []
        for name, cat_name, desc, loc, dt, handover, rep, st, color, fname in found_specs:
            item, item_created = FoundItem.objects.get_or_create(
                item_name=name,
                reporter=rep,
                defaults={
                    "category": cats[cat_name],
                    "description": desc,
                    "found_location": loc,
                    "date_found": dt,
                    "handover_location": handover,
                    "status": st,
                },
            )
            if item_created:
                item.image.save(fname, _make_sample_image(name, color, fname), save=True)
            created_found.append(item)

        # 5. Create Sample Pending Claim & Notifications
        if created_found:
            Claim.objects.get_or_create(
                claimant=users["aarav_cs"],
                found_item=created_found[0],
                defaults={
                    "claim_description": "I lost my AirPods Pro in Lecture Hall CS-204 right after the morning class.",
                    "proof_of_ownership": "Device pairs as 'Aarav AirPods' and has a tiny scratch near the USB-C port.",
                    "status": ClaimStatus.PENDING,
                },
            )

        Notification.objects.get_or_create(
            recipient=users["diya_ec"],
            title="New claim submitted for 'White Wireless Earbuds in Navy Sleeve'",
            defaults={
                "notification_type": NotificationType.NEW_CLAIM,
                "message": "Aarav S. · Computer Science & Engineering submitted ownership proof for review.",
                "link": created_found[0].get_absolute_url() if created_found else "",
            },
        )
        Notification.objects.get_or_create(
            recipient=users["aarav_cs"],
            title="Potential match found: White Wireless Earbuds in Navy Sleeve",
            defaults={
                "notification_type": NotificationType.ITEM_MATCH,
                "message": "A found Electronics item was reported near Computer Science Block.",
                "link": created_found[0].get_absolute_url() if created_found else "",
            },
        )

        ContactMessage.objects.get_or_create(
            email="student.help@campusfind.edu",
            subject="Library Lost & Found Desk Hours",
            defaults={
                "name": "Meera Kulkarni",
                "category": ContactCategory.GENERAL,
                "message": "Could you confirm whether the Student Union desk is open on Saturday mornings?",
            },
        )

        self.stdout.write(
            self.style.SUCCESS(
                "Demo data seeded! Logins:\n"
                "  Student: aarav.sharma@campusfind.edu / StudentPass@2026\n"
                "  Student: diya.nair@campusfind.edu / StudentPass@2026\n"
                "  Admin:   admin@campusfind.edu / CampusAdmin@2026"
            )
        )
