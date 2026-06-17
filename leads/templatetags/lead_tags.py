from django import template

from leads.models import LeadStatus

register = template.Library()


_STATUS_CLASSES = {
    LeadStatus.NEEDS_REVIEW: "bg-slate-100 text-slate-700",
    LeadStatus.DUPLICATE: "bg-rose-100 text-rose-800",
    LeadStatus.QUALIFIED: "bg-emerald-100 text-emerald-800",
    LeadStatus.REJECTED: "bg-zinc-200 text-zinc-700",
}


@register.simple_tag
def status_badge_class(status: str) -> str:
    return _STATUS_CLASSES.get(status, "bg-slate-100 text-slate-700")
