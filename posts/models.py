from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.validators import MinValueValidator
from datetime import timedelta


class Post(models.Model):
    """Post model for campus community posts"""
    
    class CategoryChoices(models.TextChoices):
        ROOMMATE = 'ROOMMATE', 'Roommate'
        FLAT_PG = 'FLAT_PG', 'Flat / PG'
        EVENT = 'EVENT', 'Event'
        INTERNSHIP = 'INTERNSHIP', 'Internship'
        BUY_SELL = 'BUY_SELL', 'Buy & Sell'

    class Status(models.TextChoices):
        ACTIVE = 'ACTIVE', 'Active'
        SOLD = 'SOLD', 'Sold'
        RENTED = 'RENTED', 'Rented'
        CLOSED = 'CLOSED', 'Closed'

    class ItemType(models.TextChoices):
        ELECTRONICS = 'ELECTRONICS', 'Electronics'
        BOOKS = 'BOOKS', 'Books'
        FURNITURE = 'FURNITURE', 'Furniture'
        CLOTHING = 'CLOTHING', 'Clothing'
        STATIONERY = 'STATIONERY', 'Stationery'
        SPORTS = 'SPORTS', 'Sports'
        ACCESSORIES = 'ACCESSORIES', 'Accessories'
        OTHER = 'OTHER', 'Other'

    class RoomType(models.TextChoices):
        PRIVATE = 'PRIVATE', 'Private room'
        SHARED = 'SHARED', 'Shared room'
        ENTIRE = 'ENTIRE', 'Entire flat'

    HOUSING = ('FLAT_PG', 'ROOMMATE')
    AMENITIES = (
        'Furnished', 'Wi-Fi', 'Meals', 'Laundry', 'Parking', 'AC',
        'Attached bathroom', 'Power backup',
    )
    
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='posts',
        verbose_name='User'
    )
    title = models.CharField(
        max_length=200,
        verbose_name='Title'
    )
    description = models.TextField(
        verbose_name='Description'
    )
    category = models.CharField(
        max_length=20,
        choices=CategoryChoices.choices,
        verbose_name='Category'
    )
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        blank=True,
        null=True,
        validators=[MinValueValidator(0)],
        verbose_name='Price'
    )
    location = models.CharField(
        max_length=200,
        verbose_name='Location'
    )
    phone = models.CharField(
        max_length=15,
        verbose_name='Contact Phone'
    )
    image = models.ImageField(
        upload_to='posts/',
        blank=True,
        null=True,
        verbose_name='Image'
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Created At'
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='Updated At'
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name='Is Active'
    )
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ACTIVE)
    item_type = models.CharField('Item category', max_length=20, choices=ItemType.choices, blank=True)
    room_type = models.CharField(max_length=10, choices=RoomType.choices, blank=True)
    amenities = models.JSONField(default=list, blank=True)
    available_from = models.DateField(blank=True, null=True)
    event_date = models.DateField(blank=True, null=True)
    show_phone = models.BooleanField(
        'Show my phone number to signed-in students', default=True
    )

    class Meta:
        verbose_name = 'Post'
        verbose_name_plural = 'Posts'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['is_active', 'status', 'category', '-created_at'], name='post_browse_idx'),
            models.Index(fields=['price'], name='post_price_idx'),
        ]

    def __str__(self):
        return f"{self.title} - {self.get_category_display()}"

    @property
    def is_open(self):
        return self.status == self.Status.ACTIVE

    @property
    def is_housing(self):
        return self.category in self.HOUSING

    @property
    def price_suffix(self):
        return '/month' if self.category in ('FLAT_PG', 'ROOMMATE', 'INTERNSHIP') else ''

    @property
    def price_fallback(self):
        return {'EVENT': 'Open entry', 'INTERNSHIP': 'Apply directly'}.get(self.category, 'Ask for price')

    @property
    def kind_label(self):
        return self.get_item_type_display() if self.item_type else self.get_category_display()

    def allowed_statuses(self):
        closing = {'BUY_SELL': [self.Status.SOLD], 'FLAT_PG': [self.Status.RENTED],
                   'ROOMMATE': [self.Status.RENTED]}.get(self.category, [])
        return [self.Status.ACTIVE, *closing, self.Status.CLOSED]
    
    def get_expiry_date(self):
        """Get the date when this post will expire (30 days after creation)"""
        return self.created_at + timedelta(days=30)
    
    def is_expired(self):
        """Check if the post has expired (more than 30 days old)"""
        return timezone.now() > self.get_expiry_date()
    
    def days_until_expiry(self):
        """Get the number of days until the post expires"""
        time_diff = self.get_expiry_date() - timezone.now()
        days = time_diff.days
        return max(0, days)  # Return 0 if already expired
    
    def get_expiry_display(self):
        """Get a human-readable expiry message"""
        days = self.days_until_expiry()
        if days == 0:
            return "Expires today"
        elif days == 1:
            return "Expires in 1 day"
        else:
            return f"Expires in {days} days"

    def gallery(self):
        """All photos in display order: the cover first, then the extra ones."""
        photos = [self.image] if self.image else []
        photos += [extra.image for extra in self.extra_images.all()]
        return photos


class PostImage(models.Model):
    """Extra photos for a post (the cover lives on Post.image)."""

    post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        related_name='extra_images',
    )
    image = models.ImageField(upload_to='posts/')
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['order', 'id']

    def __str__(self):
        return f"Photo {self.order + 1} of {self.post.title}"


class SavedPost(models.Model):
    """A student's bookmark on a listing."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='saved_posts')
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='saves')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [models.UniqueConstraint(fields=['user', 'post'], name='unique_saved_post')]

    def __str__(self):
        return f"{self.user.username} saved {self.post.title}"


class Report(models.Model):
    """Report model for flagging inappropriate posts"""
    
    class ReasonChoices(models.TextChoices):
        SPAM = 'SPAM', 'Spam'
        FAKE = 'FAKE', 'Fake Information'
        WRONG_CATEGORY = 'WRONG_CATEGORY', 'Wrong Category'
        SCAM = 'SCAM', 'Scam'
        OTHER = 'OTHER', 'Other'
    
    post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        related_name='reports',
        verbose_name='Post'
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='reports',
        verbose_name='Reported By'
    )
    reason = models.CharField(
        max_length=20,
        choices=ReasonChoices.choices,
        verbose_name='Reason'
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Reported At'
    )
    resolved = models.BooleanField(default=False)

    class Meta:
        verbose_name = 'Report'
        verbose_name_plural = 'Reports'
        ordering = ['-created_at']
        # Ensure a user can only report a post once
        unique_together = ['post', 'user']

    def __str__(self):
        return f"Report by {self.user.username} on {self.post.title}"
