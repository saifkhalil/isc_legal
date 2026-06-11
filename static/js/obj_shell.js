/* Object shell — tab routing, dirty-state guard, payments formset.
   Loaded on obj.html (View / Edit / Create) across all 6 modules.
*/
(function () {
  'use strict';

  function ready(fn) {
    if (document.readyState !== 'loading') fn();
    else document.addEventListener('DOMContentLoaded', fn);
  }

  function initTabs(root) {
    var tabs = root.querySelectorAll('[data-obj-tab]');
    var panes = root.querySelectorAll('[data-obj-pane]');
    if (!tabs.length) return;

    function activate(key, push) {
      tabs.forEach(function (t) { t.classList.toggle('is-active', t.dataset.objTab === key); });
      panes.forEach(function (p) { p.classList.toggle('is-active', p.dataset.objPane === key); });
      if (push && history.replaceState) {
        history.replaceState(null, '', '#' + key);
      }
    }

    tabs.forEach(function (t) {
      t.addEventListener('click', function (e) {
        e.preventDefault();
        activate(t.dataset.objTab, true);
      });
    });

    var hash = (window.location.hash || '').replace('#', '');
    var initial = hash && root.querySelector('[data-obj-tab="' + CSS.escape(hash) + '"]')
      ? hash
      : (tabs[0] && tabs[0].dataset.objTab);
    if (initial) activate(initial, false);
  }

  function initDirtyGuard(root) {
    var form = root.querySelector('[data-obj-form]');
    var bar = root.querySelector('[data-obj-actionbar]');
    if (!form || !bar) return;

    var statusEl = bar.querySelector('[data-obj-status]');
    var initial = serialize(form);
    var dirty = false;

    function setDirty(v) {
      dirty = v;
      if (statusEl) {
        statusEl.classList.toggle('is-dirty', v);
        statusEl.querySelector('[data-obj-status-text]').textContent =
          v ? (statusEl.dataset.unsavedLabel || 'Unsaved changes')
            : (statusEl.dataset.savedLabel || 'All changes saved');
        var ico = statusEl.querySelector('i');
        if (ico) ico.className = v ? 'bi bi-exclamation-circle-fill' : 'bi bi-check-circle-fill';
      }
    }

    form.addEventListener('input', function () { if (!dirty) setDirty(true); });
    form.addEventListener('change', function () { if (!dirty) setDirty(true); });

    bar.querySelectorAll('[data-obj-cancel]').forEach(function (btn) {
      btn.addEventListener('click', function (e) {
        if (dirty && !window.confirm(btn.dataset.confirm || 'Discard changes?')) {
          e.preventDefault();
        }
      });
    });

    window.addEventListener('beforeunload', function (e) {
      if (dirty && !form.dataset.submitting) { e.preventDefault(); e.returnValue = ''; }
    });
    form.addEventListener('submit', function () { form.dataset.submitting = '1'; });

    // Reveal sticky bar on first interaction or after small delay
    bar.classList.add('is-visible');

    function serialize(f) {
      var data = new FormData(f);
      var pairs = [];
      data.forEach(function (v, k) { pairs.push(k + '=' + v); });
      return pairs.join('&');
    }
  }

  function initPayments(root) {
    var container = root.querySelector('#obj-payments-list');
    var addBtn = root.querySelector('#obj-payments-add');
    var totalForms = root.querySelector('input[name$="-TOTAL_FORMS"]');
    if (!container || !addBtn || !totalForms) return;

    addBtn.addEventListener('click', function () {
      var count = parseInt(totalForms.value, 10);
      var first = container.querySelector('.obj-payments__row');
      if (!first) return;
      var clone = first.cloneNode(true);
      clone.style.display = '';
      Array.prototype.forEach.call(clone.querySelectorAll('input, select'), function (input) {
        if (input.type === 'checkbox' || input.type === 'radio') input.checked = false;
        else input.value = '';
        if (input.name) input.name = input.name.replace(/-\d+-/, '-' + count + '-');
        if (input.id) input.id = input.id.replace(/-\d+-/, '-' + count + '-');
      });
      clone.innerHTML = clone.innerHTML.replace(/-0-/g, '-' + count + '-');
      totalForms.value = count + 1;
      container.appendChild(clone);
    });

    container.addEventListener('click', function (e) {
      var btn = e.target.closest('.obj-payments__remove');
      if (!btn) return;
      var row = btn.closest('.obj-payments__row');
      if (!row) return;
      var del = row.querySelector('input[type=checkbox][name$="-DELETE"]');
      if (del) { del.checked = true; row.style.display = 'none'; }
      else { row.parentNode.removeChild(row); totalForms.value = parseInt(totalForms.value, 10) - 1; }
    });
  }

  ready(function () {
    var root = document.querySelector('[data-obj-shell]');
    if (!root) return;
    initTabs(root);
    initDirtyGuard(root);
    initPayments(root);
  });
})();
