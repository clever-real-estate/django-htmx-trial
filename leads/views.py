from __future__ import annotations

from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import HttpRequest, HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from .forms import StatusChangeForm
from .models import DuplicateMatch, Lead, LeadStatus
from .queries import annotated_lead_queryset, apply_filters
from .services import change_lead_status

PAGE_SIZE = 25


def queue(request: HttpRequest) -> HttpResponse:
    status = request.GET.get("status", "").strip()
    duplicate = request.GET.get("duplicate", "").strip()

    qs = apply_filters(annotated_lead_queryset(), status=status, duplicate=duplicate)
    paginator = Paginator(qs, PAGE_SIZE)
    page = paginator.get_page(request.GET.get("page"))

    context = {
        "page_obj": page,
        "paginator": paginator,
        "status_choices": LeadStatus.choices,
        "selected_status": status,
        "selected_duplicate": duplicate,
        "duplicate_choices": [
            ("", "All"),
            ("any", "Any duplicate"),
            ("strong", "Strong (email/phone)"),
            ("weak", "Weak (name+ZIP)"),
            ("none", "No duplicate"),
        ],
    }
    return render(request, "leads/queue.html", context)


def detail(request: HttpRequest, pk: int) -> HttpResponse:
    lead = get_object_or_404(
        Lead.objects.select_related("raw"), pk=pk
    )

    status_changes = (
        lead.status_changes.select_related("changed_by").order_by("-changed_at")
    )

    matches = (
        DuplicateMatch.objects.filter(Q(lead_a=lead) | Q(lead_b=lead))
        .select_related("lead_a__raw", "lead_b__raw")
        .order_by("signal", "id")
    )
    duplicates = []
    for match in matches:
        other = match.lead_b if match.lead_a_id == lead.id else match.lead_a
        duplicates.append({
            "other": other,
            "signal": match.signal,
            "signal_display": match.get_signal_display(),
        })

    return render(
        request,
        "leads/detail.html",
        {
            "lead": lead,
            "status_changes": status_changes,
            "duplicates": duplicates,
        },
    )


VALID_PARTIALS = {"queue_row", "detail_main", "detail_dupe"}


@require_http_methods(["POST"])
def update_status(request: HttpRequest, pk: int) -> HttpResponse:
    lead = get_object_or_404(Lead, pk=pk)
    form = StatusChangeForm(request.POST)
    if not form.is_valid():
        return HttpResponseBadRequest("Invalid status change")

    change = change_lead_status(
        lead=lead,
        to_status=form.cleaned_data["to_status"],
        note=form.cleaned_data["note"],
        user=request.user,
    )

    if not request.htmx:
        messages.success(request, f"Lead #{pk} updated.")
        return redirect(request.META.get("HTTP_REFERER") or "leads:queue")

    partial = request.POST.get("partial", "queue_row")
    if partial not in VALID_PARTIALS:
        partial = "queue_row"

    lead.refresh_from_db(fields=["status"])

    if partial == "queue_row":
        annotated = annotated_lead_queryset().get(pk=pk)
        return render(request, "leads/_row.html", {"lead": annotated})

    if partial == "detail_main":
        return render(
            request,
            "leads/_main_status_response.html",
            {"lead": lead, "new_change": change},
        )

    return render(request, "leads/_dup_status.html", {"lead": lead})
