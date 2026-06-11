# from django.utils.encoding import force_text
# from django.utils.hashcompat import md5_constructor
from django.core.cache import cache
from django.db.models import Model
from django.shortcuts import get_object_or_404
import os
import re
import subprocess
import unicodedata
from difflib import SequenceMatcher
from pdf2image import convert_from_path
from PIL import Image
import pytesseract

import cv2
import numpy as np


# ---------------------------------------------------------------------------
# Arabic text normalization & similarity
# ---------------------------------------------------------------------------
# Removes tashkeel/tatweel and folds common letter variants so visually-similar
# names compare equal: e.g. "ابي غرق" == "أبى غرق" == "آبي ٱلغرق".

_AR_DIACRITICS = re.compile(r'[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]')
_TATWEEL = '\u0640'


def normalize_arabic(text):
    """Return a canonicalized form of *text* suitable for equality comparisons.

    Strips diacritics, folds alef/ya/hamza/taa-marbuta variants, normalizes
    Persian look-alikes, collapses whitespace, and casefolds Latin characters.
    Safe to call on empty/None input.
    """
    if not text:
        return ''
    t = unicodedata.normalize('NFKC', str(text))
    t = t.replace(_TATWEEL, '')
    t = _AR_DIACRITICS.sub('', t)
    # alef variants: آ أ إ ٱ → ا
    t = re.sub(r'[\u0622\u0623\u0625\u0671]', '\u0627', t)
    # ya / alef maqsura / persian yeh → ي
    t = t.replace('\u0649', '\u064A').replace('\u06CC', '\u064A')
    # taa marbuta → ه
    t = t.replace('\u0629', '\u0647')
    # hamza on waw/ya → bare waw/ya
    t = t.replace('\u0624', '\u0648').replace('\u0626', '\u064A')
    # persian kaf → arabic kaf
    t = t.replace('\u06A9', '\u0643')
    # strip "ال" leading article? — intentionally NOT stripped (changes meaning)
    t = re.sub(r'\s+', ' ', t).strip()
    return t.casefold()


def arabic_similarity(a, b):
    """Ratio in [0, 1] of normalized *a* vs *b* (1.0 = identical)."""
    return SequenceMatcher(None, normalize_arabic(a), normalize_arabic(b)).ratio()


def is_embedded(request):
    """True when the page is rendered inside the create/edit modal iframe."""
    return bool(request.GET.get('embed'))


def post_create_redirect(request, view_url_name, list_url_name, **kwargs):
    """Redirect after a successful create, honouring the site setting.

    ``SiteSetting.create_redirect_target`` chooses the destination:
    ``'detail'`` opens the new record, ``'list'`` returns to the list.

    For embedded creates (``?embed=1``) a tiny page is returned that tells the
    parent window to navigate to that destination; otherwise a normal redirect
    is returned.
    """
    from django.urls import reverse
    from django.shortcuts import render, redirect

    target = 'detail'
    try:
        from core.models import SiteSetting
        target = SiteSetting.load().create_redirect_target or 'detail'
    except Exception:
        pass

    if target == 'list':
        url = reverse(list_url_name)
    else:
        url = reverse(view_url_name, kwargs=kwargs)

    if is_embedded(request):
        return render(request, 'includes/_embed_created.html', {'redirect_url': url})
    return redirect(url)


def find_similar(name, queryset, *, field='name', threshold=0.85, exclude_pk=None):
    """Scan *queryset* for the closest match to *name*.

    Returns ``(obj, ratio)`` for the best match if its ratio meets *threshold*
    (or normalized forms are equal), else ``(None, 0.0)``. Linear scan — fine
    for small lookup tables (<10k rows).
    """
    target = normalize_arabic(name)
    if not target:
        return None, 0.0
    best, best_ratio = None, 0.0
    for obj in queryset:
        if exclude_pk and getattr(obj, 'pk', None) == exclude_pk:
            continue
        other = normalize_arabic(getattr(obj, field, ''))
        if not other:
            continue
        if other == target:
            return obj, 1.0
        r = SequenceMatcher(None, target, other).ratio()
        if r > best_ratio:
            best, best_ratio = obj, r
    if best_ratio >= threshold:
        return best, best_ratio
    return None, 0.0


def find_similar_all(name, queryset, *, field='name', threshold=0.85,
                     exclude_pk=None, limit=10):
    """Return up to *limit* matches as ``[(obj, ratio), ...]`` sorted by ratio
    desc. Normalized-equal matches always come first with ratio 1.0.
    """
    target = normalize_arabic(name)
    if not target:
        return []
    matches = []
    for obj in queryset:
        if exclude_pk and getattr(obj, 'pk', None) == exclude_pk:
            continue
        other = normalize_arabic(getattr(obj, field, ''))
        if not other:
            continue
        r = 1.0 if other == target else SequenceMatcher(None, target, other).ratio()
        if r >= threshold:
            matches.append((obj, r))
    matches.sort(key=lambda t: t[1], reverse=True)
    return matches[:limit]


# def cache_key_func(view_instance, view_method, request, args, kwargs):
#     path = request.build_absolute_uri()
#     query_params = request.query_params.dict()
#     key = ':'.join([view_instance.__class__.__name__, view_method.__name__, path, force_text(sorted(query_params.items()))])
#     return md5_constructor(key).hexdigest()

class LegalCache:
    def __init__(self, model, obj_id=None):
        """
        Initialize LegalCache with a model and optional object ID.
        :param model: The Django model class.
        :param obj_id: The ID of the specific object (optional).
        """
        if not issubclass(model, Model):
            raise ValueError("Invalid model class provided.")
        self.model = model
        self.obj_id = obj_id

    def get_object(self):
        """
        Retrieve a single object from the cache or database.
        :return: The object instance.
        """
        if not self.obj_id:
            raise ValueError("Object ID is required for get_object().")

        cache_key = f"{self.model.__name__.lower()}_{self.obj_id}"
        data = cache.get(cache_key)

        if data is None:
            data = get_object_or_404(self.model, id=self.obj_id)
            cache.set(cache_key, data, timeout=None)  # Cache for 1 hour

        return data

    def get_objects(self):
        """
        Retrieve a queryset of all non-deleted objects from the cache or database.
        :return: Queryset of objects.
        """
        cache_key = f"{self.model.__name__.lower()}_all"
        data = cache.get(cache_key)

        if data is None:
            data = self.model.objects.filter(is_deleted=False).order_by("-created_at")
            cache.set(cache_key, data, timeout=None)  # Cache for 1 hour

        return data

    def clear_object_cache(self):
        """
        Clear cache for a specific object.
        """
        if not self.obj_id:
            raise ValueError("Object ID is required for clear_object_cache().")

        cache_key = f"{self.model.__name__.lower()}_{self.obj_id}"
        cache.delete(cache_key)

    def clear_objects_cache(self):
        """
        Clear cache for all objects of the model.
        """
        cache_key = f"{self.model.__name__.lower()}_all"
        cache.delete(cache_key)

    def clear_all_caches(self):
        """
        Clears both object-specific and model-wide cache.
        """
        self.clear_objects_cache()
        if self.obj_id:
            self.clear_object_cache()

def convert_office_to_pdf(input_path, output_dir):
    subprocess.run([
        'libreoffice', '--headless', '--convert-to', 'pdf',
        input_path, '--outdir', output_dir
    ])
    base = os.path.splitext(os.path.basename(input_path))[0]
    return os.path.join(output_dir, f'{base}.pdf')

def extract_images_from_pdf(pdf_path):
    return convert_from_path(pdf_path)

def preprocess_image_for_ocr(pil_image):
    # Convert PIL image to OpenCV format
    img_array = np.array(pil_image.convert('L'))  # Grayscale
    _, thresh = cv2.threshold(img_array, 150, 255, cv2.THRESH_BINARY)
    return Image.fromarray(thresh)

def extract_text_from_image(image):
    image = preprocess_image_for_ocr(image)
    return pytesseract.image_to_string(image, lang='ara+eng')

