from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.views import View
from django.contrib import messages
from django.db import IntegrityError, models, transaction
from django.core.paginator import Paginator
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.views.decorators.http import require_POST
from django.utils.http import url_has_allowed_host_and_scheme
from decimal import Decimal, InvalidOperation
from core.ratelimit import too_many
from inbox.models import notify
from django.urls import reverse
from .models import Post, Report, SavedPost
from .forms import PostForm, ReportForm
from .queries import mark_saved


SECTIONS = {
    'market': ('Marketplace', ('BUY_SELL',)),
    'housing': ('Housing', Post.HOUSING),
    'community': ('Community', ('EVENT', 'INTERNSHIP')),
}
SORTS = {
    'new': ('Newest first', ('-created_at',)),
    'price_low': ('Price: low to high', (models.F('price').asc(nulls_last=True), '-created_at')),
    'price_high': ('Price: high to low', (models.F('price').desc(nulls_last=True), '-created_at')),
}


def _price(value):
    try:
        number = Decimal(value)
    except (InvalidOperation, TypeError):
        return None
    return number if number.is_finite() and 0 <= number < Decimal('1e8') else None


class PostListView(View):
    """Browse and search open listings - public view"""
    template_name = 'posts/post_list.html'

    def get(self, request):
        get = lambda key: request.GET.get(key, '').strip()[:100]
        query, category, location = get('q'), get('category'), get('location')
        section, item_type, room_type = get('section'), get('item'), get('room')
        sort = get('sort') if get('sort') in SORTS else 'new'
        min_price, max_price = _price(get('min')), _price(get('max'))
        include_closed = get('closed') == '1'

        posts = Post.objects.filter(is_active=True).select_related('user', 'user__profile')
        if not include_closed:
            posts = posts.filter(status=Post.Status.ACTIVE)
        if section in SECTIONS:
            posts = posts.filter(category__in=SECTIONS[section][1])
        if query:
            types = [v for v, label in Post.ItemType.choices if query.lower() in label.lower()]
            categories = [v for v, label in Post.CategoryChoices.choices if query.lower() in label.lower()]
            posts = posts.filter(
                models.Q(title__icontains=query) | models.Q(description__icontains=query)
                | models.Q(location__icontains=query) | models.Q(user__username__icontains=query)
                | models.Q(user__first_name__icontains=query)
                | models.Q(item_type__in=types) | models.Q(category__in=categories)
            )
        if category:
            posts = posts.filter(category=category)
        if location:
            posts = posts.filter(location__icontains=location)
        if item_type:
            posts = posts.filter(item_type=item_type)
        if room_type:
            posts = posts.filter(room_type=room_type)
        if min_price is not None:
            posts = posts.filter(price__gte=min_price)
        if max_price is not None:
            posts = posts.filter(price__lte=max_price)
        posts = posts.order_by(*SORTS[sort][1], '-pk')

        page_obj = Paginator(posts, 15).get_page(request.GET.get('page'))
        page_obj.object_list = mark_saved(page_obj.object_list, request.user)

        people = []
        if query and page_obj.number == 1:
            people = User.objects.filter(
                models.Q(username__icontains=query) | models.Q(first_name__icontains=query),
                profile__public_profile=True, is_active=True,
            ).select_related('profile')[:6]

        keep = request.GET.copy()
        keep.pop('page', None)
        return render(request, self.template_name, {
            'page_obj': page_obj,
            'people': people,
            'querystring': keep.urlencode(),
            'f': {
                'q': query, 'category': category, 'location': location, 'section': section,
                'item': item_type, 'room': room_type, 'sort': sort, 'min': get('min'),
                'max': get('max'), 'closed': include_closed,
            },
            'heading': SECTIONS.get(section, ('Discover', ()))[0],
            'sorts': [(key, label) for key, (label, _) in SORTS.items()],
            'categories': Post.CategoryChoices.choices,
            'item_types': Post.ItemType.choices,
            'room_types': Post.RoomType.choices,
            'has_filters': bool(query or category or location or item_type or room_type
                                or min_price is not None or max_price is not None),
        })


class PostCreateView(LoginRequiredMixin, View):
    """Create a new post - requires login"""
    template_name = 'posts/post_create.html'
    login_url = 'accounts:login'

    def get(self, request):
        form = PostForm()
        return render(request, self.template_name, {'form': form})

    def post(self, request):
        form = PostForm(request.POST, request.FILES)
        if form.is_valid():
            form.instance.user = request.user
            post = form.save()
            messages.success(request, 'Your listing has been created successfully!')
            return redirect('posts:post_detail', pk=post.pk)
        return render(request, self.template_name, {'form': form})


class PostDetailView(View):
    """View post details - public view"""
    template_name = 'posts/post_detail.html'

    # Safety tips by category
    SAFETY_TIPS = {
        'ROOMMATE': 'Never transfer money before visiting the property.',
        'FLAT_PG': 'Visit the property before making any payment.',
        'BUY_SELL': 'Meet in a public place before exchanging money.',
        'INTERNSHIP': 'Never pay money for a job opportunity.',
        'EVENT': 'Verify the organizer before attending.',
    }

    def get(self, request, pk):
        post = get_object_or_404(
            Post.objects.prefetch_related('extra_images'), pk=pk, is_active=True
        )
        is_owner = request.user.is_authenticated and post.user == request.user
        mark_saved([post], request.user)

        # The phone number only reaches the template when this viewer may see it.
        if request.user.is_authenticated and (post.show_phone or is_owner):
            # Authenticated users see full phone number
            phone_display = post.phone
            show_full_contact = True
        else:
            # Anonymous users see masked phone number
            phone_display = self.mask_phone(post.phone) if post.show_phone else ''
            show_full_contact = False
        
        # Check if user has already reported this listing
        user_reported = False
        if request.user.is_authenticated:
            user_reported = Report.objects.filter(post=post, user=request.user).exists()
        
        # Get safety tip for this category
        safety_tip = self.SAFETY_TIPS.get(post.category, '')
        
        return render(request, self.template_name, {
            'post': post,
            'is_owner': is_owner,
            'phone_display': phone_display,
            'show_full_contact': show_full_contact,
            'user_reported': user_reported,
            'safety_tip': safety_tip,
            'can_message': (not is_owner and post.is_open
                            and getattr(post.user, 'profile', None) is not None
                            and post.user.profile.allow_messages),
            'statuses': [(v, v.label) for v in post.allowed_statuses()],
        })
    
    def mask_phone(self, phone_number):
        """
        Masks a phone number, showing only the last 2 digits.
        Example: "9876543221" becomes "********21"
        """
        if not phone_number:
            return ""
        
        phone_str = str(phone_number)
        
        # Show only last 2 digits
        if len(phone_str) > 2:
            masked = '*' * (len(phone_str) - 2) + phone_str[-2:]
        elif len(phone_str) == 2:
            masked = '**'
        else:
            masked = '*' * len(phone_str)
        
        return masked


class PostEditView(LoginRequiredMixin, UserPassesTestMixin, View):
    """Edit post - only owner can edit"""
    template_name = 'posts/post_edit.html'
    login_url = 'accounts:login'

    def test_func(self):
        """Check if user is the owner of the post"""
        post = get_object_or_404(Post, pk=self.kwargs['pk'], is_active=True)
        return post.user == self.request.user

    def get(self, request, pk):
        post = get_object_or_404(Post, pk=pk, is_active=True)
        form = PostForm(instance=post)
        return render(request, self.template_name, {'form': form, 'post': post})

    def post(self, request, pk):
        post = get_object_or_404(Post, pk=pk, is_active=True)
        form = PostForm(request.POST, request.FILES, instance=post)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your listing has been updated successfully!')
            return redirect('posts:post_detail', pk=post.pk)
        return render(request, self.template_name, {'form': form, 'post': post})


class PostDeleteView(LoginRequiredMixin, UserPassesTestMixin, View):
    """Delete post - only owner can delete"""
    template_name = 'posts/post_delete_confirm.html'
    login_url = 'accounts:login'

    def test_func(self):
        """Check if user is the owner of the post"""
        post = get_object_or_404(Post, pk=self.kwargs['pk'], is_active=True)
        return post.user == self.request.user

    def get(self, request, pk):
        """Show confirmation page"""
        post = get_object_or_404(Post, pk=pk, is_active=True)
        return render(request, self.template_name, {'post': post})

    def post(self, request, pk):
        """Delete the post"""
        post = get_object_or_404(Post, pk=pk, is_active=True)
        post.is_active = False
        post.save()
        messages.success(request, 'Your listing has been deleted successfully!')
        return redirect('posts:my_posts')


class MyPostsView(LoginRequiredMixin, View):
    """View user's own posts"""
    template_name = 'posts/my_posts.html'
    login_url = 'accounts:login'

    def get(self, request):
        posts = Post.objects.filter(user=request.user, is_active=True)
        page_obj = Paginator(posts, 15).get_page(request.GET.get('page'))
        return render(request, self.template_name, {'page_obj': page_obj})


@login_required
def saved_list(request):
    saves = SavedPost.objects.filter(user=request.user, post__is_active=True).select_related(
        'post', 'post__user', 'post__user__profile')
    page_obj = Paginator(saves, 15).get_page(request.GET.get('page'))
    posts = [save.post for save in page_obj]
    for post in posts:
        post.is_saved = True
    return render(request, 'posts/saved.html', {'page_obj': page_obj, 'posts': posts})


@login_required
@require_POST
def toggle_save(request, pk):
    post = get_object_or_404(Post, pk=pk, is_active=True)
    save, created = SavedPost.objects.get_or_create(user=request.user, post=post)
    if not created:
        save.delete()
    elif post.user != request.user:
        url = reverse('posts:post_detail', args=[post.pk])
        if not post.user.notifications.filter(url=url, kind='LISTING', read=False).exists():
            notify(post.user, 'LISTING', f'Someone saved your listing "{post.title}"', url)
    next_url = request.POST.get('next', '')
    if not url_has_allowed_host_and_scheme(next_url, {request.get_host()}, require_https=request.is_secure()):
        next_url = reverse('posts:post_detail', args=[post.pk])
    return redirect(next_url)


@login_required
@require_POST
def set_status(request, pk):
    # Filtering by owner makes other people's listings indistinguishable from missing ones.
    post = get_object_or_404(Post, pk=pk, user=request.user, is_active=True)
    status = request.POST.get('status')
    if status in post.allowed_statuses():
        post.status = status
        post.save(update_fields=['status', 'updated_at'])
        messages.success(request, f'Listing marked as {post.get_status_display().lower()}.')
    else:
        messages.error(request, 'That status is not available for this listing.')
    return redirect('posts:post_detail', pk=pk)


class ReportPostView(LoginRequiredMixin, View):
    """Report a post - requires login"""
    template_name = 'posts/report_post.html'
    login_url = 'accounts:login'

    def get(self, request, pk):
        post = get_object_or_404(Post, pk=pk, is_active=True)
        
        # Check if user already reported this listing
        already_reported = Report.objects.filter(post=post, user=request.user).exists()
        
        if already_reported:
            messages.info(request, 'You have already reported this listing.')
            return redirect('posts:post_detail', pk=pk)
        
        form = ReportForm()
        return render(request, self.template_name, {'form': form, 'post': post})

    def post(self, request, pk):
        post = get_object_or_404(Post, pk=pk, is_active=True)
        form = ReportForm(request.POST)

        if too_many(request, 'report', 10, 3600):
            messages.error(request, 'Too many reports in a short time. Try again later.')
            return redirect('posts:post_detail', pk=pk)

        if form.is_valid():
            try:
                report = form.save(commit=False)
                report.post = post
                report.user = request.user
                with transaction.atomic():
                    report.save()
                messages.success(request, 'Thank you for your report. We will review it shortly.')
                return redirect('posts:post_detail', pk=pk)
            except IntegrityError:
                # User already reported this listing
                messages.info(request, 'You have already reported this listing.')
                return redirect('posts:post_detail', pk=pk)
        
        return render(request, self.template_name, {'form': form, 'post': post})
