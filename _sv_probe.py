import html as htmlmod
import re
from django.test import Client
from accounts.models import User
from core.models import SavedView

sv = SavedView.objects.filter(model_key='cases.litigationcases').first()
owner = User.objects.get(pk=sv.user_id)
c = Client(SERVER_NAME='localhost')
c.force_login(owner)

# 1) Get the list page and extract the saved pill's actual href (as a browser sees it)
r = c.get('/ar/cases/', follow=True)
page = r.content.decode(errors='replace')
m = re.search(r'qi-sv__item.*?href="([^"]+)"', page, re.S)
raw_href = m.group(1) if m else None
print('RAW href in HTML:', raw_href)
browser_href = htmlmod.unescape(raw_href) if raw_href else None
print('Browser-decoded :', browser_href)

# 2) Baseline: total cases with no filter
r0 = c.get('/ar/cases/?clear=1', follow=True)
total = re.search(r'\((\d+)\)', r0.content.decode(errors='replace'))
print('Total cases (cleared):', total.group(1) if total else '?')

# 3) Navigate to the saved view's browser href, count results
if browser_href:
    rv = c.get(browser_href, follow=True)
    body = rv.content.decode(errors='replace')
    cnt = re.search(r'qi-stat-value|\((\d+)\)', body)
    # objs_count is shown in title "(N)"
    title_cnt = re.search(r'ls-title">.*?\((\d+)\)', body, re.S)
    print('After saved view -> count:', title_cnt.group(1) if title_cnt else '?')
    print('Final URL:', rv.redirect_chain[-1][0] if rv.redirect_chain else '(no redirect)')
    # is the pill active now?
    print('pill is-active present:', 'qi-sv__pill is-active' in body and body.count('qi-sv__pill is-active'))
