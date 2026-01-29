from django import forms
from .models import Question

class ExamBasicDetailsForm(forms.Form):
    exam_name = forms.CharField(max_length=100, label="Exam Name")
    exam_date = forms.DateField(label="Exam Date", widget=forms.DateInput(attrs={"type": "date"}))
    duration = forms.IntegerField(label="Duration (minutes)", min_value=1)

class SetSelectionForm(forms.Form):
    def __init__(self, *args, approved_sets=None, **kwargs):
        super().__init__(*args, **kwargs)
        choices = []
        if approved_sets is not None:
            # approved_sets may be a queryset/iterator of strings
            choices = [(s, s) for s in approved_sets]
        self.fields['selected_sets'] = forms.MultipleChoiceField(
            choices=choices,
            required=True,
            widget=forms.CheckboxSelectMultiple,
            label="Approved Sets"
        )
        self.fields['questions_per_set'] = forms.IntegerField(
            min_value=1,
            label="Questions per set"
        )

class QuestionForm(forms.ModelForm):
    class Meta:
        model = Question
        fields = [
            'section',
            'question_text',
            'option1', 'option2', 'option3', 'option4',
            'correct_option', 'correct_options'
        ]
        widgets = {
            'question_text': forms.Textarea(attrs={'rows': 3}),
        }
