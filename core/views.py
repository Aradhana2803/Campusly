from datetime import timedelta

from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.models import User
from django.db.models import Count
from django.shortcuts import render
from django.utils import timezone

from accounts.models import Profile
from inbox.models import Message
from posts.models import Post, Report
from posts.queries import live_posts, mark_saved


def home(request):
    """Landing page for visitors, personal dashboard for signed-in students."""
    if request.user.is_authenticated:
        return dashboard(request)
    live = live_posts()
    return render(request, 'core/home.html', {
        'market': live.filter(category='BUY_SELL')[:4],
        'housing': live.filter(category__in=Post.HOUSING)[:3],
        'latest': live[:3],
    })


def dashboard(request):
    user = request.user
    profile, _ = Profile.objects.get_or_create(user=user)
    percent, missing = profile.completion()
    live = live_posts()
    others = live.exclude(user=user)

    # Recommended: categories the student has saved or posted in, else their area.
    liked = set(user.saved_posts.values_list('post__category', flat=True))
    liked |= set(user.posts.values_list('category', flat=True))
    recommended = others.filter(category__in=liked) if liked else others.none()
    if not liked and profile.location:
        recommended = others.filter(location__icontains=profile.location)
    recommended = recommended.exclude(saves__user=user)

    context = {
        'profile': profile,
        'percent': percent,
        'missing': missing,
        'recent': mark_saved(others[:8], user),
        'recommended': mark_saved(recommended[:4], user),
        'housing': mark_saved(others.filter(category__in=Post.HOUSING)[:4], user),
        'events': live.filter(category='EVENT', event_date__gte=timezone.localdate()).order_by('event_date')[:4],
        'mine': user.posts.filter(is_active=True)[:4],
        'notes': user.notifications.all()[:5],
        'item_types': Post.ItemType.choices,
    }
    return render(request, 'core/dashboard.html', context)


def about(request):
    """About page view"""
    return render(request, 'core/about.html')


@staff_member_required
def overview(request):
    """Moderation and activity numbers for staff, straight from the database."""
    week = timezone.now() - timedelta(days=7)
    live = Post.objects.filter(is_active=True)
    labels = dict(Post.CategoryChoices.choices)
    by_category = [
        (labels.get(row['category'], row['category']), row['n'])
        for row in live.values('category').annotate(n=Count('id')).order_by('-n')
    ]
    open_reports = Report.objects.filter(resolved=False, post__is_active=True)
    stats = [
        ('Total users', User.objects.count()),
        ('Open listings', live.filter(status='ACTIVE').count()),
        ('Reported listings', Report.objects.values('post').distinct().count()),
        ('Pending moderation', open_reports.values('post').distinct().count()),
        ('New users, 7 days', User.objects.filter(date_joined__gte=week).count()),
        ('New listings, 7 days', Post.objects.filter(created_at__gte=week).count()),
        ('Messages, 7 days', Message.objects.filter(created_at__gte=week).count()),
    ]
    return render(request, 'core/overview.html', {
        'stats': stats,
        'by_category': by_category,
        'queue': open_reports.select_related('post', 'user')[:20],
    })


def manifest(request):
    return render(request, 'manifest.webmanifest', content_type='application/manifest+json')
