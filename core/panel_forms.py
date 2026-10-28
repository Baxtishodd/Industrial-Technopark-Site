from django import forms
from django_ckeditor_5.widgets import CKEditor5Widget

from contact.models import ContactSubmission
from core.models import Leadership, Management, PartnerLogo, SiteContent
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


class SiteContentSectionForm(forms.Form):
    def __init__(self, *args, field_definitions, items_by_key, **kwargs):
        super().__init__(*args, **kwargs)
        self.field_definitions = field_definitions
        self.items_by_key = items_by_key

        for definition in self.field_definitions:
            for lang_code, lang_label in (('uz', 'Uzbek'), ('ru', 'Russian'), ('en', 'English')):
                field_name = f"{definition.key}__{lang_code}"
                self.fields[field_name] = forms.CharField(
                    required=False,
                    label=lang_label,
                    widget=self._build_widget(definition.widget, definition.rows),
                )
                self.initial[field_name] = getattr(self.items_by_key[definition.key], f"value_{lang_code}", "")

    @staticmethod
    def _build_widget(widget_type, rows):
        attrs = {'class': 'form-control'}
        if widget_type == 'textarea':
            attrs['rows'] = rows
            return forms.Textarea(attrs=attrs)
        if widget_type == 'url':
            return forms.URLInput(attrs=attrs)
        return forms.TextInput(attrs=attrs)

    def save(self):
        for definition in self.field_definitions:
            item = self.items_by_key[definition.key]
            item.value_uz = self.cleaned_data.get(f"{definition.key}__uz", "")
            item.value_ru = self.cleaned_data.get(f"{definition.key}__ru", "")
            item.value_en = self.cleaned_data.get(f"{definition.key}__en", "")
            item.save(update_fields=['value_uz', 'value_ru', 'value_en'])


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


class PartnerLogoForm(StyledModelForm):
    class Meta:
        model = PartnerLogo
        fields = ['order', 'is_active', 'name', 'website_url', 'logo']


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
            'published_at': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'body_uz': CKEditor5Widget(config_name='default'),
            'body_ru': CKEditor5Widget(config_name='default'),
            'body_en': CKEditor5Widget(config_name='default'),
        }


class ContactSubmissionProcessForm(StyledModelForm):
    class Meta:
        model = ContactSubmission
        fields = ['is_processed']
