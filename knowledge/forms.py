"""Knowledge base forms."""

from django import forms

from knowledge.models import Article, ArticleAttachment, Category, Subcategory, Tag


class ArticleForm(forms.ModelForm):
  """Create/edit article with rich text content."""

  tags_input = forms.CharField(
    required=False,
    widget=forms.TextInput(attrs={
      'placeholder': 'Enter tags separated by commas',
    }),
    help_text='Comma-separated tags',
  )

  class Meta:
    model = Article
    fields = [
      'title', 'content', 'excerpt', 'category', 'subcategory',
      'status', 'is_featured',
    ]
    widgets = {
      'content': forms.Textarea(attrs={'rows': 15, 'class': 'rich-editor'}),
      'excerpt': forms.Textarea(attrs={'rows': 3}),
    }

  def __init__(self, *args, **kwargs):
    super().__init__(*args, **kwargs)
    if self.instance.pk:
      self.fields['tags_input'].initial = ', '.join(
        t.name for t in self.instance.tags.all()
      )
    self.fields['subcategory'].queryset = Subcategory.objects.none()
    if 'category' in self.data:
      try:
        cat_id = int(self.data.get('category'))
        self.fields['subcategory'].queryset = Subcategory.objects.filter(category_id=cat_id)
      except (ValueError, TypeError):
        pass
    elif self.instance.pk and self.instance.category_id:
      self.fields['subcategory'].queryset = Subcategory.objects.filter(
        category=self.instance.category,
      )

  def save(self, commit=True):
    article = super().save(commit=False)
    if commit:
      article.save()
      self._save_tags(article)
      self.save_m2m()
    return article

  def _save_tags(self, article):
    tags_str = self.cleaned_data.get('tags_input', '')
    article.tags.clear()
    for name in [t.strip() for t in tags_str.split(',') if t.strip()]:
      tag, _ = Tag.objects.get_or_create(name=name)
      article.tags.add(tag)


class ArticleAttachmentForm(forms.ModelForm):
  """Upload PDF, DOCX, or image attachments to an article."""

  class Meta:
    model = ArticleAttachment
    fields = ['file']

  def clean_file(self):
    from knowledge.attachments import validate_attachment
    f = self.cleaned_data['file']
    error = validate_attachment(f)
    if error:
      raise forms.ValidationError(error)
    return f


class SearchForm(forms.Form):
  """Knowledge base search."""

  q = forms.CharField(
    required=False,
    widget=forms.TextInput(attrs={
      'placeholder': 'Search articles...',
      'class': 'search-input',
    }),
  )
  category = forms.ModelChoiceField(
    queryset=Category.objects.all(),
    required=False,
    empty_label='All Categories',
  )
