from django.contrib import admin

from .models import Application, Contact, Program, ResearchArea, School


class ContactInline(admin.TabularInline):
    """Lets me edit a program's contacts on the program page."""

    model = Contact
    extra = 0
    fields = ["professor", "title", "rank", "status"]


class ApplicationInline(admin.StackedInline):
    """Lets me edit a program's application on the program page."""

    model = Application
    can_delete = False


class SchoolAdmin(admin.ModelAdmin):
    list_display = ["name", "abbr", "city", "state"]
    search_fields = ["name", "abbr", "city"]


class ProgramAdmin(admin.ModelAdmin):
    list_display = ["school", "department", "department_abbr", "degree", "deadline", "tier"]
    list_filter = ["tier", "school"]
    search_fields = ["department", "department_abbr", "degree"]
    inlines = [ApplicationInline, ContactInline]

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        # Django skips the application form when it was left unchanged,
        # so make sure every program still ends up with an application.
        Application.objects.get_or_create(program=form.instance)


class ApplicationAdmin(admin.ModelAdmin):
    list_display = ["program", "status", "submitted_on", "materials_done"]
    list_filter = ["status"]


class ContactAdmin(admin.ModelAdmin):
    list_display = ["professor", "program", "rank", "status", "sent_on", "reply_due"]
    list_filter = ["status", "program__school"]
    search_fields = ["professor"]
    # Always 14 days after the send date, see Contact.clean().
    readonly_fields = ["reply_due"]


class ResearchAreaAdmin(admin.ModelAdmin):
    search_fields = ["name"]


admin.site.register(School, SchoolAdmin)
admin.site.register(Program, ProgramAdmin)
admin.site.register(Application, ApplicationAdmin)
admin.site.register(Contact, ContactAdmin)
admin.site.register(ResearchArea, ResearchAreaAdmin)
