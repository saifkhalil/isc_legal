{% load i18n %}
<script>
  $(document).ready(function () {
    const users = [
      {% for user in mention_users %}
      {
        key: "{{ user.username|escapejs }}",
        value: "{{ user.username|escapejs }}",
        name: "{{ user.username|escapejs }}",
        email: "{{ user.email|escapejs }}",
        avatar: "{% if user.photo %}{{ user.photo.url|escapejs }}{% endif %}",
        initials: "{{ user.username|slice:':1'|upper|escapejs }}"
      }{% if not forloop.last %},{% endif %}
      {% endfor %}
    ];

    const escapeHtml = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({
      '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
    }[c]));

    const tribute = new Tribute({
      trigger: '@',
      lookup: 'name',
      fillAttr: 'name',
      menuItemLimit: 8,
      values: users,
      noMatchTemplate: function () {
        return '<div class="tr-empty"><i class="bi bi-person-x"></i>{% trans "No people found" %}</div>';
      },
      selectTemplate: function (item) {
        return '@' + item.original.key;
      },
      menuItemTemplate: function (item) {
        const o = item.original;
        const avatar = o.avatar
          ? '<img src="' + escapeHtml(o.avatar) + '" alt="" loading="lazy">'
          : escapeHtml(o.initials);
        return (
          '<div class="tr-item">' +
            '<span class="tr-item__avatar">' + avatar + '</span>' +
            '<span class="tr-item__info">' +
              '<span class="tr-item__name">' + escapeHtml(o.name) + '</span>' +
              (o.email ? '<span class="tr-item__email">' + escapeHtml(o.email) + '</span>' : '') +
            '</span>' +
            '<span class="tr-item__at" aria-hidden="true"><i class="bi bi-at"></i></span>' +
          '</div>'
        );
      }
    });

    document.querySelectorAll('[id="content"]').forEach((el) => tribute.attach(el));
  });
</script>