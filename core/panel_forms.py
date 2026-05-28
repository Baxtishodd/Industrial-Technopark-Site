from django import forms

from contact.models import ContactSubmission
from core.models import Leadership, Management, SiteContent
from news.models import News


class StyledModelForm(forms.ModelForm):
    text_input_class = 'form-control'
    checkbox_class = 'form-check-input'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            widget = field.widget

            if isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault('class', self.checkbox_class)
                continue

            if isinstance(widget, (forms.ClearableFileInput, forms.FileInput)):
                widget.attrs.setdefault('class', self.text_input_class)
                continue

            css_class = widget.attrs.get('class', '')
            widget.attrs['class'] = f"{css_class} {self.text_input_class}".strip()


class SiteContentForm(StyledModelForm):
    class Meta:
        model = SiteContent
        fields = ['group', 'sort_order', 'key', 'label', 'value_uz', 'value_ru', 'value_en']
        widgets = {
            'value_uz': forms.Textarea(attrs={'rows': 4}),
            'value_ru': forms.Textarea(attrs={'rows': 4}),
            'value_en': forms.Textarea(attrs={'rows': 4}),
        }


class ManagementForm(StyledModelForm):
    class Meta:
        model = Management
        fields = [
            'order',
            'avatar',
            'fullname_uz',
            'fullname_ru',
            'fullname_en',
            'position_uz',
            'position_ru',
            'position_en',
            'phone',
            'email',
        ]


class LeadershipForm(StyledModelForm):
    class Meta:
        model = Leadership
        fields = [
            'order',
            'avatar',
            'fullname_uz',
            'fullname_ru',
            'fullname_en',
            'position_uz',
            'position_ru',
            'position_en',
            'phone',
            'email',
        ]


class NewsForm(StyledModelForm):
    class Meta:
        model = News
        fields = [
            'category',
            'published_at',
            'image',
            'title_uz',
            'title_ru',
            'title_en',
            'body_uz',
            'body_ru',
            'body_en',
        ]
        widgets = {
            'published_at': forms.DateInput(attrs={'type': 'date'}),
            'body_uz': forms.Textarea(attrs={'rows': 6}),
            'body_ru': forms.Textarea(attrs={'rows': 6}),
            'body_en': forms.Textarea(attrs={'rows': 6}),
        }


class ContactSubmissionProcessForm(StyledModelForm):
    class Meta:
        model = ContactSubmission
        fields = ['is_processed']
