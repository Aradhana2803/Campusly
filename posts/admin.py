from django.contrib import admin

from inbox.models import notify

from .models import Post, PostImage, Report, SavedPost


class PostImageInline(admin.TabularInline):
    model = PostImage
    extra = 0


@admin.action(description='Remove selected listings (moderation)')
def remove_listings(modeladmin, request, queryset):
    for post in queryset.filter(is_active=True).select_related('user'):
        post.is_active = False
        post.save(update_fields=['is_active', 'updated_at'])
        post.reports.update(resolved=True)
        notify(post.user, 'MODERATION', f'Your listing "{post.title}" was removed by a moderator.')


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    inlines = [PostImageInline]
    list_display = ['title', 'category', 'status', 'is_active', 'user', 'created_at']
    list_filter = ['category', 'status', 'is_active']
    search_fields = ['title', 'description', 'user__username']
    list_select_related = ['user']
    actions = [remove_listings]


@admin.action(description='Mark selected reports as resolved')
def resolve_reports(modeladmin, request, queryset):
    queryset.update(resolved=True)


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ['post', 'reason', 'user', 'resolved', 'created_at']
    list_filter = ['resolved', 'reason']
    list_select_related = ['post', 'user']
    actions = [resolve_reports]


admin.site.register(SavedPost)
