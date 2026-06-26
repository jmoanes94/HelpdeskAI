"""Support ticket forms."""

from django import forms

from tickets.models import Ticket, TicketAttachment


class TicketForm(forms.ModelForm):
  """Create a support ticket."""

  class Meta:
    model = Ticket
    fields = ['title', 'description', 'priority']
    widgets = {
      'description': forms.Textarea(attrs={'rows': 6}),
    }


class TicketStaffForm(forms.ModelForm):
  """Staff ticket management form."""

  class Meta:
    model = Ticket
    fields = ['status', 'priority', 'assigned_staff']


class TicketAttachmentForm(forms.ModelForm):
  """Upload attachments to a support ticket."""

  class Meta:
    model = TicketAttachment
    fields = ['file']

  def clean_file(self):
    from knowledge.attachments import validate_attachment
    f = self.cleaned_data['file']
    error = validate_attachment(f)
    if error:
      raise forms.ValidationError(error)
    return f
