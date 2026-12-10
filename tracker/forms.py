from datetime import date

from django import forms

from .models import Application, Contact, Program


class ProgramForm(forms.ModelForm):
    class Meta:
        model = Program
        fields = ["school", "department", "department_abbr", "degree", "deadline", "tier", "fee"]
        widgets = {
            "deadline": forms.DateInput(attrs={"type": "date"}),
        }

    def clean_deadline(self):
        """A new program cannot have a deadline that is already in the past."""
        deadline = self.cleaned_data["deadline"]
        is_new_program = self.instance.pk is None
        if is_new_program and deadline < date.today():
            raise forms.ValidationError("The deadline cannot be before today.")
        return deadline


class ApplicationForm(forms.ModelForm):
    class Meta:
        model = Application
        fields = [
            "status",
            "submitted_on",
            "sop_done",
            "cv_done",
            "letters_done",
            "transcript_done",
            "notes",
        ]
        widgets = {
            "submitted_on": forms.DateInput(attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 3}),
        }


class ContactForm(forms.ModelForm):
    class Meta:
        model = Contact
        fields = [
            "program",
            "professor",
            "title",
            "rank",
            "research_areas",
            "status",
            "replied_on",
            "notes",
        ]
        widgets = {
            "research_areas": forms.CheckboxSelectMultiple(),
            "replied_on": forms.DateInput(attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 3}),
        }

    def clean(self):
        cleaned_data = super().clean()
        program = cleaned_data.get("program")
        rank = cleaned_data.get("rank")
        status = cleaned_data.get("status")

        # Two professors in the same program cannot share a rank.
        if program is not None and rank is not None:
            others = Contact.objects.filter(program=program, rank=rank)
            if self.instance.pk is not None:
                others = others.exclude(pk=self.instance.pk)
            if others.exists():
                self.add_error("rank", "Another professor in this program already has this rank.")

        # "Sent" can only be reached with the Approve and Send buttons,
        # so the approval rule cannot be skipped from this form.
        if status == "sent" and self.instance.sent_on is None:
            self.add_error("status", "Use the Approve and Send buttons on the professor list.")

        return cleaned_data
