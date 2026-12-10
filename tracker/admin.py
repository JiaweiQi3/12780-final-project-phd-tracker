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


class SchoolAdmin(admin.ModelAdmin):
    list_display = ["name", "abbr", "city", "state"]
    search_fields = ["name", "abbr", "city"]


class ProgramAdmin(admin.ModelAdmin):
    list_display = ["school", "department", "department_abbr", "degree", "deadline", "tier"]
    list_filter = ["tier", "school"]
    search_fields = ["department", "department_abbr", "degree"]
    inlines = [ApplicationInline, ContactInline]


class ApplicationAdmin(admin.ModelAdmin):
    list_display = ["program", "status", "submitted_on", "materials_done"]
    list_filter = ["status"]


class ContactAdmin(admin.ModelAdmin):
    list_display = ["professor", "program", "rank", "status", "sent_on", "reply_due"]
    list_filter = ["status", "program__school"]
    search_fields = ["professor"]


class ResearchAreaAdmin(admin.ModelAdmin):
    search_fields = ["name"]


admin.site.register(School, SchoolAdmin)
admin.site.register(Program, ProgramAdmin)
admin.site.register(Application, ApplicationAdmin)
admin.site.register(Contact, ContactAdmin)
admin.site.register(ResearchArea, ResearchAreaAdmin)
