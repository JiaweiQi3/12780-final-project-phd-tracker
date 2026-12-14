from datetime import date, timedelta

from django.core.exceptions import ValidationError
from django.db import models


class School(models.Model):
    """A university. One school has many programs."""

    name = models.CharField(max_length=200)
    abbr = models.CharField(max_length=20)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=2)
    lat = models.FloatField()
    lon = models.FloatField()
    website = models.URLField(blank=True)

    def __str__(self):
        return self.name


class Program(models.Model):
    """A PhD program at a school. These are facts about the program itself."""

    TIER_CHOICES = [
        ("reach", "Reach"),
        ("match", "Match"),
        ("safety", "Safety"),
    ]

    # Many programs belong to one school (many-to-one).
    school = models.ForeignKey(School, on_delete=models.CASCADE)
    department = models.CharField(max_length=200)
    department_abbr = models.CharField(
        max_length=20, help_text="Short name of the department, for example ECE"
    )
    degree = models.CharField(max_length=200)
    deadline = models.DateField()
    tier = models.CharField(max_length=10, choices=TIER_CHOICES, default="match")
    fee = models.PositiveIntegerField(default=0, help_text="Application fee in US dollars")

    def __str__(self):
        return self.school.abbr + " - " + self.department

    def days_left(self):
        """Number of days from today until the deadline. Negative if it has passed."""
        difference = self.deadline - date.today()
        return difference.days

    def urgency(self):
        """A word for how close the deadline is. The pages use it to pick a colour."""
        days = self.days_left()
        if days < 0:
            return "past"
        if days <= 7:
            return "urgent"
        if days <= 14:
            return "soon"
        return "later"


class Application(models.Model):
    """My own progress on one program. Each program has at most one application."""

    STATUS_CHOICES = [
        ("researching", "Researching"),
        ("applying", "Applying"),
        ("submitted", "Submitted"),
        ("admitted", "Admitted"),
        ("rejected", "Rejected"),
    ]

    # One application belongs to exactly one program (one-to-one).
    program = models.OneToOneField(Program, on_delete=models.CASCADE)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="researching")
    submitted_on = models.DateField(null=True, blank=True)
    sop_done = models.BooleanField("Statement of purpose done", default=False)
    cv_done = models.BooleanField("CV done", default=False)
    letters_done = models.BooleanField("Recommendation letters done", default=False)
    transcript_done = models.BooleanField("Transcript done", default=False)
    notes = models.TextField(blank=True)

    def __str__(self):
        return "Application to " + str(self.program)

    def materials_done(self):
        """How many of the four required materials are finished."""
        count = 0
        if self.sop_done:
            count = count + 1
        if self.cv_done:
            count = count + 1
        if self.letters_done:
            count = count + 1
        if self.transcript_done:
            count = count + 1
        return count

    def was_submitted(self):
        """True once the application has been sent in, also after a decision."""
        return self.status in ["submitted", "admitted", "rejected"]

    def materials_percent(self):
        """Materials finished as a percentage. The progress bar uses it."""
        return self.materials_done() * 25

    def missing_materials(self):
        """Names of the materials that are not finished yet."""
        missing = []
        if not self.sop_done:
            missing.append("Statement of purpose")
        if not self.cv_done:
            missing.append("CV")
        if not self.letters_done:
            missing.append("Recommendation letters")
        if not self.transcript_done:
            missing.append("Transcript")
        return missing


class ResearchArea(models.Model):
    """A research topic, for example "Power systems"."""

    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name


class Contact(models.Model):
    """A professor in a program that I may email."""

    STATUS_CHOICES = [
        ("queued", "Queued"),
        ("drafted", "Drafted"),
        ("sent", "Sent"),
        ("replied_yes", "Replied yes"),
        ("replied_no", "Replied no"),
        ("timed_out", "Timed out"),
    ]

    # How many days I wait for a reply after sending an email.
    REPLY_WINDOW_DAYS = 14

    # Many contacts belong to one program (many-to-one).
    program = models.ForeignKey(Program, on_delete=models.CASCADE)
    professor = models.CharField(max_length=200)
    title = models.CharField(max_length=100, blank=True)
    rank = models.PositiveIntegerField(default=1, help_text="1 is the first person to contact")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="queued")
    approved_on = models.DateField(null=True, blank=True)
    sent_on = models.DateField(null=True, blank=True)
    reply_due = models.DateField(null=True, blank=True)
    replied_on = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)

    # A contact can have many research areas, and an area can have many contacts
    # (many-to-many). Django creates the join table for us.
    research_areas = models.ManyToManyField(ResearchArea, blank=True)

    def __str__(self):
        return self.professor

    def clean(self):
        """Keep the status in step with the approval and send dates.

        The web forms and the admin both run this check, so neither of them
        can skip the Approve and Send steps.
        """
        approved = self.approved_on is not None
        sent = self.sent_on is not None
        not_sent_yet = self.status in ["queued", "drafted"]

        if self.status == "queued" and approved:
            raise ValidationError("This email is already approved, so it cannot go back to Queued.")
        if self.status != "queued" and not approved:
            raise ValidationError("Approve the email first.")
        if not_sent_yet and sent:
            raise ValidationError("This email is already marked as sent.")
        if not not_sent_yet and not sent:
            raise ValidationError("Mark the email as sent first.")

        if self.replied_on is not None:
            if not sent:
                raise ValidationError("A reply date needs a send date.")
            if self.replied_on < self.sent_on:
                raise ValidationError("The reply date cannot be before the send date.")

        if sent:
            self.reply_due = self.sent_on + timedelta(days=self.REPLY_WINDOW_DAYS)
            if self.status == "timed_out" and date.today() <= self.reply_due:
                raise ValidationError("The 14-day reply window has not ended yet.")

    def approve(self):
        """Record that the email to this professor was approved today."""
        if self.approved_on is not None:
            raise ValueError("This email is already approved.")
        self.approved_on = date.today()
        self.status = "drafted"
        self.save()

    def send(self):
        """Mark the email as sent. It must be approved first."""
        if self.approved_on is None:
            raise ValueError("This email has not been approved yet.")
        if self.sent_on is not None:
            raise ValueError("This email is already marked as sent.")
        self.sent_on = date.today()
        self.reply_due = self.sent_on + timedelta(days=self.REPLY_WINDOW_DAYS)
        self.status = "sent"
        self.save()

    def is_overdue(self):
        """True if the email was sent and the reply window has ended."""
        if self.status != "sent":
            return False
        if self.reply_due is None:
            return False
        return date.today() > self.reply_due

    def days_until_reply_due(self):
        """Days left in the reply window, or None if no email was sent."""
        if self.reply_due is None:
            return None
        difference = self.reply_due - date.today()
        return difference.days
