from django.db import models
from django.db.models import Q


class OpenIssue(models.Model):
    """Something the officers were told about once: a silent node (DR-04), or an alert that is
    higher than its lake. It is closed when it is over; the next time is a new issue and a new
    notification."""

    class Kind(models.TextChoices):
        NODE = "node", "Silent node"
        ALERT = "alert", "Alert higher than its lake"

    kind = models.CharField(max_length=10, choices=Kind.choices)
    code = models.CharField(max_length=20)
    since = models.DateTimeField()
    ended_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-since"]
        constraints = [
            models.UniqueConstraint(
                fields=["kind", "code"], condition=Q(ended_at=None), name="one_open_issue_per_code"
            ),
        ]

    def __str__(self):
        return f"{self.get_kind_display()} {self.code}"
