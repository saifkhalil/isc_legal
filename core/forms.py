from django import forms
from core.models import documents, Path, court
from core.utils import find_similar, find_similar_all, normalize_arabic
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

import os


class CourtForm(forms.ModelForm):
    class Meta:
        model = court
        fields = ["name"]
        widgets = {
            "name": forms.TextInput(
                attrs={"class": "form-control", "placeholder": _("Court name"), "autofocus": "autofocus"}
            ),
        }

    def clean_name(self):
        name = (self.cleaned_data.get("name") or "").strip()
        if not name:
            raise ValidationError(_("Name is required."))

        exclude_pk = self.instance.pk if (self.instance and self.instance.pk) else None
        qs = court.objects.filter(is_deleted=False)
        if exclude_pk:
            qs = qs.exclude(pk=exclude_pk)

        # Fast path: exact case-insensitive match.
        exact = qs.filter(name__iexact=name).first()
        if exact:
            self.similar_matches = [(exact, 1.0)]
            raise ValidationError(_("A court with this name already exists."))

        # Arabic-aware similarity (folds alef/ya/hamza/diacritic variants
        # and catches typos via Levenshtein-like ratio).
        matches = find_similar_all(name, qs, field="name", threshold=0.85,
                                   exclude_pk=exclude_pk)
        if matches:
            self.similar_matches = matches
            best, ratio = matches[0]
            if ratio >= 1.0:
                raise ValidationError(
                    _('A court with a similar name already exists: "%(name)s".'),
                    params={"name": best.name},
                )
            raise ValidationError(
                _('Name is too similar to an existing court: "%(name)s" (%(pct)d%% match).'),
                params={"name": best.name, "pct": int(round(ratio * 100))},
            )

        return name


class DocumentForm(forms.ModelForm):
    class Meta:
        model = documents
        fields = ['name', 'attachment']

    def clean_attachment(self):
        attachment = self.cleaned_data.get('attachment')

        allowed_extensions = ['.pdf', '.doc', '.docx', '.xls', '.xlsx','.ppt','.pptx'
                              '.jpg', '.jpeg', '.png', '.gif', '.bmp','.tif', '.tiff']

        if attachment:
            ext = os.path.splitext(attachment.name)[1].lower()  # Get file extension
            if ext not in allowed_extensions:
                raise ValidationError(
                    _('Unsupported file type: %(ext)s. Allowed types are: %(types)s.'),
                    code='invalid_extension',
                    params={'ext': ext, 'types': allowed_extensions}
                )

        return attachment