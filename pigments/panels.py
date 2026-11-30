"""Custom Wagtail admin panels for the pigments models."""
from wagtail.admin.panels import Panel


class EquivalentPaintsPanel(Panel):
    """Read-only list of the paints made from exactly the same pigments as this one."""

    class BoundPanel(Panel.BoundPanel):
        template_name = 'pigments/admin/equivalent_paints_panel.html'

        def get_context_data(self, parent_context=None):
            context = super().get_context_data(parent_context)
            # Use the saved paint: after a failed save, self.instance holds the
            # rejected form values, not the codes the paint actually has.
            paint = self.instance
            saved = type(paint).objects.filter(pk=paint.pk).first() if paint.pk else None
            context['has_codes'] = bool(saved and saved.pigment_code)
            context['equivalents'] = saved.equivalents() if context['has_codes'] else []
            return context
