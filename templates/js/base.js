{% load i18n %}

$(document).ready(function() {
     AOS.init();
     var tab_url = window.location.pathname.replace(/^((?:[^\/]*\/){3}).*$/, "$1");
     var active_tab = document.querySelectorAll(`a[href='${tab_url}']`);
    active_tab[0].classList.add('active');

  const sessionTimeout = {{ session_timeout }} * 1000;
  const warningBefore = 60 * 1000;       // 1 minute before logout

  let warningTimer, logoutTimer;
  const timeoutModal = new bootstrap.Modal(document.getElementById('sessionTimeoutModal'));

  function startTimers() {
    clearTimeout(warningTimer);
    clearTimeout(logoutTimer);

    warningTimer = setTimeout(() => {
      timeoutModal.show();
      startCountdown(60);
    }, sessionTimeout - warningBefore);

    logoutTimer = setTimeout(() => {
      window.location.href = "{% url 'account_logout' %}";
    }, sessionTimeout);
  }

  function startCountdown(seconds) {
    const countdownElem = document.getElementById('countdown');
    let remaining = seconds;
    countdownElem.innerText = remaining;
    const interval = setInterval(() => {
      remaining--;
      countdownElem.innerText = remaining;
      if (remaining <= 0) clearInterval(interval);
    }, 1000);
  }

  ['click', 'mousemove', 'keydown'].forEach(event =>
    document.addEventListener(event, () => startTimers())
  );

  document.getElementById('stayLoggedInBtn').addEventListener('click', () => {
    timeoutModal.hide();
    startTimers();
  });

  startTimers();
  });

  document.addEventListener("DOMContentLoaded", function () {
        // Request permission for browser notifications
        if ("Notification" in window) {
            Notification.requestPermission().then((result) => {
                console.log("Notification permission:", result);
            });
        }
        const popoverTriggerList = document.querySelectorAll('[data-bs-toggle="popover"]')
const popoverList = [...popoverTriggerList].map(popoverTriggerEl => new bootstrap.Popover(popoverTriggerEl))
var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'))
var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
  return new bootstrap.Tooltip(tooltipTriggerEl)
})
    });
     var socket = new WebSocket("ws://" + window.location.host + "/ws/notifications/");
     // Locale-aware base for notification open links (0 is a placeholder id).
     var NOTIF_OPEN_BASE = "{% url 'open_notification' notification_id=0 %}";
     function notifOpenUrl(id) { return NOTIF_OPEN_BASE.replace('/0/open', '/' + id + '/open'); }
             var translations = document.getElementById("translations");
        var translatedActions = {
            "created": translations.dataset.created,
            "updated": translations.dataset.updated,
            "deleted": translations.dataset.deleted,
            "assign": translations.dataset.assign || "Assigned",
            "reminder": translations.dataset.reminder || "Reminder",
            "mention": translations.dataset.mention || "Mentioned you in",
            "shared": translations.dataset.shared || "Shared with you",
            "late": translations.dataset.late || "Late"
        };
                  var models = document.getElementById("models");
          var translatedModels = {
              "administrativeinvestigation": models.dataset.administrativeinvestigation,
              "notation": models.dataset.notation,
              "task": models.dataset.task,
              "hearing": models.dataset.hearing,
              "litigationcases": models.dataset.litigationcases,
              "path": models.dataset.path,
          };
    socket.onmessage = function (event) {
        var notification = JSON.parse(event.data);
        if (notification.type === 'user.status') {
            console.log('User ID:', notification.user_id, 'is now', notification.status);
            return;
        }
        console.log(notification);
        var modelTranslated = translatedModels[notification.content_type] || notification.content_type;
        var notificationDropdown = document.getElementById("notificationItems");
        var actionTranslated = translatedActions[notification.action] || notification.action;

        var actionIcon = notification.action === 'created' ? 'bi-plus-lg'
                       : notification.action === 'updated' ? 'bi-pencil'
                       : notification.action === 'deleted' ? 'bi-trash'
                       : notification.action === 'assign' ? 'bi-person-plus'
                       : notification.action === 'reminder' ? 'bi-bell'
                       : notification.action === 'mention' ? 'bi-at'
                       : notification.action === 'shared' ? 'bi-person-plus'
                       : notification.action === 'late' ? 'bi-clock-history'
                       : 'bi-info-circle';
        var iconClass  = 'notif-icon-' + notification.action;

        var newItem = document.createElement("li");
        newItem.className = "notif-item is-unread";
        newItem.innerHTML = '<a class="notification-item" href="' + notifOpenUrl(notification.id) + '" data-id="' + notification.id + '">'
            + '<span class="notif-icon ' + iconClass + '" aria-hidden="true"><i class="bi ' + actionIcon + '"></i></span>'
            + '<div class="notif-body">'
            + '  <p class="notif-text"><span class="notif-action-label">' + actionTranslated + '</span> '
            + '  <span class="notif-subject">' + modelTranslated + '</span> '
            + '  <span class="notif-object">' + notification.object_name + '</span></p>'
            + '  <p class="notif-meta"><i class="bi bi-person"></i> <strong>' + notification.action_by + '</strong>'
            + '  <span class="notif-dot">&middot;</span> <span>' + notification.timestamp + '</span></p>'
            + '</div>'
            + '<span class="notif-unread-dot"></span>'
            + '</a>';

        var noNotif = document.getElementById("no_notifications");
        if (noNotif) noNotif.remove();

        notificationDropdown.insertBefore(newItem, notificationDropdown.firstChild);

        var countEl = document.getElementById("notificationCount");
        var curCount = parseInt(countEl.innerText) || 0;
        countEl.innerText = curCount + 1;
        var badge = countEl.closest('.notif-badge');
        if (badge) badge.classList.remove('d-none');
        var pulse = document.querySelector('.notif-pulse');
        if (!pulse) {
            var bell = document.getElementById("notificationDropdown");
            var p = document.createElement("span");
            p.className = "notif-pulse";
            p.setAttribute("aria-hidden", "true");
            bell.appendChild(p);
        }

        if ("Notification" in window && Notification.permission === "granted") {
            var notificationContent = notification.action_by + ' ' + actionTranslated + ' ' + notification.object_name;
            var browserNotif = new Notification("{% trans 'Legal App - New Notification' %}", {
                body: notificationContent,
                icon: "/static/images/qilogo.svg",
                requireInteraction: true,
                tag: 'notif-' + notification.id,
            });
            browserNotif.onclick = function (event) {
                event.preventDefault();
                window.focus();
                window.location.href = notifOpenUrl(notification.id);
                browserNotif.close();
            };
        }
    };


    socket.onclose = function () {
        console.log("WebSocket closed.");
    };

     var page = 1;
    var loading = false;
    var hasMore = true;

    function buildNotifItem(notification, actionTranslated, modelTranslated) {
        var actionIcon = notification.action === 'created' ? 'bi-plus-lg'
                       : notification.action === 'updated' ? 'bi-pencil'
                       : notification.action === 'deleted' ? 'bi-trash'
                       : notification.action === 'assign' ? 'bi-person-plus'
                       : notification.action === 'reminder' ? 'bi-bell'
                       : notification.action === 'mention' ? 'bi-at'
                       : notification.action === 'shared' ? 'bi-person-plus'
                       : notification.action === 'late' ? 'bi-clock-history'
                       : 'bi-info-circle';
        var iconClass  = 'notif-icon-' + notification.action;
        var isUnread = !notification.is_read;

        var li = document.createElement("li");
        li.className = "notif-item" + (isUnread ? " is-unread" : "");
        li.innerHTML = '<a class="notification-item" href="' + notifOpenUrl(notification.id) + '" data-id="' + notification.id + '">'
            + '<span class="notif-icon ' + iconClass + '" aria-hidden="true"><i class="bi ' + actionIcon + '"></i></span>'
            + '<div class="notif-body">'
            + '  <p class="notif-text"><span class="notif-action-label">' + (actionTranslated || notification.action) + '</span> '
            + '  <span class="notif-subject">' + (modelTranslated || notification.content_type) + '</span> '
            + '  <span class="notif-object">' + notification.object_name + '</span></p>'
            + '  <p class="notif-meta"><i class="bi bi-person"></i> <strong>' + notification.action_by + '</strong>'
            + '  <span class="notif-dot">&middot;</span> <span>' + notification.timestamp + '</span></p>'
            + '</div>'
            + (isUnread ? '<span class="notif-unread-dot"></span>' : '')
            + '</a>';
        return li;
    }

    function loadMoreNotifications() {
        if (!hasMore || loading) return;
        loading = true;
        page += 1;

        var loadMoreBtn = document.getElementById("notifLoadMore");
        if (loadMoreBtn) {
            loadMoreBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span> {% trans "Loading..." %}';
            loadMoreBtn.disabled = true;
        }

        fetch("{% url 'load_more_notifications' %}?page=" + page)
            .then(function(response) { return response.json(); })
            .then(function(data) {
                var list = document.getElementById("notificationItems");
                var models = document.getElementById("models");
                var translations = document.getElementById("translations");
                var tActions = {
                    "created": translations.dataset.created,
                    "updated": translations.dataset.updated,
                    "deleted": translations.dataset.deleted,
                    "assign": translations.dataset.assign || "Assigned",
                    "reminder": translations.dataset.reminder || "Reminder",
                    "late": translations.dataset.late || "Late"
                };
                var tModels = {
                    "administrativeinvestigation": models.dataset.administrativeinvestigation,
                    "notation": models.dataset.notation,
                    "task": models.dataset.task,
                    "hearing": models.dataset.hearing,
                    "litigationcases": models.dataset.litigationcases,
                    "path": models.dataset.path,
                };

                data.notifications.forEach(function(n) {
                    var actionT = tActions[n.action] || n.action;
                    var modelT  = tModels[n.content_type] || n.content_type;
                    list.appendChild(buildNotifItem(n, actionT, modelT));
                });

                hasMore = data.has_more;
                loading = false;

                if (loadMoreBtn) {
                    if (hasMore) {
                        loadMoreBtn.innerHTML = '<i class="bi bi-arrow-down-circle"></i> {% trans "Load more" %}';
                        loadMoreBtn.disabled = false;
                    } else {
                        loadMoreBtn.remove();
                    }
                }
            })
            .catch(function(error) {
                console.error("Error loading more notifications:", error);
                loading = false;
                if (loadMoreBtn) {
                    loadMoreBtn.innerHTML = '<i class="bi bi-arrow-down-circle"></i> {% trans "Load more" %}';
                    loadMoreBtn.disabled = false;
                }
            });
    }

    /* Trigger load-more when scrolling near the bottom of the list
       OR clicking the "Load more" button */
    document.getElementById("notificationItems").addEventListener("scroll", function () {
        if (this.scrollTop + this.clientHeight >= this.scrollHeight - 10) {
            loadMoreNotifications();
        }
    });
    var loadBtn = document.getElementById("notifLoadMore");
    if (loadBtn) loadBtn.addEventListener("click", loadMoreNotifications);
  {% if request.not_read_notifications_count > 0 %}
    document.getElementById("read_all_notifications").addEventListener('click', function() {
        if (confirm('{% trans "Are you sure you want to read all notifications?" %}')) {
          fetch("{% url 'read_all_notifications'  %}", {
            method: 'POST',
            headers: {
              'X-CSRFToken': '{{ csrf_token }}',
              'Content-Type': 'application/json'
            },
            body: JSON.stringify({})
          })
          .then(response => response.json())
          .then(data => {
            if (data.success) {
              alert(data.message);
              // Option 1: Remove the row from the table
              //this.closest('tr').remove();
              // Option 2: Or, reload the page to reflect changes:
              window.location.reload();
            } else {
              alert('Error: ' + data.message);
            }
          })
          .catch(error => {
            console.error('Error:', error);
            alert('{% trans "An error occurred while read all notifications" %}');
          });
        }
      });
  {% endif %}
{% if request.not_deleted_notifications_count > 0 %}
    document.getElementById("delete_all_notifications").addEventListener('click', function() {
        if (confirm('{% trans "Are you sure you want to delete all notifications?" %}')) {
          fetch("{% url 'delete_all_notifications'  %}", {
            method: 'POST',
            headers: {
              'X-CSRFToken': '{{ csrf_token }}',
              'Content-Type': 'application/json'
            },
            body: JSON.stringify({})
          })
          .then(response => response.json())
          .then(data => {
            if (data.success) {
              alert(data.message);
              // Option 1: Remove the row from the table
              //this.closest('tr').remove();
              // Option 2: Or, reload the page to reflect changes:
              window.location.reload();
            } else {
              alert('Error: ' + data.message);
            }
          })
          .catch(error => {
            console.error('Error:', error);
            alert('{% trans "An error occurred while delete all notifications" %}');

          });
        }
      });
  {% endif %}