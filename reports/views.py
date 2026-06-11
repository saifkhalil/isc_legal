import json

from django.contrib.auth.decorators import login_required
from django.core.serializers.json import DjangoJSONEncoder
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils.safestring import mark_safe

from .permissions import executive_required, manager_required, role_for
from .services import executive_kpis, lawyer_kpis, manager_kpis, parse_range


def _js(value) -> str:
    """Render a Python value as a safe JS literal string."""
    return mark_safe(json.dumps(value, default=str))


@login_required
def reports_home(request):
    role = role_for(request.user)
    return redirect(f"reports_{role}")


@login_required
def lawyer_dashboard(request):
    data = lawyer_kpis(request.user)
    return render(request, "reports/lawyer.html", {
        "data": data,
        "active_role": "lawyer",
        "role": role_for(request.user),
        "by_stage_js": _js(data["by_stage"]),
    })


@manager_required
def manager_dashboard(request):
    rng = parse_range(request.GET.get("start"), request.GET.get("end"), default_days=30)
    data = manager_kpis(rng)
    return render(request, "reports/manager.html", {
        "data": data,
        "active_role": "manager",
        "role": role_for(request.user),
        "range": data["range"],
        "workload_cases_js": _js(data["workload_cases"]),
        "workload_tasks_js": _js(data["workload_tasks"]),
        "by_stage_js": _js(data["by_stage"]),
        "by_court_js": _js(data["by_court"]),
    })


@executive_required
def executive_dashboard(request):
    data = executive_kpis()
    return render(request, "reports/executive.html", {
        "data": data,
        "active_role": "executive",
        "role": role_for(request.user),
        "trend_js": _js(data["trend"]),
        "by_type_js": _js(data["by_type"]),
        "by_category_js": _js(data["by_category"]),
    })


# --- JSON endpoints (charts can fetch fresh data without page reload) ---
@login_required
def lawyer_json(request):
    return JsonResponse(lawyer_kpis(request.user), encoder=DjangoJSONEncoder)


@manager_required
def manager_json(request):
    rng = parse_range(request.GET.get("start"), request.GET.get("end"), default_days=30)
    return JsonResponse(manager_kpis(rng), safe=False, encoder=DjangoJSONEncoder)


@executive_required
def executive_json(request):
    return JsonResponse(executive_kpis(), safe=False, encoder=DjangoJSONEncoder)
