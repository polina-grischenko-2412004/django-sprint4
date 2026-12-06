"""Register the blog's models in Django administration."""

from django.contrib import admin

from .models import Category, Comment, Location, Post


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    """Manage posts and their publication statuses."""

    list_display = ('title', 'author', 'pub_date', 'is_published', 'category')
    list_filter = ('is_published', 'category', 'location')
    search_fields = ('title', 'text')


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    """Manage categories, including their URL slugs."""

    list_display = ('title', 'slug', 'is_published')
    prepopulated_fields = {'slug': ('title',)}


@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    """Manage publication locations."""

    list_display = ('name', 'is_published')


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    """List comments in the administration interface."""

    list_display = ('author', 'post', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('text',)
