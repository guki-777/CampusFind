from django.contrib import admin
from .models import StudentProfile


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ("full_name", "college_id", "department", "semester", "is_verified_student", "created_at")
    list_filter = ("department", "semester", "is_verified_student")
    search_fields = ("full_name", "college_id", "user__email", "user__username")
