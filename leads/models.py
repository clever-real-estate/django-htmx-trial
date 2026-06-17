from django.conf import settings
from django.db import models


class LeadStatus(models.TextChoices):
    NEEDS_REVIEW = "needs_review", "Needs review"
    DUPLICATE = "duplicate", "Duplicate"
    QUALIFIED = "qualified", "Qualified"
    REJECTED = "rejected", "Rejected"


class DuplicateSignal(models.TextChoices):
    EMAIL = "email", "Email"
    PHONE = "phone", "Phone"
    NAME_POSTAL = "name_postal", "Name + Postal"


class RawLead(models.Model):
    external_id = models.CharField(max_length=128, unique=True)
    first_name = models.TextField(blank=True)
    last_name = models.TextField(blank=True)
    email = models.TextField(blank=True)
    phone = models.TextField(blank=True)
    postal_code = models.TextField(blank=True)
    market = models.TextField(blank=True)
    source = models.TextField(blank=True)
    submitted_at = models.TextField(blank=True)
    budget_min = models.TextField(blank=True)
    budget_max = models.TextField(blank=True)
    notes = models.TextField(blank=True)
    raw_payload = models.JSONField(default=dict)
    imported_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-imported_at"]

    def __str__(self) -> str:
        return f"RawLead({self.external_id})"


class Lead(models.Model):
    raw = models.OneToOneField(
        RawLead, on_delete=models.CASCADE, related_name="lead"
    )

    normalized_first_name = models.CharField(max_length=100, blank=True)
    normalized_last_name = models.CharField(max_length=100, blank=True)
    normalized_email = models.CharField(max_length=254, blank=True)
    normalized_phone = models.CharField(max_length=20, blank=True)
    normalized_postal = models.CharField(max_length=20, blank=True)

    market = models.CharField(max_length=100, blank=True)
    source = models.CharField(max_length=100, blank=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    budget_min = models.IntegerField(null=True, blank=True)
    budget_max = models.IntegerField(null=True, blank=True)

    status = models.CharField(
        max_length=32,
        choices=LeadStatus.choices,
        default=LeadStatus.NEEDS_REVIEW,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-submitted_at", "-created_at"]
        indexes = [
            models.Index(fields=["normalized_email"], name="lead_norm_email_idx"),
            models.Index(fields=["normalized_phone"], name="lead_norm_phone_idx"),
            models.Index(
                fields=["normalized_last_name", "normalized_first_name", "normalized_postal"],
                name="lead_name_postal_idx",
            ),
            models.Index(fields=["status", "submitted_at"], name="lead_status_subm_idx"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=LeadStatus.values),
                name="lead_status_valid",
            ),
        ]

    def __str__(self) -> str:
        return f"Lead({self.raw.external_id}, {self.status})"


class StatusChange(models.Model):
    lead = models.ForeignKey(
        Lead, on_delete=models.CASCADE, related_name="status_changes"
    )
    from_status = models.CharField(max_length=32, choices=LeadStatus.choices, blank=True)
    to_status = models.CharField(max_length=32, choices=LeadStatus.choices)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="lead_status_changes",
    )
    changed_at = models.DateTimeField(auto_now_add=True)
    note = models.TextField(blank=True)

    class Meta:
        ordering = ["-changed_at"]
        indexes = [
            models.Index(fields=["lead", "-changed_at"], name="status_lead_recent_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.lead_id}: {self.from_status} -> {self.to_status}"


class DuplicateMatch(models.Model):
    lead_a = models.ForeignKey(
        Lead, on_delete=models.CASCADE, related_name="duplicate_edges_a"
    )
    lead_b = models.ForeignKey(
        Lead, on_delete=models.CASCADE, related_name="duplicate_edges_b"
    )
    signal = models.CharField(max_length=32, choices=DuplicateSignal.choices)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(lead_a__lt=models.F("lead_b")),
                name="duplicate_match_ordered",
            ),
            models.UniqueConstraint(
                fields=["lead_a", "lead_b", "signal"],
                name="duplicate_match_unique_edge",
            ),
        ]
        indexes = [
            models.Index(fields=["lead_a", "signal"], name="dup_lead_a_signal_idx"),
            models.Index(fields=["lead_b", "signal"], name="dup_lead_b_signal_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.lead_a_id} ~ {self.lead_b_id} [{self.signal}]"
