from django import forms
from django.forms import inlineformset_factory
from django_ckeditor_5.widgets import CKEditor5Widget

from contact.models import ContactSubmission
from core.models import (
    Leadership,
    InvestmentOpportunity,
    InvestmentImage,
    Management,
    MenuItem,
    PageSEO,
    PartnerLogo,
    ProjectPage,
    ProjectPageItem,
    ProjectPageSection,
    ServicePage,
    ServicePageItem,
    ServicePageSection,
    SiteSettings,
    SiteContent,
)
from news.models import Album, AlbumImage, AlbumVideo, Document, News


class SearchAnalyticsFilterForm(forms.Form):
    q = forms.CharField(label='Qidiruv iborasi', required=False, max_length=100)
    start = forms.DateField(label='Boshlanish sanasi', required=False, widget=forms.DateInput(attrs={'type': 'date'}))
    end = forms.DateField(label='Tugash sanasi', required=False, widget=forms.DateInput(attrs={'type': 'date'}))
    language = forms.ChoiceField(
        label='Sayt tili', required=False,
        choices=[('', 'Barcha tillar'), ('uz', 'O‘zbekcha'), ('ru', 'Русский'), ('en', 'English')],
    )
    sort = forms.ChoiceField(
        label='Tartiblash', required=False,
        choices=[('popular', 'Eng ko‘p qidirilgan'), ('recent', 'Eng yangi'), ('no-results', 'Natijasiz qidiruvlar')],
    )

    def __init__(self, *args, report='summary', **kwargs):
        super().__init__(*args, **kwargs)
        if report != 'summary':
            self.fields.pop('sort')
        if report == 'visits':
            self.fields['q'].label = 'Sahifa manzili'
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-select' if isinstance(field.widget, forms.Select) else 'form-control'

    def clean(self):
        cleaned = super().clean()
        start, end = cleaned.get('start'), cleaned.get('end')
        if start and end and start > end:
            self.add_error('end', 'Tugash sanasi boshlanish sanasidan oldin bo‘lishi mumkin emas.')
        return cleaned


class StyledModelForm(forms.ModelForm):
    text_input_class = 'form-control'
    checkbox_class = 'form-check-input'
    field_labels = {
        'order': 'Tartib raqami',
        'is_active': 'Saytda ko‘rsatilsin',
        'avatar': 'Profil rasmi',
        'phone': 'Telefon raqami',
        'email': 'Email manzili',
        'name': 'Nomi',
        'website_url': 'Veb-sayt manzili',
        'logo': 'Logotip',
        'category': 'Bo‘lim turi',
        'published_at': 'E’lon sanasi',
        'image': 'Asosiy rasm',
        'cover': 'Muqova rasmi',
        'file': 'Yuklanadigan fayl',
        'location': 'Menyuning joyi',
        'parent': 'Yuqori menyu bandi',
        'external_url': 'Tashqi havola',
        'open_new_tab': 'Yangi oynada ochilsin',
        'label': 'Ichki nomi',
        'is_indexed': 'Qidiruv tizimlarida ko‘rsatilsin',
        'section': 'Blok turi',
        'page_section': 'Qaysi section ichida',
        'internal_name': 'Paneldagi nomi',
        'section_type': 'Section ko‘rinishi',
        'background': 'Fon rangi',
        'columns': 'Ustunlar soni',
        'icon': 'Ikonka',
        'value': 'Qiymat',
        'header_class': 'Sarlavha dizayn klassi',
        'cta_url': 'Tugma havolasi',
        'button_url': 'Tugma havolasi',
        'image_position': 'Rasm joylashuvi',
    }
    translated_labels = {
        'location': 'Joylashuv',
        'infrastructure': 'Infratuzilma',
        'fullname': 'F.I.Sh.',
        'position': 'Lavozimi',
        'title': 'Sarlavha',
        'body': 'Yangilik matni',
        'description': 'Tavsif',
        'label': 'Menyu nomi',
        'site_name': 'Sayt nomi',
        'address': 'Manzil',
        'header_title': 'Sahifa sarlavhasi',
        'header_subtitle': 'Sahifa taglavhasi',
        'eyebrow': 'Yuqori kichik sarlavha',
        'secondary_badge': 'Ikkinchi bo‘lim belgisi',
        'secondary_title': 'Ikkinchi bo‘lim sarlavhasi',
        'cta_title': 'Taklif bloki sarlavhasi',
        'cta_description': 'Taklif bloki tavsifi',
        'cta_label': 'Tugma matni',
        'button_label': 'Tugma matni',
        'seo_title': 'SEO sarlavhasi',
        'seo_description': 'SEO tavsifi',
        'badge': 'Kichik yuqori sarlavha',
    }
    language_names = {'uz': 'O‘zbekcha', 'ru': 'Русский', 'en': 'English'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Til tablarida yashirilgan majburiy maydonlar brauzer submitini bloklamasin;
        # xatolar Django tomonidan aniq ko‘rsatiladi.
        self.use_required_attribute = False
        for name, field in self.fields.items():
            if name in self.field_labels:
                field.label = self.field_labels[name]
            elif '_' in name:
                prefix, language = name.rsplit('_', 1)
                if language in self.language_names and prefix in self.translated_labels:
                    field.label = f'{self.translated_labels[prefix]} — {self.language_names[language]}'
            widget = field.widget

            if isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault('class', self.checkbox_class)
                continue

            if isinstance(widget, (forms.ClearableFileInput, forms.FileInput)):
                widget.attrs.setdefault('class', self.text_input_class)
                continue

            css_class = widget.attrs.get('class', '')
            widget.attrs['class'] = f"{css_class} {self.text_input_class}".strip()


class InvestmentOpportunityForm(StyledModelForm):
    class Meta:
        model = InvestmentOpportunity
        fields = ['title_uz', 'title_ru', 'title_en', 'description_uz', 'description_ru', 'description_en',
                  'location_uz', 'location_ru', 'location_en', 'infrastructure_uz', 'infrastructure_ru',
                  'infrastructure_en', 'area', 'image', 'status', 'order', 'is_active']
        labels = {'area': 'Maydon (m²)', 'status': 'Holati'}


class InvestmentImageForm(StyledModelForm):
    class Meta:
        model = InvestmentImage
        fields = ['image', 'order']


InvestmentImageFormSet = inlineformset_factory(InvestmentOpportunity, InvestmentImage, form=InvestmentImageForm, extra=6, can_delete=True)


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
            for lang_code, lang_label in (('uz', 'O‘zbekcha'), ('ru', 'Русский'), ('en', 'English')):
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


def clean_custom_slug(form, cleaned, kind):
    from django.core.validators import validate_unicode_slug
    from core.models import ContentSlugReservation
    value = (cleaned.get('url_slug') or '').strip()
    if not value:
        return
    try:
        validate_unicode_slug(value)
    except forms.ValidationError:
        form.add_error('url_slug', 'Faqat harflar, raqamlar, chiziqcha va pastki chiziqdan foydalaning.')
        return
    if kind == 'news' and (value.isdecimal() or value.casefold() in {'gallery', 'documents'}):
        form.add_error('url_slug', 'Bu manzil boshqa sahifa uchun ajratilgan.')
        return
    model = type(form.instance)
    if model.objects.filter(slug=value).exclude(pk=form.instance.pk).exists() or ContentSlugReservation.objects.filter(kind=kind, slug=value).exclude(object_id=form.instance.pk).exists():
        form.add_error('url_slug', 'Bu manzil boshqa sahifa yoki uning eski URL tarixida mavjud.')
        return
    form.instance.slug = value


class NewsForm(StyledModelForm):
    url_slug = forms.CharField(label='Sahifa URL nomi', max_length=180, required=False, help_text='Bo‘sh qoldirsangiz avtomatik yaratiladi. O‘zgartirilsa, eski manzil yangi manzilga yo‘naltiriladi.')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.initial['url_slug'] = self.instance.slug

    def clean(self):
        cleaned = super().clean()
        clean_custom_slug(self, cleaned, 'news')
        from django.utils.html import strip_tags
        for lang in ('uz', 'ru', 'en'):
            if not cleaned.get(f'seo_title_{lang}'):
                cleaned[f'seo_title_{lang}'] = cleaned.get(f'title_{lang}', '')
            if not cleaned.get(f'seo_description_{lang}'):
                cleaned[f'seo_description_{lang}'] = ' '.join(strip_tags(cleaned.get(f'body_{lang}', '')).split())[:160]
        return cleaned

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
            'seo_title_uz', 'seo_title_ru', 'seo_title_en',
            'seo_description_uz', 'seo_description_ru', 'seo_description_en',
            'url_slug',
        ]
        widgets = {
            'published_at': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'body_uz': CKEditor5Widget(config_name='default'),
            'body_ru': CKEditor5Widget(config_name='default'),
            'body_en': CKEditor5Widget(config_name='default'),
        }


class AlbumForm(StyledModelForm):
    existing_cover = forms.ModelChoiceField(label="Albomdan muqova tanlash", required=False,
                                           queryset=AlbumImage.objects.none())

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.fields['existing_cover'].queryset = self.instance.images.all()
            self.fields['existing_cover'].label_from_instance = lambda obj: obj.alt_text or f"Rasm #{obj.pk}"
        else:
            self.fields['existing_cover'].widget = forms.HiddenInput()

    def clean(self):
        data = super().clean()
        if data.get('existing_cover'):
            data['cover'] = data['existing_cover'].image
        return data

    class Meta:
        model = Album
        fields = ['published_at', 'cover', 'title_uz', 'title_ru', 'title_en']
        widgets = {
            'published_at': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
        }


class AlbumImageForm(StyledModelForm):
    class Meta:
        model = AlbumImage
        exclude = ['album']


AlbumImageFormSet = inlineformset_factory(
    Album,
    AlbumImage,
    form=AlbumImageForm,
    extra=1,
    can_delete=True,
)


class AlbumVideoForm(StyledModelForm):
    class Meta:
        model = AlbumVideo
        fields = ['title', 'video', 'youtube_url', 'youtube_url_ru', 'youtube_url_en', 'poster', 'duration_seconds', 'order']
        widgets = {'video': forms.ClearableFileInput(attrs={'accept': 'video/mp4'})}

    def clean_video(self):
        video = self.cleaned_data.get('video')
        if video and hasattr(video, 'read'):
            position = video.tell()
            video.seek(0)
            header = video.read(12)
            video.seek(position)
            if len(header) < 12 or header[4:8] != b'ftyp':
                raise forms.ValidationError('Yaroqli MP4 video faylini tanlang.')
        return video


AlbumVideoFormSet = inlineformset_factory(Album, AlbumVideo, form=AlbumVideoForm, extra=0, can_delete=True)


class DocumentForm(StyledModelForm):
    class Meta:
        model = Document
        fields = [
            'category', 'published_at', 'file',
            'title_uz', 'title_ru', 'title_en',
            'description_uz', 'description_ru', 'description_en',
        ]
        widgets = {
            'published_at': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'description_uz': forms.Textarea(attrs={'rows': 3}),
            'description_ru': forms.Textarea(attrs={'rows': 3}),
            'description_en': forms.Textarea(attrs={'rows': 3}),
        }


class SiteSettingsForm(StyledModelForm):
    class Meta:
        model = SiteSettings
        exclude = []
        widgets = {
            'address_uz': forms.Textarea(attrs={'rows': 3}),
            'address_ru': forms.Textarea(attrs={'rows': 3}),
            'address_en': forms.Textarea(attrs={'rows': 3}),
        }


class MenuItemForm(StyledModelForm):
    link_type = forms.ChoiceField(label='Havola turi', choices=[('page', 'Saytdagi sahifa'), ('manual', 'Havolani qo‘lda kiritish'), ('dropdown', 'Ochiladigan menyu')])
    page_target = forms.ChoiceField(label='Sahifani tanlang', required=False)
    manual_url = forms.CharField(label='Havola', required=False, max_length=1000, help_text='Masalan: /uz/contact/ yoki https://example.com')

    class Meta:
        model = MenuItem
        fields = [
            'location', 'parent', 'order', 'is_active',
            'label_uz', 'label_ru', 'label_en',
            'link_type', 'page_target', 'manual_url', 'open_new_tab',
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['parent'].queryset = MenuItem.objects.filter(parent__isnull=True).order_by('location', 'order')
        fixed = [('home', 'Bosh sahifa'), ('news_list', 'Yangiliklar'), ('gallery_list', 'Galereya'), ('document_list', 'Hujjatlar'), ('feedback', 'Qayta aloqa'), ('location', 'Manzil'), ('management', 'Boshqaruv'), ('leadership', 'Rahbariyat'), ('search', 'Qidiruv')]
        services = [(f'service:{page.slug}', page.header_title_uz or page.header_title_en) for page in ServicePage.objects.filter(is_active=True).order_by('order', 'pk')]
        projects = [(f'project:{page.slug}', page.header_title_uz or page.header_title_en) for page in ProjectPage.objects.filter(is_active=True).order_by('order', 'pk')]
        legacy = [('electric_power', 'Elektr ta’minoti'), ('security', 'Xavfsizlik'), ('hot_water', 'Issiq suv'), ('steam_supply', 'Bug‘ ta’minoti'), ('gas_supply', 'Gaz ta’minoti'), ('dyeing_finishing', 'Bo‘yash va pardozlash'), ('flour_production', 'Un ishlab chiqarish'), ('power_generation', 'Elektr energiyasi'), ('garment_manufacturing', 'Tikuvchilik'), ('oil_production', 'Yog‘ ishlab chiqarish')]
        self.fields['page_target'].choices = [('', 'Sahifani tanlang'), ('Asosiy sahifalar', fixed), ('Xizmatlar', services), ('Loyihalar', projects), ('Oldingi sahifalar', legacy)]
        if self.instance.pk:
            self.initial['link_type'] = 'manual' if self.instance.external_url else 'page' if self.instance.named_url else 'dropdown'
            self.initial['manual_url'] = self.instance.external_url
            self.initial['page_target'] = self.instance.named_url
            available = {value for group in (fixed, services, projects, legacy) for value, label in group}
            if self.instance.named_url and self.instance.named_url not in available:
                self.fields['page_target'].choices += [('Joriy havola (tekshiring)', [(self.instance.named_url, self.instance.named_url)])]

    def clean(self):
        cleaned = super().clean()
        kind = cleaned.get('link_type')
        target = cleaned.get('page_target')
        url = (cleaned.get('manual_url') or '').strip()
        if kind == 'page' and not target:
            self.add_error('page_target', 'Sahifani tanlang.')
        if kind == 'manual':
            from urllib.parse import urlsplit
            try:
                parsed = urlsplit(url)
                valid_url = (url.startswith('/') and not url.startswith('//')) or (parsed.scheme in ('http', 'https') and bool(parsed.hostname) and not parsed.username and not parsed.password)
            except ValueError:
                valid_url = False
            if not url or any(ord(char) < 32 or char == '\\' for char in url) or not valid_url:
                self.add_error('manual_url', 'Sayt ichidagi / yo‘l yoki to‘liq http(s) havola kiriting.')
        if kind == 'dropdown' and cleaned.get('parent'):
            self.add_error('link_type', 'Ichki menyu bandi uchun sahifa yoki havola tanlang.')
        if not self.errors:
            previous_target = self.instance.named_url
            self.instance.named_url = target if kind == 'page' else ''
            self.instance.external_url = url if kind == 'manual' else ''
            if kind != 'page' or previous_target != target:
                self.instance.query_string = ''
                self.instance.anchor = ''
        return cleaned


class PageSEOForm(StyledModelForm):
    class Meta:
        model = PageSEO
        fields = [
            'route_name', 'label', 'is_indexed', 'sitemap_priority', 'image',
            'title_uz', 'title_ru', 'title_en',
            'description_uz', 'description_ru', 'description_en',
        ]
        widgets = {
            'description_uz': forms.Textarea(attrs={'rows': 3}),
            'description_ru': forms.Textarea(attrs={'rows': 3}),
            'description_en': forms.Textarea(attrs={'rows': 3}),
        }


class ContactSubmissionProcessForm(StyledModelForm):
    class Meta:
        model = ContactSubmission
        fields = ['is_processed']


class ContentPageForm(StyledModelForm):
    hide_legacy_section_fields = False
    url_slug = forms.CharField(label='Sahifa URL nomi', max_length=80, required=False, help_text='Bo‘sh qoldirsangiz avtomatik yaratiladi. O‘zgartirilsa, eski manzil yangi manzilga yo‘naltiriladi.')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields.pop('slug', None)
        if self.instance.pk:
            self.initial['url_slug'] = self.instance.slug
        if self.hide_legacy_section_fields:
            for name in (
                'secondary_badge_uz', 'secondary_badge_ru', 'secondary_badge_en',
                'secondary_title_uz', 'secondary_title_ru', 'secondary_title_en',
            ):
                self.fields.pop(name, None)

    def clean(self):
        cleaned = super().clean()
        clean_custom_slug(self, cleaned, 'service' if isinstance(self.instance, ServicePage) else 'project')
        for lang in ('uz', 'ru', 'en'):
            if not cleaned.get(f'seo_title_{lang}'):
                cleaned[f'seo_title_{lang}'] = cleaned.get(f'header_title_{lang}') or cleaned.get(f'title_{lang}', '')
            if not cleaned.get(f'seo_description_{lang}'):
                cleaned[f'seo_description_{lang}'] = ' '.join((cleaned.get(f'description_{lang}') or cleaned.get(f'header_subtitle_{lang}') or '').split())[:160]
        return cleaned

    class Meta:
        fields = '__all__'
        widgets = {
            'header_subtitle_uz': forms.Textarea(attrs={'rows': 2}),
            'header_subtitle_ru': forms.Textarea(attrs={'rows': 2}),
            'header_subtitle_en': forms.Textarea(attrs={'rows': 2}),
            'description_uz': forms.Textarea(attrs={'rows': 5}),
            'description_ru': forms.Textarea(attrs={'rows': 5}),
            'description_en': forms.Textarea(attrs={'rows': 5}),
            'cta_description_uz': forms.Textarea(attrs={'rows': 3}),
            'cta_description_ru': forms.Textarea(attrs={'rows': 3}),
            'cta_description_en': forms.Textarea(attrs={'rows': 3}),
            'seo_description_uz': forms.Textarea(attrs={'rows': 3}),
            'seo_description_ru': forms.Textarea(attrs={'rows': 3}),
            'seo_description_en': forms.Textarea(attrs={'rows': 3}),
        }


class ServicePageForm(ContentPageForm):
    hide_legacy_section_fields = True

    class Meta(ContentPageForm.Meta):
        model = ServicePage


class ProjectPageForm(ContentPageForm):
    hide_legacy_section_fields = True

    class Meta(ContentPageForm.Meta):
        model = ProjectPage


class ContentSectionForm(StyledModelForm):
    client_key = forms.CharField(required=False, widget=forms.HiddenInput)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['image_position'].required = False
        self.type_locked = False
        if self.instance.pk:
            content_fields = [f'{prefix}_{lang}' for prefix in ('badge', 'title', 'description', 'button_label') for lang in ('uz', 'ru', 'en')]
            self.type_locked = any(bool(getattr(self.instance, field, '')) for field in content_fields) or bool(self.instance.image or self.instance.button_url) or self.instance.blocks.exists()
        if self.type_locked:
            self.fields['section_type'].disabled = True
            self.fields['section_type'].help_text = 'Section turi mavjud ma’lumotlarni himoya qilish uchun o‘zgartirilmaydi. Boshqa tur uchun yangi section yarating.'

    def clean_image_position(self):
        return self.cleaned_data.get('image_position') or 'right'

    def clean_button_url(self):
        value = self.cleaned_data.get('button_url', '').strip()
        if value and not ((value.startswith('/') and not value.startswith('//') and '\\' not in value) or value.startswith('https://')):
            raise forms.ValidationError('Sayt ichidagi / yo‘l yoki https:// havola kiriting.')
        return value

    class Meta:
        fields = [
            'internal_name', 'section_type', 'background', 'columns', 'order', 'is_active',
            'badge_uz', 'badge_ru', 'badge_en',
            'title_uz', 'title_ru', 'title_en',
            'description_uz', 'description_ru', 'description_en',
            'image', 'image_position', 'button_label_uz', 'button_label_ru', 'button_label_en', 'button_url',
        ]
        widgets = {
            'description_uz': forms.Textarea(attrs={'rows': 2}),
            'description_ru': forms.Textarea(attrs={'rows': 2}),
            'description_en': forms.Textarea(attrs={'rows': 2}),
        }


class ServicePageSectionForm(ContentSectionForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['section_type'].choices = [('', '---------')] + list(self._meta.model.SectionType.choices)

    class Meta(ContentSectionForm.Meta):
        model = ServicePageSection


class ProjectPageSectionForm(ContentSectionForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['section_type'].choices = [('', '---------')] + list(self._meta.model.SectionType.choices)

    class Meta(ContentSectionForm.Meta):
        model = ProjectPageSection


class ServicePageItemForm(StyledModelForm):
    section_client_key = forms.CharField(required=False, widget=forms.HiddenInput)

    def __init__(self, *args, **kwargs):
        page = kwargs.pop('page', None)
        super().__init__(*args, **kwargs)
        self.fields['section'].label = 'Blok ko‘rinishi'
        self.fields['section'].choices = (
            ('highlight', 'Qisqa afzallik'),
            ('feature', 'Xususiyat kartasi'),
        )
        if 'page_section' in self.fields:
            self.fields['page_section'].queryset = page.sections.all() if page and page.pk else ServicePageSection.objects.none()

    def clean(self):
        cleaned_data = super().clean()
        if not cleaned_data.get('DELETE') and not cleaned_data.get('page_section') and not cleaned_data.get('section_client_key'):
            raise forms.ValidationError('Blok qaysi section ichida joylashishini tanlang.')
        return cleaned_data

    class Meta:
        model = ServicePageItem
        exclude = ['service']
        widgets = {
            'description_uz': forms.Textarea(attrs={'rows': 2}),
            'description_ru': forms.Textarea(attrs={'rows': 2}),
            'description_en': forms.Textarea(attrs={'rows': 2}),
        }


class ProjectPageItemForm(StyledModelForm):
    section_client_key = forms.CharField(required=False, widget=forms.HiddenInput)

    def __init__(self, *args, **kwargs):
        page = kwargs.pop('page', None)
        super().__init__(*args, **kwargs)
        self.fields['section'].label = 'Blok ko‘rinishi'
        self.fields['section'].choices = (
            ('highlight', 'Qisqa afzallik'),
            ('stage', 'Jarayon bosqichi'),
            ('metric', 'Raqamli ko‘rsatkich'),
            ('product', 'Mahsulot kartasi'),
            ('partner', 'Hamkor logotipi'),
        )
        if 'page_section' in self.fields:
            self.fields['page_section'].queryset = page.sections.all() if page and page.pk else ProjectPageSection.objects.none()

    def clean(self):
        cleaned_data = super().clean()
        if not cleaned_data.get('DELETE') and not cleaned_data.get('page_section') and not cleaned_data.get('section_client_key'):
            raise forms.ValidationError('Blok qaysi section ichida joylashishini tanlang.')
        return cleaned_data

    class Meta:
        model = ProjectPageItem
        exclude = ['project']
        widgets = {
            'description_uz': forms.Textarea(attrs={'rows': 2}),
            'description_ru': forms.Textarea(attrs={'rows': 2}),
            'description_en': forms.Textarea(attrs={'rows': 2}),
        }


ServicePageItemFormSet = inlineformset_factory(
    ServicePage,
    ServicePageItem,
    form=ServicePageItemForm,
    extra=0,
    can_delete=True,
)

ProjectPageItemFormSet = inlineformset_factory(
    ProjectPage,
    ProjectPageItem,
    form=ProjectPageItemForm,
    extra=0,
    can_delete=True,
)

ServicePageSectionFormSet = inlineformset_factory(
    ServicePage,
    ServicePageSection,
    form=ServicePageSectionForm,
    extra=0,
    can_delete=True,
)

ProjectPageSectionFormSet = inlineformset_factory(
    ProjectPage,
    ProjectPageSection,
    form=ProjectPageSectionForm,
    extra=0,
    can_delete=True,
)
