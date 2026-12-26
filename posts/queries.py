"""Shared listing queries so views do not repeat them."""
from .models import Post


def live_posts():
    """Listings that are visible and still open."""
    return Post.objects.filter(is_active=True, status=Post.Status.ACTIVE).select_related('user', 'user__profile')


def mark_saved(posts, user):
    """Set `is_saved` on each post with a single query."""
    posts = list(posts)
    saved = set()
    if user.is_authenticated and posts:
        saved = set(user.saved_posts.filter(post__in=posts).values_list('post_id', flat=True))
    for post in posts:
        post.is_saved = post.pk in saved
    return posts
