from django.db import models


class ContactSubmission(models.Model):
    class Source(models.TextChoices):
        HOME = 'home', 'Home page'
        FEEDBACK = 'feedback', 'Feedback page'

    source = models.CharField(max_length=20, choices=Source.choices)
    name = models.CharField(max_length=255)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=50, blank=True)
    message = models.TextField()
    telegram_sent = models.BooleanField(default=False)
    telegram_error = models.CharField(max_length=255, blank=True)
    is_processed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Contact submission'
        verbose_name_plural = 'Contact submissions'

    def __str__(self):
        return f"{self.name} ({self.get_source_display()})"
